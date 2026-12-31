# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Staging stack: compose file, noindex header, demo seed."""

import re
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from django.apps import apps
from django.core.management import call_command

from accounts.models import Profile, User

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.staging.yml"
DOCKERFILE = ROOT / "Dockerfile"
# The one service of the staging stack (x04 e2; the name is explained in the file).
SERVICE = "frontend"


def _service(name: str) -> str:
    """Text of one top-level service block (stdlib only: no PyYAML)."""
    text = COMPOSE.read_text()
    match = re.search(rf"^  {name}:\n(.*?)(?=^  \w|^\w|\Z)", text, re.M | re.S)
    assert match, f"service {name} missing"
    return match.group(1)


# scenario: dev-process::staging-runs-production-servers
def test_container_runs_serve_with_debug_off_and_seed() -> None:
    service = _service(SERVICE)
    assert "python -m biohackit.cli serve --host 0.0.0.0" in service
    assert "manage.py seed_demo" in service
    assert "manage.py migrate" in service
    assert 'DEBUG: "false"' in service
    assert 'NOINDEX: "true"' in service
    assert "runserver" not in service
    # The admin styles are collected when the image is built.
    assert "manage.py collectstatic --noinput" in DOCKERFILE.read_text()


# scenario: dev-process::staging-runs-production-servers
def test_secret_key_is_required_without_default() -> None:
    service = _service(SERVICE)
    assert "SECRET_KEY: ${SECRET_KEY:?" in service
    assert not re.search(r"SECRET_KEY:.*:-", service)


# scenario: dev-process::staging-runs-production-servers
def test_user_interface_is_the_static_export_on_the_api_origin() -> None:
    dockerfile = DOCKERFILE.read_text()
    assert "ENV BIOHACKIT_STATIC_EXPORT=1" in dockerfile
    assert "ENV BIOHACKIT_FRONTEND_DIR=" in dockerfile
    # Empty API address, set before the build: the browser calls the page's origin
    # (when unset the frontend falls back to http://localhost:8000).
    api_base = dockerfile.index('ENV NEXT_PUBLIC_API_URL=""\n')
    assert api_base < dockerfile.index("RUN pnpm build")
    assert "BACKEND_INTERNAL_URL" not in dockerfile + COMPOSE.read_text()


# scenario: dev-process::staging-single-port
def test_only_18800_is_published() -> None:
    text = COMPOSE.read_text()
    assert re.findall(r"^\s+- \"(\d+:\d+)\"", text, re.M) == ["18800:8000"]
    assert '"18800:8000"' in _service(SERVICE)
    assert text.count("ports:") == 1


# scenario: dev-process::staging-not-indexed
def test_noindex_header_on_django_response(client, settings) -> None:
    settings.NOINDEX = True
    assert client.get("/api/").headers["X-Robots-Tag"] == "noindex"


# scenario: dev-process::staging-not-indexed
def test_noindex_header_on_append_slash_redirect(client, settings) -> None:
    settings.NOINDEX = True
    response = client.get("/admin")
    assert response.status_code == 301
    assert response.headers["X-Robots-Tag"] == "noindex"


# scenario: dev-process::staging-not-indexed
def test_noindex_header_on_disallowed_host(client, settings) -> None:
    settings.NOINDEX = True
    response = client.get("/api/", HTTP_HOST="evil.invalid")
    assert response.status_code == 400
    assert response.headers["X-Robots-Tag"] == "noindex"


# scenario: dev-process::staging-not-indexed
def test_noindex_header_on_whitenoise_static_file(client, settings, tmp_path) -> None:
    from whitenoise.middleware import WhiteNoiseMiddleware

    (tmp_path / "x.txt").write_text("x")
    settings.NOINDEX = True
    settings.STATIC_ROOT = tmp_path
    settings.WHITENOISE_AUTOREFRESH = True
    middleware = WhiteNoiseMiddleware(lambda request: None)
    middleware.add_files(str(tmp_path), prefix="/static/")
    # Build the real stack's first layer around a WhiteNoise instance.
    from django.test import RequestFactory

    from core.middleware import NoIndexMiddleware

    response = NoIndexMiddleware(middleware)(RequestFactory().get("/static/x.txt"))
    assert response.status_code == 200
    assert response.headers["X-Robots-Tag"] == "noindex"


# scenario: dev-process::staging-not-indexed
def test_noindex_is_first_middleware() -> None:
    from django.conf import settings as s

    assert s.MIDDLEWARE[0] == "core.middleware.NoIndexMiddleware"


# scenario: dev-process::staging-not-indexed
def test_no_noindex_header_by_default(client, settings) -> None:
    settings.NOINDEX = False
    assert "X-Robots-Tag" not in client.get("/api/").headers


# scenario: dev-process::staging-holds-only-demo-data
@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_creates_only_one_user(
    monkeypatch, settings
) -> None:
    monkeypatch.setenv("DEMO_USERNAME", "demo@example.com")
    settings.BIOHACKIT_DEMO_PASSWORD = "correct-horse-battery-9"
    before = {
        m: m.objects.count()
        for m in apps.get_models()
        if m not in (User, EmailAddress, Profile)
    }
    call_command("seed_demo")
    call_command("seed_demo")
    assert User.objects.count() == 1
    assert User.objects.get().check_password("correct-horse-battery-9")
    after = {
        m: m.objects.count()
        for m in apps.get_models()
        if m not in (User, EmailAddress, Profile)
    }
    assert after == before


# scenario: dev-process::staging-holds-only-demo-data
@pytest.mark.django_db
def test_seed_demo_skips_when_unset(monkeypatch, settings) -> None:
    monkeypatch.delenv("DEMO_USERNAME", raising=False)
    settings.BIOHACKIT_DEMO_PASSWORD = ""
    call_command("seed_demo")
    assert User.objects.count() == 0


# scenario: dev-process::staging-holds-only-demo-data
@pytest.mark.django_db
def test_seed_demo_user_has_verified_email_and_can_log_in(
    monkeypatch, settings, client
) -> None:
    monkeypatch.setenv("DEMO_USERNAME", "demo@example.com")
    settings.BIOHACKIT_DEMO_PASSWORD = "correct-horse-battery-9"
    call_command("seed_demo")
    call_command("seed_demo")
    address = EmailAddress.objects.get()
    assert address.verified
    assert address.primary
    assert client.login(email="demo@example.com", password="correct-horse-battery-9")


# scenario: dev-process::staging-runs-production-servers
def test_staging_backend_uses_console_email_backend() -> None:
    backend = _service(SERVICE)
    assert "EMAIL_BACKEND: django.core.mail.backends.console.EmailBackend" in backend


# scenario: dev-process::staging-holds-only-demo-data
def test_compose_passes_demo_password_setting_name() -> None:
    backend = _service(SERVICE)
    # Both names still override the public default.
    expected = (
        "BIOHACKIT_DEMO_PASSWORD: "
        "${BIOHACKIT_DEMO_PASSWORD:-${DEMO_PASSWORD:-enter-the-demo}}"
    )
    assert expected in backend
