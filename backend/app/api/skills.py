from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.adaptive_assessment.engine import get_available_question_counts
from app.ai.skill_extractor.extractor import (
    get_skill_categories,
    is_valid_skill_name,
    load_skill_taxonomy,
    normalize_skill_name,
)
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import Question, User, UserSkill
from app.schemas.schemas import SkillsPatchRequest
from app.services.activity_service import log_activity

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.get("")
def get_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skills = (
        db.query(UserSkill)
        .filter(UserSkill.user_id == current_user.id)
        .order_by(UserSkill.is_priority.desc(), UserSkill.proficiency_score.desc(), UserSkill.skill_name.asc())
        .all()
    )
    question_counts = get_available_question_counts(db)
    assessable_skills = set(question_counts.keys())
    taxonomy = load_skill_taxonomy()
    catalog_names = [s["name"] for s in taxonomy.get("skills", [])]

    return {
        "categories": get_skill_categories(),
        "catalog_skills": catalog_names,
        "assessable_skills": sorted(assessable_skills),
        "skill_question_counts": question_counts,
        "skills": [
            {
                "id": s.id,
                "skill_name": s.skill_name,
                "category": s.category,
                "source": s.source,
                "resume_evidence": s.resume_evidence,
                "is_confirmed": s.is_confirmed,
                "is_priority": s.is_priority,
                "verification_status": s.verification_status,
                "proficiency_level": s.proficiency_level,
                "proficiency_score": s.proficiency_score,
                "confidence_score": s.confidence_score,
                "confidence_label": s.confidence_label,
                "last_assessed_at": s.last_assessed_at,
                "can_assess": s.skill_name in assessable_skills,
            }
            for s in skills
            if s.verification_status != "unverified" or is_valid_skill_name(s.skill_name)
        ],
    }


@router.patch("")
def patch_skills(
    payload: SkillsPatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for item in payload.items:
        norm = normalize_skill_name(item.skill_name)
        s_name = norm["skill_name"]
        existing = (
            db.query(UserSkill)
            .filter(UserSkill.user_id == current_user.id, UserSkill.skill_name == s_name)
            .first()
        )
        if item.action == "delete":
            if existing:
                db.delete(existing)
            continue

        if not is_valid_skill_name(item.skill_name):
            raise HTTPException(
                status_code=400,
                detail=f"'{item.skill_name}' is not a valid skill name.",
            )

        if existing:
            if item.category is not None:
                existing.category = item.category
            if item.is_confirmed is not None:
                existing.is_confirmed = item.is_confirmed
            if item.is_priority is not None:
                existing.is_priority = item.is_priority
        else:
            db.add(
                UserSkill(
                    user_id=current_user.id,
                    skill_name=s_name,
                    category=item.category or norm["category"],
                    source="manual",
                    resume_evidence="Manually added by student",
                    is_confirmed=item.is_confirmed if item.is_confirmed is not None else True,
                    is_priority=item.is_priority if item.is_priority is not None else False,
                    verification_status="unverified",
                    proficiency_level="Unverified",
                    proficiency_score=0.0,
                    confidence_score=0.0,
                    confidence_label="Insufficient Evidence",
                )
            )
            log_activity(db, current_user.id, "skill_added", f"Added skill '{s_name}' to profile")

    db.commit()
    return get_skills(current_user=current_user, db=db)


@router.get("/profile")
def get_skills_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_skills(current_user=current_user, db=db)
