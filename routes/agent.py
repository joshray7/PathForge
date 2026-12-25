from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from services import agent_service

agent_bp = Blueprint("agent", __name__, url_prefix="/api/agent")


@agent_bp.route("/careers/search")
@login_required
def search_careers():
    query = request.args.get("q", "")
    return jsonify(agent_service.search_careers_for_agent(query))


@agent_bp.route("/careers/<slug>/roadmap")
@login_required
def career_roadmap(slug):
    return jsonify(agent_service.get_career_roadmap_for_agent(slug))


@agent_bp.route("/progress")
@login_required
def progress():
    return jsonify(agent_service.get_user_progress_for_agent(current_user))


@agent_bp.route("/next-action")
@login_required
def next_action():
    return jsonify(agent_service.get_next_recommended_action_for_agent(current_user))


@agent_bp.route("/projects/search")
@login_required
def projects_search():
    skill = request.args.get("skill")
    difficulty = request.args.get("difficulty")
    return jsonify(agent_service.find_projects_for_agent(current_user, skill, difficulty))


@agent_bp.route("/lessons/<int:lesson_id>/resources")
@login_required
def lesson_resources(lesson_id):
    return jsonify(agent_service.get_learning_resources_for_agent(lesson_id))


@agent_bp.route("/roadmap/projects", methods=["POST"])
@login_required
def add_project():
    data = request.get_json(silent=True) or {}
    project_id = data.get("project_id")
    if not isinstance(project_id, int):
        return jsonify({"success": False, "error": "project_id (integer) is required."}), 400
    return jsonify(agent_service.add_project_to_roadmap_for_agent(current_user, project_id))


@agent_bp.route("/lessons/<int:lesson_id>/complete", methods=["POST"])
@login_required
def complete_lesson(lesson_id):
    return jsonify(agent_service.mark_lesson_complete_for_agent(current_user, lesson_id))