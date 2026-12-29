# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Optional services (x04 d3): mail file by default, services status, offline use."""

import importlib
import json
import stat
from datetime import date
from pathlib import Path

import pytest
from django.test import Client, override_settings
from rest_framework.test import APIClient

from accounts.models import User
from biohackit import settings as project_settings
from biohackit.dboptions import mail_dir
from core.models import Biomarker, BiomarkerRole
from core.services_status import mail_kind
from terminology.models import Source, Unit

FILE_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
SIGNUP = "/_allauth/browser/v1/auth/signup"
NOT_CONFIGURED = "not_configured"


def _reload_settings(monkeypatch, data_dir: Path, backend: str | None):
    monkeypatch.setenv("BIOHACKIT_DATA_DIR", str(data_dir))
    if backend is None:
        monkeypatch.delenv("EMAIL_BACKEND", raising=False)
    else:
        monkeypatch.setenv("EMAIL_BACKEND", backend)
    return importlib.reload(project_settings)


@pytest.fixture
def restore_settings():
    yield
    importlib.reload(project_settings)


# scenario: self-contained-runtime::offline-desktop
@pytest.mark.django_db
def test_signup_writes_the_mail_file_without_mail_settings(
    tmp_path, monkeypatch, restore_settings
):
    s = _reload_settings(monkeypatch, tmp_path / "data", None)
    assert s.EMAIL_BACKEND == FILE_BACKEND
    folder = Path(s.EMAIL_FILE_PATH)
    assert folder == tmp_path / "data" / "mail"
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    with override_settings(
        EMAIL_BACKEND=s.EMAIL_BACKEND, EMAIL_FILE_PATH=s.EMAIL_FILE_PATH
    ):
        r = Client().post(
            SIGNUP,
            json.dumps(
                {"email": "new@example.com", "password": "correct-horse-battery-9"}
            ),
            content_type="application/json",
        )
    assert r.status_code == 401  # pending e-mail confirmation
    files = list(folder.iterdir())
    assert len(files) == 1
    assert "new@example.com" in files[0].read_text()


# scenario: self-contained-runtime::offline-desktop
@pytest.mark.django_db
def test_core_features_and_status_work_with_no_optional_services():
    source = Source.objects.create(
        name="synthetic fixture",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 11, 26),
    )
    unit = Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source)
    Biomarker.objects.create(
        name="synthetic analyte",
        loinc_code="0000-0",
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )
    user = User.objects.create_user(email="a@example.com", password="correct-horse-9")
    c = APIClient()
    c.force_authenticate(user)
    assert c.get("/api/me/username").status_code == 200
    created = c.post(
        "/api/labs/reports/",
        {
            "results": [
                {
                    "loinc_code": "0000-0",
                    "reported_value": "2.5",
                    "reported_unit": "xa/L",
                }
            ]
        },
        format="json",
    )
    assert created.status_code == 201
    export = c.get(f"/api/labs/reports/{created.json()['id']}/fhir/")
    assert export.status_code == 200
    assert json.loads(export.content)["resourceType"] == "Bundle"
    assert "2.5" in export.content.decode()
    body = c.get("/api/services/").json()
    assert body["ai"] == NOT_CONFIGURED
    assert body["ocr"] == NOT_CONFIGURED


def test_explicit_email_backend_is_used_unchanged(
    tmp_path, monkeypatch, restore_settings
):
    console = "django.core.mail.backends.console.EmailBackend"
    s = _reload_settings(monkeypatch, tmp_path / "data", console)
    assert s.EMAIL_BACKEND == console
    assert not (tmp_path / "data" / "mail").exists()


def test_mail_dir_is_owner_only(tmp_path):
    folder = mail_dir(tmp_path / "d")
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize(
    ("backend", "kind"),
    [
        (FILE_BACKEND, "file"),
        ("django.core.mail.backends.console.EmailBackend", "console"),
        ("django.core.mail.backends.smtp.EmailBackend", "smtp"),
        ("django.core.mail.backends.locmem.EmailBackend", "other"),
        ("custom", "other"),
    ],
)
def test_mail_kind(backend, kind):
    assert mail_kind(backend) == kind


@pytest.mark.django_db
def test_services_status_needs_sign_in():
    assert APIClient().get("/api/services/").status_code == 401


@pytest.mark.django_db
@override_settings(
    EMAIL_HOST="smtp.secret.example",
    EMAIL_HOST_PASSWORD="hunter2-secret",
    EMAIL_FILE_PATH="/private/place",
    EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
)
def test_services_status_leaks_no_secret_host_or_path():
    c = APIClient()
    c.force_authenticate(
        User.objects.create_user(email="s@example.com", password="correct-horse-9")
    )
    r = c.get("/api/services/")
    assert r.json() == {"email": "smtp", "ai": NOT_CONFIGURED, "ocr": NOT_CONFIGURED}
    body = r.content.decode()
    for secret in ("smtp.secret.example", "hunter2", "/private"):
        assert secret not in body
