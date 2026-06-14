"""Application configuration.

Reads settings from environment variables so the same code runs both
locally and on Render. Locally you can use a .env file (see .env.example).
"""
import os
from datetime import timedelta

# Load variables from a local .env file if present (no effect on Render,
# where the variables are set in the dashboard instead).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Config:
    # ── Core ──
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-change-me')

    # ── Database ──
    # Render provides DATABASE_URL automatically. Locally it falls back to
    # your local PostgreSQL. Render's URLs start with postgres:// but
    # SQLAlchemy needs postgresql://, so we normalize it.
    _db_url = os.environ.get(
        'DATABASE_URL',
        'postgresql://postgres:password@localhost:5432/complaintdb'
    )
    if _db_url.startswith('postgres://'):
        _db_url = _db_url.replace('postgres://', 'postgresql://', 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}

    # ── Session / Security ──
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    # Set to True automatically when served over HTTPS (Render)
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_ENV') == 'production'
    WTF_CSRF_TIME_LIMIT = None

    # ── File uploads ──
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}
    ALLOWED_MIME_TYPES = {
        'application/pdf', 'image/jpeg', 'image/png', 'image/jpg'
    }

    # ── Email (optional) ──
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_ENABLED = bool(os.environ.get('MAIL_USERNAME'))


class ProductionConfig(Config):
    DEBUG = False


class DevelopmentConfig(Config):
    DEBUG = True


def get_config():
    env = os.environ.get('FLASK_ENV', 'development')
    return ProductionConfig if env == 'production' else DevelopmentConfig
