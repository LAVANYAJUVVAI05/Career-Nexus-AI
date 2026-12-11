from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.skill_gap.analyzer import analyze_skill_gaps
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import CareerRole, SkillGap, User, UserSkill

router = APIRouter(prefix="/skill-gaps", tags=["Skill Gaps"])


@router.get("/{career_id}")
def get_skill_gaps(
    career_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    career = db.query(CareerRole).filter(CareerRole.id == career_id).first()
    if not career:
        raise HTTPException(status_code=404, detail="Career role not found.")

    user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    result = analyze_skill_gaps(career, user_skills)

    # Persist skill gaps for this user + career
    db.query(SkillGap).filter(
        SkillGap.user_id == current_user.id, SkillGap.career_id == career.id
    ).delete()
    for g in result["gaps"]:
        db.add(
            SkillGap(
                user_id=current_user.id,
                career_id=career.id,
                skill_name=g["skill_name"],
                gap_category=g["gap_category"],
                required_proficiency=g["required_proficiency"],
                current_proficiency=g["current_proficiency"],
                gap_magnitude=g["gap_magnitude"],
                learning_priority=g["learning_priority"],
            )
        )
    db.commit()

    return result
