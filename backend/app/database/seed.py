import json
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.base import Base
from app.database.session import engine
from app.models.models import CareerRequirement, CareerRole, Question, QuestionOption


def init_db() -> None:
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)


def seed_questions(db: Session) -> int:
    """Seed question bank from JSON if not already populated."""
    q_path = settings.DATA_DIR / "question_bank" / "questions.json"
    if not q_path.exists():
        return 0

    with open(q_path, "r", encoding="utf-8") as f:
        items = json.load(f)

    existing_codes = {code for (code,) in db.query(Question.question_code).all()}
    added = 0
    for item in items:
        if item["id"] in existing_codes:
            continue
        q = Question(
            question_code=item["id"],
            skill_name=item["skill"],
            topic=item["topic"],
            difficulty=item["difficulty"],
            question_text=item["question_text"],
            question_format=item.get("question_format", "mcq"),
            correct_answer=item["correct_answer"],
            explanation=item["explanation"],
            marks=item.get("marks", 1),
            concept=item.get("concept"),
        )
        db.add(q)
        db.flush()
        for idx, opt in enumerate(item.get("options", [])):
            db.add(QuestionOption(question_id=q.id, option_text=opt, option_order=idx))
        added += 1

    db.commit()
    return added


def seed_careers(db: Session) -> int:
    """Seed career roles and requirements from JSON if not already populated."""
    c_path = settings.DATA_DIR / "career_database" / "careers.json"
    if not c_path.exists():
        return 0

    with open(c_path, "r", encoding="utf-8") as f:
        careers = json.load(f)

    existing_slugs = {slug for (slug,) in db.query(CareerRole.slug).all()}
    added = 0
    for item in careers:
        if item["id"] in existing_slugs:
            continue
        role = CareerRole(
            slug=item["id"],
            title=item["title"],
            category=item["category"],
            description=item["description"],
            responsibilities=item.get("responsibilities", []),
            relevant_tools=item.get("relevant_tools", []),
            educational_background=item.get("educational_background"),
        )
        db.add(role)
        db.flush()

        for req in item.get("required_skills", []):
            db.add(
                CareerRequirement(
                    career_id=role.id,
                    skill_name=req["name"],
                    requirement_type="required",
                    expected_proficiency=req["expected_proficiency"],
                    weight=req.get("weight", 1.0),
                )
            )
        for pref in item.get("preferred_skills", []):
            db.add(
                CareerRequirement(
                    career_id=role.id,
                    skill_name=pref["name"],
                    requirement_type="preferred",
                    expected_proficiency=pref["expected_proficiency"],
                    weight=pref.get("weight", 0.5),
                )
            )
        added += 1

    db.commit()
    return added


def seed_all(db: Session) -> None:
    """Initialize tables and seed initial datasets."""
    init_db()
    seed_questions(db)
    seed_careers(db)
