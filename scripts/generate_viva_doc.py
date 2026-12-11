from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[1]


def add_qa_section(doc: Document, heading: str, qa_list: list[tuple[str, str]]):
    doc.add_heading(heading, level=1)
    for idx, (q, a) in enumerate(qa_list, start=1):
        p_q = doc.add_paragraph()
        r_q = p_q.add_run(f"Q{idx}. {q}")
        r_q.bold = True
        doc.add_paragraph(f"Answer: {a}")


def build_viva_doc():
    doc = Document()
    doc.add_heading("Career Nexus AI — Viva & External Examiner Preparation Guide", level=0)
    doc.add_paragraph(
        "Final-Year B.Tech (Artificial Intelligence & Machine Learning) — Technical Defense & Demo Reference"
    )

    # A & B: 25 External Examiner Questions + Answers
    general_25 = [
        ("What is Career Nexus AI?", "It is a full-stack AI-powered career intelligence platform that parses student resumes, verifies claimed skills via adaptive assessments, estimates proficiency and confidence, recommends careers explainably, identifies skill gaps, and generates personalized learning roadmaps."),
        ("What problem does your project solve?", "Students often list skills on resumes without knowing or proving their real proficiency. Traditional keyword-based analyzers treat claimed skills as verified abilities."),
        ("What is the main innovation of your project?", "Moving beyond resume keyword matching to evidence-based skill verification before finalizing career recommendations."),
        ("Why did you build both Stage 1 and Stage 2 career recommendations?", "Stage 1 gives preliminary guidance immediately after resume upload, while Stage 2 updates scores once the student verifies skills through adaptive assessments."),
        ("How do you prevent a resume-listed skill from being treated as verified?", "In our database, UserSkill records created from resumes default to verification_status='unverified' and proficiency_level='Unverified' until an assessment is completed."),
        ("Which file formats does the Resume Analyzer support?", "PDF (via PyMuPDF/fitz) and DOCX (via python-docx), with a 10 MB size limit and empty-file validation."),
        ("How does the Resume Analyzer extract skills?", "It uses boundary-aware regex alias matching against our curated 11-category skill taxonomy plus Scikit-learn TF-IDF cosine similarity (threshold >= 0.22) for contextual matching."),
        ("Does your Resume Analyzer use a trained deep learning model?", "No. It uses deterministic rule-based section parsing, regex alias normalization, and TF-IDF cosine similarity so that every extraction is fast, local, and explainable."),
        ("How many skills can a student assess in one session?", "Up to 5 skills per session. If more are selected, the top 5 are scheduled and the rest are explicitly recorded in deferred_skills."),
        ("How many questions are asked per skill?", "5 initial topic-diverse questions per skill, plus up to 3 adaptive follow-up questions if evidence is inconclusive (maximum 8 per skill, 40 per session)."),
        ("What types of questions are in your question bank?", "Multiple-choice (mcq), scenario-based (scenario), code-output (code_output), conceptual (conceptual), and practical problem-solving (practical) questions."),
        ("Why don't you reveal the correct answer immediately after each question?", "Revealing answers mid-session could bias remaining responses or let users game follow-up questions; explanations are shown after completion."),
        ("What happens if a student refreshes the browser during an assessment?", "Assessment sessions and answers are persisted in the database. On reload, GET /api/assessment/active restores the in-progress session seamlessly."),
        ("How is proficiency different from confidence?", "Proficiency measures what level the student demonstrated (Beginner, Intermediate, Advanced), while Confidence measures how sufficient and reliable the evidence is (Low, Medium, High confidence)."),
        ("Can a student get 'Advanced' proficiency by answering only easy questions correctly?", "No. Our ceiling guard caps Beginner-only correct performance at <= 52% (Beginner), and Advanced requires >= 2 Advanced questions answered correctly across >= 3 topics with score >= 78%."),
        ("What does the system output if there is not enough evidence?", "It marks the skill as provisional with Low confidence and displays: 'Insufficient evidence – additional assessment recommended.'"),
        ("How many career roles are in your database?", "10 curated roles: ML Engineer, AI Engineer, NLP Engineer, Data Scientist, Data Analyst, BI Analyst, Junior Data Engineer, Python Developer, Full-Stack Developer, and Software Developer."),
        ("How is the career compatibility score calculated?", "It is a weighted sum of skill match credits (required and preferred skills weighted by importance, where verified levels count more than unverified resume skills) plus up to a 5% TF-IDF resume-to-role text alignment bonus."),
        ("How does Skill Gap Analysis categorize skills?", "Into four categories: Matched, Partially Matched, Unverified (resume-only), and Missing, each with a High, Medium, or None learning priority."),
        ("What does the Learning Roadmap include?", "For each gap skill: current vs. target level, priority, ordered topics, practice tasks, a portfolio mini-project, estimated hours, verifiable resource links, and persistent status tracking."),
        ("How is the PDF report generated?", "Using ReportLab on the backend (/api/reports/assessment/{id} and /api/reports/career), populated strictly from saved database records."),
        ("What frontend stack did you use?", "React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, React Router, React Hook Form, and Zod."),
        ("What backend stack did you use?", "Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0 ORM, Alembic migrations, JWT (python-jose), and bcrypt."),
        ("How is the application launched locally on Windows?", "Using a single command: .\\run.bat (and stopped via .\\stop.bat), which checks dependencies, runs migrations, seeds data, starts both servers, and opens the browser."),
        ("How did you test the project?", "Using Pytest (5/5 tests passing including Scenarios A–F and user isolation), TypeScript/Vite build (0 errors), and Vitest + React Testing Library (1/1 passing)."),
    ]
    add_qa_section(doc, "A & B. 25 Important External Examiner Questions & Answers", general_25)

    # C: 10 Adaptive Assessment Algorithm Questions
    adaptive_10 = [
        ("How does your adaptive engine initialize a session?", "initialize_adaptive_state() creates an independent dictionary per selected skill tracking current_difficulty='Beginner', consecutive_correct=0, consecutive_incorrect=0, topics_covered=[], and history=[]."),
        ("Why did you add 2-answer hysteresis instead of changing difficulty on every question?", "Single-answer switching is noisy—one lucky guess or slip would oscillate difficulty. Requiring 2 consecutive correct or incorrect answers stabilizes difficulty transitions."),
        ("How does select_next_question() choose the next question?", "It prioritizes skills that have not finished their 5 initial questions, filters out already-asked question IDs, and sorts candidates by (difficulty match, uncovered topic novelty, difficulty distance)."),
        ("How do you ensure multi-skill assessments don't mix up skills?", "Each skill has its own independent sub-state inside adaptive_state['skills'][skill_name], and results are aggregated per skill in SkillAssessmentResult."),
        ("When does the engine stop asking follow-up questions early?", "After 5 initial questions, if the student answered >= 2 Advanced questions correctly with >= 80% accuracy, or got <= 1 correct at Beginner, evidence is decisive and follow-ups stop."),
        ("When does the engine trigger adaptive follow-ups?", "If performance is mixed (e.g., 2/5 or 3/5) or lacks multiple Advanced confirmations, up to 3 follow-up questions are asked (max 8 per skill)."),
        ("How are duplicate questions prevented?", "asked_question_ids is stored in adaptive_state and excluded via SQLAlchemy ~Question.id.in_(asked_ids), plus submit_answer() rejects duplicate (session_id, question_id) pairs."),
        ("What are the difficulty weights in proficiency calculation?", "Beginner = 1.0, Intermediate = 1.5, Advanced = 2.0."),
        ("What are the exact thresholds for Beginner, Intermediate, and Advanced?", "Configurable in config.py: < 55.0 is Beginner, 55.0–77.9 is Intermediate (with >= 1 Int/Adv correct), and >= 78.0 is Advanced (only if >= 2 Adv correct and >= 3 topics covered)."),
        ("How is the Confidence Score (0–100) calculated?", "Sample size factor (min(n/6, 1) * 35) + Topic breadth (min(topics/4, 1) * 25) + Difficulty spread (min(diffs/3, 1) * 20) + Consistency (20 * (1 - 0.5 * 4p(1-p)))."),
    ]
    add_qa_section(doc, "C. 10 Technical Questions on the Adaptive Assessment Algorithm", adaptive_10)

    # D: 10 AIML & Architecture Questions
    aiml_10 = [
        ("Is your adaptive engine a machine learning model or rule-based?", "It is a transparent, rule-based Computerized Adaptive Testing (CAT)-inspired algorithm. We intentionally chose explainable rules over black-box models because we do not have thousands of student response logs for IRT training."),
        ("Where is Scikit-learn used in the project?", "TfidfVectorizer and cosine_similarity are used in two places: (1) contextual skill extraction in skill_extractor/extractor.py and (2) resume-to-career description alignment in career_recommender/recommender.py."),
        ("Why use TF-IDF instead of a large language model API?", "TF-IDF runs locally in milliseconds with zero paid API keys, no rate limits, deterministic behavior, and full explainability for academic defense."),
        ("How does skill normalization work?", "Aliases like 'sklearn', 'ml', and 'scikit-learn' map to the canonical skill 'Machine Learning' via data/skill_taxonomy.json."),
        ("How does the frontend communicate with the backend?", "Through a typed fetch client in frontend/src/services/api.ts with Vite dev proxy (/api -> http://127.0.0.1:8000) and Bearer JWT headers."),
        ("How is the Dashboard Career Readiness score computed?", "65% of the top recommended career's compatibility score + 35% of the student's verified-to-total skill ratio."),
        ("How are new users handled on the Dashboard?", "When a user has no resume, no skills, and no completed assessments (is_new_user=True), the UI renders a 3-step onboarding guide instead of empty/fake charts."),
        ("How does setting a Target Career in Career Explorer affect other modules?", "It updates UserProfile.target_career_id in the database, which Skill Gap Analysis and Learning Roadmap read to compute gaps and generate tasks."),
        ("Why use FastAPI instead of Flask?", "FastAPI provides native Pydantic v2 validation, automatic OpenAPI/Swagger docs (/docs), dependency injection, and high performance."),
        ("How do you ensure report data is never fabricated?", "report_service.py queries only persisted SQLAlchemy models for the authenticated user and prints 'Not specified' or empty-state notes when data is absent."),
    ]
    add_qa_section(doc, "D. 10 Questions on AIML Techniques & Architecture", aiml_10)

    # E: 5 Database & Security Questions
    db_sec_5 = [
        ("How many tables are in your database and how are migrations handled?", "21 normalized tables in SQLAlchemy ORM (users, user_profiles, resumes, extracted_skills, user_skills, education, projects, experience, certifications, questions, question_options, assessment_sessions, assessment_answers, skill_assessment_results, career_roles, career_requirements, career_recommendations, skill_gaps, learning_roadmaps, roadmap_tasks, user_activity), managed with Alembic."),
        ("How is user data isolation enforced?", "Every protected endpoint uses Depends(get_current_user) to extract user_id from the JWT and filters every query by user_id == current_user.id."),
        ("How are passwords stored?", "Hashed with per-user random salts using bcrypt (never stored in plain text)."),
        ("What file upload security checks are implemented?", "Extension allowlist (.pdf, .docx), empty-file rejection, 10 MB size cap, and UUID-prefixed safe filenames inside user-specific upload folders."),
        ("Why is SQLite fine locally but PostgreSQL required for production?", "Cloud PaaS hosts like Render use ephemeral filesystems that wipe local SQLite files on restarts; PostgreSQL provides durable, concurrent cloud persistence."),
    ]
    add_qa_section(doc, "E. 5 Questions on Database Design & Security", db_sec_5)

    # F: 5 Limitations & Future Scope Questions
    lim_5 = [
        ("What is the current limitation of your question bank?", "It contains a curated academic seed set (79 questions across 14 skills); scaling to enterprise use would require a larger peer-reviewed item bank."),
        ("Can your system evaluate live coding submissions?", "Currently it evaluates MCQ, scenario, code-output, conceptual, and practical questions; sandboxed code execution is planned as future scope."),
        ("Is your confidence score a calibrated statistical probability?", "No, it is a transparent heuristic evidence-sufficiency score (0–100) based on sample size, topic breadth, difficulty spread, and consistency."),
        ("How could NLP resume parsing be improved in the future?", "By integrating transformer-based NER and sentence embeddings to capture implicit project achievements and seniority."),
        ("How would you scale the adaptive engine with real student data?", "With historical response logs from hundreds of students, we could calibrate item difficulty parameters using Item Response Theory (IRT)."),
    ]
    add_qa_section(doc, "F. 5 Questions on Limitations & Future Scope", lim_5)

    # G: 5-Minute Project Explanation
    doc.add_heading("G. 5-Minute Project Explanation Script", level=1)
    doc.add_paragraph(
        "Good morning everyone. Our project, Career Nexus AI, addresses a common gap in student placements: "
        "resumes list technical skills, but keyword matching cannot verify whether a student actually understands them. "
        "We built a full-stack platform using React, TypeScript, Tailwind CSS, FastAPI, SQLAlchemy, and Python AI/ML modules.\n\n"
        "When a student registers and uploads a PDF or DOCX resume, our Resume Analyzer extracts sections and normalizes skills "
        "using regex aliases and Scikit-learn TF-IDF cosine similarity—but marks every extracted skill as Unverified. "
        "Next, the student takes a short, topic-diverse adaptive assessment (5 initial questions plus up to 3 follow-ups per skill). "
        "Using 2-answer hysteresis, difficulty adapts between Beginner, Intermediate, and Advanced. "
        "Our Proficiency Engine applies ceiling guards so easy questions never grant an Advanced rating, and computes Confidence separately.\n\n"
        "Finally, our Two-Stage Career Recommender updates compatibility scores with verified evidence, Skill Gap Analysis highlights "
        "Matched, Partial, Unverified, and Missing skills, and the Learning Roadmap generates trackable modules and downloadable PDF reports."
    )

    # H: 10-Minute Project Explanation
    doc.add_heading("H. 10-Minute Project Explanation Script", level=1)
    doc.add_paragraph(
        "1. Problem & Motivation (1.5 min): Explain keyword stuffing on resumes and why static quizzes fail to measure depth.\n"
        "2. Architecture & Stack (1.5 min): Walk through React/Vite frontend, FastAPI REST API, 8 modular backend services, 21-table SQLAlchemy/Alembic schema.\n"
        "3. Resume NLP Pipeline (1.5 min): PyMuPDF/python-docx extraction, section segmentation, 11-category taxonomy, TF-IDF similarity, and Unverified status.\n"
        "4. Adaptive Assessment & Proficiency (3 min): Explain 5 initial + 3 follow-up design, 2-answer hysteresis, topic diversity, ceiling guards (Scenario A vs B vs C), and separate Confidence formula.\n"
        "5. Career Matching, Skill Gaps & Roadmap (1.5 min): Explain Stage 1 vs Stage 2 scoring, 4-category gap matrix, and persistent learning tasks + ReportLab PDF.\n"
        "6. Testing & Conclusion (1 min): Summarize Pytest (5/5), Vite build, Vitest, and single-command .\\run.bat execution."
    )

    # I: Complete Live Demo Script
    doc.add_heading("I. Complete Live Demo Script", level=1)
    doc.add_paragraph(
        "1. Run .\\run.bat from c:\\Users\\Asus\\Downloads\\C-N-AI to launch both backend and frontend and open http://localhost:5173.\n"
        "2. Show the Landing Page and toggle Light/Dark mode.\n"
        "3. Register a new student account -> show the New-User Onboarding cards on Overview (no fake stats).\n"
        "4. Navigate to Resume Analyzer -> upload a sample PDF resume -> show extracted Education, Projects, and Unverified skills.\n"
        "5. Open My Skills -> filter by status and star Python & SQL as priority skills.\n"
        "6. Open Skill Assessment -> start a session -> answer 2 Beginner questions right to show difficulty stepping up, refresh the browser to prove session resumption, and complete the session.\n"
        "7. Inspect the Results screen (Proficiency vs Confidence + explanations).\n"
        "8. Open Career Explorer -> show Stage 2 verified scores -> set Machine Learning Engineer as Target Career.\n"
        "9. Open Skill Gap Analysis -> click Generate Learning Roadmap -> mark a module In Progress.\n"
        "10. Open Reports -> download and open the generated PDF report."
    )

    # J: Main Innovation Explanation
    doc.add_heading("J. Explanation of the Project's Main Innovation", level=1)
    doc.add_paragraph(
        "The core innovation of Career Nexus AI is decoupling 'claimed skills' from 'demonstrated skills' inside a single "
        "explainable career intelligence loop. Instead of trusting resume keywords or awarding Advanced ratings from easy quizzes, "
        "the platform enforces topic-diverse adaptive verification, protects proficiency classifications with explicit evidence rules, "
        "reports confidence separately from score, and dynamically upgrades career recommendations from Stage 1 (preliminary) to Stage 2 (verified)."
    )

    out_viva = ROOT / "Career_Nexus_AI_Viva_Questions.docx"
    doc.save(str(out_viva))
    print(f"Saved {out_viva}")


if __name__ == "__main__":
    build_viva_doc()
