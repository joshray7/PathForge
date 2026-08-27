from tests.conftest import csrf_token


def _signup_and_create_roadmap(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={"name": "Josh", "email": "josh@test.com", "password": "testpass123", "csrf_token": t})

    r = client.get("/get-started")
    t = csrf_token(r.data)
    client.post("/get-started", data={
        "career_path": "software-engineer", "goal": "Land my first developer role",
        "experience_level": "Complete beginner", "weekly_hours": "6-10 hours", "csrf_token": t,
    })


def test_mentor_falls_back_without_an_api_key(client):
    """TestingConfig has no GEMINI_API_KEY set, so every reply should be the
    canned fallback text — this proves the product still works with zero API
    access, which matters for anyone testing without their own key."""
    _signup_and_create_roadmap(client)

    r = client.get("/mentor")
    t = csrf_token(r.data)
    r = client.post("/mentor",
        data={"message": "What should I focus on this week?", "csrf_token": t},
        headers={"X-Requested-With": "XMLHttpRequest"})

    assert r.status_code == 200
    data = r.get_json()
    assert "one clear action this week" in data["reply"]


def test_mentor_messages_are_saved_to_the_conversation(client):
    _signup_and_create_roadmap(client)

    r = client.get("/mentor")
    t = csrf_token(r.data)
    client.post("/mentor",
        data={"message": "Help me choose my next project", "csrf_token": t},
        headers={"X-Requested-With": "XMLHttpRequest"})

    r = client.get("/mentor")
    assert b"Help me choose my next project" in r.data


def test_mentor_rate_limit_returns_json_not_html(client):
    """Proves the 30/hour limit fires AND that hitting it during a fetch()
    call returns parseable JSON instead of a full HTML error page."""
    _signup_and_create_roadmap(client)

    for _ in range(30):
        r = client.get("/mentor")
        t = csrf_token(r.data)
        client.post("/mentor", data={"message": "x", "csrf_token": t},
                     headers={"X-Requested-With": "XMLHttpRequest"})

    r = client.get("/mentor")
    t = csrf_token(r.data)
    r = client.post("/mentor", data={"message": "over the limit", "csrf_token": t},
                     headers={"X-Requested-With": "XMLHttpRequest"})

    assert r.status_code == 429
    data = r.get_json()
    assert data is not None
    assert "reply" in data