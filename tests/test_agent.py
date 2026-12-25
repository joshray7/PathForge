from tests.conftest import csrf_token, signup_and_verify


def _create_roadmap(client, career_slug="software-engineer"):
    r = client.get("/get-started")
    t = csrf_token(r.data)
    client.post("/get-started", data={
        "career_path": career_slug, "goal": "Land my first developer role",
        "experience_level": "Complete beginner", "weekly_hours": "6-10 hours", "csrf_token": t,
    })


def _csrf_header(client):
    """Write endpoints need the CSRF token as a header, not a form field —
    that's how webmcp.js sends it (see static/js/webmcp.js)."""
    r = client.get("/")
    import re
    match = re.search(r'name="csrf-token" content="([^"]+)"', r.get_data(as_text=True))
    return {"X-CSRFToken": match.group(1)}


# ---------- Authentication ----------

def test_unauthenticated_agent_calls_are_blocked(client):
    r = client.get("/api/agent/progress", follow_redirects=False)
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


# ---------- Read tools ----------

def test_search_careers_finds_seeded_career(client):
    signup_and_verify(client)
    r = client.get("/api/agent/careers/search?q=software")
    data = r.get_json()
    assert data["success"] is True
    assert any(c["name"] == "Software Engineer" for c in data["careers"])


def test_get_career_roadmap_returns_structured_modules(client):
    signup_and_verify(client)
    r = client.get("/api/agent/careers/software-engineer/roadmap")
    data = r.get_json()
    assert data["success"] is True
    assert data["modules"][0]["title"] == "Foundations"
    assert len(data["modules"][0]["lessons"]) > 0


def test_get_career_roadmap_unknown_slug_returns_structured_error(client):
    signup_and_verify(client)
    r = client.get("/api/agent/careers/not-a-real-career/roadmap")
    data = r.get_json()
    assert data["success"] is False
    assert "suggested_action" in data


def test_get_user_progress_without_roadmap_returns_structured_error(client):
    signup_and_verify(client)
    r = client.get("/api/agent/progress")
    data = r.get_json()
    assert data["success"] is False
    assert data["error"] == "No active roadmap found"


def test_get_user_progress_reflects_real_roadmap(client):
    signup_and_verify(client)
    _create_roadmap(client)
    r = client.get("/api/agent/progress")
    data = r.get_json()
    assert data["success"] is True
    assert data["career"] == "Software Engineer"
    assert data["progress_percent"] == 0


def test_get_next_recommended_action_returns_first_lesson(client):
    signup_and_verify(client)
    _create_roadmap(client)
    r = client.get("/api/agent/next-action")
    data = r.get_json()
    assert data["type"] == "lesson"
    assert data["title"] == "Choose your developer environment"


def test_find_projects_returns_seeded_projects(client):
    signup_and_verify(client)
    _create_roadmap(client)
    r = client.get("/api/agent/projects/search")
    data = r.get_json()
    assert data["success"] is True
    assert len(data["projects"]) > 0


def test_get_learning_resources_returns_real_curated_links(client):
    signup_and_verify(client)
    r = client.get("/api/agent/lessons/1/resources")
    data = r.get_json()
    assert data["success"] is True
    assert len(data["resources"]) > 0
    assert "url" in data["resources"][0]


# ---------- Write tools ----------

def test_add_project_requires_csrf_token(client):
    signup_and_verify(client)
    _create_roadmap(client)
    r = client.post("/api/agent/roadmap/projects", json={"project_id": 1})
    assert r.status_code == 400


def test_add_project_to_roadmap_succeeds_and_updates_progress(client):
    signup_and_verify(client)
    _create_roadmap(client)
    headers = _csrf_header(client)

    r = client.get("/api/agent/projects/search")
    project_id = r.get_json()["projects"][0]["id"]

    r = client.post("/api/agent/roadmap/projects", json={"project_id": project_id}, headers=headers)
    data = r.get_json()
    assert data["success"] is True

    r = client.get("/api/agent/progress")
    assert data["project"]["title"] in client.get("/api/agent/progress").get_json()["active_projects"]


def test_add_project_rejects_malformed_input(client):
    signup_and_verify(client)
    _create_roadmap(client)
    headers = _csrf_header(client)
    r = client.post("/api/agent/roadmap/projects", json={"project_id": "not-a-number"}, headers=headers)
    assert r.status_code == 400


def test_mark_lesson_complete_updates_real_progress(client):
    signup_and_verify(client)
    _create_roadmap(client)
    headers = _csrf_header(client)

    r = client.post("/api/agent/lessons/1/complete", headers=headers)
    data = r.get_json()
    assert data["success"] is True
    assert data["progress_percent"] > 0


def test_mark_lesson_complete_respects_sequential_unlocking(client, app):
    """The agent must not be able to bypass the same module-lock rule the
    regular UI enforces — completing a lesson in a locked module should
    fail with a structured error, not silently succeed."""
    signup_and_verify(client)
    _create_roadmap(client)
    headers = _csrf_header(client)

    from models.career import Module, Lesson
    with app.app_context():
        module2 = Module.query.filter_by(number=2).first()
        locked_lesson = Lesson.query.filter_by(module_id=module2.id).first()
        locked_lesson_id = locked_lesson.id

    r = client.post(f"/api/agent/lessons/{locked_lesson_id}/complete", headers=headers)
    data = r.get_json()
    assert data["success"] is False
    assert "locked" in data["error"].lower()


# ---------- User isolation ----------

def test_second_user_cannot_see_first_users_progress(client):
    """One client, explicit logout between users — the standard way to
    simulate two separate people in the same test."""
    signup_and_verify(client, email="josh@test.com", name="Josh")
    _create_roadmap(client)
    headers = _csrf_header(client)

    r = client.get("/api/agent/projects/search")
    project_id = r.get_json()["projects"][0]["id"]
    client.post("/api/agent/roadmap/projects", json={"project_id": project_id}, headers=headers)

    client.get("/logout")
    signup_and_verify(client, email="ada@test.com", name="Ada")

    r = client.get("/api/agent/progress")
    data = r.get_json()
    assert data["success"] is False  # Ada has no roadmap of her own
    assert "Josh" not in str(data)