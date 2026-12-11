from pathlib import Path
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]  # c:\Users\Asus\Downloads\C-N-AI
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    APP_NAME: str = "Career Nexus AI"
    APP_ENV: str = "development"
    SECRET_KEY: str = "career-nexus-ai-dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'career_nexus.db').as_posix()}"
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value):
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://"):]

            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value[len("postgresql://"):]

        return value


    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = str(BACKEND_DIR / "uploads")

    # Adaptive Assessment Config
    MAX_SELECTED_SKILLS: int = 5
    INITIAL_QUESTIONS_PER_SKILL: int = 5
    MAX_QUESTIONS_PER_SKILL: int = 8
    MAX_FOLLOWUP_QUESTIONS_PER_SKILL: int = 3
    ASSESSMENT_MAX_QUESTIONS: int = 40

    # Proficiency Thresholds (0 - 100 scale)
    PROFICIENCY_INTERMEDIATE_THRESHOLD: float = 55.0
    PROFICIENCY_ADVANCED_THRESHOLD: float = 78.0

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATA_DIR: Path = BASE_DIR / "data"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
