# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M00 accounts contract (x05 d02 part 1): openspec/contracts/m00/api.json.

Every route of backend/accounts/urls.py is called through the Django test client and
its real response is checked against the contract, for each status the contract lists.
"""

from __future__ import annotations

import copy
import re
import subprocess
import sys
from typing import Any

import pytest
from django.urls import resolve
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts import urls as account_urls
from accounts.models import Profile, SocialHandle, User
from tests.contracts import (
    CHECK_SCRIPT,
    assert_matches_contract,
    check,
    load_contract,
)

CONTRACT_PATH = check.DEFAULT_ROOT / "m00" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
PW = "correct-horse-battery-9"
REGISTER = "/api/auth/register/"
TOKEN = "/api/auth/token/"
REFRESH = "/api/auth/token/refresh/"
ME = "/api/auth/me/"
ERASE = "/api/auth/me/erase/"
USERNAME = "/api/me/username"
ABOUT = "/api/me/about"
PERSONAS = "/api/demo/personas"
DEMO_LOGIN = "/api/demo/login"
DELETE = {"choice": "delete_everything", "confirm": True}

pytestmark = pytest.mark.django_db


def matches(method: str, path: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body."""
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, method, path, status, body)
    return body


def make_user(email: str = "a@example.com", **extra: Any) -> User:
    user: User = User.objects.create_user(email=email, password=PW, **extra)
    return user


def make_profile(user: User, slug: str) -> Profile:
    profile: Profile = Profile.objects.create(
        user=user,
        display_name=slug,
        date_of_birth="1980-05-01",
        sex="M",
        ethnicity="Italian",
        height_cm="180.5",
    )
    SocialHandle.objects.create(profile=profile, platform="telegram", handle="@a")
    return profile


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def session_client(user: User) -> APIClient:
    """Signed in by browser session, with CSRF enforced as in a real browser."""
    client = APIClient(enforce_csrf_checks=True)
    assert client.login(email=user.email, password=PW)
    return client


def post(client: APIClient, path: str, body: Any) -> Response:
    response: Response = client.post(path, body, format="json")
    return response


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_on_the_m00_contract():
    done = subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), str(CONTRACT_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout
    assert done.stdout == "contract check: 1 contract(s), 0 problem(s)\n"
    files, problems = check.discover(check.DEFAULT_ROOT)
    assert CONTRACT_PATH in files
    assert problems == []


def _contract_path(route: str) -> str:
    return "/api/" + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


def _methods(view_class: type) -> set[str]:
    allowed: list[str] = view_class().allowed_methods
    return {name.lower() for name in allowed} - {"options"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_account_route_and_method_is_in_the_contract():
    routed: dict[str, set[str]] = {}
    for pattern in account_urls.urlpatterns:
        path = _contract_path(str(pattern.pattern))
        view_class = pattern.callback.view_class
        # The route is really served under /api/ by this view.
        assert resolve(re.sub(r"\{\w+\}", "x", path)).func.view_class is view_class
        routed[path] = _methods(view_class)
    described = {
        path: set(item) & check.METHODS for path, item in CONTRACT["paths"].items()
    }
    assert described == routed
    assert len(routed) == 10


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.usefixtures("public_after_trial")
def test_removed_response_property_names_the_endpoint_and_the_property():
    make_profile(make_user(), "alice")
    drifted = copy.deepcopy(CONTRACT)
    profile = drifted["components"]["schemas"]["Profile"]
    del profile["properties"]["height_cm"]
    profile["required"].remove("height_cm")
    response = APIClient().get("/api/profiles/alice/")
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted,
            "GET",
            "/api/profiles/alice/",
            response.status_code,
            response.json(),
        )
    assert str(caught.value).splitlines() == [
        "GET /api/profiles/alice/ -> 200: response drifts from the contract:",
        "  $.height_cm: property is not in the contract",
    ]


# --- POST /api/auth/register/ -------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_register_follows_the_contract(settings):
    settings.BIOHACKIT_DEMO_MODE = False
    client = APIClient()
    account = {"email": "a@example.com", "password": PW, "display_name": "alice"}
    created = matches("POST", REGISTER, post(client, REGISTER, account), 201)
    assert created["profile"]["display_name"] == "alice"
    matches("POST", REGISTER, post(client, REGISTER, {}), 400)
    taken = matches(
        "POST", REGISTER, post(client, REGISTER, {**account, "password": "123"}), 400
    )
    assert set(taken) == {"email", "password", "display_name"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_register_closed_in_demo_mode_follows_the_contract(settings):
    settings.BIOHACKIT_DEMO_MODE = True
    account = {"email": "new@example.com", "password": PW}
    matches("POST", REGISTER, post(APIClient(), REGISTER, account), 403)
    assert not User.objects.exists()


# --- POST /api/auth/token/ and /api/auth/token/refresh/ -----------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_token_follows_the_contract():
    make_user()
    client = APIClient()
    good = {"email": "a@example.com", "password": PW}
    matches("POST", TOKEN, post(client, TOKEN, good), 200)
    matches("POST", TOKEN, post(client, TOKEN, {}), 400)
    matches("POST", TOKEN, post(client, TOKEN, {**good, "password": "wrong"}), 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_token_refresh_follows_the_contract():
    make_user()
    client = APIClient()
    pair = post(client, TOKEN, {"email": "a@example.com", "password": PW}).json()
    refreshed = matches(
        "POST", REFRESH, post(client, REFRESH, {"refresh": pair["refresh"]}), 200
    )
    assert set(refreshed) == {"access"}
    matches("POST", REFRESH, post(client, REFRESH, {}), 400)
    refused = matches("POST", REFRESH, post(client, REFRESH, {"refresh": "bad"}), 401)
    assert set(refused) == {"detail", "code"}


# --- GET /api/auth/me/ --------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_me_follows_the_contract():
    bare = make_user("bare@example.com")
    assert matches("GET", ME, signed_in(bare).get(ME), 200)["profile"] is None
    user = make_user(username="alice1")
    make_profile(user, "alice")
    me = matches("GET", ME, signed_in(user).get(ME), 200)
    assert me["profile"]["height_cm"] == "180.5"
    assert me["profile"]["social_handles"][0]["platform"] == "telegram"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_me_without_valid_credentials_follows_the_contract():
    client = APIClient()
    assert set(matches("GET", ME, client.get(ME), 401)) == {"detail"}
    client.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refused = matches("GET", ME, client.get(ME), 401)
    assert set(refused) == {"detail", "code", "messages"}


# --- GET and POST /api/auth/me/erase/ -----------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_erase_notice_follows_the_contract():
    notice = matches("GET", ERASE, signed_in(make_user()).get(ERASE), 200)
    assert set(notice["choices"]) == {"delete_everything", "keep_for_research"}
    matches("GET", ERASE, APIClient().get(ERASE), 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_erase_follows_the_contract():
    user = make_user()
    client = signed_in(user)
    matches("POST", ERASE, post(APIClient(), ERASE, DELETE), 401)
    matches("POST", ERASE, post(client, ERASE, {"choice": "other"}), 400)
    matches("POST", ERASE, post(client, ERASE, {**DELETE, "confirm": "yes"}), 400)
    keep = {"choice": "keep_for_research", "confirm": True}
    matches("POST", ERASE, post(client, ERASE, keep), 409)
    assert User.objects.filter(pk=user.pk).exists()
    matches("POST", ERASE, post(client, ERASE, DELETE), 200)
    assert not User.objects.filter(pk=user.pk).exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_refused_erasure_of_a_demo_account_follows_the_contract(settings):
    settings.BIOHACKIT_DEMO_MODE = True
    user = make_user(is_demo=True)
    matches("POST", ERASE, post(signed_in(user), ERASE, DELETE), 403)
    assert User.objects.filter(pk=user.pk).exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_session_write_without_csrf_token_follows_the_contract():
    user = make_user()
    client = session_client(user)
    matches("GET", ME, client.get(ME), 200)
    matches("POST", ERASE, post(client, ERASE, DELETE), 403)
    renamed = client.patch(USERNAME, {"username": "alice1"}, format="json")
    matches("PATCH", USERNAME, renamed, 403)
    user.refresh_from_db()
    assert user.username is None


# --- GET and PATCH /api/me/username -------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_username_follows_the_contract():
    client = signed_in(make_user())
    state = matches("GET", USERNAME, client.get(USERNAME), 200)
    assert state == {"username": None, "suggestion": None}
    changed = client.patch(USERNAME, {"username": " alice1 "}, format="json")
    assert matches("PATCH", USERNAME, changed, 200) == {"username": "alice1"}
    assert matches("GET", USERNAME, client.get(USERNAME), 200)["username"] == "alice1"
    matches("GET", USERNAME, APIClient().get(USERNAME), 401)
    anonymous = APIClient().patch(USERNAME, {"username": "bob1"}, format="json")
    matches("PATCH", USERNAME, anonymous, 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "empty"),
        ("a@b.it", "email"),
        ("ab", "length"),
        ("-bob", "characters"),
        ("Taken1", "taken"),
    ],
)
def test_refused_username_follows_the_contract(value, code):
    make_user("owner@example.com", username="taken1")
    client = signed_in(make_user())
    refused = client.patch(USERNAME, {"username": value}, format="json")
    assert matches("PATCH", USERNAME, refused, 400)["code"] == code


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_refused_username_of_a_demo_account_follows_the_contract(settings):
    settings.BIOHACKIT_DEMO_MODE = True
    user = make_user(username="persona1", is_demo=True)
    refused = signed_in(user).patch(USERNAME, {"username": "other1"}, format="json")
    matches("PATCH", USERNAME, refused, 403)
    user.refresh_from_db()
    assert user.username == "persona1"


# --- GET and PATCH /api/me/about ----------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_about_me_follows_the_contract():
    client = signed_in(make_user())
    empty = matches("GET", ABOUT, client.get(ABOUT), 200)
    assert empty == {"date_of_birth": None, "sex": "", "height_cm": None}
    given = {"date_of_birth": "1980-05-01", "sex": "F", "height_cm": "170.5"}
    changed = client.patch(ABOUT, given, format="json")
    assert matches("PATCH", ABOUT, changed, 200) == given
    assert matches("GET", ABOUT, client.get(ABOUT), 200) == given
    matches("GET", ABOUT, APIClient().get(ABOUT), 401)
    anonymous = APIClient().patch(ABOUT, given, format="json")
    matches("PATCH", ABOUT, anonymous, 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "code"),
    [
        ([], "not_an_object"),
        ({"weight": "1"}, "unknown_field"),
        ({"height_cm": 170}, "not_text"),
        ({"date_of_birth": "1980-02-30"}, "date_invalid"),
        ({"date_of_birth": "9999-01-01"}, "date_in_future"),
        ({"sex": "Z"}, "sex_unknown"),
        ({"height_cm": "0"}, "height_invalid"),
        ({"height_cm": "170.55"}, "height_does_not_fit"),
    ],
)
def test_each_refusal_of_about_me_follows_the_contract(body, code):
    refused = signed_in(make_user()).patch(ABOUT, body, format="json")
    assert matches("PATCH", ABOUT, refused, 400)["code"] == code


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_about_me_without_csrf_and_over_its_rate_follows_the_contract(monkeypatch):
    user = make_user()
    unsafe = session_client(user).patch(ABOUT, {"sex": "F"}, format="json")
    matches("PATCH", ABOUT, unsafe, 403)
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "about_me": "1/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = signed_in(user)
    matches("GET", ABOUT, client.get(ABOUT), 200)
    matches("GET", ABOUT, client.get(ABOUT), 429)
    late = client.patch(ABOUT, {"sex": "F"}, format="json")
    matches("PATCH", ABOUT, late, 429)
    assert not Profile.objects.filter(user=user).exists()


# --- GET /api/demo/personas and POST /api/demo/login --------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_demo_endpoints_follow_the_contract_in_demo_mode(settings):
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    Profile.objects.create(
        user=make_user("p@example.com", username="Persona1", is_demo=True),
        display_name="persona-one",
    )
    client = APIClient()
    rows = matches("GET", PERSONAS, client.get(PERSONAS), 200)
    assert rows == [
        {"display_name": "persona-one", "username": "Persona1", "password": "demo-pass"}
    ]
    wrong = {"username": "persona1", "password": "no"}
    matches("POST", DEMO_LOGIN, post(client, DEMO_LOGIN, wrong), 400)
    right = {"username": "persona1", "password": PW}
    matches("POST", DEMO_LOGIN, post(client, DEMO_LOGIN, right), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_empty_persona_list_follows_the_contract(settings):
    settings.BIOHACKIT_DEMO_MODE = True
    assert matches("GET", PERSONAS, APIClient().get(PERSONAS), 200) == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_demo_endpoints_follow_the_contract_with_demo_mode_off(settings):
    settings.BIOHACKIT_DEMO_MODE = False
    make_user("p@example.com", username="Persona1", is_demo=True)
    client = APIClient()
    matches("GET", PERSONAS, client.get(PERSONAS), 404)
    body = {"username": "persona1", "password": PW}
    matches("POST", DEMO_LOGIN, post(client, DEMO_LOGIN, body), 404)


# --- request bodies that are not a JSON object ---------------------------------------


def send_raw(client: APIClient, method: str, path: str, raw: str) -> Response:
    """Send `raw` as the JSON body, without encoding it."""
    send = client.patch if method == "PATCH" else client.post
    response: Response = send(path, data=raw, content_type="application/json")
    return response


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "path", "needs_sign_in"),
    [
        ("POST", REGISTER, False),
        ("POST", TOKEN, False),
        ("POST", REFRESH, False),
        ("PATCH", USERNAME, True),
        ("PATCH", ABOUT, True),
        ("POST", ERASE, True),
        ("POST", DEMO_LOGIN, False),
    ],
)
def test_unparseable_json_body_follows_the_contract(
    settings, method, path, needs_sign_in
):
    settings.BIOHACKIT_DEMO_MODE = path == DEMO_LOGIN
    user = make_user()
    client = signed_in(user) if needs_sign_in else APIClient()
    refused = matches(method, path, send_raw(client, method, path, "{"), 400)
    assert set(refused) == {"detail"}
    assert refused["detail"].startswith("JSON parse error")
    assert User.objects.filter(pk=user.pk).exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("path", [REGISTER, TOKEN, REFRESH])
@pytest.mark.parametrize("raw", ["[1]", '"text"', "1", "null"])
def test_json_body_that_is_not_an_object_follows_the_contract(settings, path, raw):
    settings.BIOHACKIT_DEMO_MODE = False
    refused = matches("POST", path, send_raw(APIClient(), "POST", path, raw), 400)
    assert set(refused) == {"non_field_errors"}


@pytest.mark.parametrize(
    ("method", "path", "needs_sign_in"),
    [("PATCH", USERNAME, True), ("POST", ERASE, True), ("POST", DEMO_LOGIN, False)],
)
@pytest.mark.parametrize("raw", ["[1]", '"text"', "1", "null"])
def test_known_defect_non_object_body_is_a_500_the_contract_does_not_list(
    settings, method, path, needs_sign_in, raw
):
    """Q1601 (see also Q1603 below): these three views call `.get` on the body and crash when it is not an
    object. The contract lists no 500 on purpose. When the views answer 400 instead,
    this test fails: move these cases to the contract tests above."""
    settings.BIOHACKIT_DEMO_MODE = path == DEMO_LOGIN
    user = make_user()
    client = APIClient(raise_request_exception=False)
    if needs_sign_in:
        client.force_authenticate(user)
    response = send_raw(client, method, path, raw)
    assert response.status_code == 500
    assert "500" not in CONTRACT["paths"][path][method.lower()]["responses"]
    assert User.objects.filter(pk=user.pk).exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_known_defect_refresh_after_erasure_is_a_500_the_contract_does_not_list():
    """Q1603: a refresh token outlives the erasure of its account, and the stock
    refresh view crashes when it looks the user up. The contract lists no 500 on
    purpose. When the endpoint answers 401 instead, this test fails: move the case to
    test_token_refresh_follows_the_contract."""
    user = make_user()
    client = APIClient(raise_request_exception=False)
    pair = post(client, TOKEN, {"email": user.email, "password": PW}).json()
    matches("POST", ERASE, post(signed_in(user), ERASE, DELETE), 200)
    assert not User.objects.exists()
    response = post(client, REFRESH, {"refresh": pair["refresh"]})
    assert response.status_code == 500
    assert "500" not in CONTRACT["paths"][REFRESH]["post"]["responses"]


# --- GET /api/profiles/{display_name}/ ----------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.usefixtures("public_after_trial")
def test_public_profile_follows_the_contract():
    make_profile(make_user(username="alice1"), "alice")
    Profile.objects.create(user=make_user("b@example.com"), display_name="bare")
    client = APIClient()
    full = matches(
        "GET", "/api/profiles/alice/", client.get("/api/profiles/alice/"), 200
    )
    assert full["sex"] == "M" and full["date_of_birth"] == "1980-05-01"
    bare = matches("GET", "/api/profiles/bare/", client.get("/api/profiles/bare/"), 200)
    assert bare["sex"] == "" and bare["height_cm"] is None
    matches("GET", "/api/profiles/nobody/", client.get("/api/profiles/nobody/"), 404)
    Profile.objects.filter(display_name="alice").update(is_public=False)
    matches("GET", "/api/profiles/alice/", client.get("/api/profiles/alice/"), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` calls above, and its call are updated."""
    listed = {
        (method.upper(), path, int(status))
        for path, item in CONTRACT["paths"].items()
        for method, operation in item.items()
        if method in check.METHODS
        for status in operation["responses"]
    }
    assert listed == CALLED


CALLED = {
    ("POST", REGISTER, 201),
    ("POST", REGISTER, 400),
    ("POST", REGISTER, 403),
    ("POST", TOKEN, 200),
    ("POST", TOKEN, 400),
    ("POST", TOKEN, 401),
    ("POST", REFRESH, 200),
    ("POST", REFRESH, 400),
    ("POST", REFRESH, 401),
    ("GET", ME, 200),
    ("GET", ME, 401),
    ("GET", ERASE, 200),
    ("GET", ERASE, 401),
    ("POST", ERASE, 200),
    ("POST", ERASE, 400),
    ("POST", ERASE, 401),
    ("POST", ERASE, 403),
    ("POST", ERASE, 409),
    ("GET", USERNAME, 200),
    ("GET", USERNAME, 401),
    ("PATCH", USERNAME, 200),
    ("PATCH", USERNAME, 400),
    ("PATCH", USERNAME, 401),
    ("PATCH", USERNAME, 403),
    ("GET", ABOUT, 200),
    ("GET", ABOUT, 401),
    ("GET", ABOUT, 429),
    ("PATCH", ABOUT, 200),
    ("PATCH", ABOUT, 400),
    ("PATCH", ABOUT, 401),
    ("PATCH", ABOUT, 403),
    ("PATCH", ABOUT, 429),
    ("GET", PERSONAS, 200),
    ("GET", PERSONAS, 404),
    ("POST", DEMO_LOGIN, 200),
    ("POST", DEMO_LOGIN, 400),
    ("POST", DEMO_LOGIN, 404),
    ("GET", "/api/profiles/{display_name}/", 200),
    ("GET", "/api/profiles/{display_name}/", 404),
}
