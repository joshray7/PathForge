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
    EMAIL_MX_CHECK_ENABLED = True

    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 465))
    MAIL_USE_TLS = False
    MAIL_USE_SSL = True
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", os.environ.get("MAIL_USERNAME", ""))
    MAIL_DEBUG = os.environ.get("MAIL_DEBUG", "0") == "1"  # set MAIL_DEBUG=1 in .env to see the raw SMTP conversation in your terminal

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
    EMAIL_MX_CHECK_ENABLED = False  # tests shouldn't depend on real DNS resolution
    MAIL_SUPPRESS_SEND = True  # tests should never hit real SMTP either
    MAIL_DEFAULT_SENDER = "noreply@pathforge.test"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}