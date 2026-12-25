"""One-time: adds resources to lessons that already exist in the database.
seed.py skips careers it's already seeded, so this fills the gap without
touching any user's progress. Safe to run more than once."""

from app import create_app
import os
from flask import Flask

from config import config_by_name
from extensions import db, login_manager, csrf, migrate, limiter, mail


def create_app(env=None):
    env = env or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name[env])

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    mail.init_app(app)

    if env == "production":
        if app.config["SECRET_KEY"] == "dev-only-change-me":
            raise RuntimeError("SECRET_KEY is not set — set it in your environment before deploying.")
        if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
            raise RuntimeError("DATABASE_URL is not set — production needs a real Postgres connection string.")

    # Models must be imported after db.init_app so they register on the metadata,
    # and BEFORE migrate.init_app so Flask-Migrate can see them for autogenerate.
    from models import user, career, roadmap, progress, project, mentor  # noqa: F401

    migrate.init_app(app, db)

    @login_manager.user_loader
    def load_user(user_id):
        from models.user import User
        return User.query.get(int(user_id))

    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.agent import agent_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(agent_bp)

    from flask import render_template, request, jsonify

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def rate_limited(e):
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"reply": "You're sending messages a bit fast — wait a minute and try again."}), 429
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()  # clear any broken transaction so the error page itself can query
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    create_app().run(debug=True)