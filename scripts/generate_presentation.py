import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from docx import Document
from docx.shared import Inches as DocInches, Pt as DocPt, RGBColor as DocRGB

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

# Load real counts from data files so every number is 100% accurate
questions_data = json.loads((DATA_DIR / "question_bank" / "questions.json").read_text(encoding="utf-8"))
careers_data = json.loads((DATA_DIR / "career_database" / "careers.json").read_text(encoding="utf-8"))
taxonomy_data = json.loads((DATA_DIR / "skill_taxonomy.json").read_text(encoding="utf-8"))

TOTAL_QUESTIONS = len(questions_data)
TOTAL_CAREERS = len(careers_data)
TOTAL_TAXONOMY_SKILLS = len(taxonomy_data.get("skills", []))
TOTAL_CATEGORIES = len(taxonomy_data.get("categories", []))

# Color Palette (Midnight Navy + Deep Blue + Electric Blue + Violet + Crisp White/Grey)
NAVY_BG = RGBColor(7, 11, 25)         # #070B19
CARD_BG = RGBColor(15, 23, 46)        # #0F172E
CARD_ALT = RGBColor(22, 33, 62)       # #16213E
BORDER_CLR = RGBColor(40, 56, 94)     # #28385E
BLUE = RGBColor(37, 99, 235)          # #2563EB
BLUE_LT = RGBColor(96, 165, 250)      # #60A5FA
VIOLET = RGBColor(124, 58, 237)       # #7C3AED
VIOLET_LT = RGBColor(167, 139, 250)   # #A78BFA
GREEN = RGBColor(16, 185, 129)        # #10B981
AMBER = RGBColor(245, 158, 11)        # #F59E0B
ROSE = RGBColor(239, 68, 68)          # #EF4444
WHITE = RGBColor(255, 255, 255)
GREY_LT = RGBColor(203, 213, 225)     # #CBD5E1
GREY_MUTED = RGBColor(148, 163, 184)  # #94A3B8

FONT_MAIN = "Segoe UI"


def set_bg(slide, color=NAVY_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=CARD_BG, border_color=BORDER_CLR, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    if radius and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.06
    return shp


def add_text(
    slide,
    left,
    top,
    width,
    height,
    text,
    size=14,
    bold=False,
    color=WHITE,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items, size=13, color=GREY_LT, space_after=6):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = f"•  {item}"
        run.font.name = FONT_MAIN
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return tb


def add_header(slide, category, title, slide_num, total=20):
    set_bg(slide)
    # Top accent bar
    add_rect(slide, 0, 0, 13.333, 0.08, fill_color=BLUE, border_color=None, radius=False)
    # Category pill
    pill = add_rect(slide, 0.6, 0.28, 2.8, 0.34, fill_color=CARD_ALT, border_color=BLUE)
    add_text(slide, 0.65, 0.30, 2.7, 0.30, category.upper(), size=10, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # Slide Title
    add_text(slide, 0.6, 0.68, 11.5, 0.55, title, size=26, bold=True, color=WHITE)
    # Divider
    add_rect(slide, 0.6, 1.28, 12.133, 0.02, fill_color=BORDER_CLR, border_color=None, radius=False)
    # Footer
    add_text(slide, 0.6, 7.05, 8.0, 0.3, "CAREER NEXUS AI  |  Final-Year B.Tech (AI & ML) Project", size=10, color=GREY_MUTED)
    add_text(slide, 11.5, 7.05, 1.233, 0.3, f"{slide_num:02d} / {total:02d}", size=10, bold=True, color=BLUE_LT, align=PP_ALIGN.RIGHT)


def add_notes(slide, text):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text


def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    speaker_notes_log = []

    def record(slide_num, title, notes):
        speaker_notes_log.append((slide_num, title, notes))

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_rect(s1, 0, 0, 13.333, 0.12, fill_color=BLUE, border_color=None, radius=False)
    add_rect(s1, 0.7, 0.9, 3.6, 0.38, fill_color=CARD_ALT, border_color=VIOLET)
    add_text(s1, 0.75, 0.92, 3.5, 0.34, "FINAL-YEAR B.TECH PROJECT  •  AI & ML", size=11, bold=True, color=VIOLET_LT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_text(s1, 0.7, 1.5, 7.5, 0.9, "CAREER NEXUS AI", size=46, bold=True, color=WHITE)
    add_text(
        s1, 0.7, 2.35, 7.6, 1.1,
        "An AI-Powered Resume Analysis, Adaptive Skill Assessment and Personalized Career Recommendation System",
        size=19, bold=False, color=BLUE_LT,
    )
    add_text(
        s1, 0.7, 3.45, 7.4, 0.6,
        "“Moving beyond resume keyword matching to evidence-based skill verification and explainable career recommendations.”",
        size=13, bold=False, color=GREY_LT,
    )

    # Placeholders Card on Left Bottom
    add_rect(s1, 0.7, 4.35, 7.4, 2.5, fill_color=CARD_BG, border_color=BORDER_CLR)
    add_text(s1, 0.9, 4.48, 7.0, 0.35, "PROJECT TEAM & ACADEMIC DETAILS", size=11, bold=True, color=BLUE_LT)
    add_bullets(
        s1, 0.9, 4.88, 7.0, 1.9,
        [
            "Team Members: [Student Name 1] ([Roll No 1]), [Student Name 2] ([Roll No 2])",
            "Department: B.Tech — Artificial Intelligence & Machine Learning (4-2)",
            "Institution: [College / University Name]",
            "Project Guide: [Guide Name & Designation]   |   Academic Year: 2025–2026",
        ],
        size=12, color=GREY_LT, space_after=6,
    )

    # Futuristic Visual Diagram on Right
    add_rect(s1, 8.45, 1.1, 4.2, 5.75, fill_color=CARD_BG, border_color=BLUE)
    add_text(s1, 8.65, 1.3, 3.8, 0.4, "CORE INTELLIGENCE PIPELINE", size=12, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER)
    steps_s1 = [
        ("1. Resume NLP Extraction", BLUE),
        ("2. Adaptive Skill Assessment", VIOLET),
        ("3. Proficiency & Confidence", GREEN),
        ("4. Explainable Career Match", BLUE),
        ("5. Skill Gap & Roadmap", AMBER),
    ]
    for i, (lbl, clr) in enumerate(steps_s1):
        y = 1.9 + i * 0.92
        add_rect(s1, 8.85, y, 3.4, 0.65, fill_color=CARD_ALT, border_color=clr)
        add_text(s1, 8.95, y + 0.12, 3.2, 0.4, lbl, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    n1 = (
        "Good morning respected panel members and faculty. Today we are presenting Career Nexus AI, "
        "our final-year B.Tech Artificial Intelligence and Machine Learning project. "
        "The core idea behind Career Nexus AI is simple but important: traditional career platforms rely "
        "heavily on keywords written in a resume, without checking whether a student can actually apply those skills. "
        "Our platform bridges that gap by combining NLP-based resume analysis, an adaptive skill assessment engine, "
        "evidence-based proficiency estimation, and explainable career recommendations with personalized learning roadmaps."
    )
    add_notes(s1, n1)
    record(1, "Title Slide", n1)

    # =========================================================================
    # SLIDE 2: ABSTRACT
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Overview", "Project Abstract", 2)

    cards_s2 = [
        ("Problem Addressed", ROSE,
         "Students often list technical skills on resumes without knowing or proving their real proficiency. Keyword-based analyzers cannot verify applied understanding or provide structured upskilling."),
        ("Proposed Solution", BLUE,
         "Career Nexus AI parses PDF/DOCX resumes, marks extracted skills as unverified, and evaluates demonstrated ability via a topic-aware adaptive assessment before recommending careers."),
        ("Core Technical Modules", VIOLET,
         "NLP Resume Analyzer (PyMuPDF, python-docx, TF-IDF), Adaptive Assessment Engine, Proficiency & Confidence Calculator, 2-Stage Career Recommender, Skill Gap Analyzer, and Roadmap Generator."),
        ("Expected Outcome", GREEN,
         "Students receive transparent proficiency and confidence scores, explainable career compatibility, prioritized skill gaps, trackable learning roadmaps, and downloadable PDF reports."),
    ]
    for idx, (ctitle, cclr, cbody) in enumerate(cards_s2):
        col = idx % 2
        row = idx // 2
        x = 0.6 + col * 6.2
        y = 1.55 + row * 2.6
        add_rect(s2, x, y, 5.9, 2.35, fill_color=CARD_BG, border_color=cclr)
        add_rect(s2, x, y, 0.12, 2.35, fill_color=cclr, border_color=None, radius=False)
        add_text(s2, x + 0.3, y + 0.2, 5.4, 0.4, ctitle, size=17, bold=True, color=WHITE)
        add_text(s2, x + 0.3, y + 0.72, 5.4, 1.45, cbody, size=13, color=GREY_LT)

    n2 = (
        "In this abstract, we summarize the four pillars of Career Nexus AI. "
        "First, the problem: students claim skills on resumes, but keyword matching cannot verify actual competence. "
        "Second, our solution separates resume-claimed skills from verified skills until the student completes an adaptive quiz. "
        "Third, the system integrates FastAPI, React, SQLAlchemy, NLP preprocessing with TF-IDF, and rule-based adaptive algorithms. "
        "Finally, the outcome is an end-to-end platform that gives students explainable career guidance and a concrete roadmap."
    )
    add_notes(s2, n2)
    record(2, "Abstract", n2)

    # =========================================================================
    # SLIDE 3: INTRODUCTION
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Context", "Introduction & Motivation", 3)

    add_rect(s3, 0.6, 1.55, 7.3, 5.2, fill_color=CARD_BG, border_color=BORDER_CLR)
    add_text(s3, 0.85, 1.75, 6.8, 0.4, "Why Evidence-Based Career Guidance Matters", size=17, bold=True, color=BLUE_LT)
    add_bullets(
        s3, 0.85, 2.3, 6.8, 4.2,
        [
            "Students face confusion choosing between roles like ML Engineer, Data Analyst, or Full-Stack Developer.",
            "Resumes frequently list buzzwords ('Python', 'Machine Learning', 'SQL') without reflecting true depth.",
            "Employers and mentors care about demonstrated problem-solving, not just keyword presence.",
            "Static quizzes either take too long or fail to distinguish beginner recall from advanced application.",
            "Combining NLP resume extraction with adaptive assessment enables personalized, explainable guidance.",
        ],
        size=13.5, color=GREY_LT, space_after=12,
    )

    # Right visual comparison
    add_rect(s3, 8.2, 1.55, 4.5, 2.45, fill_color=CARD_ALT, border_color=ROSE)
    add_text(s3, 8.4, 1.75, 4.1, 0.35, "TRADITIONAL APPROACH", size=12, bold=True, color=ROSE)
    add_text(s3, 8.4, 2.2, 4.1, 1.5, "Resume Keywords  →  Direct Job Match\n\nAssumes listing a skill means mastering it.", size=13, color=GREY_LT)

    add_rect(s3, 8.2, 4.3, 4.5, 2.45, fill_color=CARD_ALT, border_color=GREEN)
    add_text(s3, 8.4, 4.5, 4.1, 0.35, "CAREER NEXUS AI APPROACH", size=12, bold=True, color=GREEN)
    add_text(s3, 8.4, 4.95, 4.1, 1.5, "Resume NLP  →  Adaptive Verification  →  Proficiency & Confidence  →  Explainable Career Match", size=13, color=WHITE)

    n3 = (
        "Let us look at the motivation behind Career Nexus AI. Final-year students often struggle to understand "
        "where they truly stand. A student might write Python and Machine Learning on a resume after a single tutorial, "
        "while another has deep project experience. Traditional keyword-based tools treat both identically. "
        "By inserting an adaptive verification step between resume parsing and career recommendation, "
        "our system grounds every recommendation in actual demonstrated evidence."
    )
    add_notes(s3, n3)
    record(3, "Introduction", n3)

    # =========================================================================
    # SLIDE 4: PROBLEM STATEMENT
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Problem", "Problem Statement & Core Challenges", 4)

    add_rect(s4, 0.6, 1.5, 12.1, 0.85, fill_color=CARD_ALT, border_color=ROSE)
    add_text(
        s4, 0.85, 1.63, 11.6, 0.6,
        "Central Problem: Students list skills on resumes without demonstrating proficiency, and keyword-based analyzers cannot verify real understanding.",
        size=14, bold=True, color=WHITE,
    )

    challenges = [
        ("1. Unverified Resume Skills", "Claimed keywords are treated as proven abilities without any empirical check."),
        ("2. Limited Assessment Depth", "Short static quizzes ask surface-level definitions instead of testing applied reasoning."),
        ("3. Lack of Adaptive Testing", "Fixed question sequences bore advanced students and overwhelm beginners."),
        ("4. Inaccurate Level Estimation", "Raw percentages ignore question difficulty, topic breadth, and consistency."),
        ("5. Generic Recommendations", "Opaque match percentages fail to explain why a role fits or what is missing."),
        ("6. No Structured Roadmap", "Students are rarely given prioritized, actionable learning steps and mini-projects."),
    ]
    for i, (ct, cd) in enumerate(challenges):
        col = i % 3
        row = i // 3
        x = 0.6 + col * 4.1
        y = 2.6 + row * 2.15
        add_rect(s4, x, y, 3.9, 1.9, fill_color=CARD_BG, border_color=BORDER_CLR)
        add_text(s4, x + 0.2, y + 0.2, 3.5, 0.4, ct, size=14, bold=True, color=AMBER)
        add_text(s4, x + 0.2, y + 0.7, 3.5, 1.0, cd, size=12.5, color=GREY_LT)

    n4 = (
        "This slide breaks down the six specific challenges our project addresses. "
        "First, unverified resume claims. Second, shallow assessments that only test definitions. "
        "Third, lack of adaptivity in static tests. Fourth, inaccurate proficiency estimation—for example, "
        "getting easy questions right should not make someone an Advanced programmer. "
        "Fifth, black-box career recommendations without explanations, and sixth, the absence of a structured learning roadmap."
    )
    add_notes(s4, n4)
    record(4, "Problem Statement", n4)

    # =========================================================================
    # SLIDE 5: EXISTING SYSTEM
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Literature & Context", "Existing Systems & Their Limitations", 5)

    # Existing workflow diagram
    add_text(s5, 0.6, 1.5, 12.0, 0.35, "TYPICAL EXISTING SYSTEM WORKFLOW", size=12, bold=True, color=GREY_MUTED)
    ex_steps = ["Resume Upload", "Keyword Scan", "Static Match Score", "Generic Role List"]
    for i, st in enumerate(ex_steps):
        x = 0.6 + i * 3.1
        add_rect(s5, x, 1.95, 2.5, 0.75, fill_color=CARD_ALT, border_color=ROSE)
        add_text(s5, x + 0.1, 2.12, 2.3, 0.4, st, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        if i < 3:
            add_text(s5, x + 2.55, 2.12, 0.5, 0.4, "→", size=18, bold=True, color=ROSE, align=PP_ALIGN.CENTER)

    # Limitations grid
    add_text(s5, 0.6, 3.05, 12.0, 0.35, "KEY LIMITATIONS OBSERVED IN TRADITIONAL APPROACHES", size=12, bold=True, color=ROSE)
    lims = [
        ("Keyword-Only Matching", "Relies on string overlap between resume text and job descriptions."),
        ("No Skill Verification", "Does not test whether the student can solve real problems in that skill."),
        ("Fixed Questionnaires", "When tests exist, every user gets the same fixed sequence regardless of level."),
        ("Weak Explainability", "Outputs a percentage without detailing matched, partial, or missing competencies."),
        ("Limited Personalization", "Does not adapt recommendations as the student completes new assessments."),
        ("Disconnected Guidance", "Skill gap analysis and learning roadmaps are often missing or external."),
    ]
    for i, (lt, ld) in enumerate(lims):
        col = i % 2
        row = i // 2
        x = 0.6 + col * 6.2
        y = 3.5 + row * 1.12
        add_rect(s5, x, y, 5.9, 0.95, fill_color=CARD_BG, border_color=BORDER_CLR)
        add_text(s5, x + 0.2, y + 0.1, 5.5, 0.3, lt, size=13, bold=True, color=WHITE)
        add_text(s5, x + 0.2, y + 0.43, 5.5, 0.42, ld, size=11.5, color=GREY_LT)

    n5 = (
        "Traditional resume analyzers and static career portals generally follow a linear keyword-matching pipeline: "
        "upload a resume, scan for keywords, and output a static match score. "
        "Their main limitations are the lack of skill verification, fixed non-adaptive quizzes when testing exists at all, "
        "weak explainability, and disconnected or missing learning roadmaps."
    )
    add_notes(s5, n5)
    record(5, "Existing System", n5)

    # =========================================================================
    # SLIDE 6: PROPOSED SYSTEM
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Solution", "Proposed System: Career Nexus AI", 6)

    add_rect(s6, 0.6, 1.5, 12.1, 0.85, fill_color=CARD_ALT, border_color=GREEN)
    add_text(
        s6, 0.85, 1.63, 11.6, 0.6,
        "Core Innovation: Evidence-based skill verification through adaptive assessment BEFORE finalizing career recommendations.",
        size=14, bold=True, color=GREEN,
    )

    # 8-step horizontal pipeline (2 rows of 4)
    p_steps = [
        ("1. Resume Upload", "PDF / DOCX validation", BLUE),
        ("2. NLP Processing", "Text & section parsing", BLUE),
        ("3. Skill Extraction", "Normalized + unverified", VIOLET),
        ("4. Adaptive Assessment", "Topic & difficulty aware", VIOLET),
        ("5. Proficiency Engine", "Score + confidence", GREEN),
        ("6. Career Recommender", "Stage 1 → Stage 2", GREEN),
        ("7. Skill Gap Analysis", "Matched/Partial/Missing", AMBER),
        ("8. Learning Roadmap", "Tasks, projects & PDF", AMBER),
    ]
    for i, (pt, pd, pc) in enumerate(p_steps):
        col = i % 4
        row = i // 4
        x = 0.6 + col * 3.1
        y = 2.65 + row * 1.65
        add_rect(s6, x, y, 2.75, 1.25, fill_color=CARD_BG, border_color=pc)
        add_text(s6, x + 0.15, y + 0.2, 2.45, 0.35, pt, size=13, bold=True, color=WHITE)
        add_text(s6, x + 0.15, y + 0.65, 2.45, 0.45, pd, size=11.5, color=GREY_LT)
        if col < 3:
            add_text(s6, x + 2.78, y + 0.4, 0.3, 0.4, "→", size=16, bold=True, color=pc, align=PP_ALIGN.CENTER)

    add_rect(s6, 0.6, 5.95, 12.1, 0.85, fill_color=CARD_BG, border_color=BORDER_CLR)
    add_text(
        s6, 0.85, 6.1, 11.6, 0.55,
        "All 8 stages are persisted in a 21-table relational database with strict per-user data isolation and real-time analytics.",
        size=13, color=GREY_LT, align=PP_ALIGN.CENTER,
    )

    n6 = (
        "Here is our proposed Career Nexus AI system. It connects eight modules into one continuous pipeline: "
        "first, PDF or DOCX upload; second, NLP text preprocessing and section extraction; third, skill extraction where "
        "skills are explicitly marked as unverified; fourth, our adaptive assessment engine; fifth, separate proficiency "
        "and confidence estimation; sixth, two-stage career recommendations; seventh, skill gap analysis; and eighth, "
        "a personalized learning roadmap with downloadable PDF reports."
    )
    add_notes(s6, n6)
    record(6, "Proposed System", n6)

    # =========================================================================
    # SLIDE 7: PROJECT OBJECTIVES
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Goals", "Project Objectives", 7)

    objs = [
        ("01", "Analyze Resumes", "Parse PDF and DOCX resumes to extract education, projects, experience, and certifications."),
        ("02", "Extract & Normalize Skills", "Map resume mentions to a curated 11-category skill taxonomy without auto-verifying."),
        ("03", "Assess Actual Knowledge", "Evaluate real understanding via scenario, code-output, conceptual, and practical questions."),
        ("04", "Adapt Question Difficulty", "Dynamically adjust difficulty (Beginner ↔ Intermediate ↔ Advanced) using answer streaks."),
        ("05", "Estimate Proficiency & Confidence", "Compute difficulty-weighted proficiency separately from evidence confidence."),
        ("06", "Recommend Career Paths", "Provide Stage 1 preliminary and Stage 2 verified matches across 10 curated roles."),
        ("07", "Identify Skill Gaps", "Classify role requirements into Matched, Partially Matched, Missing, and Unverified."),
        ("08", "Generate Learning Roadmaps", "Produce prioritized modules with topics, practice tasks, mini-projects, and resources."),
    ]
    for i, (num, ot, od) in enumerate(objs):
        col = i % 4
        row = i // 4
        x = 0.6 + col * 3.1
        y = 1.6 + row * 2.6
        add_rect(s7, x, y, 2.9, 2.35, fill_color=CARD_BG, border_color=BLUE if row == 0 else VIOLET)
        add_text(s7, x + 0.2, y + 0.18, 0.7, 0.35, num, size=14, bold=True, color=BLUE_LT if row == 0 else VIOLET_LT)
        add_text(s7, x + 0.2, y + 0.58, 2.5, 0.5, ot, size=14, bold=True, color=WHITE)
        add_text(s7, x + 0.2, y + 1.15, 2.5, 1.05, od, size=11.5, color=GREY_LT)

    n7 = (
        "Our project is guided by eight concrete objectives. We aim to parse resumes accurately, normalize extracted skills, "
        "verify actual knowledge through adaptive questioning, estimate proficiency alongside evidence confidence, "
        "deliver explainable career recommendations, pinpoint skill gaps, and generate actionable learning roadmaps."
    )
    add_notes(s7, n7)
    record(7, "Project Objectives", n7)

    # =========================================================================
    # SLIDE 8: SYSTEM ARCHITECTURE
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Architecture", "System Architecture (Actual Implementation)", 8)

    # Layered architecture
    add_rect(s8, 3.6, 1.45, 6.1, 0.55, fill_color=CARD_ALT, border_color=BLUE)
    add_text(s8, 3.7, 1.53, 5.9, 0.38, "STUDENT BROWSER  (User Interface)", size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s8, 6.4, 2.0, 0.5, 0.3, "↓", size=14, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER)

    add_rect(s8, 1.2, 2.3, 10.9, 0.65, fill_color=CARD_BG, border_color=BLUE)
    add_text(s8, 1.4, 2.43, 10.5, 0.4, "REACT 18 + TYPESCRIPT + VITE + TAILWIND CSS + RECHARTS  (REST JSON + JWT)", size=12, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER)
    add_text(s8, 6.4, 2.95, 0.5, 0.3, "↓", size=14, bold=True, color=VIOLET_LT, align=PP_ALIGN.CENTER)

    add_rect(s8, 1.2, 3.25, 10.9, 0.65, fill_color=CARD_BG, border_color=VIOLET)
    add_text(s8, 1.4, 3.38, 10.5, 0.4, "FASTAPI REST API  (/api/auth, /api/resume, /api/skills, /api/assessment, /api/careers, /api/roadmap, /api/reports)", size=11.5, bold=True, color=VIOLET_LT, align=PP_ALIGN.CENTER)
    add_text(s8, 6.4, 3.9, 0.5, 0.3, "↓", size=14, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

    # 8 Application Services
    svcs = [
        "JWT Auth &\nOwnership", "Resume Parser\n(PyMuPDF/DOCX)", "NLP Skill\nExtractor", "Adaptive\nAssessment",
        "Proficiency &\nConfidence", "Career\nRecommender", "Skill Gap &\nRoadmap", "PDF Report\n(ReportLab)"
    ]
    for i, sv in enumerate(svcs):
        col = i % 4
        row = i // 4
        x = 1.2 + col * 2.78
        y = 4.2 + row * 0.8
        add_rect(s8, x, y, 2.55, 0.68, fill_color=CARD_ALT, border_color=GREEN)
        add_text(s8, x + 0.05, y + 0.08, 2.45, 0.52, sv, size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    add_text(s8, 6.4, 5.78, 0.5, 0.28, "↓", size=14, bold=True, color=AMBER, align=PP_ALIGN.CENTER)
    add_rect(s8, 1.2, 6.08, 10.9, 0.72, fill_color=CARD_BG, border_color=AMBER)
    add_text(s8, 1.4, 6.22, 10.5, 0.45, "SQLALCHEMY 2.0 ORM + ALEMBIC MIGRATIONS  →  SQLITE (Local) / POSTGRESQL (Production)", size=12, bold=True, color=AMBER, align=PP_ALIGN.CENTER)

    n8 = (
        "This diagram shows our actual implemented system architecture. The student interacts with a React and TypeScript "
        "single-page application built with Vite and Tailwind CSS. All requests go over REST with JWT Bearer tokens to our "
        "FastAPI backend. Inside FastAPI, we have eight modular services: authentication, resume parsing, NLP skill extraction, "
        "adaptive assessment, proficiency estimation, career recommendation, skill gap and roadmap generation, and ReportLab PDF export. "
        "All data is persisted through SQLAlchemy ORM and Alembic migrations on SQLite locally, with PostgreSQL support for production."
    )
    add_notes(s8, n8)
    record(8, "System Architecture", n8)

    # =========================================================================
    # SLIDE 9: TECHNOLOGY STACK
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Tech Stack", "Technology Stack Used in Implementation", 9)

    stacks = [
        ("Frontend", BLUE, [
            "React 18 & TypeScript",
            "Vite 5 & Tailwind CSS",
            "Framer Motion (transitions)",
            "Recharts (4 analytics charts)",
            "React Router, Hook Form & Zod",
        ]),
        ("Backend", VIOLET, [
            "Python 3.11 & FastAPI",
            "Pydantic v2 validation",
            "SQLAlchemy 2.0 ORM",
            "Alembic DB migrations",
            "Uvicorn ASGI server",
        ]),
        ("AI / ML & NLP", GREEN, [
            "PyMuPDF & python-docx",
            "Regex section & alias NLP",
            "Scikit-learn TF-IDF + Cosine",
            "Rule-based Adaptive Engine",
            "Explainable scoring formulas",
        ]),
        ("Database, Security & QA", AMBER, [
            "SQLite (dev) / PostgreSQL (prod)",
            "JWT (python-jose) & bcrypt",
            "ReportLab PDF generation",
            "Pytest + FastAPI TestClient",
            "Vitest + React Testing Library",
        ]),
    ]
    for i, (st_title, st_clr, st_items) in enumerate(stacks):
        x = 0.6 + i * 3.1
        add_rect(s9, x, 1.6, 2.9, 5.1, fill_color=CARD_BG, border_color=st_clr)
        add_rect(s9, x, 1.6, 2.9, 0.55, fill_color=st_clr, border_color=None, radius=False)
        add_text(s9, x + 0.1, 1.7, 2.7, 0.35, st_title, size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_bullets(s9, x + 0.18, 2.35, 2.54, 4.1, st_items, size=12, color=GREY_LT, space_after=10)

    n9 = (
        "Every technology shown on this slide is actively used in our codebase. "
        "On the frontend, we use React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, React Router, "
        "React Hook Form, and Zod. On the backend, Python 3.11, FastAPI, Pydantic, SQLAlchemy, and Alembic. "
        "For AI/ML and resume processing, we use PyMuPDF, python-docx, regex-based normalization, Scikit-learn TF-IDF "
        "cosine similarity, and transparent rule-based adaptive and scoring engines. Security uses JWT and bcrypt, "
        "and testing uses Pytest and Vitest."
    )
    add_notes(s9, n9)
    record(9, "Technology Stack", n9)

    # =========================================================================
    # SLIDE 10: COMPLETE PROJECT WORKFLOW
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "User Journey", "Complete End-to-End Project Workflow", 10)

    wf = [
        ("01", "Register & Login", "JWT session created"),
        ("02", "Upload Resume", "PDF/DOCX validated"),
        ("03", "Parse & Extract", "Text & sections parsed"),
        ("04", "Review Skills", "Marked as Unverified"),
        ("05", "Select Skills", "Up to 5 skills/session"),
        ("06", "Adaptive Quiz", "5–8 Qs per skill"),
        ("07", "Estimate Level", "Proficiency + Confidence"),
        ("08", "Career Match", "Stage 2 verified scores"),
        ("09", "Skill Gaps", "Matched/Partial/Missing"),
        ("10", "Roadmap & PDF", "Track tasks & export"),
    ]
    for i, (wn, wt, wd) in enumerate(wf):
        col = i % 5
        row = i // 5
        x = 0.6 + col * 2.48
        y = 1.7 + row * 2.55
        add_rect(s10, x, y, 2.25, 1.9, fill_color=CARD_BG, border_color=BLUE if row == 0 else VIOLET)
        add_text(s10, x + 0.15, y + 0.18, 0.6, 0.35, wn, size=13, bold=True, color=BLUE_LT if row == 0 else VIOLET_LT)
        add_text(s10, x + 0.15, y + 0.6, 1.95, 0.5, wt, size=13, bold=True, color=WHITE)
        add_text(s10, x + 0.15, y + 1.15, 1.95, 0.55, wd, size=11, color=GREY_LT)
        if col < 4:
            add_text(s10, x + 2.26, y + 0.72, 0.22, 0.35, "→", size=14, bold=True, color=GREY_MUTED, align=PP_ALIGN.CENTER)

    n10 = (
        "This slide traces the complete ten-step user journey. A student registers, uploads a resume, "
        "and reviews extracted skills—which remain unverified. Next, they select up to five skills for an adaptive "
        "assessment. Upon completion, the system calculates proficiency and confidence, updates career recommendations "
        "to Stage 2, computes skill gaps for their target role, generates a personalized learning roadmap, "
        "and lets them export a PDF report."
    )
    add_notes(s10, n10)
    record(10, "Complete Workflow", n10)

    # =========================================================================
    # SLIDE 11: SMART RESUME ANALYZER
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "NLP Module", "Smart Resume Analyzer & Skill Extraction", 11)

    pipe = ["PDF / DOCX\nUpload", "PyMuPDF /\npython-docx", "Regex Section\nSegmentation", "Taxonomy Alias\n+ TF-IDF", "Unverified\nSkill Profile"]
    for i, ptxt in enumerate(pipe):
        x = 0.6 + i * 2.48
        add_rect(s11, x, 1.55, 2.15, 0.95, fill_color=CARD_ALT, border_color=BLUE)
        add_text(s11, x + 0.08, 1.65, 1.99, 0.75, ptxt, size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < 4:
            add_text(s11, x + 2.17, 1.82, 0.3, 0.4, "→", size=16, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER)

    add_rect(s11, 0.6, 2.8, 5.9, 3.9, fill_color=CARD_BG, border_color=BORDER_CLR)
    add_text(s11, 0.85, 3.0, 5.4, 0.35, "Actual NLP & Parsing Techniques", size=15, bold=True, color=BLUE_LT)
    add_bullets(
        s11, 0.85, 3.45, 5.4, 3.1,
        [
            "File validation: PDF/DOCX only, max 10 MB, non-empty check.",
            "Section detection: Summary, Skills, Education, Projects, Experience, Certifications.",
            f"Curated taxonomy: {TOTAL_TAXONOMY_SKILLS} canonical skills across {TOTAL_CATEGORIES} categories.",
            "Boundary-aware regex alias matching + Scikit-learn TF-IDF cosine similarity (threshold ≥ 0.22).",
            "Stores exact evidence snippet from the resume line.",
        ],
        size=12.5, color=GREY_LT, space_after=8,
    )

    add_rect(s11, 6.8, 2.8, 5.9, 3.9, fill_color=CARD_BG, border_color=AMBER)
    add_text(s11, 7.05, 3.0, 5.4, 0.35, "Claimed vs. Verified Distinction", size=15, bold=True, color=AMBER)
    add_bullets(
        s11, 7.05, 3.45, 5.4, 3.1,
        [
            "Resume-Listed Skills: Extracted automatically; marked Unverified.",
            "User-Confirmed Skills: Student can confirm, exclude, or add missing skills.",
            "Assessment-Verified Skills: Only upgraded after passing adaptive evaluation.",
            "Prevents keyword-stuffing from inflating career compatibility scores.",
        ],
        size=12.5, color=GREY_LT, space_after=10,
    )

    n11 = (
        "Our Smart Resume Analyzer processes PDF files with PyMuPDF and Word files with python-docx. "
        "It cleans the text, segments it into standard resume sections, and extracts skills using two complementary methods: "
        "boundary-aware alias matching against our curated taxonomy of 11 categories, and Scikit-learn TF-IDF cosine similarity "
        "for contextual inference. Crucially, every extracted skill is labeled Unverified until proven in an assessment."
    )
    add_notes(s11, n11)
    record(11, "Smart Resume Analyzer", n11)

    # =========================================================================
    # SLIDE 12: INTELLIGENT ADAPTIVE SKILL ASSESSMENT
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Core AIML Innovation", "Intelligent Adaptive Skill Assessment Engine", 12)

    # Flowchart on left
    flow = [
        ("START: Select up to 5 Skills", BLUE),
        ("Ask 5 Initial Topic-Diverse Qs / Skill", VIOLET),
        ("Evaluate Answer & Update Streak", BLUE),
        ("2 Consecutive Correct/Wrong? → Adapt Difficulty", GREEN),
        ("Check Evidence: Decisive or Follow-up (Max 8/Skill)", AMBER),
        ("FINALIZE: Compute Proficiency & Confidence", GREEN),
    ]
    for i, (ft, fc) in enumerate(flow):
        y = 1.55 + i * 0.88
        add_rect(s12, 0.6, y, 5.5, 0.62, fill_color=CARD_ALT, border_color=fc)
        add_text(s12, 0.75, y + 0.12, 5.2, 0.38, ft, size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        if i < len(flow) - 1:
            add_text(s12, 3.1, y + 0.62, 0.5, 0.26, "↓", size=12, bold=True, color=fc, align=PP_ALIGN.CENTER)

    # Right explanation cards
    add_rect(s12, 6.45, 1.55, 6.25, 2.55, fill_color=CARD_BG, border_color=BORDER_CLR)
    add_text(s12, 6.7, 1.72, 5.8, 0.35, "Configuration & Question Bank", size=15, bold=True, color=BLUE_LT)
    add_bullets(
        s12, 6.7, 2.15, 5.8, 1.85,
        [
            f"Curated bank of {TOTAL_QUESTIONS} questions across 14 supported skills.",
            "Question types: MCQ, Scenario, Code-Output, Conceptual, Practical.",
            "5 initial questions per skill + up to 3 follow-ups (max 8/skill, 40 total).",
            "Independent adaptive state per skill; zero duplicate questions.",
        ],
        size=12, color=GREY_LT, space_after=6,
    )

    add_rect(s12, 6.45, 4.3, 6.25, 2.45, fill_color=CARD_BG, border_color=VIOLET)
    add_text(s12, 6.7, 4.47, 5.8, 0.35, "Hysteresis & Answer Protection", size=15, bold=True, color=VIOLET_LT)
    add_bullets(
        s12, 6.7, 4.9, 5.8, 1.75,
        [
            "Does NOT jump difficulty after a single answer (requires 2 consecutive).",
            "Prioritizes uncovered topics before revisiting any topic.",
            "Correct answers & explanations are NEVER sent to frontend during active quiz.",
            "Browser refresh resumes seamlessly via GET /api/assessment/active.",
        ],
        size=12, color=GREY_LT, space_after=6,
    )

    n12 = (
        "This is the most important technical module of Career Nexus AI. Instead of a fixed quiz, our rule-based adaptive "
        "engine maintains independent state for each selected skill—up to 5 skills per session. It starts with 5 topic-diverse "
        "questions and can ask up to 3 targeted follow-ups, capped at 8 per skill or 40 total. To avoid noisy jumps, difficulty "
        "only steps up or down after two consecutive correct or incorrect answers. Answers are never exposed until submission."
    )
    add_notes(s12, n12)
    record(12, "Adaptive Skill Assessment", n12)

    # =========================================================================
    # SLIDE 13: TOPIC COVERAGE AND DIFFICULTY ADAPTATION
    # =========================================================================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "Assessment Depth", "Topic Coverage & Difficulty Adaptation (Python Example)", 13)

    # Difficulty definitions
    diffs = [
        ("Beginner (Weight 1.0x)", GREEN, "Tests syntax, built-in types, and fundamental operations."),
        ("Intermediate (Weight 1.5x)", BLUE, "Tests data structures, OOP, exceptions, and practical scenarios."),
        ("Advanced (Weight 2.0x)", VIOLET, "Tests lazy generators, decorators, default binding, and optimization."),
    ]
    for i, (dt, dc, dd) in enumerate(diffs):
        x = 0.6 + i * 4.1
        add_rect(s13, x, 1.55, 3.9, 1.35, fill_color=CARD_BG, border_color=dc)
        add_text(s13, x + 0.18, 1.7, 3.5, 0.35, dt, size=13.5, bold=True, color=dc)
        add_text(s13, x + 0.18, 2.1, 3.5, 0.7, dd, size=11.5, color=GREY_LT)

    # Topic vs Difficulty Matrix Table
    rows, cols = 6, 4
    tbl_shp = s13.shapes.add_table(rows, cols, Inches(0.6), Inches(3.15), Inches(12.1), Inches(3.6))
    tbl = tbl_shp.table
    headers = ["Python Topic", "Beginner", "Intermediate", "Advanced"]
    matrix = [
        ["Fundamentals & Data Types", "List vs Tuple, Mutability", "—", "—"],
        ["Data Structures & Functions", "Implicit None return", "Dict O(1) lookup", "Mutable default args"],
        ["OOP & Decorators", "—", "__init__ lifecycle", "@functools.wraps"],
        ["Exceptions & File Handling", "—", "try/except/else, with open()", "—"],
        ["Practical Programming", "—", "—", "Generator O(1) memory"],
    ]
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BLUE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT_MAIN
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = WHITE
    for r_idx, row_vals in enumerate(matrix, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG if r_idx % 2 == 1 else CARD_ALT
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(11.5)
            p.font.color.rgb = GREY_LT if c_idx > 0 else WHITE
            p.font.bold = (c_idx == 0)

    n13 = (
        "Why does topic coverage matter? If a test asks five questions only on Python syntax, it misses OOP, exception handling, "
        "and memory efficiency. Our matrix for Python spans Fundamentals, Data Types, Data Structures, Functions, OOP, "
        "Exception Handling, File Handling, and Practical Programming across Beginner, Intermediate, and Advanced levels. "
        "The selector prioritizes uncovered topics so we measure both breadth and depth."
    )
    add_notes(s13, n13)
    record(13, "Topic Coverage & Difficulty", n13)

    # =========================================================================
    # SLIDE 14: SKILL PROFICIENCY AND CONFIDENCE ESTIMATION
    # =========================================================================
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "Evidence Engine", "Skill Proficiency vs. Evidence Confidence", 14)

    add_rect(s14, 0.6, 1.5, 5.9, 1.55, fill_color=CARD_BG, border_color=BLUE)
    add_text(s14, 0.85, 1.65, 5.4, 0.35, "Proficiency (What Level You Demonstrated)", size=14, bold=True, color=BLUE_LT)
    add_text(s14, 0.85, 2.05, 5.4, 0.9, "Difficulty-weighted score (1.0x / 1.5x / 2.0x) with ceiling guards:\n• Advanced requires ≥ 2 Advanced correct, ≥ 3 topics, score ≥ 78.\n• Only Beginner correct is capped at ≤ 52 (Beginner).", size=11.5, color=GREY_LT)

    add_rect(s14, 6.8, 1.5, 5.9, 1.55, fill_color=CARD_BG, border_color=VIOLET)
    add_text(s14, 7.05, 1.65, 5.4, 0.35, "Confidence (How Reliable the Evidence Is)", size=14, bold=True, color=VIOLET_LT)
    add_text(s14, 7.05, 2.05, 5.4, 0.9, "Computed separately (Low / Medium / High confidence) from:\n• Sample size (35%) + Topic breadth (25%)\n• Difficulty spread (20%) + Answer consistency (20%).", size=11.5, color=GREY_LT)

    # 3 Student Cases
    cases = [
        ("Student A (Illustrative)", AMBER,
         "Answers all Beginner questions correctly, fails Intermediate.",
         "Proficiency: Beginner (capped ≤ 52%)\nNever falsely promoted to Advanced."),
        ("Student B (Illustrative)", GREEN,
         "Consistent across Beginner, Intermediate, and ≥ 2 Advanced in ≥ 3 topics.",
         "Proficiency: Advanced\nConfidence: High confidence."),
        ("Student C (Illustrative)", ROSE,
         "Only 2 questions answered or mixed/inconsistent pattern.",
         "Status: Provisional (Low confidence)\n“Insufficient evidence – additional assessment recommended.”"),
    ]
    for i, (ct, cc, cd, co) in enumerate(cases):
        x = 0.6 + i * 4.1
        add_rect(s14, x, 3.3, 3.9, 3.4, fill_color=CARD_BG, border_color=cc)
        add_text(s14, x + 0.2, 3.48, 3.5, 0.35, ct, size=14, bold=True, color=cc)
        add_text(s14, x + 0.2, 3.95, 3.5, 1.0, cd, size=12, color=GREY_LT)
        add_rect(s14, x + 0.2, 5.1, 3.5, 1.35, fill_color=CARD_ALT, border_color=BORDER_CLR)
        add_text(s14, x + 0.3, 5.2, 3.3, 1.15, co, size=11.5, bold=True, color=WHITE)

    n14 = (
        "A key academic strength of our system is separating Proficiency from Evidence Confidence. "
        "Proficiency measures what level the student demonstrated, protected by ceiling guards so easy questions "
        "never grant an Advanced label. Confidence measures how sufficient our evidence is based on question count, "
        "topic diversity, difficulty coverage, and consistency. Notice these three cases: Student A stays Beginner, "
        "Student B earns Advanced with High confidence, and Student C receives an insufficient-evidence prompt."
    )
    add_notes(s14, n14)
    record(14, "Proficiency & Confidence", n14)

    # =========================================================================
    # SLIDE 15: CAREER RECOMMENDATION ENGINE
    # =========================================================================
    s15 = prs.slides.add_slide(blank)
    add_header(s15, "Recommendations", "Two-Stage Explainable Career Recommendation Engine", 15)

    add_rect(s15, 0.6, 1.55, 5.9, 2.35, fill_color=CARD_BG, border_color=AMBER)
    add_text(s15, 0.85, 1.72, 5.4, 0.35, "Stage 1: Preliminary (Pre-Assessment)", size=15, bold=True, color=AMBER)
    add_text(s15, 0.85, 2.15, 5.4, 1.55, "Uses confirmed resume skills (0.55 preliminary credit) + TF-IDF semantic alignment bonus (up to +5%) against role descriptions. Clearly warns the student to verify skills.", size=12.5, color=GREY_LT)

    add_rect(s15, 6.8, 1.55, 5.9, 2.35, fill_color=CARD_BG, border_color=GREEN)
    add_text(s15, 7.05, 1.72, 5.4, 0.35, "Stage 2: Verified (Post-Assessment)", size=15, bold=True, color=GREEN)
    add_text(s15, 7.05, 2.15, 5.4, 1.55, "Prioritizes demonstrated proficiency levels (Beginner=1.0, Intermediate=2.0, Advanced=3.0) weighted by role skill importance; unverified skills drop to 0.40 credit.", size=12.5, color=GREY_LT)

    # Illustrative example card
    add_rect(s15, 0.6, 4.15, 12.1, 2.6, fill_color=CARD_ALT, border_color=BLUE)
    add_text(s15, 0.85, 4.3, 11.6, 0.35, f"ILLUSTRATIVE EXAMPLE ({TOTAL_CAREERS} CURATED ROLES IN DATABASE)", size=12, bold=True, color=BLUE_LT)
    add_bullets(
        s15, 0.85, 4.72, 11.6, 1.9,
        [
            "Role: Machine Learning Engineer  |  Supported Roles: Python Dev, Data Analyst, ML Engineer, AI Engineer, NLP Engineer, Data Scientist, BI Analyst, Jr Data Engineer, Full-Stack Dev, Software Dev.",
            "Matching Skills: Python (Advanced), Machine Learning (Intermediate)  |  Unverified: SQL  |  Missing: Cloud & DevOps.",
            "Transparent Explanation: Shows exact matching, partial, and missing skills plus concrete next steps—never an arbitrary percentage.",
        ],
        size=12, color=WHITE, space_after=8,
    )

    n15 = (
        "Our Career Recommendation Engine operates in two stages across ten curated career roles. "
        "Before assessments, Stage 1 gives preliminary compatibility scores based on resume skills and TF-IDF similarity. "
        "Once the student verifies skills, Stage 2 weights demonstrated proficiency much higher than unverified keywords. "
        "Every recommendation explains why it matches, listing matched, partially matched, unverified, and missing skills."
    )
    add_notes(s15, n15)
    record(15, "Career Recommendation Engine", n15)

    # =========================================================================
    # SLIDE 16: SKILL GAP ANALYSIS (WITH NATIVE EDITABLE CHART)
    # =========================================================================
    s16 = prs.slides.add_slide(blank)
    add_header(s16, "Gap Diagnostics", "Interactive Skill Gap Analysis", 16)

    # Left: Native PowerPoint Bar Chart (Illustrative Comparison)
    chart_data = CategoryChartData()
    chart_data.categories = ["Python", "ML", "Data Analysis", "SQL", "Deep Learning"]
    chart_data.add_series("Required Level (1-3)", (3.0, 3.0, 2.0, 2.0, 2.0))
    chart_data.add_series("Student Level (Illustrative)", (3.0, 2.0, 2.0, 0.5, 0.0))
    chart_frame = s16.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.6), Inches(6.5), Inches(5.1), chart_data
    )
    chart = chart_frame.chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.font.size = Pt(10)
    chart.legend.font.color.rgb = GREY_LT

    # Right: 4 Gap Categories
    gaps_info = [
        ("Matched Skills", GREEN, "Verified proficiency meets or exceeds the target role's expected level (Priority: None)."),
        ("Partially Matched", BLUE, "Verified skill exists but is below target level (e.g., Beginner → Intermediate)."),
        ("Unverified (Resume)", AMBER, "Listed on resume but not yet assessed; high priority for verification."),
        ("Missing Skills", ROSE, "Not present in profile; prioritized as High/Medium learning targets."),
    ]
    for i, (gt, gc, gd) in enumerate(gaps_info):
        y = 1.6 + i * 1.32
        add_rect(s16, 7.4, y, 5.3, 1.15, fill_color=CARD_BG, border_color=gc)
        add_text(s16, 7.6, y + 0.12, 4.9, 0.32, gt, size=13.5, bold=True, color=gc)
        add_text(s16, 7.6, y + 0.48, 4.9, 0.55, gd, size=11.5, color=GREY_LT)

    n16 = (
        "When a student selects a target career, the Skill Gap Analyzer compares their verified profile against that role's "
        "requirements. As shown in this illustrative comparison for Machine Learning Engineer, every required skill is classified "
        "into one of four states: Matched, Partially Matched, Unverified, or Missing, and assigned a High or Medium learning priority."
    )
    add_notes(s16, n16)
    record(16, "Skill Gap Analysis", n16)

    # =========================================================================
    # SLIDE 17: PERSONALIZED LEARNING ROADMAP
    # =========================================================================
    s17 = prs.slides.add_slide(blank)
    add_header(s17, "Upskilling Plan", "Personalized Learning Roadmap", 17)

    rm_steps = [
        ("Module 1: SQL (High Priority)", "Unverified → Intermediate • ~12h",
         ["Topics: JOINs, GROUP BY, Window Functions", "Practice: 10 multi-table SQL queries", "Mini-Project: E-commerce KPI schema"]),
        ("Module 2: Machine Learning (Medium)", "Intermediate → Advanced • ~18h",
         ["Topics: Regularization, Ensembles, CV", "Practice: Imbalanced fraud dataset", "Mini-Project: End-to-end churn pipeline"]),
        ("Module 3: Deep Learning (Medium)", "None → Intermediate • ~20h",
         ["Topics: Activations, CNNs, Transformers", "Practice: 3-layer MLP in PyTorch", "Mini-Project: Image/text classifier"]),
    ]
    for i, (rt, rs, ritems) in enumerate(rm_steps):
        x = 0.6 + i * 4.1
        add_rect(s17, x, 1.65, 3.9, 3.7, fill_color=CARD_BG, border_color=BLUE if i == 0 else VIOLET)
        add_text(s17, x + 0.2, 1.85, 3.5, 0.4, rt, size=13.5, bold=True, color=WHITE)
        add_text(s17, x + 0.2, 2.3, 3.5, 0.3, rs, size=11, bold=True, color=BLUE_LT)
        add_bullets(s17, x + 0.2, 2.75, 3.5, 2.3, ritems, size=11.5, color=GREY_LT, space_after=8)

    add_rect(s17, 0.6, 5.6, 12.1, 1.15, fill_color=CARD_ALT, border_color=GREEN)
    add_text(
        s17, 0.85, 5.75, 11.6, 0.85,
        "Persistent Progress Tracking: Students update each module between Not Started → In Progress → Completed (saved in roadmap_tasks), with verifiable external documentation links (Python.org, SQLBolt, Scikit-learn, PyTorch).",
        size=12.5, color=WHITE,
    )

    n17 = (
        "Based on the identified skill gaps, our Roadmap Generator builds a structured, prioritized learning plan. "
        "Each module specifies the current and target level, estimated hours, ordered topics, hands-on practice tasks, "
        "a portfolio mini-project, and verifiable official documentation links. Students track progress in real time."
    )
    add_notes(s17, n17)
    record(17, "Learning Roadmap", n17)

    # =========================================================================
    # SLIDE 18: IMPLEMENTATION & TESTING RESULTS
    # =========================================================================
    s18 = prs.slides.add_slide(blank)
    add_header(s18, "Verification & QA", "Implementation Highlights & Observed Test Results", 18)

    add_rect(s18, 0.6, 1.55, 6.2, 5.2, fill_color=CARD_BG, border_color=BLUE)
    add_text(s18, 0.85, 1.75, 5.7, 0.38, "Implemented Application Modules (11 Pages)", size=15, bold=True, color=BLUE_LT)
    add_bullets(
        s18, 0.85, 2.25, 5.7, 4.3,
        [
            "Landing Page + JWT Login & Registration (Zod + strength meter)",
            "Overview Dashboard (5 summary cards + 4 Recharts visualizations)",
            "Smart Resume Analyzer (PDF/DOCX upload, sections, skill review)",
            "My Skills Profile (category/status filters, priority stars)",
            "Adaptive Skill Assessment (live exam UI + refresh recovery)",
            "Career Explorer, Skill Gap Analysis & Learning Roadmap",
            "Assessment History, ReportLab PDF Reports, Profile & Settings",
        ],
        size=12, color=GREY_LT, space_after=8,
    )

    add_rect(s18, 7.1, 1.55, 5.6, 5.2, fill_color=CARD_BG, border_color=GREEN)
    add_text(s18, 7.35, 1.75, 5.1, 0.38, "Actual Executed Test Results", size=15, bold=True, color=GREEN)
    add_bullets(
        s18, 7.35, 2.25, 5.1, 4.3,
        [
            "Pytest Suite (backend/tests): 5 / 5 PASSED",
            "  • Scenario A: Basic correct, Intermediate poor → NOT Advanced",
            "  • Scenario B: Multi-topic + ≥2 Advanced → Advanced",
            "  • Scenario C: Inconsistent/short → Follow-up / Low confidence",
            "  • Scenario D: Multi-skill independent adaptive states",
            "  • Scenarios E & F: Session resume + User isolation + PDF",
            "Frontend Build (tsc -b && vite build): PASSED (0 errors)",
            "Frontend Vitest (App.test.tsx): 1 / 1 PASSED",
        ],
        size=11.5, color=GREY_LT, space_after=7,
    )

    n18 = (
        "All eleven authenticated pages and public landing/auth pages are fully implemented and connected to FastAPI. "
        "On the testing side, we executed our automated suites after our final edits: all 5 Pytest suites passed—covering "
        "Scenarios A through F, PDF resume upload, adaptive assessment, career matching, and PDF report generation. "
        "Our TypeScript/Vite production build succeeded with zero errors, and our Vitest component test passed."
    )
    add_notes(s18, n18)
    record(18, "Implementation & Testing", n18)

    # =========================================================================
    # SLIDE 19: ADVANTAGES, LIMITATIONS AND FUTURE SCOPE
    # =========================================================================
    s19 = prs.slides.add_slide(blank)
    add_header(s19, "Evaluation", "Advantages, Limitations & Future Scope", 19)

    cols_s19 = [
        ("Advantages", GREEN, [
            "Separates resume claims from verified skills.",
            "Adaptive 5–8 Q/skill testing with zero repetition.",
            "Separate Proficiency & Evidence Confidence.",
            "Explainable 2-stage career recommendations.",
            "Actionable roadmaps + ReportLab PDF export.",
            "Single-command Windows launch (run.bat).",
        ]),
        ("Honest Limitations", AMBER, [
            f"Curated bank of {TOTAL_QUESTIONS} questions across 14 skills.",
            "MCQ/scenario format; no live code compiler yet.",
            "Rule-based adaptive engine (not IRT/ML-trained).",
            "Local SQLite default (PostgreSQL needed for cloud).",
            "Confidence is heuristic, not psychometrically calibrated.",
        ]),
        ("Future Scope", VIOLET, [
            "Expand question bank & programming languages.",
            "Sandboxed live coding & debugging evaluations.",
            "Sentence-transformer semantic resume embeddings.",
            "Live job-market API & internship integration.",
            "Multilingual UI and IRT-based item calibration.",
        ]),
    ]
    for i, (ct, cc, citems) in enumerate(cols_s19):
        x = 0.6 + i * 4.1
        add_rect(s19, x, 1.6, 3.9, 5.1, fill_color=CARD_BG, border_color=cc)
        add_rect(s19, x, 1.6, 3.9, 0.52, fill_color=cc, border_color=None, radius=False)
        add_text(s19, x + 0.1, 1.68, 3.7, 0.35, ct, size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_bullets(s19, x + 0.18, 2.3, 3.54, 4.2, citems, size=12, color=GREY_LT, space_after=10)

    n19 = (
        "Let us honestly evaluate our system's advantages, current limitations, and future scope. "
        "Its main advantages are evidence-based verification, adaptive topic-diverse testing, explainable career matching, "
        "and single-command local execution. Honestly, our current question bank has a curated academic size, assessments "
        "are MCQ/scenario-based rather than live code execution, and our adaptive engine is rule-based rather than IRT-trained. "
        "In the future, we plan to add live coding sandboxes, transformer embeddings, and live job-market feeds."
    )
    add_notes(s19, n19)
    record(19, "Advantages, Limitations & Future", n19)

    # =========================================================================
    # SLIDE 20: CONCLUSION & THANK YOU
    # =========================================================================
    s20 = prs.slides.add_slide(blank)
    add_header(s20, "Conclusion", "Conclusion & Thank You", 20)

    add_rect(s20, 0.9, 1.85, 11.5, 2.2, fill_color=CARD_BG, border_color=BLUE)
    add_text(
        s20, 1.2, 2.05, 10.9, 0.5,
        "Bridging Resume Claims and Demonstrated Potential",
        size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
    )
    add_text(
        s20, 1.2, 2.7, 10.9, 1.1,
        "Career Nexus AI demonstrates that combining NLP resume parsing, topic-aware adaptive assessment, "
        "and explainable recommendation logic delivers trustworthy, actionable career guidance for students.",
        size=14, color=GREY_LT, align=PP_ALIGN.CENTER,
    )

    add_rect(s20, 2.4, 4.4, 8.5, 0.95, fill_color=CARD_ALT, border_color=VIOLET)
    add_text(
        s20, 2.6, 4.6, 8.1, 0.55,
        "“Discover Your Skills. Understand Your Potential. Build Your Career.”",
        size=17, bold=True, color=VIOLET_LT, align=PP_ALIGN.CENTER,
    )

    add_text(s20, 0.9, 5.7, 11.5, 0.8, "THANK YOU  •  Questions & Live Demo", size=28, bold=True, color=BLUE_LT, align=PP_ALIGN.CENTER)

    n20 = (
        "In conclusion, Career Nexus AI bridges the gap between what students claim on their resumes and what they can "
        "demonstrate in practice, turning verified evidence into clear career recommendations and personalized learning roadmaps. "
        "Discover Your Skills. Understand Your Potential. Build Your Career. Thank you—we are happy to answer your questions "
        "and walk through a live demonstration."
    )
    add_notes(s20, n20)
    record(20, "Conclusion & Thank You", n20)

    out_pptx = ROOT / "Career_Nexus_AI_Final_Presentation.pptx"
    prs.save(str(out_pptx))
    print(f"Saved {out_pptx}")

    # Build Speaker Notes DOCX
    doc = Document()
    doc.add_heading("Career Nexus AI — Presentation Speaker Notes", level=0)
    doc.add_paragraph("Prepared for Final-Year B.Tech (AI & ML) Project Evaluation (30–60 seconds per slide).")
    for num, title, notes in speaker_notes_log:
        doc.add_heading(f"Slide {num:02d}: {title}", level=2)
        doc.add_paragraph(notes)
    out_notes = ROOT / "Career_Nexus_AI_Speaker_Notes.docx"
    doc.save(str(out_notes))
    print(f"Saved {out_notes}")


if __name__ == "__main__":
    build_presentation()
