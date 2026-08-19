from datetime import datetime, timezone

from extensions import db


class MentorConversation(db.Model):
    __tablename__ = "mentor_conversations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    messages = db.relationship(
        "MentorMessage", backref="conversation", lazy=True,
        cascade="all, delete-orphan", order_by="MentorMessage.created_at",
    )


class MentorMessage(db.Model):
    __tablename__ = "mentor_messages"

    ROLE_USER = "user"
    ROLE_MENTOR = "mentor"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("mentor_conversations.id"), nullable=False)

    role = db.Column(db.String(10), nullable=False)  # "user" or "mentor"
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))