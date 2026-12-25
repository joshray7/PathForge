"""
Agent-facing service layer for WebMCP tools.

Every function here takes the authenticated `user` object as an argument —
never a user_id from tool input. The caller (routes/agent.py) is
responsible for deriving `user` from the Flask-Login session, never from
anything the agent/client supplies. This is the server-side half of the
"never trust a user_id from the agent" security requirement.
"""

from extensions import db
from models.career import CareerPath, Lesson
from models.project import Project
from models.progress import UserProjectProgress, UserLessonProgress
from services.roadmap_service import get_dashboard_stats, get_modules_with_progress, get_current_lesson


def _word_start_match(name, query):
    """Same matching philosophy as the career search box on roadmap setup —
    word-start, not substring-anywhere. Kept consistent across the app."""
    if not query:
        return True
    lower_name = name.lower()
    query = query.lower().strip()
    if lower_name.startswith(query):
        return True
    return any(word.startswith(query) for word in lower_name.split())


def search_careers_for_agent(query):
    careers = CareerPath.query.all()
    matched = [c for c in careers if _word_start_match(c.name, query)]
    return {
        "success": True,
        "careers": [
            {
                "id": c.id,
                "slug": c.slug,
                "name": c.name,
                "description": c.description,
                "core_skills": c.core_skills,
                "available": c.is_available,
            }
            for c in matched
        ],
    }


def get_career_roadmap_for_agent(slug):
    career = CareerPath.query.filter_by(slug=slug).first()
    if career is None or not career.is_available:
        return {
            "success": False,
            "error": "Career not found or not available yet.",
            "suggested_action": "Use search_careers to find an available career.",
        }

    modules = [
        {
            "number": m.number,
            "title": m.title,
            "time_period": m.time_period,
            "description": m.description,
            "lessons": [
                {
                    "id": l.id, "number": l.number, "title": l.title,
                    "description": l.description, "estimated_minutes": l.estimated_minutes,
                }
                for l in m.lessons
            ],
        }
        for m in career.modules
    ]
    projects = [
        {
            "id": p.id, "title": p.title, "difficulty": p.difficulty,
            "estimated_time": p.estimated_time, "skills": p.skills,
        }
        for p in career.projects
    ]

    return {
        "success": True,
        "career": career.name,
        "slug": career.slug,
        "description": career.description,
        "core_skills": career.core_skills,
        "modules": modules,
        "projects": projects,
    }


def get_user_progress_for_agent(user):
    roadmap = user.active_roadmap
    if roadmap is None:
        return {
            "success": False,
            "error": "No active roadmap found",
            "suggested_action": "Create or select a career roadmap first.",
        }

    career = roadmap.career_path
    stats = get_dashboard_stats(user, roadmap)
    modules_progress = get_modules_with_progress(user, career)
    current_lesson, current_module = get_current_lesson(user, career)

    completed_lessons, remaining_lessons = [], []
    for entry in modules_progress:
        for lesson in entry["module"].lessons:
            item = {"id": lesson.id, "title": lesson.title, "module": entry["module"].title}
            (completed_lessons if lesson.id in entry["completed_lesson_ids"] else remaining_lessons).append(item)

    completed_projects = [
        p.project.title for p in user.project_progress
        if p.status == UserProjectProgress.STATUS_COMPLETE and p.project.career_path_id == career.id
    ]
    active_projects = [
        p.project.title for p in user.project_progress
        if p.status == UserProjectProgress.STATUS_IN_PROGRESS and p.project.career_path_id == career.id
    ]

    return {
        "success": True,
        "career": career.name,
        "goal": roadmap.goal,
        "progress_percent": stats["progress_percent"],
        "current_module": current_module.title if current_module else None,
        "current_lesson": current_lesson.title if current_lesson else None,
        "completed_lessons": completed_lessons,
        "remaining_lessons": remaining_lessons,
        "completed_projects": completed_projects,
        "active_projects": active_projects,
        "weekly_commitment": roadmap.weekly_hours,
        "hours_invested": stats["hours_invested"],
    }


def get_next_recommended_action_for_agent(user):
    roadmap = user.active_roadmap
    if roadmap is None:
        return {
            "success": False,
            "error": "No active roadmap found",
            "suggested_action": "Create or select a career roadmap first.",
        }

    current_lesson, current_module = get_current_lesson(user, roadmap.career_path)
    if current_lesson is None:
        return {
            "success": True,
            "type": "complete",
            "message": "All lessons in your current roadmap are complete. Consider a project or a new career path.",
        }

    return {
        "success": True,
        "type": "lesson",
        "title": current_lesson.title,
        "module": current_module.title,
        "reason": f"This is the next lesson in {current_module.title}, the module you're currently working through.",
        "estimated_time_minutes": current_lesson.estimated_minutes,
        "lesson_id": current_lesson.id,
    }


def find_projects_for_agent(user, skill=None, difficulty=None):
    roadmap = user.active_roadmap
    if roadmap is None:
        return {
            "success": False,
            "error": "No active roadmap found",
            "suggested_action": "Create or select a career roadmap first.",
        }

    projects = roadmap.career_path.projects
    if skill:
        skill_lower = skill.lower()
        projects = [p for p in projects if any(skill_lower in s.lower() for s in (p.skills or []))]
    if difficulty:
        projects = [p for p in projects if p.difficulty.lower() == difficulty.lower()]

    progress_by_id = {pp.project_id: pp.status for pp in user.project_progress}

    return {
        "success": True,
        "projects": [
            {
                "id": p.id, "title": p.title, "description": p.description,
                "difficulty": p.difficulty, "estimated_time": p.estimated_time,
                "skills": p.skills, "status": progress_by_id.get(p.id, "available"),
            }
            for p in projects
        ],
    }


def get_learning_resources_for_agent(lesson_id):
    lesson = Lesson.query.get(lesson_id)
    if lesson is None:
        return {"success": False, "error": "Lesson not found."}
    return {"success": True, "lesson": lesson.title, "resources": lesson.resources or []}


def add_project_to_roadmap_for_agent(user, project_id):
    roadmap = user.active_roadmap
    if roadmap is None:
        return {
            "success": False,
            "error": "No active roadmap found",
            "suggested_action": "Create or select a career roadmap first.",
        }

    project = Project.query.get(project_id)
    if project is None:
        return {"success": False, "error": "Project not found."}

    # Ownership/scope check — an agent can't add a project from a career
    # that isn't the user's own active roadmap.
    if project.career_path_id != roadmap.career_path_id:
        return {
            "success": False,
            "error": "That project doesn't belong to your current career path.",
            "suggested_action": "Use find_projects to see projects for your active roadmap.",
        }

    progress = UserProjectProgress.query.filter_by(user_id=user.id, project_id=project.id).first()
    if progress is None:
        progress = UserProjectProgress(user_id=user.id, project_id=project.id, status=UserProjectProgress.STATUS_IN_PROGRESS)
        db.session.add(progress)
    else:
        progress.status = UserProjectProgress.STATUS_IN_PROGRESS
    db.session.commit()

    return {
        "success": True,
        "message": f'"{project.title}" added to your roadmap.',
        "project": {"id": project.id, "title": project.title, "status": progress.status},
    }


def mark_lesson_complete_for_agent(user, lesson_id):
    roadmap = user.active_roadmap
    if roadmap is None:
        return {
            "success": False,
            "error": "No active roadmap found",
            "suggested_action": "Create or select a career roadmap first.",
        }

    lesson = Lesson.query.get(lesson_id)
    if lesson is None:
        return {"success": False, "error": "Lesson not found."}

    if lesson.module.career_path_id != roadmap.career_path_id:
        return {"success": False, "error": "That lesson doesn't belong to your current career path."}

    # Preserve sequential unlocking — the exact same rule the regular UI
    # enforces, not a relaxed version for the agent.
    modules_progress = get_modules_with_progress(user, roadmap.career_path)
    entry = next((m for m in modules_progress if m["module"].id == lesson.module_id), None)
    if entry is None or entry["status"] == "locked":
        return {
            "success": False,
            "error": "This lesson's module is locked. Complete the prior module first.",
            "suggested_action": "Use get_next_recommended_action to find your current unlocked lesson.",
        }

    progress = UserLessonProgress.query.filter_by(user_id=user.id, lesson_id=lesson.id).first()
    if progress is None:
        progress = UserLessonProgress(user_id=user.id, lesson_id=lesson.id)
        db.session.add(progress)
    progress.mark_complete()
    db.session.commit()

    stats = get_dashboard_stats(user, roadmap)
    return {
        "success": True,
        "message": f'"{lesson.title}" marked complete.',
        "progress_percent": stats["progress_percent"],
    }