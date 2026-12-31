# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import base64
import json
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlparse

import pytest
from allauth.account.adapter import get_adapter
from allauth.account.models import EmailAddress
from allauth.socialaccount.adapter import get_adapter as get_social_adapter
from allauth.socialaccount.models import SocialAccount
from django.apps import apps
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.db.utils import OperationalError
from django.test import Client
from django.urls import resolve
from rest_framework.test import APIClient

from accounts.demo import check_demo_database
from accounts.models import Profile, User
from tests.test_login_providers import CALLBACK, FORUM_SETTINGS, forum_reply, start

DATASET = Path(__file__).resolve().parents[2] / "data/demo/personas.json"
PW = "correct-horse-battery-9"
SIGNUP = "/_allauth/browser/v1/auth/signup"
ERASE_URL = "/api/auth/me/erase/"
ERASE = {"choice": "delete_everything", "confirm": True}
USERNAME_URL = "/api/me/username"
NEW_PW = "another-long-pass-7"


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


@pytest.mark.django_db
def test_every_loaded_persona_can_enter_and_read_their_reports(settings):
    # scenario: product-walkthrough::enter-as-a-persona
    # scenario: dev-process::staging-opens-on-the-demo-personas
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET))
    personas = APIClient().get("/api/demo/personas").json()
    assert len(personas) == 3
    seen: set[int] = set()
    for persona in personas:
        visitor = APIClient()
        assert visitor.get("/api/labs/reports/").status_code in (401, 403)
        login = {"username": persona["username"], "password": persona["password"]}
        assert visitor.post("/api/demo/login", login, format="json").status_code == 200
        reports = visitor.get("/api/labs/reports/").json()
        assert reports["count"] > 0
        ids = {row["id"] for row in reports["results"]}
        assert ids and not ids & seen  # their own reports, not another persona's
        seen |= ids


@pytest.mark.django_db
def test_visitor_cannot_erase_a_shared_persona(settings):
    # scenario: dev-process::a-visitor-cannot-erase-a-shared-persona
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET))
    before = APIClient().get("/api/demo/personas").json()
    assert len(before) == 3
    for persona in before:
        visitor = APIClient(enforce_csrf_checks=True)
        login = {"username": persona["username"], "password": persona["password"]}
        assert visitor.post("/api/demo/login", login, format="json").status_code == 200
        token = visitor.cookies["csrftoken"].value
        refused = visitor.post(ERASE_URL, ERASE, format="json", HTTP_X_CSRFTOKEN=token)
        assert refused.status_code == 403
        assert "shared" in refused.json()["detail"]  # the demo guard, not CSRF
        assert visitor.get("/api/labs/reports/").json()["count"] > 0
    assert APIClient().get("/api/demo/personas").json() == before


@pytest.mark.django_db
@pytest.mark.parametrize(("demo_mode", "is_demo"), [(False, True), (True, False)])
def test_other_accounts_can_still_be_erased(settings, client, demo_mode, is_demo):
    # scenario: accounts-and-profiles::erasure-on-request
    settings.BIOHACKIT_DEMO_MODE = demo_mode
    user = make_user("person@example.com", demo=is_demo)
    client.force_authenticate(user)
    assert client.post(ERASE_URL, ERASE, format="json").status_code == 200
    assert not User.objects.filter(pk=user.pk).exists()


def enter(persona: dict[str, str]) -> APIClient:
    """A new visitor who enters as this persona, as the /demo page does."""
    visitor = APIClient()
    login = {"username": persona["username"], "password": persona["password"]}
    assert visitor.post("/api/demo/login", login, format="json").status_code == 200
    return visitor


def app_headers(email: str, password: str) -> dict[str, str]:
    """Sign in through allauth's app client, which uses a header and no cookie."""
    login = {"email": email, "password": password}
    r = APIClient().post("/_allauth/app/v1/auth/login", login, format="json")
    assert r.status_code == 200, r.content
    return {"HTTP_X_SESSION_TOKEN": r.json()["meta"]["session_token"]}


@pytest.mark.django_db
@pytest.mark.parametrize("client_kind", ["browser", "app"])
def test_visitor_cannot_change_the_password_of_a_persona(settings, client_kind):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET))
    persona = APIClient().get("/api/demo/personas").json()[0]
    user = User.objects.get(username=persona["username"])
    if client_kind == "browser":
        visitor, headers = enter(persona), {}
    else:
        visitor, headers = APIClient(), app_headers(user.email, persona["password"])
    url = f"/_allauth/{client_kind}/v1/account/password/change"
    body = {"current_password": persona["password"], "new_password": NEW_PW}

    refused = visitor.post(url, body, format="json", **headers)
    assert refused.status_code == 403
    assert "shared" in refused.json()["detail"]
    enter(APIClient().get("/api/demo/personas").json()[0])  # the listed password works

    # The same request does change it outside demo mode: only the guard stopped it.
    settings.BIOHACKIT_DEMO_MODE = False
    visitor.post(url, body, format="json", **headers)
    user.refresh_from_db()
    assert user.check_password(NEW_PW)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "path",
    [
        "/_allauth/browser/v1/account/email",
        "/_allauth/browser/v1/account/phone",
        "/_allauth/browser/v1/account/providers",
        "/_allauth/browser/v1/account/authenticators/totp",
        "/_allauth/browser/v1/account/authenticators/recovery-codes",
        "/_allauth/browser/v1/account/authenticators/webauthn",
        "/_allauth/app/v1/account/email",
        "/accounts/password/change/",
        "/accounts/password/set/",
        "/accounts/email/",
        "/accounts/2fa/totp/activate/",
        "/accounts/2fa/webauthn/add/",
        "/accounts/3rdparty/",
        "/accounts/social/connections/",
    ],
)
def test_sign_in_data_is_read_only_in_demo_mode(settings, path):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    resolve(path)  # allauth really serves this route
    settings.BIOHACKIT_DEMO_MODE = True
    visitor = APIClient()
    visitor.force_login(make_user("persona@example.com", demo=True))
    for method in ("post", "put", "patch", "delete"):
        refused = getattr(visitor, method)(path, {}, format="json")
        assert refused.status_code == 403
        assert "shared" in refused.json()["detail"]


@pytest.mark.django_db
def test_demo_guard_leaves_reading_and_other_modes_alone(settings):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    url = "/_allauth/browser/v1/account/email"
    visitor = APIClient()
    visitor.force_login(make_user("persona@example.com", demo=True))
    settings.BIOHACKIT_DEMO_MODE = True
    assert visitor.get(url).status_code == 200
    settings.BIOHACKIT_DEMO_MODE = False
    added = visitor.post(url, {"email": "second@example.com"}, format="json")
    assert added.status_code == 200


@pytest.mark.django_db
def test_visitor_cannot_swap_the_usernames_of_two_personas(settings):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET))
    before = APIClient().get("/api/demo/personas").json()
    first, second = enter(before[0]), enter(before[1])
    for visitor, name in ((first, "free-name"), (second, before[0]["username"])):
        refused = visitor.patch(USERNAME_URL, {"username": name}, format="json")
        assert refused.status_code == 403
        assert "shared" in refused.json()["detail"]
    call_command("load_demo", personas=str(DATASET))  # the next start still resets
    assert APIClient().get("/api/demo/personas").json() == before


@pytest.mark.django_db
def test_demo_account_can_be_renamed_outside_demo_mode(settings, client):
    # scenario: accounts-and-profiles::override-later
    settings.BIOHACKIT_DEMO_MODE = False
    client.force_authenticate(make_user("persona@example.com", demo=True))
    renamed = client.patch(USERNAME_URL, {"username": "free-name"}, format="json")
    assert renamed.status_code == 200


REDIRECT_URL = "/_allauth/browser/v1/auth/provider/redirect"
FORUM_LOGIN = "/accounts/discourse_connect/login/"
CONNECT = {
    "provider": "discourse_connect",
    "callback_url": "/",
    "process": "connect",
}


def nonce_from(response) -> str:
    """The nonce that the redirect to the forum carries."""
    assert response.status_code == 302
    sso = parse_qs(urlparse(response["Location"]).query)["sso"][0]
    return dict(parse_qsl(base64.b64decode(sso).decode()))["nonce"]


@pytest.fixture
def persona_visitor(settings) -> Client:
    """A visitor signed in with the password, on a site with a provider configured."""
    settings.SOCIALACCOUNT_PROVIDERS = FORUM_SETTINGS
    settings.BIOHACKIT_DEMO_MODE = True
    user = make_user("persona@example.com", demo=True)
    EmailAddress.objects.create(
        user=user, email=user.email, verified=True, primary=True
    )
    visitor = Client()
    login = {"email": user.email, "password": PW}
    url = "/_allauth/browser/v1/auth/login"
    assert visitor.post(url, login, "application/json").status_code == 200
    return visitor


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("method", "url", "content_type"),
    [
        ("post", REDIRECT_URL, None),
        ("post", "/_allauth/app/v1/auth/provider/redirect", None),
        ("post", "/_allauth/browser/v1/auth/provider/token", "application/json"),
        ("post", "/_allauth/app/v1/auth/provider/token", "application/json"),
        ("post", "/_allauth/app/v1/auth/provider/token", "text/plain"),
        ("post", FORUM_LOGIN, None),
        ("post", f"{FORUM_LOGIN}?process=connect", None),
        ("get", f"{FORUM_LOGIN}?process=connect", None),
    ],
)
def test_visitor_cannot_start_linking_a_provider(
    persona_visitor, method, url, content_type
):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    resolve(url.partition("?")[0])  # allauth really serves this route
    if content_type:
        refused = persona_visitor.post(url, json.dumps(CONNECT), content_type)
    elif "?" in url:
        refused = getattr(persona_visitor, method)(url)
    else:
        refused = persona_visitor.post(url, CONNECT)
    assert refused.status_code == 403
    assert "shared" in refused.json()["detail"]
    assert not SocialAccount.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("url", [REDIRECT_URL, FORUM_LOGIN])
@pytest.mark.parametrize("demo_mode", [True, False])
def test_provider_callback_does_not_link_a_persona(
    settings, persona_visitor, url, demo_mode
):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    # Started with the guard off, so that only the adapter can stop the callback.
    settings.BIOHACKIT_DEMO_MODE = False
    nonce = nonce_from(persona_visitor.post(url, CONNECT))
    settings.BIOHACKIT_DEMO_MODE = demo_mode
    reply = forum_reply(nonce, email="visitor@example.com")
    persona_visitor.get(CALLBACK, reply)
    # Outside demo mode the same steps do link it: only the adapter stopped them.
    assert SocialAccount.objects.count() == (0 if demo_mode else 1)


@pytest.mark.django_db
@pytest.mark.parametrize("demo_mode", [True, False])
def test_provider_sign_in_with_the_email_of_a_persona_does_not_link(
    settings, persona_visitor, demo_mode
):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    settings.BIOHACKIT_DEMO_MODE = demo_mode
    visitor = Client()
    nonce = start(visitor)  # process=login is not refused by the guard
    visitor.get(CALLBACK, forum_reply(nonce, email="persona@example.com"))
    assert SocialAccount.objects.count() == (0 if demo_mode else 1)
    assert ("_auth_user_id" in visitor.session) is not demo_mode


@pytest.mark.django_db
@pytest.mark.parametrize("body", ["not json", "[]", "{}"])
def test_guard_leaves_a_malformed_token_request_to_allauth(persona_visitor, body):
    # scenario: dev-process::a-visitor-cannot-change-how-a-shared-persona-signs-in
    url = "/_allauth/browser/v1/auth/provider/token"
    assert persona_visitor.post(url, body, "application/json").status_code == 400
