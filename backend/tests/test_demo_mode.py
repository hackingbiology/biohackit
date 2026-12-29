# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import pytest
from allauth.account.adapter import get_adapter
from allauth.account.models import EmailAddress
from allauth.socialaccount.adapter import get_adapter as get_social_adapter
from django.apps import apps
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.db.utils import OperationalError
from rest_framework.test import APIClient

from accounts.demo import check_demo_database
from accounts.models import Profile, User

PW = "correct-horse-battery-9"
SIGNUP = "/_allauth/browser/v1/auth/signup"


@pytest.fixture
def client():
    return APIClient()


def make_user(email: str, *, demo: bool) -> User:
    user = User.objects.create_user(
        email=email, password=PW, is_demo=demo, username=email.split("@")[0]
    )
    Profile.objects.create(user=user, display_name=email.split("@")[0])
    return user


@pytest.mark.django_db
def test_demo_mode_refuses_start_with_real_user(settings):
    # scenario: product-walkthrough::demo-mode-on-a-real-database
    settings.BIOHACKIT_DEMO_MODE = True
    make_user("real@example.com", demo=False)
    with pytest.raises(ImproperlyConfigured, match="not marked is_demo"):
        check_demo_database()
    with pytest.raises(ImproperlyConfigured):
        apps.get_app_config("accounts").ready()


@pytest.mark.django_db
def test_demo_mode_starts_with_only_demo_users(settings):
    # scenario: product-walkthrough::demo-mode-on-a-real-database
    settings.BIOHACKIT_DEMO_MODE = True
    make_user("persona@example.com", demo=True)
    check_demo_database()


@pytest.mark.django_db
def test_real_user_allowed_with_demo_mode_off(settings):
    settings.BIOHACKIT_DEMO_MODE = False
    make_user("real@example.com", demo=False)
    check_demo_database()


def test_demo_check_tolerates_unmigrated_database(settings, monkeypatch):
    settings.BIOHACKIT_DEMO_MODE = True

    def no_table(*args, **kwargs):
        raise OperationalError("no such table: accounts_user")

    monkeypatch.setattr(User.objects, "filter", no_table)
    check_demo_database()


@pytest.mark.django_db
def test_signup_closed_in_demo_mode(settings, client):
    # scenario: product-walkthrough::sign-up-closed-in-demo-mode
    settings.BIOHACKIT_DEMO_MODE = True
    r = client.post(
        "/api/auth/register/",
        {"email": "new@example.com", "password": PW},
        format="json",
    )
    assert r.status_code == 403
    h = client.post(
        SIGNUP,
        {"email": "new2@example.com", "password": PW},
        format="json",
    )
    assert h.status_code in (400, 403, 409)
    assert not User.objects.filter(email__startswith="new").exists()
    assert get_adapter().is_open_for_signup(None) is False
    assert get_social_adapter().is_open_for_signup(None, None) is False


@pytest.mark.django_db
def test_signup_open_with_demo_mode_off(settings, client):
    # scenario: product-walkthrough::sign-up-closed-in-demo-mode
    settings.BIOHACKIT_DEMO_MODE = False
    r = client.post(
        "/api/auth/register/",
        {"email": "new@example.com", "password": PW},
        format="json",
    )
    assert r.status_code == 201
    assert get_adapter().is_open_for_signup(None) is True
    assert get_social_adapter().is_open_for_signup(None, None) is True
    h = client.post(
        SIGNUP,
        {"email": "new2@example.com", "password": PW},
        format="json",
    )
    assert h.status_code in (200, 401)
    assert User.objects.filter(email="new2@example.com").exists()


@pytest.mark.django_db
def test_personas_404_with_demo_mode_off(settings, client):
    # scenario: product-walkthrough::no-demo-page-on-a-real-instance
    settings.BIOHACKIT_DEMO_MODE = False
    assert client.get("/api/demo/personas").status_code == 404


@pytest.mark.django_db
def test_personas_list_has_no_email(settings, client):
    # scenario: product-walkthrough::enter-as-a-persona
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    make_user("persona@example.com", demo=True)
    r = client.get("/api/demo/personas")
    assert r.status_code == 200
    assert r.json() == [
        {
            "display_name": "persona",
            "username": "persona",
            "password": "demo-pass",
        }
    ]
    assert all("email" not in row for row in r.json())


@pytest.mark.django_db
def test_seed_demo_passes_guard_and_is_listed(settings, client, monkeypatch):
    # scenario: product-walkthrough::demo-mode-on-a-real-database
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = PW
    monkeypatch.setenv("DEMO_USERNAME", "seeded@example.com")
    call_command("seed_demo")
    call_command("seed_demo")
    check_demo_database()
    rows = client.get("/api/demo/personas").json()
    assert [r["username"] for r in rows] == ["demo-user"]


@pytest.mark.django_db
def test_seed_demo_refuses_existing_non_demo_account(settings, monkeypatch):
    # scenario: product-walkthrough::demo-mode-on-a-real-database
    settings.BIOHACKIT_DEMO_PASSWORD = PW
    User.objects.create_user(email="old@example.com", password=PW)
    monkeypatch.setenv("DEMO_USERNAME", "old@example.com")
    with pytest.raises(CommandError):
        call_command("seed_demo")
    assert not User.objects.get(email="old@example.com").is_demo


@pytest.mark.django_db
def test_demo_user_can_sign_in(settings, client):
    # scenario: product-walkthrough::enter-as-a-persona
    settings.BIOHACKIT_DEMO_MODE = True
    user = make_user("persona@example.com", demo=True)
    EmailAddress.objects.create(
        user=user, email=user.email, verified=True, primary=True
    )
    r = client.post(
        "/_allauth/browser/v1/auth/login",
        {"email": user.email, "password": PW},
        format="json",
    )
    assert r.status_code == 200
    assert r.json()["meta"]["is_authenticated"] is True
