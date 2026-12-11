import io
import fitz  # PyMuPDF


def _make_sample_resume_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Aarav Sharma\n"
        "Summary\n"
        "Final-year B.Tech AI & ML student passionate about Python, Machine Learning, and SQL.\n\n"
        "Skills\n"
        "Python, SQL, Machine Learning, Scikit-learn, Pandas, React, Git, Communication\n\n"
        "Education\n"
        "B.Tech in Artificial Intelligence and Machine Learning, ABC Institute of Technology, 2022 - 2026\n\n"
        "Projects\n"
        "Customer Churn Predictor\n"
        "- Built a supervised ML classification model in Python using Scikit-learn and Pandas.\n\n"
        "Certifications\n"
        "Machine Learning Specialization - Coursera\n"
    )
    page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _register_and_login(client, email: str, name: str = "Aarav Sharma"):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
            "college_name": "ABC Institute of Technology",
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return data["access_token"], data["user"]


def test_full_end_to_end_workflow_and_isolation(client):
    # 1. Register User A & test duplicate email rejection
    token_a, user_a = _register_and_login(client, "aarav@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}

    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup User",
            "email": "aarav@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # 2. Check /auth/me and new-user dashboard onboarding state
    me = client.get("/api/auth/me", headers=headers_a)
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "aarav@example.com"

    dash_new = client.get("/api/dashboard/summary", headers=headers_a)
    assert dash_new.status_code == 200
    assert dash_new.json()["is_new_user"] is True

    # 3. Upload PDF resume & verify extraction (skills must be unverified!)
    pdf_bytes = _make_sample_resume_pdf()
    up = client.post(
        "/api/resume/upload",
        headers=headers_a,
        files={"file": ("aarav_resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert up.status_code == 200, up.text
    resume_data = up.json()
    assert resume_data["analysis_status"] == "analyzed"
    extracted_names = {s["skill_name"] for s in resume_data["extracted_skills"]}
    assert "Python" in extracted_names
    assert "SQL" in extracted_names
    assert "Machine Learning" in extracted_names

    skills_res = client.get("/api/skills", headers=headers_a)
    assert skills_res.status_code == 200
    python_skill = next(s for s in skills_res.json()["skills"] if s["skill_name"] == "Python")
    assert python_skill["verification_status"] == "unverified"
    assert python_skill["proficiency_level"] == "Unverified"

    # 4. Preliminary Career Recommendations (Stage 1)
    recs_stage1 = client.get("/api/careers/recommendations", headers=headers_a)
    assert recs_stage1.status_code == 200
    assert recs_stage1.json()["stage"] == "preliminary"
    assert len(recs_stage1.json()["top_recommendations"]) >= 3

    # 5. Start Adaptive Assessment (test >5 skills deferral too, max_questions=40)
    start_res = client.post(
        "/api/assessment/start",
        headers=headers_a,
        json={
            "selected_skills": ["Python", "SQL", "Machine Learning", "Data Analysis", "NLP", "React"],
            "max_questions": 40,
        },
    )
    assert start_res.status_code == 201, start_res.text
    session_id = start_res.json()["session_id"]
    assert len(start_res.json()["selected_skills"]) == 5
    assert "React" in start_res.json()["deferred_skills"]

    # Scenario E: Browser refresh / resume in-progress assessment
    active_res = client.get("/api/assessment/active", headers=headers_a)
    assert active_res.status_code == 200
    assert active_res.json()["has_active"] is True
    assert active_res.json()["session"]["session_id"] == session_id

    # 6. Answer adaptive questions: verify no answer leak, no repetition, and completion
    seen_q_ids = set()
    while True:
        nxt = client.get(f"/api/assessment/{session_id}/next", headers=headers_a)
        assert nxt.status_code == 200
        payload = nxt.json()
        if payload["completed"]:
            break
        q = payload["question"]
        assert "correct_answer" not in q
        assert "explanation" not in q
        assert q["id"] not in seen_q_ids
        seen_q_ids.add(q["id"])

        ans = client.post(
            f"/api/assessment/{session_id}/answer",
            headers=headers_a,
            json={"question_id": q["id"], "selected_answer": q["options"][0]["text"]},
        )
        assert ans.status_code == 200
        assert ans.json()["accepted"] is True

    assert len(seen_q_ids) >= 5

    # 7. Complete Assessment -> verify proficiency, confidence, and Stage 2 recommendations
    comp = client.post(f"/api/assessment/{session_id}/complete", headers=headers_a)
    assert comp.status_code == 200, comp.text
    comp_data = comp.json()
    assert comp_data["session"]["status"] == "completed"
    assert len(comp_data["skill_results"]) >= 1
    assert len(comp_data["question_review"]) == len(seen_q_ids)

    recs_stage2 = client.get("/api/careers/recommendations", headers=headers_a)
    assert recs_stage2.status_code == 200
    assert recs_stage2.json()["stage"] == "verified"

    # 8. Skill Gap Analysis & Learning Roadmap
    careers = client.get("/api/careers", headers=headers_a).json()["careers"]
    ml_career = next(c for c in careers if c["slug"] == "ml-engineer")

    gaps = client.get(f"/api/skill-gaps/{ml_career['id']}", headers=headers_a)
    assert gaps.status_code == 200
    assert gaps.json()["career_title"] == "Machine Learning Engineer"

    rm = client.post(
        "/api/roadmap/generate",
        headers=headers_a,
        json={"career_id": ml_career["id"]},
    )
    assert rm.status_code == 201
    tasks = rm.json()["roadmap"]["tasks"]
    if tasks:
        t_id = tasks[0]["id"]
        upd = client.patch(
            f"/api/roadmap/tasks/{t_id}",
            headers=headers_a,
            json={"status": "completed"},
        )
        assert upd.status_code == 200
        assert upd.json()["roadmap"]["progress"]["completed"] == 1

    # 9. Dashboard Analytics & PDF Report
    analytics = client.get("/api/dashboard/analytics", headers=headers_a)
    assert analytics.status_code == 200
    assert len(analytics.json()["assessment_trend"]) == 1

    pdf_res = client.get(f"/api/reports/assessment/{session_id}", headers=headers_a)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"

    # 10. User Data Isolation: User B cannot access User A's assessment or report
    token_b, _ = _register_and_login(client, "priya@example.com", "Priya Patel")
    headers_b = {"Authorization": f"Bearer {token_b}"}
    iso_res = client.get(f"/api/assessment/{session_id}/results", headers=headers_b)
    assert iso_res.status_code == 404
    iso_pdf = client.get(f"/api/reports/assessment/{session_id}", headers=headers_b)
    assert iso_pdf.status_code == 404
