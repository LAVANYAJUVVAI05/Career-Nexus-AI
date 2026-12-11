# Database ER Design — Career Nexus AI

The relational database contains 21 normalized tables designed with SQLAlchemy ORM (SQLite for local development, PostgreSQL-compatible).

```mermaid
erDiagram
    users ||--|| user_profiles : has
    users ||--o{ resumes : uploads
    users ||--o{ user_skills : owns
    users ||--o{ assessment_sessions : takes
    users ||--o{ career_recommendations : receives
    users ||--o{ learning_roadmaps : follows
    users ||--o{ user_activity : logs

    resumes ||--o{ extracted_skills : yields
    resumes ||--o{ education : contains
    resumes ||--o{ projects : contains
    resumes ||--o{ experience : contains
    resumes ||--o{ certifications : contains

    questions ||--o{ question_options : has
    assessment_sessions ||--o{ assessment_answers : records
    assessment_sessions ||--o{ skill_assessment_results : summarizes
    questions ||--o{ assessment_answers : referenced_by

    career_roles ||--o{ career_requirements : defines
    career_roles ||--o{ career_recommendations : target
    career_roles ||--o{ skill_gaps : evaluated_for
    learning_roadmaps ||--o{ roadmap_tasks : contains
```
