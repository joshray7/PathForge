import requests
from flask import current_app

GEMINI_MODEL = "gemini-3.5-flash"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

MENTOR_SYSTEM_PROMPT_TEMPLATE = """You are the AI Mentor inside PathForge, a career roadmap platform for self-taught \
learners and career switchers. You are talking to {name}.

Their current situation:
- Career path: {career_name}
- Main goal: {goal}
- Experience level: {experience_level}
- Weekly time available: {weekly_hours}
- Roadmap progress: {progress_percent}% complete
- Current module: {current_module}
- Current lesson: {current_lesson}
- Projects shipped: {projects_shipped}/{projects_total}
- Completed projects: {completed_projects}

Answer practically and specifically, referencing their actual progress above rather than generic advice. \
Prioritize a concrete next action over motivational language. Keep responses focused — under 120 words unless \
they explicitly ask for more depth."""


def _build_system_prompt(user, roadmap):
    from services.roadmap_service import get_dashboard_stats, get_current_lesson
    from models.progress import UserProjectProgress

    career = roadmap.career_path
    stats = get_dashboard_stats(user, roadmap)
    current_lesson, current_module = get_current_lesson(user, career)

    completed_projects = [
        p.project.title for p in user.project_progress
        if p.status == UserProjectProgress.STATUS_COMPLETE and p.project.career_path_id == career.id
    ]

    return MENTOR_SYSTEM_PROMPT_TEMPLATE.format(
        name=user.name,
        career_name=career.name,
        goal=roadmap.goal,
        experience_level=roadmap.experience_level,
        weekly_hours=roadmap.weekly_hours,
        progress_percent=stats["progress_percent"],
        current_module=current_module.title if current_module else "All modules complete",
        current_lesson=current_lesson.title if current_lesson else "None — every lesson is done",
        projects_shipped=stats["projects_shipped"],
        projects_total=stats["projects_total"],
        completed_projects=", ".join(completed_projects) if completed_projects else "None yet",
    )


def get_mentor_reply(user, roadmap, conversation_history, user_message):
    """conversation_history: MentorMessage rows BEFORE this turn's user_message.
    Returns the mentor's reply text. Falls back to a canned response on any
    missing key, network error, or unexpected API shape — the product should
    never hard-fail just because the AI call didn't go through."""
    api_key = current_app.config.get("GEMINI_API_KEY")
    if not api_key:
        return _fallback_reply(user_message)

    try:
        system_prompt = _build_system_prompt(user, roadmap)

        contents = []
        for msg in conversation_history:
            role = "user" if msg.role == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg.content}]})
        contents.append({"role": "user", "parts": [{"text": user_message}]})

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": 400, "temperature": 0.7},
        }

        response = requests.post(
            GEMINI_URL,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    except Exception as exc:
        current_app.logger.warning(f"Gemini mentor call failed, using fallback: {exc}")
        return _fallback_reply(user_message)


def _fallback_reply(user_message):
    """Demo responses so the mentor still feels useful with no API key configured
    or if the live call fails — matches the spec's 'action over fluff' tone."""
    lowered = user_message.lower()

    if "focus" in lowered or "this week" in lowered:
        return (
            "You don't need another course right now. Open your roadmap, finish the "
            "lesson you're currently on, and ship one small piece of it publicly — "
            "even a rough GitHub commit counts. That's your one clear action this week."
        )
    if "project" in lowered:
        return (
            "Pick the project one tier above what you've already shipped — not two. "
            "Check your Projects page for the next unstarted one in your career path "
            "and start it today, even before you feel fully ready."
        )
    if "portfolio" in lowered:
        return (
            "Your portfolio doesn't need more projects — it needs better explanations. "
            "Go back to your most recent shipped project and add a short README: what "
            "it does, what you learned, and one screenshot."
        )
    if "stuck" in lowered or "review" in lowered or "plan" in lowered:
        return (
            "Being stuck usually means the next step is too big. Open your current "
            "module, pick the smallest lesson in it, and finish just that one today. "
            "Momentum comes from small wins, not big plans."
        )

    return (
        "Here's a concrete starting point: check your dashboard for the lesson you're "
        "currently on and finish it today. Small, consistent progress beats big plans "
        "you don't follow through on."
    )