from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.career_recommender.recommender import compute_career_recommendations
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import CareerRecommendation, CareerRole, Resume, User, UserProfile, UserSkill

router = APIRouter(prefix="/careers", tags=["Careers"])


def _compute_and_persist_recommendations(db: Session, user: User):
    careers = db.query(CareerRole).all()
    user_skills = db.query(UserSkill).filter(UserSkill.user_id == user.id).all()
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    resume_text = latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else ""
    recs = compute_career_recommendations(careers, user_skills, resume_text)

    db.query(CareerRecommendation).filter(CareerRecommendation.user_id == user.id).delete()
    for r in recs:
        db.add(
            CareerRecommendation(
                user_id=user.id,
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
    db.commit()
    return recs


@router.get("")
def list_careers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    careers = db.query(CareerRole).all()
    user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    resume_text = latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else ""
    recs = compute_career_recommendations(careers, user_skills, resume_text)
    rec_map = {r["career_id"]: r for r in recs}

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    target_id = profile.target_career_id if profile else None

    catalogue = []
    for c in careers:
        r = rec_map.get(c.id, {})
        catalogue.append(
            {
                "id": c.id,
                "slug": c.slug,
                "title": c.title,
                "category": c.category,
                "description": c.description,
                "responsibilities": c.responsibilities or [],
                "relevant_tools": c.relevant_tools or [],
                "educational_background": c.educational_background,
                "compatibility_score": r.get("compatibility_score", 0.0),
                "matching_skills": r.get("matching_skills", []),
                "missing_skills": r.get("missing_skills", []),
                "is_target": c.id == target_id,
                "requirements": [
                    {
                        "skill_name": req.skill_name,
                        "requirement_type": req.requirement_type,
                        "expected_proficiency": req.expected_proficiency,
                        "weight": req.weight,
                    }
                    for req in c.requirements
                ],
            }
        )
    return {"careers": catalogue, "target_career_id": target_id}


@router.get("/recommendations")
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recs = _compute_and_persist_recommendations(db, current_user)
    return {
        "stage": recs[0]["stage"] if recs else "preliminary",
        "top_recommendations": recs[:5],
        "all_recommendations": recs,
    }


@router.get("/{career_id}")
def get_career_detail(
    career_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    career = db.query(CareerRole).filter(CareerRole.id == career_id).first()
    if not career:
        raise HTTPException(status_code=404, detail="Career role not found.")

    user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    rec = compute_career_recommendations([career], user_skills, "")[0]
    return {
        "id": career.id,
        "slug": career.slug,
        "title": career.title,
        "category": career.category,
        "description": career.description,
        "responsibilities": career.responsibilities or [],
        "relevant_tools": career.relevant_tools or [],
        "educational_background": career.educational_background,
        "requirements": [
            {
                "skill_name": req.skill_name,
                "requirement_type": req.requirement_type,
                "expected_proficiency": req.expected_proficiency,
                "weight": req.weight,
            }
            for req in career.requirements
        ],
        "recommendation": rec,
    }
