import io
from types import SimpleNamespace

from app.ai.adaptive_assessment.engine import (
    compute_session_budget,
    initialize_adaptive_state,
    update_adaptive_state_on_answer,
)
from app.ai.career_recommender.recommender import compute_career_recommendations
from app.ai.proficiency_engine.calculator import calculate_skill_proficiency_and_confidence
from app.ai.roadmap.generator import generate_roadmap_tasks
from app.ai.skill_extractor.extractor import extract_skills_from_text
from app.ai.skill_gap.analyzer import analyze_skill_gaps
from app.models.models import CareerRequirement, CareerRole, Question, UserSkill


def test_high_score_with_insufficient_evidence_never_high_confidence():
    answers = [
        {"difficulty": "Advanced", "topic": "Decorators", "is_correct": True},
        {"difficulty": "Advanced", "topic": "Decorators", "is_correct": True},
    ]
    res = calculate_skill_proficiency_and_confidence(answers)
    assert res["evidence_sufficiency"] == "Insufficient"
    assert res["confidence_label"] == "Low confidence"
    assert res["verification_status"] == "provisional"
    assert res["confidence_score"] < 45.0


def test_inconsistent_answers_reduce_confidence():
    consistent = [
        {"difficulty": "Beginner", "topic": "T1", "is_correct": True},
        {"difficulty": "Beginner", "topic": "T2", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "T3", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "T4", "is_correct": True},
        {"difficulty": "Advanced", "topic": "T5", "is_correct": False},
    ]
    inconsistent = [
        {"difficulty": "Beginner", "topic": "T1", "is_correct": False},
        {"difficulty": "Beginner", "topic": "T2", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "T3", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "T4", "is_correct": False},
        {"difficulty": "Advanced", "topic": "T5", "is_correct": True},
    ]
    res_c = calculate_skill_proficiency_and_confidence(consistent)
    res_i = calculate_skill_proficiency_and_confidence(inconsistent)
    assert res_i["confidence_score"] < res_c["confidence_score"]


def test_early_stopping_on_decisive_high_and_low():
    # Decisive high: 5 answers with >=2 Advanced correct, >=80% accuracy, >=3 topics
    state_hi = initialize_adaptive_state(["Python"], {"Python": 10})
    seq_hi = [
        ("Beginner", "T1", True),
        ("Intermediate", "T2", True),
        ("Intermediate", "T3", True),
        ("Advanced", "T4", True),
        ("Advanced", "T5", True),
    ]
    for idx, (diff, topic, ok) in enumerate(seq_hi, start=1):
        q = Question(id=idx, skill_name="Python", topic=topic, difficulty=diff)
        state_hi = update_adaptive_state_on_answer(state_hi, q, is_correct=ok)
    assert state_hi["skills"]["Python"]["completed"] is True
    assert state_hi["skills"]["Python"]["needs_followup"] is False

    # Decisive low: 0 correct out of 5
    state_lo = initialize_adaptive_state(["SQL"], {"SQL": 8})
    for idx in range(1, 6):
        q = Question(id=100 + idx, skill_name="SQL", topic=f"S{idx}", difficulty="Beginner")
        state_lo = update_adaptive_state_on_answer(state_lo, q, is_correct=False)
    assert state_lo["skills"]["SQL"]["completed"] is True
    assert state_lo["skills"]["SQL"]["needs_followup"] is False


def test_dynamic_availability_for_insufficient_skill_coverage(db_session, client):
    # Remove all but 3 questions for "Git" in the isolated test DB
    git_qs = db_session.query(Question).filter(Question.skill_name == "Git").all()
    for q in git_qs[3:]:
        db_session.delete(q)
    db_session.commit()

    budget = compute_session_budget(db_session, ["Git"], 40)
    assert budget["per_skill_available"]["Git"] == 3
    assert budget["effective_max_questions"] == 3
    assert "Git" in budget["insufficient_skills"]

    # Register & start assessment for Git -> max_questions must be 3, never 40!
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "avail@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    start = client.post(
        "/api/assessment/start",
        headers=headers,
        json={"selected_skills": ["Git"], "max_questions": 40},
    )
    assert start.status_code == 201
    assert start.json()["max_questions"] == 3
    assert start.json()["skill_availability"]["Git"] == 3


def test_provisional_and_unverified_never_treated_as_verified():
    career = CareerRole(
        id=1,
        slug="ml-eng",
        title="ML Engineer",
        category="AI",
        description="ML",
        requirements=[
            CareerRequirement(
                skill_name="Python",
                requirement_type="required",
                expected_proficiency="Intermediate",
                weight=1.0,
            ),
            CareerRequirement(
                skill_name="SQL",
                requirement_type="required",
                expected_proficiency="Intermediate",
                weight=1.0,
            ),
        ],
    )
    user_skills = [
        UserSkill(
            skill_name="Python",
            category="Programming",
            is_confirmed=True,
            verification_status="provisional",
            proficiency_level="Advanced",
            confidence_label="Low confidence",
        ),
        UserSkill(
            skill_name="SQL",
            category="Database",
            is_confirmed=True,
            verification_status="unverified",
            proficiency_level="Unverified",
            confidence_label="Insufficient Evidence",
        ),
    ]
    gaps = analyze_skill_gaps(career, user_skills)
    assert gaps["summary"]["matched"] == 0
    assert gaps["summary"]["provisional"] == 1
    assert gaps["summary"]["unverified"] == 1

    recs = compute_career_recommendations([career], user_skills, "")
    assert recs[0]["stage"] == "preliminary"
    assert recs[0]["matching_skills"] == []


def test_personalized_roadmap_skips_foundation_and_preserves_progress(client):
    # 1. Unit check: Intermediate verified user skips Foundation
    gaps = [
        {
            "skill_name": "Python",
            "requirement_type": "required",
            "gap_category": "partial",
            "verification_status": "verified",
            "required_proficiency": "Advanced",
            "current_proficiency": "Intermediate",
            "learning_priority": "High",
        }
    ]
    tasks = generate_roadmap_tasks(gaps, weak_topics_by_skill={"Python": ["Decorators"]})
    stage_keys = [s["stage_key"] for s in tasks[0]["stages"]]
    assert "foundation" not in stage_keys
    assert "intermediate" in stage_keys
    assert "advanced" in stage_keys

    # 2. Integration check: item toggle persists and survives roadmap regeneration!
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Roadmap User",
            "email": "roadmap@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    careers = client.get("/api/careers", headers=headers).json()["careers"]
    target_id = careers[0]["id"]

    gen1 = client.post("/api/roadmap/generate", headers=headers, json={"career_id": target_id})
    assert gen1.status_code == 201
    rm1 = gen1.json()["roadmap"]
    first_task = rm1["tasks"][0]
    first_item_id = first_task["stages"][0]["items"][0]["id"]

    tog = client.patch(
        f"/api/roadmap/tasks/{first_task['id']}",
        headers=headers,
        json={"toggle_item_id": first_item_id},
    )
    assert tog.status_code == 200
    assert first_item_id in tog.json()["roadmap"]["tasks"][0]["completed_item_ids"]
    assert tog.json()["roadmap"]["tasks"][0]["status"] == "in_progress"

    # Regenerate same roadmap -> completed item MUST still be preserved!
    gen2 = client.post("/api/roadmap/generate", headers=headers, json={"career_id": target_id})
    assert gen2.status_code == 201
    rm2 = gen2.json()["roadmap"]
    assert len(rm2["tasks"]) == len(rm1["tasks"])
    assert first_item_id in rm2["tasks"][0]["completed_item_ids"]
    assert rm2["tasks"][0]["status"] == "in_progress"
    assert "hours_completed" in rm2 and "hours_remaining" in rm2
    assert len(rm2["analytics"]["skill_comparison"]) == len(rm2["tasks"])
    assert rm2["motivation"]["streak_days"] >= 1
    assert any(a["key"] == "first_task" and a["earned"] for a in rm2["motivation"]["achievements"])


def test_resume_extractor_no_false_positive_ml_in_html_and_invalid_pdf(client):
    skills = extract_skills_from_text("Skills\nHTML, CSS, JavaScript\nBuilt responsive web pages.")
    names = {s["skill_name"] for s in skills}
    assert "HTML/CSS" in names
    assert "JavaScript" in names
    assert "Machine Learning" not in names

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Resume User",
            "email": "reserr@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    bad_pdf = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("corrupt.pdf", io.BytesIO(b"not a real pdf"), "application/pdf")},
    )
    assert bad_pdf.status_code == 422


def test_initial_vs_followup_question_budget(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Budget User",
            "email": "budget@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    start = client.post(
        "/api/assessment/start",
        headers=headers,
        json={"selected_skills": ["Python"], "max_questions": 40},
    )
    assert start.status_code == 201
    data = start.json()
    assert data["initial_questions"] == 5
    assert data["potential_followup_questions"] == 3
    assert data["max_questions"] == 8


def test_report_snapshot_consistency_immutability_and_isolation(client):
    reg_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Report Owner",
            "email": "repowner@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}

    # Add a skill and generate a report snapshot
    client.patch(
        "/api/skills",
        headers=headers_a,
        json={"items": [{"skill_name": "Python", "action": "upsert"}]},
    )
    gen = client.post(
        "/api/reports/generate",
        headers=headers_a,
        json={"report_type": "career"},
    )
    assert gen.status_code == 201, gen.text
    rep_id = gen.json()["report"]["id"]
    snap = gen.json()["snapshot"]
    assert snap["overview"]["unverified_skills_count"] == 1
    rm_skills = [t["skill_name"] for t in snap["learning_roadmap"]["tasks"]]
    assert len(rm_skills) == len(set(rm_skills))

    # Mutate skills afterwards -> historical snapshot MUST remain unchanged!
    client.patch(
        "/api/skills",
        headers=headers_a,
        json={"items": [{"skill_name": "SQL", "action": "upsert"}]},
    )
    hist = client.get(f"/api/reports/{rep_id}", headers=headers_a)
    assert hist.status_code == 200
    assert hist.json()["snapshot"]["overview"]["unverified_skills_count"] == 1

    # PDF from saved snapshot
    pdf = client.get(f"/api/reports/{rep_id}/pdf", headers=headers_a)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    # User B cannot access User A's saved report or PDF
    reg_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Other User",
            "email": "otherrep@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    assert client.get(f"/api/reports/{rep_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/reports/{rep_id}/pdf", headers=headers_b).status_code == 404


def test_invalid_skill_rejected_and_verified_skill_consistent_across_report(db_session, client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Consistency User",
            "email": "consistent@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 1. Invalid skill 'ui' is rejected by /api/skills
    bad_sk = client.patch(
        "/api/skills",
        headers=headers,
        json={"items": [{"skill_name": "ui", "action": "upsert"}]},
    )
    assert bad_sk.status_code == 400

    # 2. Simulate verified Python (Intermediate) even with is_confirmed=False
    user_id = reg.json()["user"]["id"]
    db_session.add(
        UserSkill(
            user_id=user_id,
            skill_name="Python",
            category="Programming Languages",
            is_confirmed=False,
            verification_status="verified",
            proficiency_level="Intermediate",
            proficiency_score=63.6,
            confidence_score=75.0,
            confidence_label="High confidence",
        )
    )
    db_session.commit()

    # Generate report -> Python MUST appear as Intermediate in verified_skills, skill_gaps, and roadmap (never None!)
    gen = client.post("/api/reports/generate", headers=headers, json={"report_type": "career"})
    assert gen.status_code == 201
    snap = gen.json()["snapshot"]
    v_py = next(s for s in snap["verified_skills"]["skills"] if s["skill_name"] == "Python")
    assert v_py["proficiency_level"] == "Intermediate"
    gap_py = next((g for g in snap["skill_gaps"]["gaps"] if g["skill_name"] == "Python"), None)
    if gap_py:
        assert gap_py["current_proficiency"] == "Intermediate"
    rm_py = next((t for t in snap["learning_roadmap"]["tasks"] if t["skill_name"] == "Python"), None)
    if rm_py:
        assert rm_py["current_level"] == "Intermediate"
    rm_names = [t["skill_name"] for t in snap["learning_roadmap"]["tasks"]]
    assert len(rm_names) == len(set(rm_names))


def test_assessment_session_details_invalid_and_authorization(client):
    reg_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Hist User A",
            "email": "hista@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
    start = client.post(
        "/api/assessment/start",
        headers=headers_a,
        json={"selected_skills": ["Python"], "max_questions": 40},
    )
    sid = start.json()["session_id"]

    # In-progress session returns 400
    assert client.get(f"/api/assessment/{sid}/results", headers=headers_a).status_code == 400
    # Non-existent session returns 404
    assert client.get("/api/assessment/99999/results", headers=headers_a).status_code == 404

    # Answer 1 question and complete
    nxt = client.get(f"/api/assessment/{sid}/next", headers=headers_a).json()["question"]
    client.post(
        f"/api/assessment/{sid}/answer",
        headers=headers_a,
        json={"question_id": nxt["id"], "selected_answer": nxt["options"][0]["text"]},
    )
    client.post(f"/api/assessment/{sid}/complete", headers=headers_a)

    res = client.get(f"/api/assessment/{sid}/results", headers=headers_a)
    assert res.status_code == 200
    data = res.json()
    assert data["session"]["id"] == sid
    assert data["session"]["initial_questions_answered"] == 1
    assert data["session"]["followup_questions_answered"] == 0

    # User B cannot access User A's session details
    reg_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Hist User B",
            "email": "histb@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    assert client.get(f"/api/assessment/{sid}/results", headers=headers_b).status_code == 404
