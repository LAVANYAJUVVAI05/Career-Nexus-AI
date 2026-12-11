from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.ai.adaptive_assessment.engine import (
    compute_session_budget,
    get_available_question_counts,
    initialize_adaptive_state,
    select_next_question,
    update_adaptive_state_on_answer,
)
from app.ai.career_recommender.recommender import compute_career_recommendations
from app.ai.proficiency_engine.calculator import calculate_skill_proficiency_and_confidence
from app.core.config import settings
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import (
    AssessmentAnswer,
    AssessmentSession,
    CareerRecommendation,
    CareerRole,
    Question,
    Resume,
    SkillAssessmentResult,
    User,
    UserSkill,
)
from app.schemas.schemas import AssessmentAnswerRequest, AssessmentStartRequest
from app.services.activity_service import log_activity

router = APIRouter(prefix="/assessment", tags=["Adaptive Assessment"])


def _get_user_session(db: Session, session_id: int, user: User) -> AssessmentSession:
    session = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.id == session_id, AssessmentSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Assessment session not found.")
    return session


@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_assessment(
    payload: AssessmentStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    requested_max = payload.max_questions or settings.ASSESSMENT_MAX_QUESTIONS
    # Deduplicate while preserving order
    deduped_skills = list(dict.fromkeys(s.strip() for s in payload.selected_skills if s.strip()))

    # Filter to skills that actually have questions in the question bank
    question_counts = get_available_question_counts(db)
    valid_skills = [s for s in deduped_skills if question_counts.get(s, 0) > 0]
    unsupported = [s for s in deduped_skills if question_counts.get(s, 0) == 0]

    if not valid_skills:
        raise HTTPException(
            status_code=400,
            detail="None of the selected skills have assessment questions available yet.",
        )

    # Respect per-session skill limit and dynamic question-bank availability
    max_skills_in_session = min(
        settings.MAX_SELECTED_SKILLS,
        max(1, requested_max // settings.INITIAL_QUESTIONS_PER_SKILL),
    )
    active_skills = valid_skills[:max_skills_in_session]
    deferred_skills = valid_skills[max_skills_in_session:] + unsupported

    budget = compute_session_budget(db, active_skills, requested_max)
    effective_max = budget["effective_max_questions"]
    if effective_max <= 0:
        raise HTTPException(
            status_code=400,
            detail="No eligible questions are available for the selected skills.",
        )

    state = initialize_adaptive_state(active_skills, budget["per_skill_available"])
    session = AssessmentSession(
        user_id=current_user.id,
        selected_skills=active_skills,
        deferred_skills=deferred_skills,
        status="in_progress",
        max_questions=effective_max,
        questions_answered=0,
        adaptive_state=state,
    )
    db.add(session)
    log_activity(
        db,
        current_user.id,
        "assessment_started",
        f"Started adaptive assessment for {', '.join(active_skills)}",
    )
    db.commit()
    db.refresh(session)

    msg_parts = [f"Scheduled {len(active_skills)} skill(s) (up to {effective_max} available questions)."]
    if budget["insufficient_skills"]:
        low_list = ", ".join(
            f"{s} ({budget['per_skill_available'][s]})" for s in budget["insufficient_skills"]
        )
        msg_parts.append(
            f"Limited question-bank coverage for: {low_list}; assessment will adapt to available questions."
        )
    if deferred_skills:
        msg_parts.append(
            f"{len(deferred_skills)} skill(s) were deferred to keep this session focused."
        )

    return {
        "session_id": session.id,
        "selected_skills": active_skills,
        "deferred_skills": deferred_skills,
        "max_questions": session.max_questions,
        "initial_questions": budget["initial_questions"],
        "potential_followup_questions": budget["potential_followup_questions"],
        "skill_availability": budget["per_skill_available"],
        "insufficient_skills": budget["insufficient_skills"],
        "message": " ".join(msg_parts),
    }


@router.get("/{session_id}/next")
def get_next_question(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_user_session(db, session_id, current_user)
    if session.status == "completed":
        return {"completed": True, "question": None, "questions_answered": session.questions_answered, "max_questions": session.max_questions}

    question = select_next_question(db, session)
    if not question:
        return {
            "completed": True,
            "question": None,
            "questions_answered": session.questions_answered,
            "max_questions": session.max_questions,
        }

    # IMPORTANT: Never return correct_answer or explanation while assessment is active
    options = sorted(question.options, key=lambda o: o.option_order)
    return {
        "completed": False,
        "questions_answered": session.questions_answered,
        "max_questions": session.max_questions,
        "question": {
            "id": question.id,
            "skill_name": question.skill_name,
            "topic": question.topic,
            "difficulty": question.difficulty,
            "question_text": question.question_text,
            "question_format": question.question_format,
            "concept": question.concept,
            "marks": question.marks,
            "options": [{"id": o.id, "text": o.option_text} for o in options],
        },
    }


@router.post("/{session_id}/answer")
def submit_answer(
    session_id: int,
    payload: AssessmentAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_user_session(db, session_id, current_user)
    if session.status != "in_progress":
        raise HTTPException(status_code=400, detail="Assessment session is already completed.")

    question = db.query(Question).filter(Question.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    already_answered = (
        db.query(AssessmentAnswer)
        .filter(AssessmentAnswer.session_id == session.id, AssessmentAnswer.question_id == question.id)
        .first()
    )
    if already_answered:
        raise HTTPException(status_code=400, detail="This question has already been answered in this session.")

    is_correct = payload.selected_answer.strip() == question.correct_answer.strip()
    marks_earned = float(question.marks) if is_correct else 0.0

    ans = AssessmentAnswer(
        session_id=session.id,
        question_id=question.id,
        skill_name=question.skill_name,
        topic=question.topic,
        difficulty=question.difficulty,
        selected_answer=payload.selected_answer,
        is_correct=is_correct,
        marks_earned=marks_earned,
        marks_possible=float(question.marks),
    )
    db.add(ans)

    session.questions_answered += 1
    new_state = update_adaptive_state_on_answer(dict(session.adaptive_state or {}), question, is_correct)
    session.adaptive_state = new_state
    flag_modified(session, "adaptive_state")

    db.commit()
    db.refresh(session)

    # Check if more questions remain
    next_q = select_next_question(db, session)
    return {
        "accepted": True,
        "questions_answered": session.questions_answered,
        "max_questions": session.max_questions,
        "has_next": next_q is not None,
    }


@router.post("/{session_id}/complete")
def complete_assessment(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_user_session(db, session_id, current_user)
    if session.status == "completed":
        return get_assessment_results(session_id=session_id, current_user=current_user, db=db)

    answers = db.query(AssessmentAnswer).filter(AssessmentAnswer.session_id == session.id).all()
    if not answers:
        raise HTTPException(status_code=400, detail="Cannot complete an assessment with zero answers.")

    # Group answers by skill
    by_skill: Dict[str, List[Dict[str, Any]]] = {}
    for a in answers:
        by_skill.setdefault(a.skill_name, []).append(
            {
                "difficulty": a.difficulty,
                "topic": a.topic,
                "is_correct": a.is_correct,
            }
        )

    total_correct = sum(1 for a in answers if a.is_correct)
    session.overall_score = round((total_correct / len(answers)) * 100.0, 1)
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)

    # Clear any stale results for this session
    db.query(SkillAssessmentResult).filter(SkillAssessmentResult.session_id == session.id).delete()

    now = datetime.now(timezone.utc)
    for skill_name, skill_answers in by_skill.items():
        metrics = calculate_skill_proficiency_and_confidence(skill_answers)
        db.add(
            SkillAssessmentResult(
                session_id=session.id,
                user_id=current_user.id,
                skill_name=skill_name,
                questions_asked=metrics["questions_asked"],
                correct_count=metrics["correct_count"],
                raw_accuracy=metrics["raw_accuracy"],
                proficiency_score=metrics["proficiency_score"],
                proficiency_level=metrics["proficiency_level"],
                confidence_score=metrics["confidence_score"],
                confidence_label=metrics["confidence_label"],
                topic_breakdown=metrics["topic_breakdown"],
                strengths=metrics["strengths"],
                improvements=metrics["improvements"],
            )
        )

        # Update UserSkill
        u_skill = (
            db.query(UserSkill)
            .filter(UserSkill.user_id == current_user.id, UserSkill.skill_name == skill_name)
            .first()
        )
        if not u_skill:
            u_skill = UserSkill(
                user_id=current_user.id,
                skill_name=skill_name,
                category="Tools and Frameworks",
                source="manual",
                is_confirmed=True,
            )
            db.add(u_skill)

        u_skill.verification_status = metrics["verification_status"]
        u_skill.proficiency_level = metrics["proficiency_level"]
        u_skill.proficiency_score = metrics["proficiency_score"]
        u_skill.confidence_score = metrics["confidence_score"]
        u_skill.confidence_label = metrics["confidence_label"]
        u_skill.last_assessed_at = now

    db.flush()

    # Recompute Stage 2 Career Recommendations
    all_careers = db.query(CareerRole).all()
    all_user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    recs = compute_career_recommendations(
        all_careers,
        all_user_skills,
        latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else "",
    )
    db.query(CareerRecommendation).filter(CareerRecommendation.user_id == current_user.id).delete()
    for r in recs:
        db.add(
            CareerRecommendation(
                user_id=current_user.id,
                career_id=r["career_id"],
                stage=r["stage"],
                compatibility_score=r["compatibility_score"],
                matching_skills=r["matching_skills"],
                partial_skills=r["partial_skills"],
                missing_skills=r["missing_skills"],
                explanation=r["explanation"],
                next_steps=r["next_steps"],
            )
        )

    log_activity(
        db,
        current_user.id,
        "assessment_completed",
        f"Completed assessment #{session.id} with overall score {session.overall_score}%",
    )
    db.commit()

    return get_assessment_results(session_id=session.id, current_user=current_user, db=db)


@router.get("/active")
def get_active_assessment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the user's latest in-progress assessment session so browser refresh resumes cleanly."""
    session = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.user_id == current_user.id, AssessmentSession.status == "in_progress")
        .order_by(AssessmentSession.started_at.desc())
        .first()
    )
    if not session:
        return {"has_active": False, "session": None}
    return {
        "has_active": True,
        "session": {
            "session_id": session.id,
            "selected_skills": session.selected_skills,
            "deferred_skills": session.deferred_skills,
            "questions_answered": session.questions_answered,
            "max_questions": session.max_questions,
        },
    }


@router.get("/history")
def get_assessment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.user_id == current_user.id)
        .order_by(AssessmentSession.started_at.desc())
        .all()
    )
    history = []
    for s in sessions:
        results = (
            db.query(SkillAssessmentResult)
            .filter(SkillAssessmentResult.session_id == s.id)
            .all()
        )
        history.append(
            {
                "id": s.id,
                "status": s.status,
                "selected_skills": s.selected_skills,
                "deferred_skills": s.deferred_skills,
                "questions_answered": s.questions_answered,
                "max_questions": s.max_questions,
                "overall_score": s.overall_score,
                "started_at": s.started_at,
                "completed_at": s.completed_at,
                "skill_results": [
                    {
                        "skill_name": r.skill_name,
                        "proficiency_level": r.proficiency_level,
                        "proficiency_score": r.proficiency_score,
                        "confidence_label": r.confidence_label,
                        "confidence_score": r.confidence_score,
                        "raw_accuracy": r.raw_accuracy,
                    }
                    for r in results
                ],
            }
        )
    return {"sessions": history}


@router.get("/{session_id}/results")
def get_assessment_results(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_user_session(db, session_id, current_user)
    if session.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Assessment is still in progress. Complete it before viewing results.",
        )

    skill_results = (
        db.query(SkillAssessmentResult)
        .filter(SkillAssessmentResult.session_id == session.id)
        .all()
    )
    answers = (
        db.query(AssessmentAnswer)
        .filter(AssessmentAnswer.session_id == session.id)
        .order_by(AssessmentAnswer.id.asc())
        .all()
    )

    answer_reviews = []
    answers_by_skill: Dict[str, List[Dict[str, Any]]] = {}
    for a in answers:
        q = a.question
        answers_by_skill.setdefault(a.skill_name, []).append(
            {
                "difficulty": a.difficulty,
                "topic": a.topic,
                "is_correct": a.is_correct,
            }
        )
        answer_reviews.append(
            {
                "question_id": a.question_id,
                "skill_name": a.skill_name,
                "topic": a.topic,
                "difficulty": a.difficulty,
                "question_text": q.question_text if q else "",
                "selected_answer": a.selected_answer,
                "correct_answer": q.correct_answer if q else "",
                "is_correct": a.is_correct,
                "explanation": q.explanation if q else "",
            }
        )

    total_correct = sum(1 for a in answers if a.is_correct)
    init_answered = sum(min(len(ans), settings.INITIAL_QUESTIONS_PER_SKILL) for ans in answers_by_skill.values())
    foll_answered = sum(max(0, len(ans) - settings.INITIAL_QUESTIONS_PER_SKILL) for ans in answers_by_skill.values())
    serialized_skill_results = []
    for r in skill_results:
        computed = calculate_skill_proficiency_and_confidence(answers_by_skill.get(r.skill_name, []))
        serialized_skill_results.append(
            {
                "skill_name": r.skill_name,
                "questions_asked": r.questions_asked,
                "correct_count": r.correct_count,
                "incorrect_count": max(0, r.questions_asked - r.correct_count),
                "raw_accuracy": r.raw_accuracy,
                "proficiency_score": r.proficiency_score,
                "proficiency_level": r.proficiency_level,
                "confidence_score": r.confidence_score,
                "confidence_label": r.confidence_label,
                "evidence_sufficiency": computed["evidence_sufficiency"],
                "verification_status": computed["verification_status"],
                "recommendation": computed["recommendation"],
                "topic_breakdown": r.topic_breakdown,
                "strengths": r.strengths,
                "improvements": r.improvements,
            }
        )

    return {
        "session": {
            "id": session.id,
            "status": session.status,
            "selected_skills": session.selected_skills,
            "deferred_skills": session.deferred_skills,
            "questions_answered": session.questions_answered,
            "initial_questions_answered": init_answered,
            "followup_questions_answered": foll_answered,
            "max_questions": session.max_questions,
            "correct_answers": total_correct,
            "incorrect_answers": len(answers) - total_correct,
            "overall_score": session.overall_score,
            "started_at": session.started_at,
            "completed_at": session.completed_at,
        },
        "skill_results": serialized_skill_results,
        "question_review": answer_reviews,
    }
