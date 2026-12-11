# Career Nexus AI

**Your Skills. Your Potential. Your Career.**

An AI-powered resume analysis, adaptive skill assessment, and evidence-based career recommendation platform built for final-year B.Tech AI & ML demonstration and real-world student career intelligence.

## Core Modules

1. **Smart Resume Analyzer** (`PyMuPDF`, `python-docx`, `Scikit-learn TF-IDF`): Extracts sections, education, projects, experience, certifications, and normalized skills across 11 categories. Resume-listed skills are never auto-verified.
2. **Intelligent Adaptive Skill Assessment**: Topic-diverse, non-repetitive assessment engine (3 initial questions per skill + up to 2 targeted follow-ups, max 15 questions) that dynamically adjusts difficulty (`Beginner` ↔ `Intermediate` ↔ `Advanced`) based on live responses.
3. **Proficiency & Evidence Engine**: Difficulty-weighted scoring with ceiling guards, strictly separating **Proficiency** (`Beginner | Intermediate | Advanced`) from **Evidence Confidence** (`Insufficient Evidence | Moderate Confidence | High Confidence`).
4. **Two-Stage Career Recommendation Engine**: Stage 1 (preliminary resume match) & Stage 2 (verified proficiency match) across 10+ tech/AI/data roles with transparent explanations.
5. **Skill Gap Analysis & Personalized Learning Roadmap**: Compares verified profile against target role requirements and generates trackable modules with real learning resources.
6. **PDF Career Intelligence Reports**: Real, session-backed PDF report downloads via ReportLab.

## Windows Single-Command Startup (Recommended)

Simply run from the project root:

```powershell
.\run.bat
```

This checks Python & Node.js, sets up `.venv` & `node_modules` if needed, applies Alembic migrations, seeds the question bank & career database, launches both FastAPI (`http://127.0.0.1:8000`) and Vite (`http://localhost:5173`), and opens the app in your browser.

To stop both services safely:

```powershell
.\stop.bat
```

## Manual Installation & Startup

### 1. Environment Setup

```powershell
copy .env.example .env
```

### 2. Backend (FastAPI + SQLite + AI/ML)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs available at: `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite + TypeScript + Tailwind)

Open a second terminal in the project root:

```powershell
cd frontend
npm install
npm run dev
```

Application available at: `http://localhost:5173`

## Running Automated Tests

### Backend (Pytest)
```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Frontend (Vitest + React Testing Library)
```powershell
npm --prefix frontend test
```

## Documentation
- [System Architecture](docs/architecture.md)
- [Database ER Design](docs/database_er.md)
- [Demonstration Workflow](docs/demo_workflow.md)
- [Production Deployment Guide](docs/deployment.md)
