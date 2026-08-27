"""One-time: adds resources to lessons that already exist in the database.
seed.py skips careers it's already seeded, so this fills the gap without
touching any user's progress. Safe to run more than once."""

from app import create_app
from extensions import db
from models.career import Lesson
from seed import CAREERS

app = create_app()
with app.app_context():
    updated = 0
    for career_data in CAREERS:
        for lessons in career_data["lessons_by_module"].values():
            for title, _desc, _minutes, resources in lessons:
                lesson = Lesson.query.filter_by(title=title).first()
                if lesson and not lesson.resources:
                    lesson.resources = resources
                    updated += 1

    db.session.commit()
    print(f"Updated {updated} lesson(s) with resources.")