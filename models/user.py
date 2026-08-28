from datetime import datetime, timezone, date, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    streak_count = db.Column(db.Integer, default=0)
    last_active_date = db.Column(db.Date, nullable=True)
    email_verified = db.Column(db.Boolean, nullable=False, default=False)

    # Relationships
    roadmaps = db.relationship("Roadmap", backref="user", lazy=True, cascade="all, delete-orphan")
    lesson_progress = db.relationship("UserLessonProgress", backref="user", lazy=True, cascade="all, delete-orphan")
    project_progress = db.relationship("UserProjectProgress", backref="user", lazy=True, cascade="all, delete-orphan")
    mentor_conversations = db.relationship("MentorConversation", backref="user", lazy=True, cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def update_streak(self):
        """Call once per dashboard visit. Increments on a new consecutive day,
        resets if a day was missed, no-ops if already counted today."""
        today = date.today()
        if self.last_active_date == today:
            return
        if self.last_active_date == today - timedelta(days=1):
            self.streak_count = (self.streak_count or 0) + 1
        else:
            self.streak_count = 1
        self.last_active_date = today

    @property
    def active_roadmap(self):
        """Most recently created roadmap — the one driving the dashboard."""
        from models.roadmap import Roadmap
        return (
            Roadmap.query.filter_by(user_id=self.id)
            .order_by(Roadmap.created_at.desc())
            .first()
        )

    def __repr__(self):
        return f"<User {self.email}>"