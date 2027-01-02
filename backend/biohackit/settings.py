# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import os
import sys
from datetime import timedelta
from pathlib import Path

import environ

from biohackit.dboptions import (
    default_data_dir,
    mail_dir,
    sqlite_database,
    with_trgm_threshold,
)

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    NOINDEX=(bool, False),
    EMAIL_BACKEND=(str, "django.core.mail.backends.filebased.EmailBackend"),
)
# Read .env file if present; CI/production inject env vars directly.
environ.Env.read_env(BASE_DIR / ".env", overwrite=False)

# --- Security --------------------------------------------------------------- #
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")
# Staging only: ask crawlers not to index any response (see core.middleware).
NOINDEX = env("NOINDEX")
# Default: messages are written as files under <data dir>/mail (x04 d3), so a start
# with no mail settings works offline. An explicit EMAIL_BACKEND wins (staging: console).
EMAIL_BACKEND = env("EMAIL_BACKEND")
if EMAIL_BACKEND.endswith("filebased.EmailBackend"):
    EMAIL_FILE_PATH = str(
        mail_dir(default_data_dir(sys.platform, os.environ, Path.home()))
    )

# --- Application definition ------------------------------------------------- #
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    # third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.headless",
    "allauth.mfa",
    "accounts.providers.discourse_connect",
    "accounts",
    "core",
    "terminology",
    "protocols",
    "substances",
    "catalog",
    "demo",
    "jobs",
    "dashboards",
    "drafts",
    "planning",
]

MIDDLEWARE = [
    # first, so it wraps every response (WhiteNoise, redirects, 400s)
    "core.middleware.NoIndexMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "accounts.middleware.DemoAccountGuardMiddleware",
]

ROOT_URLCONF = "biohackit.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "biohackit.wsgi.application"

# --- Database --------------------------------------------------------------- #
# Default: one SQLite file in the data directory (x04). DATABASE_URL still selects
# PostgreSQL (or any other engine) explicitly.
if env.str("DATABASE_URL", default=""):
    DATABASES = {"default": env.db("DATABASE_URL")}
else:
    DATABASES = {
        "default": sqlite_database(
            default_data_dir(sys.platform, os.environ, Path.home())
        )
    }
if DATABASES["default"]["ENGINE"].endswith("postgresql"):
    # Cut-off used by the indexable `<%` word-similarity operator of the LOINC search
    # (terminology/search.py). pg_trgm's default 0.6 would miss a one-letter typo of a
    # six-letter word ("glucse" scores 0.571), so it is lowered for every connection.
    _db_options = DATABASES["default"].setdefault("OPTIONS", {})
    _db_options["options"] = with_trgm_threshold(str(_db_options.get("options", "")))

# --- Auth ------------------------------------------------------------------- #
# Custom user model is added in TG2 (accounts app).  AUTH_USER_MODEL will be
# set to 'accounts.User' once that app exists.
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# django-allauth ------------------------------------------------------------ #
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"  # required by passkey signup
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_LOGIN_BY_CODE_ENABLED = True
SITE_ID = 1
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:3000")
# Optional: folder of a built Next.js static export (out/) that Django serves on the
# API origin (x04 c2). Empty means no UI route is added.
BIOHACKIT_FRONTEND_DIR = env("BIOHACKIT_FRONTEND_DIR", default="")

# Demo mode (x05 b1): sign-up closed, only is_demo users allowed.
BIOHACKIT_DEMO_MODE = env.bool("BIOHACKIT_DEMO_MODE", default=False)
BIOHACKIT_DEMO_PASSWORD = env("BIOHACKIT_DEMO_PASSWORD", default="")
# Trial of the first release: each person's data are for that person only (accounts/visibility.py).
BIOHACKIT_TRIAL = env.bool("BIOHACKIT_TRIAL", default=True)
ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter"
SOCIALACCOUNT_ADAPTER = "accounts.adapters.SocialAccountAdapter"

# Off by default. On (staging, x04 e2): the pages Django renders itself are not
# routed: no /admin/ (biohackit/urls.py) and no allauth HTML page under /accounts/.
BIOHACKIT_HIDE_SERVER_PAGES = env.bool("BIOHACKIT_HIDE_SERVER_PAGES", default=False)

# Headless API (/_allauth/browser/v1/...) used by the Next.js sign-in page.
# True leaves only the third-party sign-in callbacks under /accounts/.
HEADLESS_ONLY = BIOHACKIT_HIDE_SERVER_PAGES
HEADLESS_FRONTEND_URLS = {
    "account_confirm_email": FRONTEND_URL + "/account/verify-email/{key}",
    "account_reset_password": FRONTEND_URL + "/account/password/reset",
    "account_reset_password_from_key": FRONTEND_URL
    + "/account/password/reset/key/{key}",
    "account_signup": FRONTEND_URL + "/account/signup",
    "socialaccount_login_error": FRONTEND_URL + "/account/login",
}

# Passkeys
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes", "webauthn"]
MFA_PASSKEY_LOGIN_ENABLED = True
MFA_PASSKEY_SIGNUP_ENABLED = True
MFA_WEBAUTHN_ALLOW_INSECURE_ORIGIN = DEBUG

# Account linking: connect a social login to an existing account only when the
# provider marks the email verified (allauth never connects unverified emails).
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_QUERY_EMAIL = True


def _build_social_providers():
    """Only providers with credentials in the environment are configured.

    Identity-only scopes everywhere (openid/email/profile or equivalent).
    """
    out = {}

    def app(prefix, **extra):
        cid = env(f"{prefix}_CLIENT_ID", default="")
        secret = env(f"{prefix}_SECRET", default="")
        if not (cid and secret):
            return None
        return {"client_id": cid, "secret": secret, **extra}

    simple = {
        "google": ("GOOGLE", ["profile", "email"]),
        "microsoft": ("MICROSOFT", ["User.Read"]),
        "apple": ("APPLE", ["name", "email"]),
        "facebook": ("FACEBOOK", ["email"]),
        "weixin": ("WEIXIN", ["snsapi_login"]),
    }
    for pid, (prefix, scope) in simple.items():
        a = app(prefix)
        if a:
            if pid == "apple":
                a["key"] = env("APPLE_KEY_ID", default="")
                a["settings"] = {
                    "certificate_key": env("APPLE_PRIVATE_KEY", default="")
                }
            out[pid] = {"APPS": [a], "SCOPE": scope}
    forum_url = env("RAPAMYCIN_NEWS_URL", default="")
    forum_secret = env("RAPAMYCIN_NEWS_SSO_SECRET", default="")
    if forum_url and forum_secret:
        out["discourse_connect"] = {
            "APPS": [
                {
                    "client_id": "rapamycin_news",
                    "secret": forum_secret,
                    "settings": {"url": forum_url},
                }
            ]
        }
    return out


SOCIALACCOUNT_PROVIDERS = _build_social_providers()

# djangorestframework + simplejwt ------------------------------------------- #
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    # Reverse proxies in front of Django (0 = none: REMOTE_ADDR is used and X-Forwarded-For is
    # ignored, so it cannot be spoofed to dodge a throttle).
    "NUM_PROXIES": env.int("DRF_NUM_PROXIES", default=0),
    # Scoped throttles only apply to views that set `throttle_scope`.
    "DEFAULT_THROTTLE_RATES": {
        "loinc_search": env("LOINC_SEARCH_THROTTLE_RATE", default="60/min"),
        "substance_resolve": env("SUBSTANCE_RESOLVE_THROTTLE_RATE", default="60/min"),
        "public_protocols": env("PUBLIC_PROTOCOLS_THROTTLE_RATE", default="60/min"),
        "catalog": env("CATALOG_THROTTLE_RATE", default="120/min"),
        "substance_extraction": env(
            "SUBSTANCE_EXTRACTION_THROTTLE_RATE", default="60/min"
        ),
        "therapy_sessions": env("THERAPY_SESSIONS_THROTTLE_RATE", default="10/min"),
        "daily_therapy_sessions": env(
            "DAILY_THERAPY_SESSIONS_THROTTLE_RATE", default="60/min"
        ),
        "daily_today": env("DAILY_TODAY_THROTTLE_RATE", default="60/min"),
        "intake_state": env("INTAKE_STATE_THROTTLE_RATE", default="60/min"),
        "nutrition": env("NUTRITION_THROTTLE_RATE", default="60/min"),
        "exercise": env("EXERCISE_THROTTLE_RATE", default="60/min"),
        "dashboard": env("DASHBOARD_THROTTLE_RATE", default="60/min"),
        "drafts": env("DRAFTS_THROTTLE_RATE", default="60/min"),
        "planner": env("PLANNER_THROTTLE_RATE", default="60/min"),
        "about_me": env("ABOUT_ME_THROTTLE_RATE", default="60/min"),
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --- Internationalisation --------------------------------------------------- #
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --- Static files ----------------------------------------------------------- #
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# --- Private files ---------------------------------------------------------- #
# Retained originals of imports (M02 TG-g). Not under STATIC_ROOT or any URL: no route serves it.
PRIVATE_MEDIA_ROOT = env("PRIVATE_MEDIA_ROOT", default=str(BASE_DIR / "private_media"))

# --- Misc ------------------------------------------------------------------- #
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
