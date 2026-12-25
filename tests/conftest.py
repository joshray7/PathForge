import re
import pytest

from app import create_app
from extensions import db, limiter


def _seed_software_engineer():
    """Reuses the real CAREERS/ROADMAP_MODULES data from seed.py — so tests
    exercise the same content real users see, instead of a fake duplicate
    that could drift out of sync with it."""
    from seed import CAREERS, ROADMAP_MODULES
    from models.career import CareerPath, Module, Lesson
    from models.project import Project

    career_data = next(c for c in CAREERS if c["slug"] == "software-engineer")
    career = CareerPath(
        slug=career_data["slug"], name=career_data["name"],
        description=career_data["description"], icon=career_data["icon"],
        core_skills=career_data["core_skills"], is_available=True,
    )
    db.session.add(career)
    db.session.flush()

    for number, title, time_period, description in ROADMAP_MODULES:
        module = Module(career_path_id=career.id, number=number, title=title,
                         time_period=time_period, description=description)
        db.session.add(module)
        db.session.flush()

        lessons = career_data["lessons_by_module"].get(number, [])
        for lesson_number, (l_title, l_desc, l_minutes, l_resources) in enumerate(lessons, start=1):
            db.session.add(Lesson(module_id=module.id, number=lesson_number, title=l_title,
                                   description=l_desc, estimated_minutes=l_minutes, resources=l_resources))

    for title, difficulty, est_time, description, skills in career_data["projects"]:
        db.session.add(Project(career_path_id=career.id, title=title, difficulty=difficulty,
                                estimated_time=est_time, description=description, skills=skills))

    db.session.commit()


@pytest.fixture
def app():
    """Fresh app + in-memory database for every single test — no test can
    see another test's data, which is what keeps them reliable."""
    test_app = create_app("testing")

    with test_app.app_context():
        db.create_all()
        _seed_software_engineer()

        # The rate limiter's counters live on one shared object across the
        # whole app, not per-test — without resetting here, an earlier
        # test's login attempts would count toward this test's limit.
        limiter.storage.reset()

        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def csrf_token(html):
    """Every POST form needs a real token or Flask-WTF rejects it with 400 —
    this pulls the one the server just generated out of the page's HTML."""
    match = re.search(rb'name="csrf_token" value="([^"]+)"', html)
    return match.group(1).decode()


def signup_and_verify(client, email="josh@test.com", name="Josh"):
    """Signs up through the real form, then marks the account verified
    directly in the DB. Most tests care about what happens after
    verification (dashboard, roadmap, mentor) — the verification mechanism
    itself (tokens, expiry, resend) gets its own dedicated tests instead of
    every other test needing to route through a real token.

    No nested app_context here on purpose — the `app` fixture already keeps
    one active for the whole test, and opening a second one creates a
    separate session whose commit the already-in-use outer session won't
    see (its identity map still holds the pre-update User instance)."""
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": name, "email": email, "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    from models.user import User
    from extensions import db

    user = User.query.filter_by(email=email).first()
    user.email_verified = True
    db.session.commit()