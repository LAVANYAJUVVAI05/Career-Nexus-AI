from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    assessment,
    auth,
    careers,
    dashboard,
    reports,
    resume,
    roadmap,
    skill_gaps,
    skills,
)
from app.core.config import settings
from app.database.seed import seed_all
from app.database.session import SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Resume Analysis, Adaptive Skill Assessment, and Personalized Career Recommendation Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(resume.router, prefix="/api")
app.include_router(skills.router, prefix="/api")
app.include_router(assessment.router, prefix="/api")
app.include_router(careers.router, prefix="/api")
app.include_router(skill_gaps.router, prefix="/api")
app.include_router(roadmap.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(reports.router, prefix="/api")

# Frontend production build
FRONTEND_DIST = (
    Path(__file__).resolve().parents[2] / "frontend" / "dist"
)

if (FRONTEND_DIST / "assets").is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="frontend-assets",
    )

@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}

# Serve React frontend
@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found")

    index_file = FRONTEND_DIST / "index.html"

    if not index_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Frontend build not found"
        )

    if full_path:
        requested_file = (FRONTEND_DIST / full_path).resolve()

        if (
            requested_file.is_relative_to(FRONTEND_DIST.resolve())
            and requested_file.is_file()
        ):
            return FileResponse(requested_file)

    return FileResponse(index_file)
