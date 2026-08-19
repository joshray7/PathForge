from models.career import Lesson
from models.progress import UserLessonProgress, UserProjectProgress


def _completed_lesson_ids(user_id, lesson_ids):
    if not lesson_ids:
        return set()
    rows = UserLessonProgress.query.filter(
        UserLessonProgress.user_id == user_id,
        UserLessonProgress.lesson_id.in_(lesson_ids),
        UserLessonProgress.completed.is_(True),
    ).all()
    return {row.lesson_id for row in rows}


def get_modules_with_progress(user, career_path):
    """Returns each module annotated with completion %, lesson counts, and a
    status of 'complete' / 'active' / 'locked'. Modules unlock sequentially:
    the first module that isn't 100% complete is 'active', everything after
    it is 'locked', everything before it is 'complete'."""
    modules = career_path.modules  # already ordered by Module.number
    result = []
    reached_active = False

    for module in modules:
        lesson_ids = [l.id for l in module.lessons]
        total = len(lesson_ids)
        completed_ids = _completed_lesson_ids(user.id, lesson_ids)
        completed = len(completed_ids)
        percent = round((completed / total) * 100) if total else 100

        if not reached_active:
            if percent >= 100:
                status = "complete"
            else:
                status = "active"
                reached_active = True
        else:
            status = "locked"

        result.append({
            "module": module,
            "percent": percent,
            "lessons_total": total,
            "lessons_completed": completed,
            "completed_lesson_ids": completed_ids,
            "status": status,
        })

    return result


def get_current_lesson(user, career_path):
    """First not-yet-completed lesson, in module/lesson order. None if the
    whole career path is finished (or has no lessons yet)."""
    modules_progress = get_modules_with_progress(user, career_path)
    for entry in modules_progress:
        if entry["status"] == "locked":
            continue
        for lesson in entry["module"].lessons:
            if lesson.id not in entry["completed_lesson_ids"]:
                return lesson, entry["module"]
    return None, None


def get_dashboard_stats(user, roadmap):
    """Roadmap progress %, hours invested, and projects shipped — all
    computed from real progress rows rather than hardcoded numbers."""
    career_path = roadmap.career_path

    all_lesson_ids = [
        lesson.id for module in career_path.modules for lesson in module.lessons
    ]
    completed_rows = UserLessonProgress.query.filter(
        UserLessonProgress.user_id == user.id,
        UserLessonProgress.lesson_id.in_(all_lesson_ids),
        UserLessonProgress.completed.is_(True),
    ).all() if all_lesson_ids else []

    total_lessons = len(all_lesson_ids)
    completed_lesson_count = len(completed_rows)
    progress_percent = round((completed_lesson_count / total_lessons) * 100) if total_lessons else 0

    completed_lesson_ids = {row.lesson_id for row in completed_rows}
    minutes_invested = sum(
        lesson.estimated_minutes
        for module in career_path.modules
        for lesson in module.lessons
        if lesson.id in completed_lesson_ids
    )
    hours_invested = round(minutes_invested / 60, 1)

    project_ids = [p.id for p in career_path.projects]
    projects_shipped = UserProjectProgress.query.filter(
        UserProjectProgress.user_id == user.id,
        UserProjectProgress.project_id.in_(project_ids),
        UserProjectProgress.status == UserProjectProgress.STATUS_COMPLETE,
    ).count() if project_ids else 0

    return {
        "progress_percent": progress_percent,
        "hours_invested": hours_invested,
        "projects_shipped": projects_shipped,
        "projects_total": len(project_ids),
    }