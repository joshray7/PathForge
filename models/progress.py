from datetime import datetime, timezone

from extensions import db


class UserLessonProgress(db.Model):
    __tablename__ = "user_lesson_progress"
    __table_args__ = (db.UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id"), nullable=False)

    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    def mark_complete(self):
        self.completed = True
        self.completed_at = datetime.now(timezone.utc)


class UserProjectProgress(db.Model):
    __tablename__ = "user_project_progress"
    __table_args__ = (db.UniqueConstraint("user_id", "project_id", name="uq_user_project"),)

    STATUS_LOCKED = "locked"
    STATUS_AVAILABLE = "available"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETE = "complete"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)

    status = db.Column(db.String(20), default=STATUS_AVAILABLE)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))