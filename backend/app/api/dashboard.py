from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.career_recommender.recommender import compute_career_recommendations
from app.ai.skill_extractor.extractor import is_valid_skill_name
from app.ai.skill_gap.analyzer import analyze_skill_gaps
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import (
    AssessmentSession,
    CareerRole,
    LearningRoadmap,
    Resume,
    User,
    UserActivity,
    UserProfile,
    UserSkill,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    raw_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    skills = [
        s for s in raw_skills
        if (s.is_confirmed or s.verification_status in ("verified", "provisional"))
        and (s.verification_status != "unverified" or is_valid_skill_name(s.skill_name))
    ]
    sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.user_id == current_user.id)
        .order_by(AssessmentSession.started_at.desc())
        .all()
    )
    completed_sessions = [s for s in sessions if s.status == "completed"]
    verified_skills = [s for s in skills if s.verification_status == "verified"]
    provisional_skills = [s for s in skills if s.verification_status == "provisional"]
    unverified_skills = [s for s in skills if s.verification_status == "unverified"]

    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .first()
    )
    roadmap_progress = {"total": 0, "completed": 0, "total_items": 0, "completed_items": 0, "percentage": 0.0, "career_title": None}
    if roadmap and roadmap.tasks:
        total = len(roadmap.tasks)
        done = sum(1 for t in roadmap.tasks if t.status == "completed")
        total_items = sum(
            len([it for st in (t.stages or []) for it in st.get("items", [])])
            for t in roadmap.tasks
        )
        done_items = sum(len(t.completed_item_ids or []) for t in roadmap.tasks)
        pct = (
            round((done_items / total_items) * 100.0, 1)
            if total_items > 0
            else round((done / total) * 100.0, 1)
        )
        roadmap_progress = {
            "total": total,
            "completed": done,
            "total_items": total_items,
            "completed_items": done_items,
            "percentage": pct,
            "career_title": roadmap.career_title,
        }

    careers = db.query(CareerRole).all()
    recs = compute_career_recommendations(
        careers,
        skills,
        latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else "",
    )
    top_recs = recs[:4]

    # Career Readiness: combination of top career compatibility & verification ratio
    verification_ratio = (len(verified_skills) / len(skills)) * 100.0 if skills else 0.0
    top_compat = top_recs[0]["compatibility_score"] if top_recs else 0.0
    career_readiness = round((0.65 * top_compat) + (0.35 * verification_ratio), 1) if skills else 0.0

    assessment_completion = (
        round((len(verified_skills) / len(skills)) * 100.0, 1) if skills else 0.0
    )

    activities = (
        db.query(UserActivity)
        .filter(UserActivity.user_id == current_user.id)
        .order_by(UserActivity.created_at.desc())
        .limit(8)
        .all()
    )

    is_new_user = (latest_resume is None) and (len(skills) == 0) and (len(completed_sessions) == 0)
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()

    # Skill gap overview for target career (or top recommendation)
    target_career_id = profile.target_career_id if profile and profile.target_career_id else (top_recs[0]["career_id"] if top_recs else None)
    skill_gap_overview = None
    if target_career_id:
        target_career = next((c for c in careers if c.id == target_career_id), None)
        if target_career:
            gap_res = analyze_skill_gaps(target_career, skills)
            skill_gap_overview = {
                "career_id": target_career.id,
                "career_title": target_career.title,
                "summary": gap_res["summary"],
            }

    return {
        "is_new_user": is_new_user,
        "user": {
            "full_name": current_user.full_name,
            "email": current_user.email,
            "college_name": current_user.college_name,
            "target_career_id": profile.target_career_id if profile else None,
        },
        "cards": {
            "resume_status": latest_resume.analysis_status.capitalize() if latest_resume else "Not Uploaded",
            "resume_filename": latest_resume.filename if latest_resume else None,
            "extracted_skills_count": len(skills),
            "verified_skills_count": len(verified_skills),
            "provisional_skills_count": len(provisional_skills),
            "unverified_skills_count": len(unverified_skills),
            "assessment_completion": assessment_completion,
            "completed_assessments_count": len(completed_sessions),
            "career_readiness": career_readiness,
        },
        "top_careers": top_recs,
        "skill_gap_overview": skill_gap_overview,
        "roadmap_progress": roadmap_progress,
        "recent_activity": [
            {
                "id": a.id,
                "action_type": a.action_type,
                "description": a.description,
                "created_at": a.created_at,
            }
            for a in activities
        ],
    }


@router.get("/analytics")
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    skills = [
        s for s in raw_skills
        if (s.is_confirmed or s.verification_status in ("verified", "provisional"))
        and (s.verification_status != "unverified" or is_valid_skill_name(s.skill_name))
    ]

    # 1. Skill proficiency bar chart
    skill_proficiency_chart = [
        {
            "skill": s.skill_name,
            "proficiency_score": s.proficiency_score,
            "confidence_score": s.confidence_score,
            "level": s.proficiency_level,
            "status": s.verification_status,
        }
        for s in sorted(skills, key=lambda x: x.proficiency_score, reverse=True)[:10]
    ]

    # 2. Skill category distribution
    cat_counts = Counter(s.category for s in skills)
    category_distribution = [{"category": k, "count": v} for k, v in cat_counts.items()]

    # 3. Career compatibility visualization
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    careers = db.query(CareerRole).all()
    recs = compute_career_recommendations(
        careers,
        skills,
        latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else "",
    )
    career_compatibility = [
        {"career": r["title"], "score": r["compatibility_score"], "stage": r["stage"]}
        for r in recs[:6]
    ]

    # 4. Assessment performance trend
    completed_sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.user_id == current_user.id, AssessmentSession.status == "completed")
        .order_by(AssessmentSession.completed_at.asc())
        .all()
    )
    assessment_trend = [
        {
            "session": f"#{s.id}",
            "date": s.completed_at.strftime("%b %d") if s.completed_at else "",
            "score": s.overall_score,
            "questions": s.questions_answered,
        }
        for s in completed_sessions
    ]

    return {
        "skill_proficiency": skill_proficiency_chart,
        "category_distribution": category_distribution,
        "career_compatibility": career_compatibility,
        "assessment_trend": assessment_trend,
    }
