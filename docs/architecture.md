# System Architecture — Career Nexus AI

```mermaid
flowchart LR
    U["Student Browser (React + Vite + Tailwind)"] -->|REST JSON + JWT| API["FastAPI Backend (/api/*)"]
    API --> AUTH["JWT Auth & Ownership Guard"]
    API --> RES["Resume Analyzer (PyMuPDF + python-docx + TF-IDF)"]
    API --> ADAPT["Adaptive Assessment Engine (Rule-Based CAT)"]
    API --> PROF["Proficiency & Confidence Engine"]
    API --> REC["2-Stage Career Recommender"]
    API --> GAP["Skill Gap & Roadmap Generator"]
    API --> PDF["PDF Report Service (ReportLab)"]
    RES & ADAPT & PROF & REC & GAP --> DB[("SQLite / PostgreSQL (21 Normalized Tables)")]
```

## Key Design Decisions

1. **Resume-Listed vs Verified Separation**: Extracted skills are stored as `unverified` until the student completes an adaptive assessment.
2. **Adaptive Assessment Engine**: Selects 3 topic-diverse initial questions per skill + up to 2 targeted follow-ups when evidence is inconclusive, capped at 15 questions per session.
3. **Separate Proficiency & Confidence**: Proficiency uses difficulty-weighted scoring with ceiling guards (e.g., 2 Beginner answers cannot grant Advanced); Confidence is computed separately from sample size, topic diversity, difficulty coverage, and consistency.
4. **Two-Stage Explainable Recommendations**: Stage 1 provides preliminary matches from resume skills; Stage 2 updates scores using demonstrated proficiency.
