from flask import Blueprint, render_template, redirect, url_for, request, flash, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from urllib.parse import urlparse

from extensions import db, limiter
from models.user import User
from services.email_validation import is_valid_email_format, domain_can_receive_mail
from services.email_service import send_verification_email, verify_token

auth_bp = Blueprint("auth", __name__, url_prefix="/")


def _is_safe_redirect(target):
    """Only allow redirecting back to a relative, same-site path (open-redirect protection)."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and not parsed.scheme


@auth_bp.route("/signup", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    # Preserve a career chosen on the landing page while logged out
    selected_career = request.args.get("career") or session.get("selected_career")
    if selected_career:
        session["selected_career"] = selected_career

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = None
        if not name or not email or not password or not confirm_password:
            error = "Please fill in your name, email, and password."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm_password:
            error = "Passwords don't match."
        elif not is_valid_email_format(email):
            error = "That doesn't look like a valid email address."
        elif current_app.config.get("EMAIL_MX_CHECK_ENABLED", True) and not domain_can_receive_mail(email):
            error = "That email domain doesn't appear to be able to receive mail."
        elif User.query.filter_by(email=email).first():
            error = "An account with that email already exists."

        if error:
            flash(error, "error")
            return render_template("auth/signup.html", selected_career=selected_career, name=name, email=email)

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)

        sent = send_verification_email(user)
        if not sent:
            flash("Account created, but we couldn't send the verification email right now — try resending it.", "error")

        return redirect(url_for("auth.verify_notice"))

    return render_template("auth/signup.html", selected_career=selected_career)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    next_url = request.args.get("next")

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))
        next_url = request.form.get("next") or next_url

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash("Incorrect email or password.", "error")
            return render_template("auth/login.html", email=email, next=next_url)

        login_user(user, remember=remember)

        if next_url and _is_safe_redirect(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", next=next_url)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.home"))


@auth_bp.route("/verify-notice")
@login_required
def verify_notice():
    if current_user.email_verified:
        return redirect(url_for("main.roadmap_setup"))
    return render_template("auth/verify_notice.html")


@auth_bp.route("/resend-verification", methods=["POST"])
@login_required
@limiter.limit("3 per hour", key_func=lambda: f"user:{current_user.id}")
def resend_verification():
    if current_user.email_verified:
        return redirect(url_for("main.dashboard"))

    sent = send_verification_email(current_user)
    if sent:
        flash("Verification email resent — check your inbox.", "info")
    else:
        flash("Couldn't send the email right now. Try again in a moment.", "error")
    return redirect(url_for("auth.verify_notice"))


@auth_bp.route("/verify-email/<token>")
def verify_email(token):
    email = verify_token(token)

    if email is None:
        flash("That verification link is invalid or has expired.", "error")
        if current_user.is_authenticated:
            return redirect(url_for("auth.verify_notice"))
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(email=email).first()
    if user is None:
        flash("That verification link is invalid.", "error")
        return redirect(url_for("auth.login"))

    user.email_verified = True
    db.session.commit()
    flash("Email verified! Welcome to PathForge.", "info")

    if current_user.is_authenticated and current_user.id == user.id:
        return redirect(url_for("main.roadmap_setup"))
    return redirect(url_for("auth.login"))