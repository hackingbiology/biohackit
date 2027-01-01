# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Usernames (x05 b1b, Q1095): rules, API, social pre-fill, backfill, demo sign-in."""

import pytest
from allauth.socialaccount.adapter import get_adapter as get_social_adapter
from allauth.socialaccount.models import SocialAccount, SocialLogin
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient

from accounts.models import Profile, User
from accounts.usernames import unique_username, username_problem

PW = "correct-horse-battery-9"
URL = "/api/me/username"


def make(email: str, username: str | None = None, **extra) -> User:
    return User.objects.create_user(
        email=email, password=PW, username=username, **extra
    )


@pytest.fixture
def client() -> APIClient:
    return APIClient()


@pytest.fixture
def signed_in(client: APIClient) -> User:
    user = make("new@example.com")
    client.force_authenticate(user)
    return user


@pytest.mark.django_db
def test_username_refused_when_taken_ignoring_case_or_email_shaped(signed_in, client):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    make("owner@example.com", "alice")
    taken = client.patch(URL, {"username": "Alice"}, format="json")
    assert taken.status_code == 400
    assert taken.json()["code"] == "taken"
    email = client.patch(URL, {"username": "a@b.it"}, format="json")
    assert (email.status_code, email.json()["code"]) == (400, "email")
    for value, code in [
        ("", "empty"),
        ("ab", "length"),
        ("x" * 31, "length"),
        ("-bob", "characters"),
        ("bo b", "characters"),
    ]:
        r = client.patch(URL, {"username": value}, format="json")
        assert (r.status_code, r.json()["code"]) == (400, code)
    signed_in.refresh_from_db()
    assert signed_in.username is None


@pytest.mark.django_db
def test_user_without_username_is_told_and_can_choose(signed_in, client):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    assert client.get(URL).json() == {"username": None, "suggestion": None}
    r = client.patch(URL, {"username": "  Carol_9 "}, format="json")
    assert (r.status_code, r.json()) == (200, {"username": "Carol_9"})
    assert client.get(URL).json()["username"] == "Carol_9"


@pytest.mark.django_db
def test_username_needs_sign_in(client):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    assert client.get(URL).status_code in (401, 403)
    assert client.patch(URL, {"username": "x1y"}, format="json").status_code in (
        401,
        403,
    )


@pytest.mark.django_db
def test_database_refuses_duplicate_ignoring_case():
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    make("a@example.com", "Dora")
    with pytest.raises(IntegrityError), transaction.atomic():
        make("b@example.com", "dORA")
    make("c@example.com")
    make("d@example.com")  # several users without a username are fine


def social_login(handle: str | None) -> SocialLogin:
    extra = {"username": handle} if handle else {}
    account = SocialAccount(provider="discourse_connect", uid="1", extra_data=extra)
    return SocialLogin(user=User(email="s@example.com"), account=account)


@pytest.mark.django_db
def test_social_handle_prefills_and_is_made_unique():
    # scenario: accounts-and-profiles::social-sign-in
    adapter = get_social_adapter()
    # the handle is only suggested, never stored before the user confirms it
    made = adapter.populate_user(None, social_login("bob"), {"username": "bob"})
    assert made.username is None


@pytest.mark.django_db
def test_social_handle_is_cleaned_and_never_an_email():
    # scenario: accounts-and-profiles::social-sign-in
    assert unique_username("a b!c") == "abc"
    assert unique_username("me@example.com") == "member"
    assert unique_username("é") == "member"
    assert len(unique_username("x" * 80)) <= 30


@pytest.mark.django_db
def test_social_user_can_override_and_suggestion_is_offered(client):
    # scenario: accounts-and-profiles::social-sign-in
    make("bob@example.com", "bob")
    user = make("s@example.com")
    SocialAccount.objects.create(
        user=user, provider="discourse_connect", uid="9", extra_data={"username": "bob"}
    )
    client.force_authenticate(user)
    assert client.get(URL).json() == {"username": None, "suggestion": "bob2"}
    assert client.patch(URL, {"username": "robert"}, format="json").status_code == 200
    assert client.get(URL).json() == {"username": "robert", "suggestion": None}


@pytest.mark.django_db
@pytest.mark.usefixtures("public_after_trial")
def test_username_can_be_changed_later_and_is_shown_publicly(client):
    # scenario: accounts-and-profiles::override-later
    user = make("e@example.com", "first")
    Profile.objects.create(user=user, display_name="e-slug")
    client.force_authenticate(user)
    assert client.patch(URL, {"username": "second"}, format="json").status_code == 200
    # Keeping the same name, even in another case, is not "taken".
    assert client.patch(URL, {"username": "SECOND"}, format="json").status_code == 200
    me = client.get("/api/auth/me/").json()
    assert me["username"] == "SECOND"
    public = APIClient().get("/api/profiles/e-slug/")
    assert public.json()["username"] == "SECOND"
    assert "e@example.com" not in public.content.decode()


@pytest.mark.django_db(transaction=True)
def test_migration_backfills_every_existing_user_uniquely():
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    executor = MigrationExecutor(connection)
    executor.migrate([("accounts", "0002_user_is_demo")])
    old = executor.loader.project_state([("accounts", "0002_user_is_demo")]).apps
    old_user = old.get_model("accounts", "User")
    ids = [
        old_user.objects.create(email=f"u{i}@example.com", password="x").pk
        for i in range(3)
    ]
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())
    names = list(User.objects.order_by("pk").values_list("username", flat=True))
    assert names == [f"member-{i}" for i in ids]
    assert not any("@" in n or "example" in n for n in names)


@pytest.mark.django_db
def test_demo_login_by_username_and_personas_list_it(settings, client):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    user = make("p@example.com", "Persona1", is_demo=True)
    Profile.objects.create(user=user, display_name="persona-one")
    rows = client.get("/api/demo/personas").json()
    assert rows[0]["username"] == "Persona1"
    assert all("email" not in row for row in rows)
    bad = client.post(
        "/api/demo/login", {"username": "persona1", "password": "no"}, format="json"
    )
    assert bad.status_code == 400
    ok = client.post(
        "/api/demo/login", {"username": "persona1", "password": PW}, format="json"
    )
    assert ok.status_code == 200
    assert "csrftoken" in ok.cookies
    session = client.get("/_allauth/browser/v1/auth/session")
    assert session.status_code == 200


@pytest.mark.django_db
def test_demo_login_closed_outside_demo_mode_and_for_real_users(settings, client):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    make("r@example.com", "realone")
    settings.BIOHACKIT_DEMO_MODE = False
    body = {"username": "realone", "password": PW}
    assert client.post("/api/demo/login", body, format="json").status_code == 404
    settings.BIOHACKIT_DEMO_MODE = True
    assert client.post("/api/demo/login", body, format="json").status_code == 400


def test_username_problem_accepts_a_good_name(db):
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    assert username_problem("good.name-1_x") is None


@pytest.mark.django_db
@pytest.mark.usefixtures("public_after_trial")
def test_public_profile_slug_never_derives_from_the_email():
    # scenario: accounts-and-profiles::e-mail-sign-in-without-username
    from accounts.social import ensure_profile

    user = make("secret.person@example.com")
    profile = ensure_profile(user)
    assert "secret" not in profile.display_name
    assert "example" not in profile.display_name
    body = APIClient().get(f"/api/profiles/{profile.display_name}/").content.decode()
    assert "secret.person" not in body
    assert "example.com" not in body
