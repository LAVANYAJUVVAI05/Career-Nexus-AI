from typing import Any, Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.core.config import settings
from app.models.models import AssessmentSession, Question

DIFFICULTY_ORDER = ["Beginner", "Intermediate", "Advanced"]


def get_available_question_counts(
    db: Session, skills: Optional[List[str]] = None
) -> Dict[str, int]:
    """Dynamically count eligible questions per skill in the database."""
    query = db.query(Question.skill_name, func.count(Question.id)).group_by(Question.skill_name)
    if skills:
        query = query.filter(Question.skill_name.in_(skills))
    return {name: int(cnt) for name, cnt in query.all()}


def compute_session_budget(
    db: Session, active_skills: List[str], requested_max: int
) -> Dict[str, Any]:
    """
    Compute the exact deliverable question budget for the selected skills.
    Never promises more questions than the question bank can actually supply.
    """
    counts = get_available_question_counts(db, active_skills)
    per_skill_available = {s: counts.get(s, 0) for s in active_skills}
    per_skill_cap = {
        s: min(per_skill_available[s], settings.MAX_QUESTIONS_PER_SKILL)
        for s in active_skills
    }
    initial_total = sum(
        min(per_skill_available[s], settings.INITIAL_QUESTIONS_PER_SKILL)
        for s in active_skills
    )
    followup_total = sum(
        min(
            max(0, per_skill_available[s] - settings.INITIAL_QUESTIONS_PER_SKILL),
            settings.MAX_FOLLOWUP_QUESTIONS_PER_SKILL,
        )
        for s in active_skills
    )
    total_deliverable = sum(per_skill_cap.values())
    effective_max = min(requested_max, total_deliverable)
    initial_questions = min(initial_total, effective_max)
    potential_followup_questions = max(0, min(followup_total, effective_max - initial_questions))
    insufficient_skills = [
        s for s in active_skills if per_skill_available[s] < settings.INITIAL_QUESTIONS_PER_SKILL
    ]
    return {
        "effective_max_questions": effective_max,
        "initial_questions": initial_questions,
        "potential_followup_questions": potential_followup_questions,
        "total_deliverable": total_deliverable,
        "per_skill_available": per_skill_available,
        "per_skill_cap": per_skill_cap,
        "insufficient_skills": insufficient_skills,
    }


def initialize_adaptive_state(
    selected_skills: List[str],
    per_skill_available: Optional[Dict[str, int]] = None,
) -> Dict[str, Any]:
    """Create independent adaptive tracking state for each selected skill."""
    skills_state: Dict[str, Any] = {}
    for skill in selected_skills:
        avail = per_skill_available.get(skill) if per_skill_available else None
        skills_state[skill] = {
            "current_difficulty": "Beginner",
            "consecutive_correct": 0,
            "consecutive_incorrect": 0,
            "questions_asked": 0,
            "correct_count": 0,
            "history": [],  # list of {"difficulty": str, "is_correct": bool, "topic": str}
            "topics_covered": [],
            "weak_topics": [],
            "available_questions": avail,
            "needs_followup": False,
            "completed": False,
        }
    return {
        "skills": skills_state,
        "asked_question_ids": [],
        "skill_cursor": 0,
    }


def _next_difficulty(s_state: Dict[str, Any], is_correct: bool) -> str:
    """
    Adaptive difficulty adjustment with hysteresis:
    Do NOT change difficulty based on only one answer; require 2 consecutive
    correct answers to step up, or 2 consecutive incorrect answers to step down.
    """
    current = s_state.get("current_difficulty", "Beginner")
    idx = DIFFICULTY_ORDER.index(current) if current in DIFFICULTY_ORDER else 0

    if is_correct:
        s_state["consecutive_correct"] = s_state.get("consecutive_correct", 0) + 1
        s_state["consecutive_incorrect"] = 0
        if s_state["consecutive_correct"] >= 2 and idx < len(DIFFICULTY_ORDER) - 1:
            s_state["consecutive_correct"] = 0
            return DIFFICULTY_ORDER[idx + 1]
    else:
        s_state["consecutive_incorrect"] = s_state.get("consecutive_incorrect", 0) + 1
        s_state["consecutive_correct"] = 0
        if s_state["consecutive_incorrect"] >= 2 and idx > 0:
            s_state["consecutive_incorrect"] = 0
            return DIFFICULTY_ORDER[idx - 1]

    return current


def _has_inconsistent_performance(history: List[Dict[str, Any]]) -> bool:
    """Detect inconsistent patterns such as passing harder items while failing easier ones."""
    if len(history) < 2:
        return False
    beg_wrong = any(not h["is_correct"] and h["difficulty"] == "Beginner" for h in history)
    higher_right = any(
        h["is_correct"] and h["difficulty"] in ("Intermediate", "Advanced") for h in history
    )
    return beg_wrong and higher_right


def _needs_adaptive_followup(skill_state: Dict[str, Any]) -> bool:
    """
    Determine if a skill needs up to MAX_FOLLOWUP_QUESTIONS_PER_SKILL additional questions (up to 8 total).
    Stops early only when evidence is decisive or available questions are exhausted.
    """
    asked = skill_state["questions_asked"]
    correct = skill_state["correct_count"]
    history = skill_state.get("history", [])
    topics_covered = skill_state.get("topics_covered", [])
    avail = skill_state.get("available_questions")

    initial_limit = settings.INITIAL_QUESTIONS_PER_SKILL  # 5
    max_per_skill = settings.MAX_QUESTIONS_PER_SKILL      # 8

    if avail is not None and asked >= avail:
        return False
    if asked >= max_per_skill:
        return False
    if asked < min(initial_limit, avail if avail is not None else initial_limit):
        return True

    adv_correct = sum(
        1 for h in history if h["is_correct"] and h["difficulty"] == "Advanced"
    )
    int_or_adv_correct = sum(
        1 for h in history if h["is_correct"] and h["difficulty"] in ("Intermediate", "Advanced")
    )
    inconsistent = _has_inconsistent_performance(history)

    # Decisive high performance: >=2 Advanced correct, >=80% accuracy, >=3 topics, no inconsistency
    if adv_correct >= 2 and (correct / asked) >= 0.8 and len(topics_covered) >= 3 and not inconsistent:
        return False

    # Decisive low performance: 0 correct after initial set, or <=1 Beginner-only correct without inconsistency
    if correct == 0:
        return False
    if correct <= 1 and int_or_adv_correct == 0 and not inconsistent:
        return False

    # Mixed/inconsistent performance, single Advanced correct, or <3 topics -> ask targeted follow-up
    return True


def update_adaptive_state_on_answer(
    state: Dict[str, Any],
    question: Question,
    is_correct: bool,
) -> Dict[str, Any]:
    """Update adaptive state for the specific skill after a student submits an answer."""
    skill = question.skill_name
    skills_state = state.get("skills", {})
    s_state = skills_state.get(skill)
    if not s_state:
        return state

    s_state["questions_asked"] += 1
    if is_correct:
        s_state["correct_count"] += 1
        if question.topic in s_state.get("weak_topics", []):
            # Keep weak_topics only if accuracy on that topic remains < 100%
            pass
    else:
        weak = s_state.setdefault("weak_topics", [])
        if question.topic not in weak:
            weak.append(question.topic)

    s_state["history"].append(
        {
            "difficulty": question.difficulty,
            "is_correct": is_correct,
            "topic": question.topic,
        }
    )
    if question.topic not in s_state["topics_covered"]:
        s_state["topics_covered"].append(question.topic)

    s_state["current_difficulty"] = _next_difficulty(s_state, is_correct)
    s_state["needs_followup"] = _needs_adaptive_followup(s_state)
    if not s_state["needs_followup"]:
        s_state["completed"] = True

    if question.id not in state["asked_question_ids"]:
        state["asked_question_ids"].append(question.id)

    skills_state[skill] = s_state
    state["skills"] = skills_state
    return state


def select_next_question(
    db: Session,
    session: AssessmentSession,
) -> Optional[Question]:
    """
    Select the next adaptive question for the assessment session.
    Balances across selected skills, enforces topic diversity, targets weak/unverified areas
    in follow-up mode, and never repeats questions.
    """
    if session.questions_answered >= session.max_questions:
        return None

    state = dict(session.adaptive_state or {})
    skills_state = state.get("skills", {})
    asked_ids = set(state.get("asked_question_ids", []))
    selected_skills = session.selected_skills or []

    if not selected_skills:
        return None

    candidates_order = sorted(
        selected_skills,
        key=lambda sk: (
            skills_state.get(sk, {}).get("completed", False),
            skills_state.get(sk, {}).get("questions_asked", 0) >= settings.INITIAL_QUESTIONS_PER_SKILL,
            skills_state.get(sk, {}).get("questions_asked", 0),
        ),
    )

    state_dirty = False
    for skill in candidates_order:
        s_state = skills_state.get(skill, {})
        if s_state.get("completed", False):
            continue
        if s_state.get("questions_asked", 0) >= settings.MAX_QUESTIONS_PER_SKILL:
            s_state["completed"] = True
            state_dirty = True
            continue

        target_diff = s_state.get("current_difficulty", "Beginner")
        covered_topics = set(s_state.get("topics_covered", []))
        weak_topics = set(s_state.get("weak_topics", []))
        in_followup = s_state.get("questions_asked", 0) >= settings.INITIAL_QUESTIONS_PER_SKILL
        history = s_state.get("history", [])
        adv_correct = sum(1 for h in history if h["is_correct"] and h["difficulty"] == "Advanced")

        pool = (
            db.query(Question)
            .filter(Question.skill_name == skill, ~Question.id.in_(asked_ids) if asked_ids else True)
            .all()
        )
        if not pool:
            s_state["completed"] = True
            s_state["needs_followup"] = False
            state_dirty = True
            continue

        # In follow-up mode, if candidate has 1 Advanced correct, probe another Advanced item if available
        desired_diff = target_diff
        if in_followup and adv_correct == 1 and target_diff in ("Intermediate", "Advanced"):
            desired_diff = "Advanced"

        def score_candidate(q: Question) -> tuple:
            diff_match = 0 if q.difficulty == desired_diff else 1
            topic_novelty = 0 if q.topic not in covered_topics else 1
            # In follow-up mode, unseen topics or weak topics are prioritized
            weak_priority = 0 if (in_followup and (q.topic not in covered_topics or q.topic in weak_topics)) else 1
            diff_dist = abs(
                DIFFICULTY_ORDER.index(q.difficulty) - DIFFICULTY_ORDER.index(desired_diff)
            )
            return (diff_match, weak_priority, topic_novelty, diff_dist, q.id)

        pool.sort(key=score_candidate)
        if state_dirty:
            session.adaptive_state = state
            flag_modified(session, "adaptive_state")
            db.commit()
        return pool[0]

    if state_dirty:
        session.adaptive_state = state
        flag_modified(session, "adaptive_state")
        db.commit()
    return None
