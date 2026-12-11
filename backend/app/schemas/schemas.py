from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & Profile ---
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    college_name: Optional[str] = Field(None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    college_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfileOut(BaseModel):
    headline: Optional[str] = None
    bio: Optional[str] = None
    target_career_id: Optional[int] = None
    career_interests: List[str] = []
    graduation_year: Optional[int] = None
    branch: Optional[str] = None
    preferred_theme: str = "dark"

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    college_name: Optional[str] = Field(None, max_length=255)
    headline: Optional[str] = Field(None, max_length=255)
    bio: Optional[str] = None
    target_career_id: Optional[int] = None
    career_interests: Optional[List[str]] = None
    graduation_year: Optional[int] = None
    branch: Optional[str] = None
    preferred_theme: Optional[str] = None


class AuthMeResponse(BaseModel):
    user: UserOut
    profile: UserProfileOut


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Resume ---
class ExtractedSkillUpdateItem(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=120)
    category: Optional[str] = None
    is_confirmed: bool = True


class ResumeSkillsPatch(BaseModel):
    skills: List[ExtractedSkillUpdateItem]


# --- Skills ---
class SkillPatchItem(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=120)
    category: Optional[str] = None
    is_confirmed: Optional[bool] = None
    is_priority: Optional[bool] = None
    action: str = Field("upsert", pattern="^(upsert|delete)$")


class SkillsPatchRequest(BaseModel):
    items: List[SkillPatchItem]


# --- Assessment ---
class AssessmentStartRequest(BaseModel):
    selected_skills: List[str] = Field(..., min_length=1)
    max_questions: Optional[int] = Field(None, ge=3, le=40)


class PasswordUpdateRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_new_password: str = Field(..., min_length=8, max_length=128)


class AssessmentAnswerRequest(BaseModel):
    question_id: int
    selected_answer: str


# --- Roadmap ---
class RoadmapGenerateRequest(BaseModel):
    career_id: int


class RoadmapTaskPatch(BaseModel):
    status: Optional[str] = Field(None, pattern="^(not_started|in_progress|completed)$")
    completed_item_ids: Optional[List[str]] = None
    toggle_item_id: Optional[str] = None


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    session_id: Optional[int] = None
    report_type: str = Field("assessment", pattern="^(assessment|career)$")
