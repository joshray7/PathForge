import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base config. Values pulled from environment variables — never hard-code secrets here."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

    # Neon Postgres connection string, e.g.:
    # postgresql://user:password@ep-xxxx.neon.tech/pathforge?sslmode=require
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///pathforge_dev.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION_DAYS = 30


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "testing-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = True  # deliberately ON — we want tests to prove CSRF actually works
    GEMINI_API_KEY = ""  # force the fallback path — tests should never hit the real API


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}