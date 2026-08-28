from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort, jsonify
from flask_login import login_required, current_user

from extensions import db, limiter
from flask_limiter.util import get_remote_address
from models.career import CareerPath, Module, Lesson
from models.roadmap import Roadmap
from models.progress import UserLessonProgress, UserProjectProgress
from models.mentor import MentorConversation, MentorMessage
from services.roadmap_service import get_modules_with_progress, get_current_lesson, get_dashboard_stats
from services.mentor_service import get_mentor_reply

main_bp = Blueprint("main", __name__)


@main_bp.before_request
def require_email_verification():
    if request.endpoint == "main.home":
        return
    if current_user.is_authenticated and not current_user.email_verified:
        flash("Please verify your email before continuing.", "info")
        return redirect(url_for("auth.verify_notice"))

CAREER_GOALS = [
    "Land my first developer role",
    "Build a strong portfolio",
    "Change careers with confidence",
    "Become job-ready in six months",
]

EXPERIENCE_LEVELS = [
    "Complete beginner",
    "I know the basics",
    "I have built a few projects",
    "I am preparing for jobs",
]

WEEKLY_HOURS = ["3-5 hours", "6-10 hours", "11-15 hours", "15+ hours"]


@main_bp.route("/")
def home():
    careers = CareerPath.query.filter_by(is_available=True).all()
    return render_template("landing.html", careers=careers)


@main_bp.route("/get-started", methods=["GET", "POST"])
@login_required
def roadmap_setup():
    careers = CareerPath.query.filter_by(is_available=True).all()
    unavailable_names = [c.name for c in CareerPath.query.filter_by(is_available=False).all()]

    # Pre-select whatever career the user picked on the landing page / signup, if any
    preselected_slug = None
    selected_name = session.get("selected_career")
    if selected_name:
        match = CareerPath.query.filter_by(name=selected_name).first()
        preselected_slug = match.slug if match else None

    if request.method == "POST":
        career_slug = request.form.get("career_path")
        goal = request.form.get("goal")
        experience_level = request.form.get("experience_level")
        weekly_hours = request.form.get("weekly_hours")

        career = CareerPath.query.filter_by(slug=career_slug).first()

        error = None
        if not career:
            error = "Please choose a career direction."
        elif goal not in CAREER_GOALS:
            error = "Please choose a valid goal."
        elif experience_level not in EXPERIENCE_LEVELS:
            error = "Please choose a valid experience level."
        elif weekly_hours not in WEEKLY_HOURS:
            error = "Please choose your weekly availability."

        if error:
            flash(error, "error")
            return render_template(
                "roadmap_setup.html", careers=careers, preselected_slug=career_slug, unavailable_names=unavailable_names,
                goals=CAREER_GOALS, experience_levels=EXPERIENCE_LEVELS, weekly_hours_options=WEEKLY_HOURS,
                selected_goal=goal, selected_experience=experience_level, selected_hours=weekly_hours,
            )

        roadmap = Roadmap(
            user_id=current_user.id,
            career_path_id=career.id,
            goal=goal,
            experience_level=experience_level,
            weekly_hours=weekly_hours,
        )
        db.session.add(roadmap)
        db.session.commit()

        session.pop("selected_career", None)
        return redirect(url_for("main.dashboard"))

    return render_template(
        "roadmap_setup.html", careers=careers, preselected_slug=preselected_slug, unavailable_names=unavailable_names,
        goals=CAREER_GOALS, experience_levels=EXPERIENCE_LEVELS, weekly_hours_options=WEEKLY_HOURS,
    )


def _require_active_roadmap():
    """Shared guard: several pages assume the user has finished onboarding."""
    roadmap = current_user.active_roadmap
    if roadmap is None:
        flash("Let's set up your roadmap first.", "info")
        return None
    return roadmap


@main_bp.route("/dashboard")
@login_required
def dashboard():
    roadmap = _require_active_roadmap()
    if roadmap is None:
        return redirect(url_for("main.roadmap_setup"))

    current_user.update_streak()
    db.session.commit()

    career_path = roadmap.career_path
    stats = get_dashboard_stats(current_user, roadmap)
    modules_progress = get_modules_with_progress(current_user, career_path)
    current_lesson, current_module = get_current_lesson(current_user, career_path)

    recommended_projects = career_path.projects[:2]

    return render_template(
        "dashboard.html",
        active_nav="overview",
        roadmap=roadmap,
        career_path=career_path,
        stats=stats,
        modules_progress=modules_progress,
        current_lesson=current_lesson,
        current_module=current_module,
        recommended_projects=recommended_projects,
        today=date.today(),
    )


@main_bp.route("/roadmap")
@login_required
def roadmap():
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))

    career_path = rm.career_path
    modules_progress = get_modules_with_progress(current_user, career_path)

    return render_template(
        "roadmap.html",
        active_nav="roadmap",
        roadmap=rm,
        career_path=career_path,
        modules_progress=modules_progress,
    )


@main_bp.route("/roadmap/module/<int:module_id>")
@login_required
def module_detail(module_id):
    module = Module.query.get_or_404(module_id)
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))
    if module.career_path_id != rm.career_path_id:
        abort(404)

    modules_progress = get_modules_with_progress(current_user, rm.career_path)
    entry = next(m for m in modules_progress if m["module"].id == module.id)

    if entry["status"] == "locked":
        flash("Finish the current module first to unlock this one.", "info")
        return redirect(url_for("main.roadmap"))

    return render_template(
        "module.html",
        active_nav="roadmap",
        module=module,
        entry=entry,
        roadmap=rm,
    )


@main_bp.route("/roadmap/lesson/<int:lesson_id>", methods=["GET", "POST"])
@login_required
def lesson_detail(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    module = lesson.module
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))
    if module.career_path_id != rm.career_path_id:
        abort(404)

    progress = UserLessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()

    if request.method == "POST":
        if progress is None:
            progress = UserLessonProgress(user_id=current_user.id, lesson_id=lesson.id)
            db.session.add(progress)
        progress.mark_complete()
        db.session.commit()
        flash(f'"{lesson.title}" marked complete.', "info")
        return redirect(url_for("main.module_detail", module_id=module.id))

    return render_template(
        "lesson.html",
        active_nav="roadmap",
        lesson=lesson,
        module=module,
        roadmap=rm,
        completed=bool(progress and progress.completed),
    )


@main_bp.route("/projects")
@login_required
def projects():
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))

    career_path = rm.career_path
    progress_rows = UserProjectProgress.query.filter(
        UserProjectProgress.user_id == current_user.id,
        UserProjectProgress.project_id.in_([p.id for p in career_path.projects]),
    ).all()
    progress_by_project = {row.project_id: row for row in progress_rows}

    projects_with_status = [
        {"project": p, "status": progress_by_project[p.id].status if p.id in progress_by_project else UserProjectProgress.STATUS_AVAILABLE}
        for p in career_path.projects
    ]

    return render_template(
        "projects.html",
        active_nav="projects",
        career_path=career_path,
        projects_with_status=projects_with_status,
    )


@main_bp.route("/projects/<int:project_id>/start", methods=["POST"])
@login_required
def project_start(project_id):
    progress = UserProjectProgress.query.filter_by(user_id=current_user.id, project_id=project_id).first()
    if progress is None:
        progress = UserProjectProgress(user_id=current_user.id, project_id=project_id, status=UserProjectProgress.STATUS_IN_PROGRESS)
        db.session.add(progress)
    else:
        progress.status = UserProjectProgress.STATUS_IN_PROGRESS
    db.session.commit()
    return redirect(url_for("main.projects"))


@main_bp.route("/projects/<int:project_id>/complete", methods=["POST"])
@login_required
def project_complete(project_id):
    progress = UserProjectProgress.query.filter_by(user_id=current_user.id, project_id=project_id).first()
    if progress is None:
        progress = UserProjectProgress(user_id=current_user.id, project_id=project_id)
        db.session.add(progress)
    progress.status = UserProjectProgress.STATUS_COMPLETE
    db.session.commit()
    flash("Project marked complete — nice work.", "info")
    return redirect(url_for("main.projects"))


MENTOR_PROMPT_CHIPS = [
    "What should I focus on this week?",
    "Help me choose my next project",
    "Review my learning plan",
    "How can I improve my portfolio?",
    "I feel stuck. What should I do next?",
]


def mentor_rate_limit_key():
    """Key by logged-in user, not IP — the goal is stopping one account
    from running up Gemini costs, not throttling a whole shared network."""
    return f"user:{current_user.id}" if current_user.is_authenticated else get_remote_address()


@main_bp.route("/mentor", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per hour", key_func=mentor_rate_limit_key, methods=["POST"])
def mentor():
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))

    conversation = (
        MentorConversation.query.filter_by(user_id=current_user.id)
        .order_by(MentorConversation.created_at.desc())
        .first()
    )
    if conversation is None:
        conversation = MentorConversation(user_id=current_user.id)
        db.session.add(conversation)
        db.session.commit()

    if request.method == "POST":
        user_message = request.form.get("message", "").strip()
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
        reply_text = None

        if user_message:
            history_before = list(conversation.messages)  # snapshot before adding this turn

            db.session.add(MentorMessage(
                conversation_id=conversation.id, role=MentorMessage.ROLE_USER, content=user_message,
            ))
            db.session.commit()

            reply_text = get_mentor_reply(current_user, rm, history_before, user_message)

            db.session.add(MentorMessage(
                conversation_id=conversation.id, role=MentorMessage.ROLE_MENTOR, content=reply_text,
            ))
            db.session.commit()

        if is_ajax:
            return jsonify({"reply": reply_text})
        return redirect(url_for("main.mentor"))

    return render_template(
        "mentor.html",
        active_nav="mentor",
        conversation=conversation,
        prompt_chips=MENTOR_PROMPT_CHIPS,
    )


@main_bp.route("/profile")
@login_required
def profile():
    rm = _require_active_roadmap()
    if rm is None:
        return redirect(url_for("main.roadmap_setup"))

    career_path = rm.career_path
    stats = get_dashboard_stats(current_user, rm)
    modules_progress = get_modules_with_progress(current_user, career_path)
    completed_modules = sum(1 for entry in modules_progress if entry["status"] == "complete")

    completed_projects = [
        p.project for p in current_user.project_progress
        if p.status == UserProjectProgress.STATUS_COMPLETE and p.project.career_path_id == career_path.id
    ]

    skills_practised = set(career_path.core_skills)
    for project in completed_projects:
        skills_practised.update(project.skills)

    return render_template(
        "profile.html",
        active_nav="profile",
        roadmap=rm,
        career_path=career_path,
        stats=stats,
        completed_modules=completed_modules,
        total_modules=len(modules_progress),
        skills_practised=sorted(skills_practised),
        completed_projects=completed_projects,
    )

@main_bp.route("/profile/delete", methods=["POST"])
@login_required
def delete_account():
    """Delete the current user's account and all associated data."""
    user = current_user

    # Delete related data first due to foreign key constraints
    UserLessonProgress.query.filter_by(user_id=user.id).delete()
    UserProjectProgress.query.filter_by(user_id=user.id).delete()
    MentorMessage.query.filter(MentorMessage.conversation.has(user_id=user.id)).delete(synchronize_session=False)
    MentorConversation.query.filter_by(user_id=user.id).delete()
    Roadmap.query.filter_by(user_id=user.id).delete()

    # Finally, delete the user
    db.session.delete(user)
    db.session.commit()

    flash("Your account and all associated data have been deleted.", "info")
    return redirect(url_for("main.home"))

@main_bp.route("/profile/delete-confirmation")
@login_required
def delete_account_confirmation():
    """Render a confirmation page before deleting the account."""
    return render_template("profile_delete_confirmation.html", active_nav="profile")

@main_bp.route("/profile/delete-cancel", methods=["POST"])
@login_required 
def cancel_account_deletion():
    """Cancel the account deletion process and redirect to the profile page."""
    flash("Account deletion canceled.", "info")
    return redirect(url_for("main.profile"))

@main_bp.route("/privacy")
def privacy():
    return render_template("privacy.html", active_nav="privacy")

@main_bp.route("/terms")
def terms():
    return render_template("terms.html", active_nav="terms")

@main_bp.route("/contact")
def contact():
    return render_template("contact.html", active_nav="contact")