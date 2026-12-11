import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.resume_analyzer.parser import (
    extract_sections,
    extract_text_from_file,
    parse_certifications,
    parse_education,
    parse_experience,
    parse_projects,
    preprocess_text,
)
from app.ai.skill_extractor.extractor import extract_skills_from_text, is_valid_skill_name, normalize_skill_name
from app.core.config import settings
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import (
    Certification,
    Education,
    Experience,
    ExtractedSkill,
    Project,
    Resume,
    User,
    UserSkill,
)
from app.schemas.schemas import ResumeSkillsPatch
from app.services.activity_service import log_activity

router = APIRouter(prefix="/resume", tags=["Resume Analyzer"])

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _run_resume_analysis(db: Session, resume: Resume, user: User) -> Dict[str, Any]:
    try:
        raw_text = extract_text_from_file(resume.file_path, resume.file_type)
    except ValueError as exc:
        resume.analysis_status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    if not raw_text or len(raw_text.strip()) < 20:
        resume.analysis_status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract readable text from this resume. Please upload a text-based PDF or DOCX.",
        )

    cleaned_text = preprocess_text(raw_text)
    sections = extract_sections(cleaned_text)
    extracted_skills = extract_skills_from_text(cleaned_text)
    known_skill_names = [s["skill_name"] for s in extracted_skills]

    edu_items = parse_education(sections.get("education", ""))
    proj_items = parse_projects(sections.get("projects", ""), known_skill_names)
    exp_items = parse_experience(sections.get("experience", ""))
    cert_items = parse_certifications(sections.get("certifications", ""))

    # Clear previous extracted artifacts for this resume
    db.query(ExtractedSkill).filter(ExtractedSkill.resume_id == resume.id).delete()
    db.query(Education).filter(Education.resume_id == resume.id).delete()
    db.query(Project).filter(Project.resume_id == resume.id).delete()
    db.query(Experience).filter(Experience.resume_id == resume.id).delete()
    db.query(Certification).filter(Certification.resume_id == resume.id).delete()

    for sk in extracted_skills:
        db.add(
            ExtractedSkill(
                resume_id=resume.id,
                user_id=user.id,
                skill_name=sk["skill_name"],
                category=sk["category"],
                skill_type=sk["skill_type"],
                evidence_snippet=sk["evidence_snippet"],
                is_confirmed=True,
            )
        )
        # Upsert into UserSkill WITHOUT marking as verified
        existing_us = (
            db.query(UserSkill)
            .filter(UserSkill.user_id == user.id, UserSkill.skill_name == sk["skill_name"])
            .first()
        )
        if not existing_us:
            db.add(
                UserSkill(
                    user_id=user.id,
                    skill_name=sk["skill_name"],
                    category=sk["category"],
                    source="resume",
                    resume_evidence=sk["evidence_snippet"],
                    is_confirmed=True,
                    verification_status="unverified",
                    proficiency_level="Unverified",
                    proficiency_score=0.0,
                    confidence_score=0.0,
                    confidence_label="Insufficient Evidence",
                )
            )
        elif not existing_us.resume_evidence:
            existing_us.resume_evidence = sk["evidence_snippet"]

    for e in edu_items:
        db.add(Education(resume_id=resume.id, user_id=user.id, **e))
    for p in proj_items:
        db.add(Project(resume_id=resume.id, user_id=user.id, **p))
    for ex in exp_items:
        db.add(Experience(resume_id=resume.id, user_id=user.id, **ex))
    for c in cert_items:
        db.add(Certification(resume_id=resume.id, user_id=user.id, **c))

    resume.raw_text = raw_text
    resume.cleaned_text = cleaned_text
    resume.sections_json = sections
    resume.analysis_status = "analyzed"
    resume.analyzed_at = datetime.now(timezone.utc)

    log_activity(
        db,
        user.id,
        "resume_analyzed",
        f"Analyzed {resume.filename}: extracted {len(extracted_skills)} skills",
    )
    db.commit()
    db.refresh(resume)
    return _serialize_resume(db, resume)


def _serialize_resume(db: Session, resume: Resume) -> Dict[str, Any]:
    skills = db.query(ExtractedSkill).filter(ExtractedSkill.resume_id == resume.id).all()
    edu = db.query(Education).filter(Education.resume_id == resume.id).all()
    projs = db.query(Project).filter(Project.resume_id == resume.id).all()
    exps = db.query(Experience).filter(Experience.resume_id == resume.id).all()
    certs = db.query(Certification).filter(Certification.resume_id == resume.id).all()

    return {
        "id": resume.id,
        "filename": resume.filename,
        "file_type": resume.file_type,
        "file_size_bytes": resume.file_size_bytes,
        "analysis_status": resume.analysis_status,
        "analyzed_at": resume.analyzed_at,
        "created_at": resume.created_at,
        "sections": resume.sections_json or {},
        "extracted_skills": [
            {
                "id": s.id,
                "skill_name": s.skill_name,
                "category": s.category,
                "skill_type": s.skill_type,
                "evidence_snippet": s.evidence_snippet,
                "is_confirmed": s.is_confirmed,
            }
            for s in skills
        ],
        "education": [
            {
                "id": e.id,
                "institution": e.institution,
                "degree": e.degree,
                "year_range": e.year_range,
                "details": e.details,
            }
            for e in edu
        ],
        "projects": [
            {"id": p.id, "title": p.title, "description": p.description, "technologies": p.technologies or []}
            for p in projs
        ],
        "experience": [
            {"id": x.id, "role": x.role, "organization": x.organization, "duration": x.duration, "description": x.description}
            for x in exps
        ],
        "certifications": [{"id": c.id, "name": c.name, "issuer": c.issuer} for c in certs],
    }


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Only PDF and DOCX files are supported.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    upload_dir = (Path(settings.UPLOAD_DIR) / f"user_{current_user.id}").resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    clean_filename = "".join(c if c.isalnum() or c in ("-", "_", ".") else "_" for c in Path(file.filename).name)
    safe_name = f"{uuid.uuid4().hex}_{clean_filename}"
    dest_path = (upload_dir / safe_name).resolve()
    if not dest_path.is_relative_to(upload_dir):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    with open(dest_path, "wb") as f:
        f.write(content)

    resume = Resume(
        user_id=current_user.id,
        filename=Path(file.filename).name,
        file_type=ext.lstrip("."),
        file_size_bytes=len(content),
        file_path=str(dest_path),
        analysis_status="uploaded",
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return _run_resume_analysis(db, resume, current_user)


@router.get("")
def get_latest_resume(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    if not resume:
        return {"has_resume": False, "resume": None}
    return {"has_resume": True, "resume": _serialize_resume(db, resume)}


@router.post("/analyze")
def reanalyze_resume(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="No resume found to analyze. Please upload a resume first.")
    return _run_resume_analysis(db, resume, current_user)


@router.patch("/skills")
def patch_resume_skills(
    payload: ResumeSkillsPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="No resume found.")

    for item in payload.skills:
        if item.is_confirmed and not is_valid_skill_name(item.skill_name):
            raise HTTPException(
                status_code=400,
                detail=f"'{item.skill_name}' is not a valid skill name.",
            )
        norm = normalize_skill_name(item.skill_name)
        s_name = norm["skill_name"]
        cat = item.category or norm["category"]

        ext_skill = (
            db.query(ExtractedSkill)
            .filter(ExtractedSkill.resume_id == resume.id, ExtractedSkill.skill_name == s_name)
            .first()
        )
        if ext_skill:
            ext_skill.is_confirmed = item.is_confirmed
            ext_skill.category = cat
        elif item.is_confirmed:
            db.add(
                ExtractedSkill(
                    resume_id=resume.id,
                    user_id=current_user.id,
                    skill_name=s_name,
                    category=cat,
                    skill_type=norm["skill_type"],
                    evidence_snippet="Added manually during resume review",
                    is_confirmed=True,
                )
            )

        us = (
            db.query(UserSkill)
            .filter(UserSkill.user_id == current_user.id, UserSkill.skill_name == s_name)
            .first()
        )
        if us:
            # Never hide assessment-verified skills even if toggled in resume review
            if us.verification_status in ("verified", "provisional"):
                us.is_confirmed = True
            else:
                us.is_confirmed = item.is_confirmed
            us.category = cat
        elif item.is_confirmed:
            db.add(
                UserSkill(
                    user_id=current_user.id,
                    skill_name=s_name,
                    category=cat,
                    source="manual",
                    resume_evidence="Added during resume review",
                    is_confirmed=True,
                    verification_status="unverified",
                    proficiency_level="Unverified",
                )
            )

    db.commit()
    return _serialize_resume(db, resume)
