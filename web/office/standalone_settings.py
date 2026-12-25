"""Local-only Windows profile. No server can be exposed through this profile."""
import os
from pathlib import Path

# Strip inherited deployment configuration before loading common settings.
for name in ("DB_PASSWORD", "DB_NAME", "DB_HOST", "DB_PORT", "OFFICE_HOST",
             "COLLAGE_SHARE_IP", "OFFICE_K3S"):
    os.environ.pop(name, None)
from .settings import *  # noqa: F403

STANDALONE = True
DATA_DIR = Path(os.environ["COLLAGE_DATA_DIR"]).resolve()
VAULT_DIR = DATA_DIR / "backups"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DATA_DIR / "office.sqlite3",
    "OPTIONS": {"timeout": 30, "transaction_mode": "IMMEDIATE"},
    # Do not pool SQLite connections across the web or backup worker.
    "CONN_MAX_AGE": 0,
}}
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
SHARE_IP = ""
SECURE_SSL_REDIRECT = False
SECURE_PROXY_SSL_HEADER = None
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_NAME = "college_standalone_session"
CSRF_COOKIE_NAME = "college_standalone_csrf"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SAMESITE = "Strict"
SECURE_REFERRER_POLICY = "same-origin"
MIDDLEWARE.insert(0, "records.local_only.LocalOnly")  # noqa: F405
ROOT_URLCONF = "office.standalone_urls"
