import os
from flask import Flask

from config import config_by_name
from extensions import db, login_manager


def create_app(env=None):
    env = env or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name[env])

    db.init_app(app)
    login_manager.init_app(app)

    if env == "production":
        if app.config["SECRET_KEY"] == "dev-only-change-me":
            raise RuntimeError("SECRET_KEY is not set — set it in your environment before deploying.")
        if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
            raise RuntimeError("DATABASE_URL is not set — production needs a real Postgres connection string.")

    # Models must be imported after db.init_app so they register on the metadata
    from models import user, career, roadmap, progress, project, mentor  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        from models.user import User
        return User.query.get(int(user_id))

    from routes.main import main_bp
    from routes.auth import auth_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    from flask import render_template

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()  # clear any broken transaction so the error page itself can query
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)