from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import AssessmentSession, CareerReport, User
from app.schemas.schemas import ReportGenerateRequest
from app.services.activity_service import log_activity
from app.services.report_service import (
    build_report_snapshot,
    generate_report_pdf_from_snapshot,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


def _serialize_report_summary(r: CareerReport) -> dict:
    return {
        "id": r.id,
        "session_id": r.session_id,
        "title": r.title,
        "report_type": r.report_type,
        "overall_score": r.overall_score,
        "skills_assessed_count": r.skills_assessed_count,
        "verified_skills_count": r.verified_skills_count,
        "target_career_title": r.target_career_title,
        "created_at": r.created_at,
    }


def _get_user_report(db: Session, report_id: int, user: User) -> CareerReport:
    report = (
        db.query(CareerReport)
        .filter(CareerReport.id == report_id, CareerReport.user_id == user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@router.get("")
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved historical report snapshots and completed assessment sessions."""
    reports = (
        db.query(CareerReport)
        .filter(CareerReport.user_id == current_user.id)
        .order_by(CareerReport.created_at.desc())
        .all()
    )
    completed_sessions = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.user_id == current_user.id,
            AssessmentSession.status == "completed",
        )
        .order_by(AssessmentSession.completed_at.desc())
        .all()
    )
    return {
        "reports": [_serialize_report_summary(r) for r in reports],
        "completed_sessions": [
            {
                "id": s.id,
                "overall_score": s.overall_score,
                "selected_skills": s.selected_skills or [],
                "questions_answered": s.questions_answered,
                "completed_at": s.completed_at,
            }
            for s in completed_sessions
        ],
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_report_snapshot(
    payload: ReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and persist a consistent, immutable Career Intelligence Report snapshot."""
    session = None
    if payload.session_id is not None:
        session = (
            db.query(AssessmentSession)
            .filter(
                AssessmentSession.id == payload.session_id,
                AssessmentSession.user_id == current_user.id,
            )
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="Assessment session not found.")
    else:
        session = (
            db.query(AssessmentSession)
            .filter(
                AssessmentSession.user_id == current_user.id,
                AssessmentSession.status == "completed",
            )
            .order_by(AssessmentSession.completed_at.desc())
            .first()
        )

    snapshot = build_report_snapshot(
        db=db,
        user=current_user,
        session=session,
        report_type=payload.report_type,
    )
    ov = snapshot["overview"]
    report = CareerReport(
        user_id=current_user.id,
        session_id=session.id if session else None,
        title=ov["report_title"],
        report_type=payload.report_type,
        overall_score=ov["overall_score"],
        skills_assessed_count=ov["skills_assessed_count"],
        verified_skills_count=ov["verified_skills_count"],
        target_career_title=ov["target_career_title"],
        snapshot_json=snapshot,
    )
    db.add(report)
    log_activity(
        db,
        current_user.id,
        "report_generated",
        f"Generated {report.title}",
    )
    db.commit()
    db.refresh(report)
    return {
        "report": _serialize_report_summary(report),
        "snapshot": report.snapshot_json,
    }


@router.get("/{report_id}")
def get_report_detail(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a saved historical report snapshot for the interactive report viewer."""
    report = _get_user_report(db, report_id, current_user)
    return {
        "report": _serialize_report_summary(report),
        "snapshot": report.snapshot_json,
    }


@router.get("/{report_id}/pdf")
def download_saved_report_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download PDF rendered directly from a saved report snapshot."""
    report = _get_user_report(db, report_id, current_user)
    pdf_bytes = generate_report_pdf_from_snapshot(report.snapshot_json)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="career_nexus_report_{report.id}.pdf"'
        },
    )


@router.get("/assessment/{session_id}")
def download_assessment_report(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.id == session_id,
            AssessmentSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Assessment session not found.")

    existing_report = (
        db.query(CareerReport)
        .filter(
            CareerReport.user_id == current_user.id,
            CareerReport.session_id == session.id,
        )
        .order_by(CareerReport.created_at.desc())
        .first()
    )
    if existing_report:
        snapshot = existing_report.snapshot_json
    else:
        snapshot = build_report_snapshot(db=db, user=current_user, session=session, report_type="assessment")
        ov = snapshot["overview"]
        db.add(
            CareerReport(
                user_id=current_user.id,
                session_id=session.id,
                title=ov["report_title"],
                report_type="assessment",
                overall_score=ov["overall_score"],
                skills_assessed_count=ov["skills_assessed_count"],
                verified_skills_count=ov["verified_skills_count"],
                target_career_title=ov["target_career_title"],
                snapshot_json=snapshot,
            )
        )
        db.commit()

    pdf_bytes = generate_report_pdf_from_snapshot(snapshot)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="career_nexus_report_session_{session.id}.pdf"'
        },
    )


@router.get("/career")
def download_career_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download overall Career Intelligence PDF report using the latest completed assessment (if any)."""
    session = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.user_id == current_user.id,
            AssessmentSession.status == "completed",
        )
        .order_by(AssessmentSession.completed_at.desc())
        .first()
    )
    snapshot = build_report_snapshot(db=db, user=current_user, session=session, report_type="career")
    pdf_bytes = generate_report_pdf_from_snapshot(snapshot)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="career_nexus_career_report.pdf"'},
    )
