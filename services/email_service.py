from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app, url_for
from flask_mail import Message

from extensions import mail

VERIFY_SALT = "email-verify"  # namespaces this serializer so the same SECRET_KEY
                               # can't be reused to forge tokens for something else
TOKEN_MAX_AGE_SECONDS = 86400  # 24 hours


def generate_verification_token(email):
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.dumps(email, salt=VERIFY_SALT)


def verify_token(token, max_age=TOKEN_MAX_AGE_SECONDS):
    """Returns the email the token was issued for, or None if it's invalid
    OR expired — the caller doesn't need to tell those apart, both mean
    'this link no longer works, offer to resend.'"""
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    try:
        return serializer.loads(token, salt=VERIFY_SALT, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None


def send_verification_email(user):
    """Sends the verification link. Never raises — a failed send shouldn't
    break signup or resend; the person can always try 'resend' again."""
    token = generate_verification_token(user.email)
    verify_url = url_for("auth.verify_email", token=token, _external=True)

    message = Message(
        subject="Verify your PathForge email",
        recipients=[user.email],
        body=(
            f"Hi {user.name},\n\n"
            f"Confirm your email to start building your roadmap:\n{verify_url}\n\n"
            f"This link expires in 24 hours.\n\n— PathForge"
        ),
    )
    try:
        mail.send(message)
        return True
    except Exception as exc:
        current_app.logger.warning(f"Failed to send verification email to {user.email}: {exc}")
        return False