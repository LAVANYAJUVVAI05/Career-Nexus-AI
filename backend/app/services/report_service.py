import io
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.ai.career_recommender.recommender import compute_career_recommendations
from app.ai.proficiency_engine.calculator import calculate_skill_proficiency_and_confidence
from app.ai.roadmap.generator import generate_roadmap_tasks
from app.ai.skill_extractor.extractor import is_valid_skill_name
from app.ai.skill_gap.analyzer import analyze_skill_gaps
from app.core.config import settings
from app.models.models import (
    AssessmentAnswer,
    AssessmentSession,
    CareerRecommendation,
    CareerRole,
    LearningRoadmap,
    Resume,
    SkillAssessmentResult,
    SkillGap,
    User,
    UserProfile,
    UserSkill,
)


def build_report_snapshot(
    db: Session,
    user: User,
    session: Optional[AssessmentSession] = None,
    report_type: str = "assessment",
) -> Dict[str, Any]:
    """
    Build a 100% consistent, self-contained Career Intelligence Report snapshot
    from verified user records so historical reports never silently mutate.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    raw_user_skills = (
        db.query(UserSkill)
        .filter(UserSkill.user_id == user.id)
        .order_by(UserSkill.proficiency_score.desc(), UserSkill.skill_name.asc())
        .all()
    )
    user_skills = [
        s for s in raw_user_skills
        if (s.is_confirmed or s.verification_status in ("verified", "provisional"))
        and (s.verification_status != "unverified" or is_valid_skill_name(s.skill_name))
    ]

    verified_skills_list = [s for s in user_skills if s.verification_status == "verified"]
    provisional_skills_list = [s for s in user_skills if s.verification_status == "provisional"]
    unverified_skills_list = [s for s in user_skills if s.verification_status == "unverified"]

    # Assessment performance & skill-wise results
    skill_results_data: List[Dict[str, Any]] = []
    assessment_perf: Dict[str, Any] = {
        "session_id": session.id if session and session.id else None,
        "status": session.status if session else "not_started",
        "questions_answered": session.questions_answered if session else 0,
        "initial_questions_answered": 0,
        "followup_questions_answered": 0,
        "max_questions": session.max_questions if session else 0,
        "correct_answers": 0,
        "incorrect_answers": 0,
        "overall_score": round(session.overall_score, 1) if session else 0.0,
        "selected_skills": list(session.selected_skills or []) if session else [],
        "deferred_skills": list(session.deferred_skills or []) if session else [],
        "started_at": session.started_at.isoformat() if session and session.started_at else None,
        "completed_at": session.completed_at.isoformat() if session and session.completed_at else None,
    }

    if session and session.id:
        answers = (
            db.query(AssessmentAnswer)
            .filter(AssessmentAnswer.session_id == session.id)
            .order_by(AssessmentAnswer.id.asc())
            .all()
        )
        answers_by_skill: Dict[str, List[Dict[str, Any]]] = {}
        for a in answers:
            answers_by_skill.setdefault(a.skill_name, []).append(
                {"difficulty": a.difficulty, "topic": a.topic, "is_correct": a.is_correct}
            )
        total_correct = sum(1 for a in answers if a.is_correct)
        init_ans = sum(min(len(ans), settings.INITIAL_QUESTIONS_PER_SKILL) for ans in answers_by_skill.values())
        foll_ans = sum(max(0, len(ans) - settings.INITIAL_QUESTIONS_PER_SKILL) for ans in answers_by_skill.values())
        assessment_perf["initial_questions_answered"] = init_ans
        assessment_perf["followup_questions_answered"] = foll_ans
        assessment_perf["questions_answered"] = len(answers)
        assessment_perf["correct_answers"] = total_correct
        assessment_perf["incorrect_answers"] = max(0, len(answers) - total_correct)

        saved_results = (
            db.query(SkillAssessmentResult)
            .filter(SkillAssessmentResult.session_id == session.id)
            .all()
        )
        for sr in saved_results:
            computed = calculate_skill_proficiency_and_confidence(
                answers_by_skill.get(sr.skill_name, [])
            )
            skill_results_data.append(
                {
                    "skill_name": sr.skill_name,
                    "questions_asked": sr.questions_asked,
                    "correct_count": sr.correct_count,
                    "incorrect_count": max(0, sr.questions_asked - sr.correct_count),
                    "raw_accuracy": sr.raw_accuracy,
                    "proficiency_score": sr.proficiency_score,
                    "proficiency_level": sr.proficiency_level,
                    "confidence_score": sr.confidence_score,
                    "confidence_label": sr.confidence_label,
                    "evidence_sufficiency": computed["evidence_sufficiency"],
                    "verification_status": computed["verification_status"],
                    "topic_breakdown": sr.topic_breakdown or {},
                    "strengths": sr.strengths or [],
                    "improvements": sr.improvements or [],
                    "recommendation": computed["recommendation"],
                }
            )

    # Verified skill profile & distribution (deduplicated)
    prof_dist = Counter(s.proficiency_level for s in user_skills)
    serialized_skills = [
        {
            "skill_name": s.skill_name,
            "category": s.category,
            "source": s.source,
            "verification_status": s.verification_status,
            "proficiency_level": s.proficiency_level,
            "proficiency_score": round(s.proficiency_score, 1),
            "confidence_score": round(s.confidence_score, 1),
            "confidence_label": s.confidence_label,
        }
        for s in user_skills
    ]

    # Career recommendations using the EXACT same user_skills + latest resume
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    resume_text = latest_resume.cleaned_text if latest_resume and latest_resume.cleaned_text else ""
    careers = db.query(CareerRole).all()
    recs = compute_career_recommendations(careers, user_skills, resume_text)
    top_recs = recs[:5]

    # Target career for consistent Skill Gap & Learning Roadmap
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    target_career_id = (
        profile.target_career_id
        if profile and profile.target_career_id
        else (top_recs[0]["career_id"] if top_recs else None)
    )
    target_career = next((c for c in careers if c.id == target_career_id), None)

    skill_gaps_section: Dict[str, Any] = {
        "career_id": target_career.id if target_career else None,
        "career_title": target_career.title if target_career else "Not Selected",
        "summary": {"matched": 0, "partial": 0, "provisional": 0, "unverified": 0, "missing": 0},
        "gaps": [],
    }
    if target_career:
        skill_gaps_section = analyze_skill_gaps(target_career, user_skills)

    # Consistent Learning Roadmap (use active roadmap if it matches target_career, else derive cleanly)
    active_roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .first()
    )
    weak_map = {
        sr["skill_name"]: sr["improvements"]
        for sr in skill_results_data
        if sr.get("improvements")
    }

    roadmap_tasks_snapshot: List[Dict[str, Any]] = []
    roadmap_pct = 0.0
    if active_roadmap and target_career and active_roadmap.career_id == target_career.id and active_roadmap.tasks:
        seen_rm_skills = set()
        total_items = 0
        done_items = 0
        for t in sorted(active_roadmap.tasks, key=lambda x: ({"High": 0, "Medium": 1, "Low": 2}.get(x.priority, 3), x.id)):
            sk_key = t.skill_name.lower()
            if sk_key in seen_rm_skills:
                continue
            seen_rm_skills.add(sk_key)
            stages = t.stages or []
            all_ids = [it["id"] for st in stages for it in st.get("items", []) if "id" in it]
            done_ids = [iid for iid in (t.completed_item_ids or []) if iid in all_ids]
            total_items += len(all_ids)
            done_items += len(done_ids)
            # Ensure current_level reflects current verified skill status consistently
            matching_gap = next((g for g in skill_gaps_section["gaps"] if g["skill_name"].lower() == sk_key), None)
            curr_lvl = matching_gap["current_proficiency"] if matching_gap else t.current_level
            roadmap_tasks_snapshot.append(
                {
                    "skill_name": t.skill_name,
                    "current_level": curr_lvl,
                    "target_level": t.target_level,
                    "priority": t.priority,
                    "estimated_hours": t.estimated_hours,
                    "status": t.status,
                    "stages": stages,
                    "completed_item_ids": done_ids,
                    "mini_project": t.mini_project,
                }
            )
        if total_items > 0:
            roadmap_pct = round((done_items / total_items) * 100.0, 1)
        elif roadmap_tasks_snapshot:
            done_tasks = sum(1 for t in roadmap_tasks_snapshot if t["status"] == "completed")
            roadmap_pct = round((done_tasks / len(roadmap_tasks_snapshot)) * 100.0, 1)
    elif skill_gaps_section["gaps"]:
        derived = generate_roadmap_tasks(skill_gaps_section["gaps"], weak_topics_by_skill=weak_map)
        for t in derived:
            roadmap_tasks_snapshot.append(
                {
                    "skill_name": t["skill_name"],
                    "current_level": t["current_level"],
                    "target_level": t["target_level"],
                    "priority": t["priority"],
                    "estimated_hours": t["estimated_hours"],
                    "status": t["status"],
                    "stages": t["stages"],
                    "completed_item_ids": t["completed_item_ids"],
                    "mini_project": t["mini_project"],
                }
            )

    # Improvement recommendations derived strictly from actual gaps & weak topics
    improvement_recs: List[Dict[str, str]] = []
    for sr in skill_results_data:
        if sr["improvements"]:
            improvement_recs.append(
                {
                    "area": sr["skill_name"],
                    "priority": "High" if sr["proficiency_score"] < 55 else "Medium",
                    "action": f"Focus on weak topics ({', '.join(sr['improvements'][:3])}) to strengthen {sr['skill_name']} proficiency.",
                }
            )
        elif sr["evidence_sufficiency"] != "Sufficient":
            improvement_recs.append(
                {
                    "area": sr["skill_name"],
                    "priority": "Medium",
                    "action": f"Complete additional adaptive questions in {sr['skill_name']} to raise evidence confidence from {sr['confidence_label']}.",
                }
            )
    for g in skill_gaps_section["gaps"]:
        if g["gap_category"] in ("missing", "unverified", "provisional") and g["learning_priority"] == "High":
            verb = "Verify via adaptive assessment" if g["gap_category"] in ("unverified", "provisional") else f"Build {g['required_proficiency']}-level competency"
            improvement_recs.append(
                {
                    "area": g["skill_name"],
                    "priority": "High",
                    "action": f"{verb} for {skill_gaps_section['career_title']} ({g['requirement_type']} skill).",
                }
            )
    # Deduplicate improvement recs by area+action
    seen_imp = set()
    unique_imp_recs = []
    for item in improvement_recs:
        key = (item["area"].lower(), item["action"])
        if key not in seen_imp:
            seen_imp.add(key)
            unique_imp_recs.append(item)

    # Executive Summary (Assessment Performance + Career Readiness)
    top_career_title = top_recs[0]["title"] if top_recs else "Not yet determined"
    top_career_score = top_recs[0]["compatibility_score"] if top_recs else 0.0
    verification_ratio = (len(verified_skills_list) / len(user_skills)) * 100.0 if user_skills else 0.0
    career_readiness = round((0.65 * top_career_score) + (0.35 * verification_ratio), 1) if user_skills else 0.0

    summary_parts = [
        f"{user.full_name} holds {len(verified_skills_list)} assessment-verified skill(s), "
        f"{len(provisional_skills_list)} provisional skill(s), and {len(unverified_skills_list)} unverified resume skill(s) "
        f"(overall career readiness: {career_readiness}%)."
    ]
    if session and session.id:
        top_sr = max(skill_results_data, key=lambda x: x["proficiency_score"], default=None)
        top_skill_note = (
            f" Strongest assessed skill in this session was {top_sr['skill_name']} "
            f"({top_sr['proficiency_level']}, {top_sr['proficiency_score']}% weighted, {top_sr['confidence_label']})."
            if top_sr else ""
        )
        summary_parts.append(
            f"In Assessment #{session.id}, {assessment_perf['questions_answered']} total questions were answered "
            f"({assessment_perf['initial_questions_answered']} initial + {assessment_perf['followup_questions_answered']} adaptive follow-up), "
            f"with {assessment_perf['correct_answers']} correct ({assessment_perf['overall_score']}% accuracy).{top_skill_note}"
        )
    if top_recs:
        gap_sum = skill_gaps_section["summary"]
        summary_parts.append(
            f"Top recommended career is {top_career_title} ({top_career_score}% compatibility, {top_recs[0]['stage']} stage). "
            f"For {skill_gaps_section['career_title']}, {gap_sum['matched']} requirement(s) are matched, "
            f"{gap_sum['partial']} partial, {gap_sum.get('provisional', 0)} provisional, "
            f"{gap_sum['unverified']} unverified, and {gap_sum['missing']} missing."
        )
    exec_summary = " ".join(summary_parts)

    title = (
        f"Assessment #{session.id} Career Intelligence Report"
        if session and session.id
        else "Career Intelligence Report"
    )

    return {
        "overview": {
            "report_title": title,
            "report_type": report_type,
            "generated_at": now_iso,
            "student": {
                "full_name": user.full_name,
                "email": user.email,
                "college_name": user.college_name or "Not specified",
            },
            "session_id": assessment_perf["session_id"],
            "assessment_date": assessment_perf["completed_at"] or assessment_perf["started_at"],
            "overall_score": assessment_perf["overall_score"],
            "skills_assessed_count": len(skill_results_data),
            "verified_skills_count": len(verified_skills_list),
            "provisional_skills_count": len(provisional_skills_list),
            "unverified_skills_count": len(unverified_skills_list),
            "target_career_title": skill_gaps_section["career_title"],
            "career_readiness": career_readiness,
            "roadmap_completion_pct": roadmap_pct,
        },
        "executive_summary": exec_summary,
        "assessment_performance": assessment_perf,
        "skill_results": skill_results_data,
        "verified_skills": {
            "distribution": {
                "Advanced": prof_dist.get("Advanced", 0),
                "Intermediate": prof_dist.get("Intermediate", 0),
                "Beginner": prof_dist.get("Beginner", 0),
                "Unverified": prof_dist.get("Unverified", 0),
            },
            "skills": serialized_skills,
        },
        "career_recommendations": top_recs,
        "skill_gaps": skill_gaps_section,
        "learning_roadmap": {
            "career_title": skill_gaps_section["career_title"],
            "completion_pct": roadmap_pct,
            "total_hours": sum(t.get("estimated_hours", 0) for t in roadmap_tasks_snapshot),
            "tasks": roadmap_tasks_snapshot,
        },
        "improvement_recommendations": unique_imp_recs[:10],
    }


class _NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_page_footer(self, page_count: int):
        self.saveState()
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#1E3A8A"))
            self.drawString(0.6 * inch, A4[1] - 0.42 * inch, "CAREER NEXUS AI — Career Intelligence Report")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(0.6 * inch, A4[1] - 0.48 * inch, A4[0] - 0.6 * inch, A4[1] - 0.48 * inch)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(0.6 * inch, 0.55 * inch, A4[0] - 0.6 * inch, 0.55 * inch)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(0.6 * inch, 0.38 * inch, "Career Nexus AI — Confidential Career Intelligence Report")
        self.drawRightString(A4[0] - 0.6 * inch, 0.38 * inch, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text if text is not None else "")), style)


def _build_horizontal_score_chart(title: str, labels: List[str], values: List[float], bar_hex: str) -> Drawing:
    """Create a clean horizontal bar chart (0-100 scale) for ReportLab PDF."""
    height = max(110, 26 * len(labels) + 45)
    drawing = Drawing(490, height)
    drawing.add(String(0, height - 14, title, fontName="Helvetica-Bold", fontSize=9.5, fillColor=colors.HexColor("#1E3A8A")))
    bc = HorizontalBarChart()
    bc.x = 135
    bc.y = 18
    bc.height = height - 42
    bc.width = 330
    bc.data = [values]
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = 100
    bc.valueAxis.valueStep = 25
    bc.valueAxis.labels.fontSize = 7.5
    bc.categoryAxis.categoryNames = [lbl[:22] for lbl in labels]
    bc.categoryAxis.labels.fontSize = 8
    bc.bars[0].fillColor = colors.HexColor(bar_hex)
    bc.barLabels.nudge = 6
    bc.barLabelFormat = "%.0f%%"
    bc.barLabels.fontSize = 7.5
    drawing.add(bc)
    return drawing


def _build_gap_overview_chart(summary: Dict[str, int]) -> Drawing:
    """Create a vertical bar chart of skill-gap counts."""
    drawing = Drawing(490, 130)
    drawing.add(String(0, 116, "Skill Gap Overview (Counts)", fontName="Helvetica-Bold", fontSize=9.5, fillColor=colors.HexColor("#1E3A8A")))
    labels = ["Matched", "Partial", "Provisional", "Unverified", "Missing"]
    vals = [
        summary.get("matched", 0),
        summary.get("partial", 0),
        summary.get("provisional", 0),
        summary.get("unverified", 0),
        summary.get("missing", 0),
    ]
    bc = VerticalBarChart()
    bc.x = 35
    bc.y = 22
    bc.height = 82
    bc.width = 430
    bc.data = [vals]
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = max(5, max(vals) + 1)
    bc.valueAxis.valueStep = max(1, (max(vals) + 1) // 4 or 1)
    bc.valueAxis.labels.fontSize = 7.5
    bc.categoryAxis.categoryNames = labels
    bc.categoryAxis.labels.fontSize = 8
    bc.bars[0].fillColor = colors.HexColor("#2563EB")
    bc.barLabels.nudge = 5
    bc.barLabelFormat = "%d"
    bc.barLabels.fontSize = 7.5
    drawing.add(bc)
    return drawing


def generate_report_pdf_from_snapshot(snapshot: Dict[str, Any]) -> bytes:
    """Render a professional, wrapped, paginated PDF report from a saved report snapshot."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CNTitle",
        parent=styles["Heading1"],
        fontSize=19,
        leading=23,
        textColor=colors.white,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "CNSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#E0E7FF"),
    )
    h2_style = ParagraphStyle(
        "CNSection",
        parent=styles["Heading2"],
        fontSize=12.5,
        leading=16,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "CNBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )
    cell_style = ParagraphStyle(
        "CNCell",
        parent=styles["Normal"],
        fontSize=8.2,
        leading=11.5,
        wordWrap="CJK",
        textColor=colors.HexColor("#1E293B"),
    )
    cell_bold = ParagraphStyle(
        "CNCellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )

    ov = snapshot.get("overview", {})
    student = ov.get("student", {})
    perf = snapshot.get("assessment_performance", {})
    elements: List[Any] = []

    # Cover / Header Banner
    banner_table = Table(
        [
            [_p("CAREER NEXUS AI", title_style)],
            [_p(ov.get("report_title", "Career Intelligence Report"), subtitle_style)],
            [_p(f"Generated: {ov.get('generated_at', '')[:19].replace('T', ' ')} UTC  |  Student: {student.get('full_name', '')}", subtitle_style)],
        ],
        colWidths=[7.07 * inch],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1E3A8A")),
                ("TOPPADDING", (0, 0), (-1, 0), 14),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 10))

    # 1. Report Overview & 2. Executive Summary
    elements.append(Paragraph("1. Report Overview & Executive Summary", h2_style))
    elements.append(_p(snapshot.get("executive_summary", ""), body_style))
    elements.append(Spacer(1, 6))

    ov_rows = [
        [_p("Student Name", cell_style), _p(student.get("full_name", ""), cell_style), _p("Target Career", cell_style), _p(ov.get("target_career_title", "Not Selected"), cell_style)],
        [_p("Email", cell_style), _p(student.get("email", ""), cell_style), _p("Verified Skills", cell_style), _p(f"{ov.get('verified_skills_count', 0)} verified / {ov.get('provisional_skills_count', 0)} provisional", cell_style)],
        [_p("College", cell_style), _p(student.get("college_name", "Not specified"), cell_style), _p("Career Readiness", cell_style), _p(f"{ov.get('career_readiness', 0):.1f}% (Assessment: {ov.get('overall_score', 0):.1f}%)", cell_style)],
    ]
    ov_table = Table(ov_rows, colWidths=[1.25 * inch, 2.25 * inch, 1.25 * inch, 2.32 * inch])
    ov_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(ov_table)

    # 3. Assessment Performance & 4. Skill-wise Results
    sr_list = snapshot.get("skill_results", [])
    init_q = perf.get("initial_questions_answered", perf.get("questions_answered", 0))
    foll_q = perf.get("followup_questions_answered", 0)
    perf_block: List[Any] = [
        Paragraph("2. Assessment Performance & Skill-wise Results", h2_style),
        _p(
            f"Session #{perf.get('session_id') or 'N/A'} • Total Answered: {perf.get('questions_answered', 0)} "
            f"({init_q} initial + {foll_q} adaptive follow-up) • "
            f"Correct: {perf.get('correct_answers', 0)} • Incorrect: {perf.get('incorrect_answers', 0)} • "
            f"Accuracy: {perf.get('overall_score', 0):.1f}%",
            body_style,
        ),
        Spacer(1, 5),
    ]
    if sr_list:
        sr_rows = [
            [
                _p("Skill", cell_bold),
                _p("Score", cell_bold),
                _p("Proficiency", cell_bold),
                _p("Confidence & Evidence", cell_bold),
                _p("Focus Areas", cell_bold),
            ]
        ]
        for sr in sr_list:
            focus = ", ".join(sr.get("improvements", [])[:3]) or "Strong across tested topics"
            sr_rows.append(
                [
                    _p(sr["skill_name"], cell_style),
                    _p(f"{sr['correct_count']}/{sr['questions_asked']} ({sr['raw_accuracy']:.0f}%)", cell_style),
                    _p(f"{sr['proficiency_level']} ({sr['proficiency_score']:.1f}%)", cell_style),
                    _p(f"{sr['confidence_label']} ({sr['confidence_score']:.0f}%) • {sr.get('evidence_sufficiency', '')}", cell_style),
                    _p(focus, cell_style),
                ]
            )
        sr_table = Table(sr_rows, colWidths=[1.2 * inch, 1.0 * inch, 1.3 * inch, 1.87 * inch, 1.7 * inch], repeatRows=1)
        sr_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        perf_block.append(sr_table)
    else:
        perf_block.append(_p("No skill-level assessment results recorded for this report.", body_style))
    elements.append(KeepTogether(perf_block[:3]))
    if len(perf_block) > 3:
        elements.append(perf_block[3])
        elements.append(Spacer(1, 8))
        elements.append(
            KeepTogether(
                [
                    _build_horizontal_score_chart(
                        "Skill-wise Assessment Proficiency (%)",
                        [sr["skill_name"] for sr in sr_list[:8]],
                        [float(sr["proficiency_score"]) for sr in sr_list[:8]],
                        "#1E3A8A",
                    )
                ]
            )
        )

    # 5. Verified Skill Profile
    v_skills = snapshot.get("verified_skills", {}).get("skills", [])
    elements.append(Paragraph("3. Skill Profile Summary", h2_style))
    if v_skills:
        sk_rows = [[_p("Skill", cell_bold), _p("Category", cell_bold), _p("Status", cell_bold), _p("Proficiency", cell_bold), _p("Confidence", cell_bold)]]
        for sk in v_skills[:25]:
            sk_rows.append(
                [
                    _p(sk["skill_name"], cell_style),
                    _p(sk["category"], cell_style),
                    _p(sk["verification_status"].capitalize(), cell_style),
                    _p(sk["proficiency_level"], cell_style),
                    _p(sk["confidence_label"], cell_style),
                ]
            )
        sk_table = Table(sk_rows, colWidths=[1.35 * inch, 1.5 * inch, 0.95 * inch, 1.3 * inch, 1.97 * inch], repeatRows=1)
        sk_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(sk_table)
    else:
        elements.append(_p("No confirmed skills recorded yet.", body_style))

    # 6. Career Recommendations
    recs = snapshot.get("career_recommendations", [])
    elements.append(Paragraph("4. Career Recommendations", h2_style))
    if recs:
        rec_rows = [[_p("Career Role", cell_bold), _p("Stage", cell_bold), _p("Match", cell_bold), _p("Matched / Missing", cell_bold)]]
        for rec in recs[:5]:
            matched = ", ".join(rec.get("matching_skills", [])[:3]) or "None"
            missing = ", ".join(rec.get("missing_skills", [])[:3]) or "None"
            rec_rows.append(
                [
                    _p(rec["title"], cell_style),
                    _p(rec["stage"].capitalize(), cell_style),
                    _p(f"{rec['compatibility_score']:.1f}%", cell_style),
                    _p(f"Matched: {matched} | Missing: {missing}", cell_style),
                ]
            )
        rec_table = Table(rec_rows, colWidths=[1.75 * inch, 0.85 * inch, 0.7 * inch, 3.77 * inch], repeatRows=1)
        rec_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(rec_table)
        elements.append(Spacer(1, 8))
        elements.append(
            KeepTogether(
                [
                    _build_horizontal_score_chart(
                        "Career Compatibility (%)",
                        [rec["title"] for rec in recs[:5]],
                        [float(rec["compatibility_score"]) for rec in recs[:5]],
                        "#4F46E5",
                    )
                ]
            )
        )
    else:
        elements.append(_p("No career recommendations available yet.", body_style))

    # 7. Skill Gap Analysis
    sg = snapshot.get("skill_gaps", {})
    gaps = sg.get("gaps", [])
    elements.append(Paragraph(f"5. Skill Gap Analysis — {sg.get('career_title', 'Target Role')}", h2_style))
    if gaps:
        sg_rows = [[_p("Skill", cell_bold), _p("Status", cell_bold), _p("Current", cell_bold), _p("Required", cell_bold), _p("Priority", cell_bold)]]
        for g in gaps[:15]:
            sg_rows.append(
                [
                    _p(g["skill_name"], cell_style),
                    _p(g["gap_category"].upper(), cell_style),
                    _p(g["current_proficiency"], cell_style),
                    _p(g["required_proficiency"], cell_style),
                    _p(g["learning_priority"], cell_style),
                ]
            )
        sg_table = Table(sg_rows, colWidths=[1.6 * inch, 1.15 * inch, 1.65 * inch, 1.35 * inch, 1.32 * inch], repeatRows=1)
        sg_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(sg_table)
        elements.append(Spacer(1, 8))
        elements.append(KeepTogether([_build_gap_overview_chart(sg.get("summary", {}))]))
    else:
        elements.append(_p("No skill gap entries computed.", body_style))

    # 8. Learning Roadmap & 9. Improvement Recommendations
    rm = snapshot.get("learning_roadmap", {})
    rm_tasks = rm.get("tasks", [])
    elements.append(Paragraph(f"6. Personalized Learning Roadmap ({rm.get('completion_pct', 0):.1f}% Complete • ~{rm.get('total_hours', 0)}h)", h2_style))
    if rm_tasks:
        rm_rows = [[_p("Skill & Stage", cell_bold), _p("Level Progression", cell_bold), _p("Key Topics & Practice", cell_bold), _p("Status & Hours", cell_bold)]]
        for idx, t in enumerate(rm_tasks[:12], start=1):
            topics_list = [it["title"] for st in (t.get("stages") or []) for it in st.get("items", []) if it.get("type") == "topic"][:3]
            practice_list = [it["title"] for st in (t.get("stages") or []) for it in st.get("items", []) if it.get("type") == "exercise"][:1]
            detail_parts = []
            if topics_list:
                detail_parts.append("Topics: " + "; ".join(topics_list))
            if practice_list:
                detail_parts.append("Practice: " + practice_list[0])
            rm_rows.append(
                [
                    _p(f"{idx}. {t['skill_name']}", cell_style),
                    _p(f"{t['current_level']} -> {t['target_level']}", cell_style),
                    _p(" | ".join(detail_parts) or "Core concepts & applied practice", cell_style),
                    _p(f"{t['status'].replace('_', ' ').upper()} (~{t['estimated_hours']}h, {t['priority']})", cell_style),
                ]
            )
        rm_table = Table(rm_rows, colWidths=[1.3 * inch, 1.45 * inch, 2.97 * inch, 1.35 * inch], repeatRows=1)
        rm_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(rm_table)
    else:
        elements.append(_p("All target role skills are currently matched or no roadmap generated.", body_style))

    imps = snapshot.get("improvement_recommendations", [])
    elements.append(Paragraph("7. Improvement Recommendations", h2_style))
    if imps:
        for imp in imps:
            elements.append(_p(f"• [{imp['priority']}] {imp['area']}: {imp['action']}", body_style))
    else:
        elements.append(_p("Continue building applied projects and maintaining verified proficiency.", body_style))

    doc.build(elements, canvasmaker=_NumberedCanvas)
    buffer.seek(0)
    return buffer.read()


def generate_assessment_report_pdf(
    user: User,
    session: AssessmentSession,
    user_skills: List[UserSkill],
    recommendations: List[CareerRecommendation],
    skill_gaps: List[SkillGap],
    roadmap: Optional[LearningRoadmap],
) -> bytes:
    """Backward-compatible wrapper when called without a DB session."""
    snapshot = {
        "overview": {
            "report_title": f"Assessment #{session.id} Career Intelligence Report",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "student": {
                "full_name": user.full_name,
                "email": user.email,
                "college_name": user.college_name or "Not specified",
            },
            "session_id": session.id,
            "overall_score": session.overall_score,
            "verified_skills_count": sum(1 for s in user_skills if s.verification_status == "verified"),
            "provisional_skills_count": sum(1 for s in user_skills if s.verification_status == "provisional"),
            "target_career_title": roadmap.career_title if roadmap else "Target Role",
        },
        "executive_summary": f"Career Intelligence Report for {user.full_name} (Assessment #{session.id}, overall score {session.overall_score:.1f}%).",
        "assessment_performance": {
            "session_id": session.id,
            "questions_answered": session.questions_answered,
            "correct_answers": sum(sr.correct_count for sr in (session.skill_results or [])),
            "incorrect_answers": max(0, session.questions_answered - sum(sr.correct_count for sr in (session.skill_results or []))),
            "overall_score": session.overall_score,
        },
        "skill_results": [
            {
                "skill_name": sr.skill_name,
                "questions_asked": sr.questions_asked,
                "correct_count": sr.correct_count,
                "raw_accuracy": sr.raw_accuracy,
                "proficiency_score": sr.proficiency_score,
                "proficiency_level": sr.proficiency_level,
                "confidence_score": sr.confidence_score,
                "confidence_label": sr.confidence_label,
                "evidence_sufficiency": "",
                "improvements": sr.improvements or [],
            }
            for sr in (session.skill_results or [])
        ],
        "verified_skills": {
            "skills": [
                {
                    "skill_name": s.skill_name,
                    "category": s.category,
                    "verification_status": s.verification_status,
                    "proficiency_level": s.proficiency_level,
                    "confidence_label": s.confidence_label,
                }
                for s in user_skills
            ]
        },
        "career_recommendations": [
            {
                "title": r.career.title if r.career else f"Career #{r.career_id}",
                "stage": r.stage,
                "compatibility_score": r.compatibility_score,
                "matching_skills": r.matching_skills or [],
                "missing_skills": r.missing_skills or [],
            }
            for r in recommendations[:5]
        ],
        "skill_gaps": {
            "career_title": roadmap.career_title if roadmap else "Target Role",
            "gaps": [
                {
                    "skill_name": g.skill_name,
                    "gap_category": g.gap_category,
                    "current_proficiency": g.current_proficiency,
                    "required_proficiency": g.required_proficiency,
                    "learning_priority": g.learning_priority,
                }
                for g in skill_gaps
            ],
        },
        "learning_roadmap": {
            "completion_pct": 0.0,
            "tasks": [
                {
                    "skill_name": t.skill_name,
                    "current_level": t.current_level,
                    "target_level": t.target_level,
                    "priority": t.priority,
                    "estimated_hours": t.estimated_hours,
                    "status": t.status,
                }
                for t in (roadmap.tasks if roadmap else [])
            ],
        },
        "improvement_recommendations": [],
    }
    return generate_report_pdf_from_snapshot(snapshot)
