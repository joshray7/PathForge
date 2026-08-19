from datetime import datetime, timezone

from extensions import db


class Roadmap(db.Model):
    __tablename__ = "roadmaps"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    career_path_id = db.Column(db.Integer, db.ForeignKey("career_paths.id"), nullable=False)

    goal = db.Column(db.String(120), nullable=False)             # e.g. "Land my first developer role"
    experience_level = db.Column(db.String(60), nullable=False)  # e.g. "Complete beginner"
    weekly_hours = db.Column(db.String(30), nullable=False)      # e.g. "6-10 hours"

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def progress_percent(self):
        """% of this career path's lessons the user has completed."""
        from models.career import Lesson
        from models.progress import UserLessonProgress

        total = (
            Lesson.query.join(Lesson.module)
            .filter_by(career_path_id=self.career_path_id)
            .count()
        )
        if total == 0:
            return 0

        completed = (
            UserLessonProgress.query.join(UserLessonProgress.lesson)
            .join(Lesson.module)
            .filter(
                UserLessonProgress.user_id == self.user_id,
                UserLessonProgress.completed.is_(True),
            )
            .count()
        )
        return round((completed / total) * 100)

    def __repr__(self):
        return f"<Roadmap user={self.user_id} career={self.career_path_id}>"