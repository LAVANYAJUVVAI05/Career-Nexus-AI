from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.ai.roadmap.generator import LEVEL_RANK, _extract_base_level, generate_roadmap_tasks
from app.ai.skill_gap.analyzer import analyze_skill_gaps
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import (
    CareerRole,
    LearningRoadmap,
    RoadmapTask,
    SkillAssessmentResult,
    User,
    UserActivity,
    UserProfile,
    UserSkill,
)
from app.schemas.schemas import RoadmapGenerateRequest, RoadmapTaskPatch
from app.services.activity_service import log_activity

router = APIRouter(prefix="/roadmap", tags=["Learning Roadmap"])


def _all_stage_item_ids(stages: list) -> list[str]:
    return [it["id"] for st in (stages or []) for it in st.get("items", []) if "id" in it]


def _compute_learning_streak(activities: list[UserActivity]) -> int:
    """Compute consecutive days with real learning/assessment activity ending today or yesterday."""
    if not activities:
        return 0
    active_dates = sorted(
        {
            (a.created_at.astimezone(timezone.utc) if a.created_at.tzinfo else a.created_at.replace(tzinfo=timezone.utc)).date()
            for a in activities
        },
        reverse=True,
    )
    today = datetime.now(timezone.utc).date()
    if active_dates[0] not in (today, today - timedelta(days=1)):
        return 0
    streak = 1
    for i in range(1, len(active_dates)):
        if active_dates[i] == active_dates[i - 1] - timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def _serialize_roadmap(roadmap: LearningRoadmap, db: Optional[Session] = None, user_id: Optional[int] = None) -> dict:
    raw_tasks = sorted(
        roadmap.tasks,
        key=lambda t: ({"High": 0, "Medium": 1, "Low": 2}.get(t.priority, 3), t.id),
    )
    # Defensive deduplication by skill_name so duplicate skills can never appear
    tasks = []
    seen_skills = set()
    for t in raw_tasks:
        sk_key = t.skill_name.strip().lower()
        if sk_key in seen_skills:
            continue
        seen_skills.add(sk_key)
        tasks.append(t)
    total = len(tasks)
    completed = sum(1 for t in tasks if t.status == "completed")
    in_progress = sum(1 for t in tasks if t.status == "in_progress")

    total_items = 0
    completed_items_count = 0
    total_hours = 0
    hours_completed_total = 0.0
    serialized_tasks = []

    user_skill_map: dict[str, UserSkill] = {}
    if db is not None and user_id is not None:
        for us in db.query(UserSkill).filter(UserSkill.user_id == user_id).all():
            user_skill_map[us.skill_name.lower()] = us

    skill_comparison = []

    for t in tasks:
        stages = t.stages or []
        all_ids = _all_stage_item_ids(stages)
        done_ids = [iid for iid in (t.completed_item_ids or []) if iid in all_ids]
        item_total = len(all_ids)
        item_done = len(done_ids)
        total_items += item_total
        completed_items_count += item_done
        est_h = t.estimated_hours or 0
        total_hours += est_h
        task_pct = (
            round((item_done / item_total) * 100.0, 1)
            if item_total > 0
            else (100.0 if t.status == "completed" else 0.0)
        )
        t_hours_done = round(est_h * (task_pct / 100.0), 1)
        hours_completed_total += t_hours_done

        curr_rank = LEVEL_RANK.get(_extract_base_level(t.current_level), 0)
        target_rank = LEVEL_RANK.get(_extract_base_level(t.target_level), 2)
        us = user_skill_map.get(t.skill_name.lower())
        skill_comparison.append(
            {
                "skill": t.skill_name,
                "current_rank": curr_rank,
                "target_rank": target_rank,
                "current_label": t.current_level,
                "target_label": t.target_level,
                "progress_pct": task_pct,
                "proficiency_score": round(us.proficiency_score, 1) if us else 0.0,
            }
        )

        serialized_tasks.append(
            {
                "id": t.id,
                "skill_name": t.skill_name,
                "current_level": t.current_level,
                "target_level": t.target_level,
                "priority": t.priority,
                "topics": t.topics or [],
                "practice_tasks": t.practice_tasks or [],
                "mini_project": t.mini_project,
                "estimated_hours": est_h,
                "hours_completed": t_hours_done,
                "resources": t.resources or [],
                "stages": stages,
                "completed_item_ids": done_ids,
                "item_progress": {
                    "total": item_total,
                    "completed": item_done,
                    "percentage": task_pct,
                },
                "status": t.status,
            }
        )

    if total_items > 0:
        pct = round((completed_items_count / total_items) * 100.0, 1)
    else:
        pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0

    hours_completed_rounded = round(hours_completed_total, 1)
    hours_remaining = round(max(0.0, total_hours - hours_completed_rounded), 1)

    strongest_skills = [
        {
            "skill_name": us.skill_name,
            "proficiency_level": us.proficiency_level,
            "proficiency_score": round(us.proficiency_score, 1),
        }
        for us in sorted(
            [u for u in user_skill_map.values() if u.verification_status == "verified"],
            key=lambda x: x.proficiency_score,
            reverse=True,
        )[:4]
    ]
    skills_needing_improvement = [
        {"skill_name": t["skill_name"], "priority": t["priority"], "current_level": t["current_level"], "target_level": t["target_level"]}
        for t in serialized_tasks
        if t["status"] != "completed"
    ][:4]

    learning_activities = []
    streak_days = 0
    if db is not None and user_id is not None:
        learning_activities = (
            db.query(UserActivity)
            .filter(
                UserActivity.user_id == user_id,
                UserActivity.action_type.in_(
                    ["roadmap_generated", "roadmap_task_completed", "roadmap_item_completed", "assessment_completed"]
                ),
            )
            .order_by(UserActivity.created_at.desc())
            .limit(12)
            .all()
        )
        streak_days = _compute_learning_streak(learning_activities)

    achievements = [
        {
            "key": "first_task",
            "title": "First Step",
            "description": "Completed your first roadmap learning task",
            "earned": completed_items_count >= 1 or completed >= 1,
        },
        {
            "key": "module_master",
            "title": "Module Master",
            "description": "Completed an entire skill module",
            "earned": completed >= 1,
        },
        {
            "key": "halfway",
            "title": "Halfway Milestone",
            "description": "Reached 50% overall roadmap completion",
            "earned": pct >= 50.0,
        },
        {
            "key": "roadmap_complete",
            "title": "Career Ready",
            "description": "Completed 100% of roadmap modules",
            "earned": total > 0 and pct >= 100.0,
        },
    ]

    return {
        "id": roadmap.id,
        "career_id": roadmap.career_id,
        "career_title": roadmap.career_title,
        "created_at": roadmap.created_at,
        "total_estimated_hours": total_hours,
        "hours_completed": hours_completed_rounded,
        "hours_remaining": hours_remaining,
        "progress": {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "not_started": total - completed - in_progress,
            "total_items": total_items,
            "completed_items": completed_items_count,
            "percentage": pct,
        },
        "analytics": {
            "skill_comparison": skill_comparison,
            "strongest_skills": strongest_skills,
            "skills_needing_improvement": skills_needing_improvement,
        },
        "motivation": {
            "streak_days": streak_days,
            "achievements": achievements,
            "recent_activity": [
                {
                    "id": a.id,
                    "action_type": a.action_type,
                    "description": a.description,
                    "created_at": a.created_at,
                }
                for a in learning_activities[:6]
            ],
        },
        "tasks": serialized_tasks,
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    career = db.query(CareerRole).filter(CareerRole.id == payload.career_id).first()
    if not career:
        raise HTTPException(status_code=404, detail="Career role not found.")

    user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    gap_result = analyze_skill_gaps(career, user_skills)

    # Gather weak topics from latest SkillAssessmentResult per skill
    latest_results = (
        db.query(SkillAssessmentResult)
        .filter(SkillAssessmentResult.user_id == current_user.id)
        .order_by(SkillAssessmentResult.created_at.desc())
        .all()
    )
    weak_topics_by_skill: dict[str, list[str]] = {}
    for sr in latest_results:
        if sr.skill_name not in weak_topics_by_skill and sr.improvements:
            weak_topics_by_skill[sr.skill_name] = list(sr.improvements)

    # Preserve completed items from existing roadmap tasks (never wipe user progress!)
    preserved_completed: dict[str, list[str]] = {}
    existing_tasks = (
        db.query(RoadmapTask).filter(RoadmapTask.user_id == current_user.id).all()
    )
    for et in existing_tasks:
        key = et.skill_name.lower()
        existing_done = list(et.completed_item_ids or [])
        if existing_done:
            preserved_completed.setdefault(key, []).extend(existing_done)

    generated_tasks = generate_roadmap_tasks(
        gap_result["gaps"],
        weak_topics_by_skill=weak_topics_by_skill,
        preserved_completed=preserved_completed,
    )

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if profile:
        profile.target_career_id = career.id

    db.query(RoadmapTask).filter(RoadmapTask.user_id == current_user.id).delete()
    db.query(LearningRoadmap).filter(LearningRoadmap.user_id == current_user.id).delete()
    db.flush()

    roadmap = LearningRoadmap(
        user_id=current_user.id,
        career_id=career.id,
        career_title=career.title,
    )
    db.add(roadmap)
    db.flush()

    for t in generated_tasks:
        db.add(RoadmapTask(roadmap_id=roadmap.id, user_id=current_user.id, **t))

    log_activity(
        db,
        current_user.id,
        "roadmap_generated",
        f"Generated personalized learning roadmap for {career.title}",
    )
    db.commit()
    db.refresh(roadmap)

    return {"has_roadmap": True, "roadmap": _serialize_roadmap(roadmap, db, current_user.id)}


@router.get("")
def get_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .first()
    )
    if not roadmap:
        return {"has_roadmap": False, "roadmap": None}
    return {"has_roadmap": True, "roadmap": _serialize_roadmap(roadmap, db, current_user.id)}


@router.patch("/tasks/{task_id}")
def update_roadmap_task(
    task_id: int,
    payload: RoadmapTaskPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = (
        db.query(RoadmapTask)
        .filter(RoadmapTask.id == task_id, RoadmapTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Roadmap task not found.")

    all_ids = _all_stage_item_ids(task.stages or [])
    current_done = list(task.completed_item_ids or [])

    if payload.toggle_item_id is not None:
        if payload.toggle_item_id in all_ids:
            if payload.toggle_item_id in current_done:
                current_done = [i for i in current_done if i != payload.toggle_item_id]
            else:
                current_done.append(payload.toggle_item_id)
                log_activity(
                    db,
                    current_user.id,
                    "roadmap_item_completed",
                    f"Completed task in {task.skill_name}",
                )
        task.completed_item_ids = current_done
        flag_modified(task, "completed_item_ids")
        if all_ids and len(current_done) >= len(all_ids):
            task.status = "completed"
        elif current_done:
            task.status = "in_progress"
        else:
            task.status = "not_started"
    elif payload.completed_item_ids is not None:
        valid_done = [i for i in dict.fromkeys(payload.completed_item_ids) if i in all_ids]
        task.completed_item_ids = valid_done
        flag_modified(task, "completed_item_ids")
        if all_ids and len(valid_done) >= len(all_ids):
            task.status = "completed"
        elif valid_done:
            task.status = "in_progress"
        else:
            task.status = "not_started"
    elif payload.status is not None:
        task.status = payload.status
        if payload.status == "completed" and all_ids:
            task.completed_item_ids = all_ids
            flag_modified(task, "completed_item_ids")
        elif payload.status == "not_started":
            task.completed_item_ids = []
            flag_modified(task, "completed_item_ids")

    if task.status == "completed":
        log_activity(
            db,
            current_user.id,
            "roadmap_task_completed",
            f"Completed learning module: {task.skill_name}",
        )
    db.commit()
    db.refresh(task)

    roadmap = db.query(LearningRoadmap).filter(LearningRoadmap.id == task.roadmap_id).first()
    return {"has_roadmap": True, "roadmap": _serialize_roadmap(roadmap, db, current_user.id)}
