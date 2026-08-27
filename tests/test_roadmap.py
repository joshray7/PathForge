from tests.conftest import csrf_token


def _signup_and_create_roadmap(client, email="josh@test.com"):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={"name": "Josh", "email": email, "password": "testpass123", "csrf_token": t})

    r = client.get("/get-started")
    t = csrf_token(r.data)
    client.post("/get-started", data={
        "career_path": "software-engineer", "goal": "Land my first developer role",
        "experience_level": "Complete beginner", "weekly_hours": "6-10 hours", "csrf_token": t,
    })


def test_dashboard_redirects_to_setup_without_a_roadmap(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={"name": "Josh", "email": "josh@test.com", "password": "testpass123", "csrf_token": t})

    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/get-started"


def test_second_module_is_locked_until_first_is_complete(client, app):
    from models.career import CareerPath, Module

    _signup_and_create_roadmap(client)

    with app.app_context():
        career = CareerPath.query.filter_by(slug="software-engineer").first()
        module2 = Module.query.filter_by(career_path_id=career.id, number=2).first()
        module2_id = module2.id

    # Directly visiting a locked module's URL should bounce back to the roadmap,
    # not just be visually hidden — this is the real security-style check.
    r = client.get(f"/roadmap/module/{module2_id}", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/roadmap"


def test_completing_all_lessons_in_a_module_unlocks_the_next(client, app):
    from models.career import CareerPath, Module, Lesson

    _signup_and_create_roadmap(client)

    with app.app_context():
        career = CareerPath.query.filter_by(slug="software-engineer").first()
        module1 = Module.query.filter_by(career_path_id=career.id, number=1).first()
        module2 = Module.query.filter_by(career_path_id=career.id, number=2).first()
        lesson_ids = [l.id for l in Lesson.query.filter_by(module_id=module1.id).order_by(Lesson.number).all()]
        module2_id = module2.id

    for lesson_id in lesson_ids:
        r = client.get(f"/roadmap/lesson/{lesson_id}")
        t = csrf_token(r.data)
        client.post(f"/roadmap/lesson/{lesson_id}", data={"csrf_token": t})

    # Module 2 should now be reachable — same URL that was blocked before
    r = client.get(f"/roadmap/module/{module2_id}", follow_redirects=False)
    assert r.status_code == 200


def test_dashboard_stats_reflect_completed_lessons(client, app):
    from models.career import CareerPath, Module, Lesson

    _signup_and_create_roadmap(client)

    with app.app_context():
        career = CareerPath.query.filter_by(slug="software-engineer").first()
        module1 = Module.query.filter_by(career_path_id=career.id, number=1).first()
        first_lesson = Lesson.query.filter_by(module_id=module1.id, number=1).first()
        lesson_id = first_lesson.id

    r = client.get("/dashboard")
    assert b"0%" in r.data  # nothing completed yet

    r = client.get(f"/roadmap/lesson/{lesson_id}")
    t = csrf_token(r.data)
    client.post(f"/roadmap/lesson/{lesson_id}", data={"csrf_token": t})

    r = client.get("/dashboard")
    assert b"0.0h" not in r.data  # hours-invested should now be nonzero