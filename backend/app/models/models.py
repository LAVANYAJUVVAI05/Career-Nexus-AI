from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. users
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    college_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    skills = relationship("UserSkill", back_populates="user", cascade="all, delete-orphan")
    assessment_sessions = relationship("AssessmentSession", back_populates="user", cascade="all, delete-orphan")
    career_recommendations = relationship("CareerRecommendation", back_populates="user", cascade="all, delete-orphan")
    roadmaps = relationship("LearningRoadmap", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("CareerReport", back_populates="user", cascade="all, delete-orphan")
    activities = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan")


# 2. user_profiles
class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    headline = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    target_career_id = Column(Integer, ForeignKey("career_roles.id", ondelete="SET NULL"), nullable=True)
    career_interests = Column(JSON, default=list)
    graduation_year = Column(Integer, nullable=True)
    branch = Column(String(120), nullable=True)
    preferred_theme = Column(String(20), default="dark", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")
    target_career = relationship("CareerRole")


# 3. resumes
class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    raw_text = Column(Text, nullable=True)
    cleaned_text = Column(Text, nullable=True)
    sections_json = Column(JSON, default=dict)
    analysis_status = Column(String(50), default="uploaded", nullable=False)  # uploaded | analyzed | failed
    analyzed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="resumes")
    extracted_skills = relationship("ExtractedSkill", back_populates="resume", cascade="all, delete-orphan")
    education_items = relationship("Education", back_populates="resume", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="resume", cascade="all, delete-orphan")
    experiences = relationship("Experience", back_populates="resume", cascade="all, delete-orphan")
    certifications = relationship("Certification", back_populates="resume", cascade="all, delete-orphan")


# 4. extracted_skills
class ExtractedSkill(Base):
    __tablename__ = "extracted_skills"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    category = Column(String(120), nullable=False)
    skill_type = Column(String(30), default="technical", nullable=False)  # technical | soft
    evidence_snippet = Column(Text, nullable=True)
    is_confirmed = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    resume = relationship("Resume", back_populates="extracted_skills")


# 5. user_skills
class UserSkill(Base):
    __tablename__ = "user_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_name", name="uq_user_skill_name"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False, index=True)
    category = Column(String(120), nullable=False)
    source = Column(String(40), default="resume", nullable=False)  # resume | manual
    resume_evidence = Column(Text, nullable=True)
    is_confirmed = Column(Boolean, default=True, nullable=False)
    is_priority = Column(Boolean, default=False, nullable=False)
    # Verification & Proficiency (strictly separated from resume listing!)
    verification_status = Column(String(40), default="unverified", nullable=False)  # unverified | provisional | verified
    proficiency_level = Column(String(40), default="Unverified", nullable=False)  # Unverified | Beginner | Intermediate | Advanced
    proficiency_score = Column(Float, default=0.0, nullable=False)
    confidence_score = Column(Float, default=0.0, nullable=False)
    confidence_label = Column(String(40), default="Insufficient Evidence", nullable=False)
    last_assessed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="skills")


# 6. education
class Education(Base):
    __tablename__ = "education"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    institution = Column(String(255), nullable=True)
    degree = Column(String(255), nullable=True)
    field_of_study = Column(String(255), nullable=True)
    year_range = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)

    resume = relationship("Resume", back_populates="education_items")


# 7. projects
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    technologies = Column(JSON, default=list)

    resume = relationship("Resume", back_populates="projects")


# 8. experience
class Experience(Base):
    __tablename__ = "experience"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(255), nullable=False)
    organization = Column(String(255), nullable=True)
    duration = Column(String(120), nullable=True)
    description = Column(Text, nullable=True)

    resume = relationship("Resume", back_populates="experiences")


# 9. certifications
class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    issuer = Column(String(255), nullable=True)

    resume = relationship("Resume", back_populates="certifications")


# 10. questions
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    question_code = Column(String(50), unique=True, index=True, nullable=False)
    skill_name = Column(String(120), index=True, nullable=False)
    topic = Column(String(120), index=True, nullable=False)
    difficulty = Column(String(30), index=True, nullable=False)  # Beginner | Intermediate | Advanced
    question_text = Column(Text, nullable=False)
    question_format = Column(String(30), default="mcq", nullable=False)
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    marks = Column(Integer, default=1, nullable=False)
    concept = Column(String(255), nullable=True)

    options = relationship("QuestionOption", back_populates="question", cascade="all, delete-orphan")


# 11. question_options
class QuestionOption(Base):
    __tablename__ = "question_options"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    option_text = Column(Text, nullable=False)
    option_order = Column(Integer, default=0, nullable=False)

    question = relationship("Question", back_populates="options")


# 12. assessment_sessions
class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_skills = Column(JSON, default=list, nullable=False)
    deferred_skills = Column(JSON, default=list, nullable=False)
    status = Column(String(30), default="in_progress", nullable=False)  # in_progress | completed | abandoned
    max_questions = Column(Integer, default=15, nullable=False)
    questions_answered = Column(Integer, default=0, nullable=False)
    overall_score = Column(Float, default=0.0, nullable=False)
    adaptive_state = Column(JSON, default=dict, nullable=False)
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="assessment_sessions")
    answers = relationship("AssessmentAnswer", back_populates="session", cascade="all, delete-orphan")
    skill_results = relationship("SkillAssessmentResult", back_populates="session", cascade="all, delete-orphan")


# 13. assessment_answers
class AssessmentAnswer(Base):
    __tablename__ = "assessment_answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    topic = Column(String(120), nullable=False)
    difficulty = Column(String(30), nullable=False)
    selected_answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    marks_earned = Column(Float, default=0.0, nullable=False)
    marks_possible = Column(Float, default=1.0, nullable=False)
    answered_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("AssessmentSession", back_populates="answers")
    question = relationship("Question")


# 14. skill_assessment_results
class SkillAssessmentResult(Base):
    __tablename__ = "skill_assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    questions_asked = Column(Integer, nullable=False)
    correct_count = Column(Integer, nullable=False)
    raw_accuracy = Column(Float, nullable=False)
    proficiency_score = Column(Float, nullable=False)
    proficiency_level = Column(String(40), nullable=False)
    confidence_score = Column(Float, nullable=False)
    confidence_label = Column(String(40), nullable=False)
    topic_breakdown = Column(JSON, default=dict)
    strengths = Column(JSON, default=list)
    improvements = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("AssessmentSession", back_populates="skill_results")


# 15. career_roles
class CareerRole(Base):
    __tablename__ = "career_roles"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(150), nullable=False)
    category = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    responsibilities = Column(JSON, default=list)
    relevant_tools = Column(JSON, default=list)
    educational_background = Column(Text, nullable=True)

    requirements = relationship("CareerRequirement", back_populates="career", cascade="all, delete-orphan")


# 16. career_requirements
class CareerRequirement(Base):
    __tablename__ = "career_requirements"

    id = Column(Integer, primary_key=True, index=True)
    career_id = Column(Integer, ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    requirement_type = Column(String(30), nullable=False)  # required | preferred
    expected_proficiency = Column(String(40), nullable=False)  # Beginner | Intermediate | Advanced
    weight = Column(Float, default=1.0, nullable=False)

    career = relationship("CareerRole", back_populates="requirements")


# 17. career_recommendations
class CareerRecommendation(Base):
    __tablename__ = "career_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_id = Column(Integer, ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(String(30), nullable=False)  # preliminary | verified
    compatibility_score = Column(Float, nullable=False)
    matching_skills = Column(JSON, default=list)
    partial_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    explanation = Column(Text, nullable=False)
    next_steps = Column(JSON, default=list)
    computed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="career_recommendations")
    career = relationship("CareerRole")


# 18. skill_gaps
class SkillGap(Base):
    __tablename__ = "skill_gaps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_id = Column(Integer, ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    gap_category = Column(String(40), nullable=False)  # matched | partial | missing | unverified
    required_proficiency = Column(String(40), nullable=False)
    current_proficiency = Column(String(40), nullable=False)
    gap_magnitude = Column(Float, default=0.0, nullable=False)
    learning_priority = Column(String(30), nullable=False)  # High | Medium | Low | None
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# 19. learning_roadmaps
class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_id = Column(Integer, ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    career_title = Column(String(150), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="roadmaps")
    tasks = relationship("RoadmapTask", back_populates="roadmap", cascade="all, delete-orphan")


# 20. roadmap_tasks
class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"

    id = Column(Integer, primary_key=True, index=True)
    roadmap_id = Column(Integer, ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False)
    current_level = Column(String(40), nullable=False)
    target_level = Column(String(40), nullable=False)
    priority = Column(String(30), nullable=False)
    topics = Column(JSON, default=list)
    practice_tasks = Column(JSON, default=list)
    mini_project = Column(Text, nullable=True)
    estimated_hours = Column(Integer, default=8, nullable=False)
    resources = Column(JSON, default=list)
    stages = Column(JSON, default=list)
    completed_item_ids = Column(JSON, default=list)
    status = Column(String(30), default="not_started", nullable=False)  # not_started | in_progress | completed
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    roadmap = relationship("LearningRoadmap", back_populates="tasks")


# 21. career_reports
class CareerReport(Base):
    __tablename__ = "career_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(Integer, ForeignKey("assessment_sessions.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    report_type = Column(String(40), default="assessment", nullable=False)  # assessment | career
    overall_score = Column(Float, default=0.0, nullable=False)
    skills_assessed_count = Column(Integer, default=0, nullable=False)
    verified_skills_count = Column(Integer, default=0, nullable=False)
    target_career_title = Column(String(150), nullable=True)
    snapshot_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="reports")


# 22. user_activity
class UserActivity(Base):
    __tablename__ = "user_activity"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(60), nullable=False)
    description = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="activities")
