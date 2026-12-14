import os
import secrets
from dotenv import load_dotenv

load_dotenv()

_WEAK_SECRET_VALUES = {
    "dev",
    "secret",
    "changeme",
    "change-me",
    "change-this-to-a-long-random-secret-key",
    "opps-dev-secret-key-change-in-production",
}


def _normalize_database_url(raw_url: str | None, instance_path: str) -> str:
    """Return a SQLAlchemy-compatible database URI for PostgreSQL or SQLite."""
    if not raw_url or not raw_url.strip():
        os.makedirs(instance_path, exist_ok=True)
        db_file = os.path.join(instance_path, "opps.db")
        return f"sqlite:///{db_file}"

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+pg8000://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+pg8000://" + url[len("postgresql://"):]
    return url


def is_strong_secret_key(value: str | None) -> bool:
    """Validate that a secret key is non-placeholder and at least 32 characters."""
    if not value:
        return False
    cleaned = value.strip()
    if len(cleaned) < 32:
        return False
    if cleaned.lower() in _WEAK_SECRET_VALUES:
        return False
    return True


def _resolve_secret_key(instance_path: str, is_production: bool) -> str:
    """Require a strong SECRET_KEY in production; use ephemeral/local key in dev."""
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if is_production:
        if not is_strong_secret_key(env_key):
            raise RuntimeError(
                "SECRET_KEY environment variable must be set to a strong random value "
                "(at least 32 characters) when FLASK_ENV=production."
            )
        return env_key

    if env_key:
        return env_key

    os.makedirs(instance_path, exist_ok=True)
    key_file = os.path.join(instance_path, ".dev_secret_key")
    if os.path.exists(key_file):
        with open(key_file, "r", encoding="utf-8") as fh:
            stored = fh.read().strip()
            if stored:
                return stored

    generated = secrets.token_hex(32)
    with open(key_file, "w", encoding="utf-8") as fh:
        fh.write(generated)
    return generated


class Config:
    """Application configuration loaded from environment variables."""

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    FLASK_ENV = os.environ.get("FLASK_ENV", "development").strip().lower()
    IS_PRODUCTION = FLASK_ENV == "production"

    SECRET_KEY = _resolve_secret_key(INSTANCE_DIR, IS_PRODUCTION)
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.environ.get("DATABASE_URL"),
        INSTANCE_DIR,
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    WTF_CSRF_TIME_LIMIT = 3600

    # Judge0 API Configuration
    JUDGE0_API_URL = os.environ.get("JUDGE0_API_URL", "https://ce.judge0.com").rstrip("/")
    JUDGE0_API_KEY = os.environ.get("JUDGE0_API_KEY", "").strip()
    JUDGE0_RAPIDAPI_HOST = os.environ.get("JUDGE0_RAPIDAPI_HOST", "judge0-ce.p.rapidapi.com").strip()
    JUDGE0_TIMEOUT = int(os.environ.get("JUDGE0_TIMEOUT", "15"))

    # Optional environment-driven seed accounts (passwords are never hardcoded)
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@opps.edu").strip()
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin").strip()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()

    DEMO_STUDENT_EMAIL = os.environ.get("DEMO_STUDENT_EMAIL", "").strip()
    DEMO_STUDENT_USERNAME = os.environ.get("DEMO_STUDENT_USERNAME", "").strip()
    DEMO_STUDENT_PASSWORD = os.environ.get("DEMO_STUDENT_PASSWORD", "").strip()
