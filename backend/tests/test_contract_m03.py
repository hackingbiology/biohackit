# SPDX-License-Identifier: AGPL-3.0-or-later
"""The M03 substance registry contract (x05 d03 part 1): openspec/contracts/m03/api.json.

The ten registry routes of backend/substances/urls.py are called through the Django
test client and the real response is checked against the contract, for each status the
contract lists. The other routes of that file (products, extractions) are named in
PENDING_LATER_PARTS until a later part of d03 describes them. All rows are hand-written
synthetic fixtures (invented names, TEST- codes): no real substance, code or synonym.
"""

from __future__ import annotations

import copy
import re
import subprocess
import sys
from datetime import date
from typing import Any

import pytest
from django.core.cache import cache
from django.db import transaction
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from substances import urls as substance_urls
from substances.models import (
    CodeSystem,
    ReviewReason,
    ReviewStatus,
    Substance,
    SubstanceCode,
    SubstanceReviewItem,
    SubstanceSynonym,
    normalise_name,
)
from tests.contracts import (
    CHECK_SCRIPT,
    assert_matches_contract,
    check,
    load_contract,
)

CONTRACT_PATH = check.DEFAULT_ROOT / "m03" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
PREFIX = "/api/substances/"
LIST = PREFIX
DETAIL = PREFIX + "{pk}/"
CODES = PREFIX + "{pk}/codes/"
CODE = PREFIX + "{pk}/codes/{code_id}/"
RESOLVE = PREFIX + "resolve/"
SYNONYMS = PREFIX + "synonyms/"
APPROVE = PREFIX + "synonyms/{synonym_id}/approve/"
QUEUE = PREFIX + "review-queue/"
ITEM_RESOLVE = PREFIX + "review-queue/{item_id}/resolve/"
ITEM_REJECT = PREFIX + "review-queue/{item_id}/reject/"
# Routes of backend/substances/urls.py that a later part of d03 will describe.
PENDING_LATER_PARTS: dict[str, set[str]] = {
    PREFIX + "products/": {"get", "post"},
    PREFIX + "products/{pk}/": {"get", "patch"},
    PREFIX + "products/{pk}/ingredients/": {"post"},
    PREFIX + "products/{pk}/ingredients/{ingredient_id}/": {"patch", "delete"},
    PREFIX + "extractions/": {"post"},
    PREFIX + "extractions/{extraction_id}/": {"get"},
    PREFIX + "extractions/{extraction_id}/items/{item_id}/decide/": {"post"},
    PREFIX + "extractions/{extraction_id}/commit/": {"post"},
}
PW = "correct-horse-battery-9"
UNKNOWN = 999999
SOURCE = "synthetic contract fixture"
NEW_CODE = {
    "system": "unii",
    "code": "TEST-CODE-2",
    "source": SOURCE,
    "fetched_on": "2026-01-03",
}
# A lone UTF-16 surrogate, written as a JSON escape: valid JSON, not valid text.
SURROGATE = "\\ud800"

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def staff_user() -> User:
    # No password: hashing one is slow, and only the session tests sign in with it.
    made: User = User.objects.create_user(
        email="staff@example.com", password=None, is_staff=True
    )
    return made


@pytest.fixture
def member_user() -> User:
    made: User = User.objects.create_user(email="member@example.com", password=None)
    return made


def signed_in(user: User) -> APIClient:
    api = APIClient()
    api.force_authenticate(user)
    return api


def session_client(user: User) -> APIClient:
    """Signed in by browser session, with CSRF enforced as in a real browser."""
    user.set_password(PW)
    user.save()
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=user.email, password=PW)
    return browser


@pytest.fixture
def staff(staff_user: User) -> APIClient:
    return signed_in(staff_user)


@pytest.fixture
def member(member_user: User) -> APIClient:
    return signed_in(member_user)


@pytest.fixture
def substance() -> Substance:
    made: Substance = Substance.objects.create(name="Test substance")
    return made


@pytest.fixture
def code(substance: Substance) -> SubstanceCode:
    made: SubstanceCode = SubstanceCode.objects.create(
        substance=substance,
        system=CodeSystem.RXCUI,
        code="TEST-CODE-1",
        source=SOURCE,
        fetched_on=date(2026, 1, 2),
    )
    return made


def add_synonym(
    substance: Substance, name: str, reviewer: User | None = None
) -> SubstanceSynonym:
    made: SubstanceSynonym = SubstanceSynonym.objects.create(
        substance=substance,
        name=name,
        normalised_name=normalise_name(name),
        language="en",
        source=SOURCE,
        reviewer=reviewer,
        reviewed_at=timezone.now() if reviewer else None,
    )
    return made


def add_item(name: str = "zorblax unknown") -> SubstanceReviewItem:
    made: SubstanceReviewItem = SubstanceReviewItem.objects.create(
        submitted_name=name,
        normalised_name=normalise_name(name),
        reason=ReviewReason.NO_MATCH,
    )
    return made


def url(template: str, **ids: int) -> str:
    return template.format(**ids)


def post(client: APIClient, path: str, body: Any = None) -> Response:
    response: Response = client.post(path, body, format="json")
    return response


def patch(client: APIClient, path: str, body: Any) -> Response:
    response: Response = client.patch(path, body, format="json")
    return response


def send_raw(client: APIClient, method: str, path: str, raw: str) -> Response:
    """Send `raw` as the JSON body, without encoding it."""
    send = client.patch if method == "PATCH" else client.post
    response: Response = send(path, data=raw, content_type="application/json")
    return response


def matches(method: str, path: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body."""
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, method, path, status, body)
    return body


def refused(method: str, path: str, response: Response, key: str) -> None:
    """A 400 that follows the contract and holds one message under `key`."""
    body = matches(method, path, response, 400)
    assert set(body) == {key}, body


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_on_the_m03_contract():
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


def _nodes(node: Any) -> list[dict[str, Any]]:
    """Every JSON object of the contract."""
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        found.append(node)
        for child in node.values():
            found.extend(_nodes(child))
    elif isinstance(node, list):
        for child in node:
            found.extend(_nodes(child))
    return found


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_no_mapping_and_no_code_system_is_written():
    """The repository states no FHIR or OMOP mapping for a registry resource and no
    system URI for a substance code (Q1720, Q1721), so the contract writes none."""
    schemas = CONTRACT["components"]["schemas"]
    assert all(schema["x-mapping"] == "none" for schema in schemas.values())
    keys = {key for node in _nodes(CONTRACT) for key in node}
    assert not keys & {"x-fhir", "x-omop", "x-coded", "x-code-system"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_enums_are_the_choices_of_the_models():
    schemas = CONTRACT["components"]["schemas"]
    systems = CodeSystem.values
    assert schemas["SubstanceCode"]["properties"]["system"]["enum"] == systems
    assert schemas["CodeCreate"]["properties"]["system"]["enum"] == systems
    assert schemas["CodeEdit"]["properties"]["system"]["enum"] == systems
    item = schemas["ReviewItem"]["properties"]
    assert item["reason"]["enum"] == ReviewReason.values
    assert item["status"]["enum"] == ReviewStatus.values
    outcome = schemas["NameResolution"]["properties"]
    assert outcome["reason"]["enum"] == [*ReviewReason.values, None]
    parameter = CONTRACT["paths"][QUEUE]["get"]["parameters"][0]
    assert parameter["schema"]["enum"] == ReviewStatus.values


# --- routes -------------------------------------------------------------------------


def _contract_path(route: str) -> str:
    return PREFIX + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


def _methods(view_class: type) -> set[str]:
    allowed: list[str] = view_class().allowed_methods
    return {name.lower() for name in allowed} - {"options"}


def _concrete(path: str) -> str:
    return re.sub(r"\{\w+\}", "1", path)


def _resolves(path: str) -> bool:
    try:
        resolve(_concrete(path))
    except Resolver404:
        return False
    return True


def route_differences(
    contract: dict[str, Any], pending: dict[str, set[str]]
) -> list[str]:
    """What differs between backend/substances/urls.py and the contract's paths plus
    the routes left for later parts."""
    routed: dict[str, set[str]] = {}
    for pattern in substance_urls.urlpatterns:
        path = _contract_path(str(pattern.pattern))
        view_class = pattern.callback.view_class
        # The route is really served under /api/substances/ by this view.
        assert resolve(_concrete(path)).func.view_class is view_class
        routed[path] = _methods(view_class)
    described = {
        path: set(item) & check.METHODS for path, item in contract["paths"].items()
    }
    differences = [
        f"{path}: the contract path does not resolve to a route"
        for path in sorted(described)
        if not _resolves(path)
    ]
    for path in sorted(set(described) & set(pending)):
        differences.append(f"{path}: in the contract and still listed as pending")
    known = {**pending, **described}
    for path in sorted(set(routed) | set(known)):
        for method in sorted(routed.get(path, set()) - known.get(path, set())):
            differences.append(
                f"{method.upper()} {path}: neither in the contract nor pending"
            )
        for method in sorted(known.get(path, set()) - routed.get(path, set())):
            differences.append(f"{method.upper()} {path}: not served by the route")
    return differences


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_substance_route_and_method_is_in_the_contract_or_pending():
    assert route_differences(CONTRACT, PENDING_LATER_PARTS) == []
    assert set(CONTRACT["paths"]) == {
        LIST,
        DETAIL,
        CODES,
        CODE,
        RESOLVE,
        SYNONYMS,
        APPROVE,
        QUEUE,
        ITEM_RESOLVE,
        ITEM_REJECT,
    }
    assert len(substance_urls.urlpatterns) == 10 + len(PENDING_LATER_PARTS)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_route_comparison_names_what_is_in_neither_list_and_what_is_not_served():
    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][CODES]
    assert route_differences(no_route, PENDING_LATER_PARTS) == [
        f"POST {CODES}: neither in the contract nor pending"
    ]

    products = PREFIX + "products/"
    not_pending = {k: v for k, v in PENDING_LATER_PARTS.items() if k != products}
    assert route_differences(CONTRACT, not_pending) == [
        f"GET {products}: neither in the contract nor pending",
        f"POST {products}: neither in the contract nor pending",
    ]

    no_method = copy.deepcopy(CONTRACT)
    no_method["paths"][QUEUE]["post"] = no_method["paths"][QUEUE].pop("get")
    assert route_differences(no_method, PENDING_LATER_PARTS) == [
        f"GET {QUEUE}: neither in the contract nor pending",
        f"POST {QUEUE}: not served by the route",
    ]

    dead = copy.deepcopy(CONTRACT)
    dead["paths"][PREFIX + "classes/"] = dead["paths"][QUEUE]
    assert route_differences(dead, PENDING_LATER_PARTS) == [
        f"{PREFIX}classes/: the contract path does not resolve to a route",
        f"GET {PREFIX}classes/: not served by the route",
    ]

    twice = {**PENDING_LATER_PARTS, RESOLVE: {"post"}}
    assert route_differences(CONTRACT, twice) == [
        f"{RESOLVE}: in the contract and still listed as pending"
    ]


# --- drift is named -----------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(member, code):
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["SubstanceCode"]
    del schema["properties"]["provisional"]
    schema["required"].remove("provisional")
    response = member.get(LIST)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", LIST, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {LIST} -> 200: response drifts from the contract:",
        "  $[0].codes[0].provisional: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(member, substance):
    drifted = copy.deepcopy(CONTRACT)
    drifted["components"]["schemas"]["Substance"]["properties"]["id"] = {
        "type": "string"
    }
    path = url(DETAIL, pk=substance.pk)
    response = member.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.id: expected string, got integer",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_undeclared_status_names_the_endpoint_and_the_status(member):
    drifted = copy.deepcopy(CONTRACT)
    del drifted["paths"][LIST]["post"]["responses"]["403"]
    response = post(member, LIST, {"name": "Test substance"})
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "POST", LIST, response.status_code, response.json()
        )
    assert str(caught.value) == (
        f"POST {LIST} -> 403: status 403 is not in the contract "
        "(documented: 201, 400, 401)"
    )


# --- GET and POST /api/substances/ --------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_substance_list_follows_the_contract(member, staff):
    assert matches("GET", LIST, member.get(LIST), 200) == []
    bare = Substance.objects.create(name="Test substance")
    classed = Substance.objects.create(
        name="Test substance two",
        substance_class="Test class",
        class_source=SOURCE,
        class_fetched_on=date(2026, 1, 2),
    )
    SubstanceCode.objects.create(
        substance=classed,
        system=CodeSystem.ATC,
        code="TEST-CODE-1",
        source=SOURCE,
        fetched_on=date(2026, 1, 2),
    )
    rows = matches("GET", LIST, member.get(LIST), 200)
    assert [row["id"] for row in rows] == [bare.pk, classed.pk]
    assert rows[0]["class_fetched_on"] is None and rows[0]["codes"] == []
    assert rows[1]["class_fetched_on"] == "2026-01-02"
    assert rows[1]["codes"][0]["provisional"] is True
    assert matches("GET", LIST, staff.get(LIST), 200) == rows


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_substance_create_follows_the_contract(staff):
    bare = matches("POST", LIST, post(staff, LIST, {"name": " Test substance "}), 201)
    assert bare["name"] == "Test substance" and bare["substance_class"] == ""
    full = {
        "name": "Test substance two",
        "substance_class": "Test class",
        "class_source": SOURCE,
        "class_fetched_on": "2026-01-02",
        "codes": [NEW_CODE, {**NEW_CODE, "system": "atc"}],
    }
    made = matches("POST", LIST, post(staff, LIST, full), 201)
    assert [c["system"] for c in made["codes"]] == ["unii", "atc"]
    assert made["codes"][0]["fetched_on"] == "2026-01-03"


CLASSED = {"name": "Test substance", "substance_class": "Test class"}


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "name"),
        ({"name": 1}, "name"),
        ({"name": "x" * 201}, "name"),
        ({"name": "a\x00b"}, "name"),
        ({"name": "Test substance", "substance_class": 1}, "substance_class"),
        (CLASSED, "class_source"),
        ({**CLASSED, "class_source": SOURCE}, "class_fetched_on"),
        ({"name": "Test substance", "codes": "TEST"}, "codes"),
        ({"name": "Test substance", "codes": [NEW_CODE, NEW_CODE]}, "codes"),
        ({"name": "Test substance", "codes": [{**NEW_CODE, "system": "x"}]}, "system"),
        ({"name": "Test substance", "codes": [{**NEW_CODE, "code": ""}]}, "code"),
        ({"name": "Test substance", "codes": [{**NEW_CODE, "source": " "}]}, "source"),
        (
            {"name": "Test substance", "codes": [{**NEW_CODE, "fetched_on": "x"}]},
            "fetched_on",
        ),
        (
            {"name": "Test substance", "codes": [{**NEW_CODE, "provisional": False}]},
            "provisional",
        ),
        ([1], "detail"),
        ("text", "detail"),
    ],
)
def test_refused_substance_create_follows_the_contract(staff, body, key):
    refused("POST", LIST, post(staff, LIST, body), key)
    assert not Substance.objects.exists()


# --- GET and PATCH /api/substances/{pk}/ --------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_substance_detail_follows_the_contract(member, staff, code):
    path = url(DETAIL, pk=code.substance_id)
    seen = matches("GET", path, member.get(path), 200)
    assert seen["codes"][0]["code"] == "TEST-CODE-1"
    missing = url(DETAIL, pk=UNKNOWN)
    assert set(matches("GET", missing, member.get(missing), 404)) == {"detail"}
    assert set(matches("PATCH", missing, patch(staff, missing, {}), 404)) == {"detail"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_substance_edit_follows_the_contract(staff, code):
    path = url(DETAIL, pk=code.substance_id)
    renamed = matches("PATCH", path, patch(staff, path, {"name": "Renamed test"}), 200)
    assert renamed["name"] == "Renamed test" and len(renamed["codes"]) == 1
    classed = {
        "substance_class": "Test class",
        "class_source": SOURCE,
        "class_fetched_on": "2026-01-02",
    }
    changed = matches("PATCH", path, patch(staff, path, classed), 200)
    assert changed["class_fetched_on"] == "2026-01-02"
    cleared = matches("PATCH", path, patch(staff, path, {"substance_class": ""}), 200)
    assert (cleared["class_source"], cleared["class_fetched_on"]) == ("", None)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({"name": ""}, "name"),
        ({"substance_class": 1}, "substance_class"),
        ({"substance_class": "Test class"}, "class_source"),
        ({"substance_class": "Test class", "class_source": SOURCE}, "class_fetched_on"),
        ("text", "detail"),
    ],
)
def test_refused_substance_edit_follows_the_contract(staff, substance, body, key):
    path = url(DETAIL, pk=substance.pk)
    refused("PATCH", path, patch(staff, path, body), key)
    substance.refresh_from_db()
    assert (substance.name, substance.substance_class) == ("Test substance", "")


# --- POST /api/substances/{pk}/codes/ and PATCH .../codes/{code_id}/ ----------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_code_create_follows_the_contract(staff, substance):
    path = url(CODES, pk=substance.pk)
    made = matches("POST", path, post(staff, path, NEW_CODE), 201)
    assert made == {**NEW_CODE, "id": made["id"], "provisional": True}
    missing = url(CODES, pk=UNKNOWN)
    matches("POST", missing, post(staff, missing, NEW_CODE), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({**NEW_CODE, "system": ["unii"]}, "system"),
        ({**NEW_CODE, "code": "x" * 65}, "code"),
        ({**NEW_CODE, "code": "TEST-CODE-1", "system": "rxcui"}, "code"),
        ({**NEW_CODE, "source": ""}, "source"),
        ({**NEW_CODE, "fetched_on": "2999-01-01"}, "fetched_on"),
        ({**NEW_CODE, "fetched_on": None}, "fetched_on"),
        ({**NEW_CODE, "provisional": True}, "provisional"),
        ([NEW_CODE], "detail"),
    ],
)
def test_refused_code_create_follows_the_contract(staff, code, body, key):
    path = url(CODES, pk=code.substance_id)
    refused("POST", path, post(staff, path, body), key)
    assert SubstanceCode.objects.count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_code_edit_follows_the_contract(staff, code):
    path = url(CODE, pk=code.substance_id, code_id=code.pk)
    dated = matches(
        "PATCH", path, patch(staff, path, {"fetched_on": "2026-01-05"}), 200
    )
    assert dated["fetched_on"] == "2026-01-05" and dated["code"] == "TEST-CODE-1"
    change = {"code": "TEST-CODE-3", "system": "atc", "fetched_on": "2026-01-06"}
    changed = matches("PATCH", path, patch(staff, path, change), 200)
    assert (changed["system"], changed["code"]) == ("atc", "TEST-CODE-3")
    assert changed["provisional"] is True
    other = Substance.objects.create(name="Test substance two")
    for missing in (
        url(CODE, pk=code.substance_id, code_id=UNKNOWN),
        url(CODE, pk=other.pk, code_id=code.pk),
        url(CODE, pk=UNKNOWN, code_id=code.pk),
    ):
        matches("PATCH", missing, patch(staff, missing, change), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({"code": "TEST-CODE-3"}, "fetched_on"),
        ({"system": "nope", "fetched_on": "2026-01-05"}, "system"),
        ({"code": " ", "fetched_on": "2026-01-05"}, "code"),
        ({"code": "TEST-CODE-9", "fetched_on": "2026-01-05"}, "code"),
        ({"source": 1, "fetched_on": "2026-01-05"}, "source"),
        ({"fetched_on": "05/01/2026"}, "fetched_on"),
        ({"provisional": False}, "provisional"),
        (7, "detail"),
    ],
)
def test_refused_code_edit_follows_the_contract(staff, code, body, key):
    SubstanceCode.objects.create(
        substance=code.substance,
        system=CodeSystem.RXCUI,
        code="TEST-CODE-9",
        source=SOURCE,
        fetched_on=date(2026, 1, 2),
    )
    path = url(CODE, pk=code.substance_id, code_id=code.pk)
    refused("PATCH", path, patch(staff, path, body), key)
    code.refresh_from_db()
    assert (code.code, code.fetched_on) == ("TEST-CODE-1", date(2026, 1, 2))


# --- POST /api/substances/resolve/ --------------------------------------------------


def resolved(client: APIClient, name: str) -> Any:
    return matches("POST", RESOLVE, post(client, RESOLVE, {"name": name}), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_resolved_name_follows_the_contract(member, staff, staff_user, code):
    add_synonym(code.substance, "zorblax", staff_user)
    for client in (member, staff):
        body = resolved(client, "  ZORBLAX ")
        assert (body["status"], body["reason"]) == ("resolved", None)
        assert body["substance"]["id"] == code.substance_id
        assert body["codes"] == body["substance"]["codes"] != []
        assert (body["review_item_id"], body["candidates"]) == (None, [])
    assert not SubstanceReviewItem.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_each_ambiguous_reason_follows_the_contract(member, staff, staff_user, code):
    """Hand-made rows for the five reasons a name is queued (ReviewReason)."""
    other = Substance.objects.create(name="Test substance two")
    add_synonym(code.substance, "zorblaxine", staff_user)
    add_synonym(code.substance, "quibblix")
    add_synonym(code.substance, "twofold test name", staff_user)
    add_synonym(other, "twofold test name", staff_user)
    add_synonym(other, "codeless test name", staff_user)
    wanted = {
        "vantrelloquist": ("no_match", []),
        "quibblix": ("unreviewed_synonym", [code.substance_id]),
        "zorblaxina": ("near_match", [code.substance_id]),
        "twofold test name": ("several_substances", [code.substance_id, other.pk]),
        "codeless test name": ("no_code", [other.pk]),
    }
    for name, (reason, candidate_ids) in wanted.items():
        seen = resolved(member, name)
        assert (seen["status"], seen["reason"]) == ("ambiguous", reason)
        assert (seen["substance"], seen["codes"], seen["candidates"]) == (None, [], [])
        as_staff = resolved(staff, name)
        assert as_staff["review_item_id"] == seen["review_item_id"]  # reused
        assert [c["id"] for c in as_staff["candidates"]] == candidate_ids
    assert SubstanceReviewItem.objects.count() == len(wanted)
    with_language = {"name": "vantrelloquist", "language": "it"}
    queued = matches("POST", RESOLVE, post(member, RESOLVE, with_language), 200)
    assert SubstanceReviewItem.objects.get(pk=queued["review_item_id"]).language == "it"
    no_language = {"name": "vantrelloquist", "language": None}
    matches("POST", RESOLVE, post(member, RESOLVE, no_language), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "name"),
        ({"name": 5}, "name"),
        ({"name": "  "}, "name"),
        ({"name": "x" * 201}, "name"),
        ({"name": "a\x00b"}, "name"),
        ({"name": "zorblax", "language": 5}, "language"),
        ({"name": "zorblax", "language": "x" * 36}, "language"),
        (["zorblax"], "detail"),
    ],
)
def test_refused_name_follows_the_contract(member, body, key):
    refused("POST", RESOLVE, post(member, RESOLVE, body), key)
    assert not SubstanceReviewItem.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_throttled_resolve_follows_the_contract(member, monkeypatch):
    monkeypatch.setattr(
        ScopedRateThrottle, "THROTTLE_RATES", {"substance_resolve": "1/min"}
    )
    resolved(member, "vantrelloquist")
    throttled = post(member, RESOLVE, {"name": "vantrelloquist"})
    assert set(matches("POST", RESOLVE, throttled, 429)) == {"detail"}
    assert throttled["Retry-After"].isdigit()
    # The limit is checked before the body: a refused request is throttled too.
    matches("POST", RESOLVE, post(member, RESOLVE, {}), 429)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_refused_resolve_counts_against_the_rate(member, monkeypatch):
    monkeypatch.setattr(
        ScopedRateThrottle, "THROTTLE_RATES", {"substance_resolve": "1/min"}
    )
    refused("POST", RESOLVE, post(member, RESOLVE, {}), "name")
    matches("POST", RESOLVE, post(member, RESOLVE, {"name": "vantrelloquist"}), 429)


# --- GET and POST /api/substances/synonyms/, POST .../approve/ ----------------------


def synonym_body(substance: Substance) -> dict[str, Any]:
    return {
        "substance": substance.pk,
        "name": "Zorblax",
        "language": "en",
        "source": SOURCE,
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_synonyms_follow_the_contract(staff, staff_user, substance):
    assert matches("GET", SYNONYMS, staff.get(SYNONYMS), 200) == []
    made = matches(
        "POST", SYNONYMS, post(staff, SYNONYMS, synonym_body(substance)), 201
    )
    assert (made["reviewer"], made["reviewed_at"]) == (None, None)
    assert made["substance"] == substance.pk
    path = url(APPROVE, synonym_id=made["id"])
    approved = matches("POST", path, post(staff, path), 200)
    assert approved["reviewer"] == staff_user.pk
    assert approved["reviewed_at"].startswith("20")
    again = matches("POST", path, post(staff, path), 400)
    assert set(again) == {"detail"}
    assert matches("GET", SYNONYMS, staff.get(SYNONYMS), 200) == [approved]
    missing = url(APPROVE, synonym_id=UNKNOWN)
    matches("POST", missing, post(staff, missing), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("changes", "key"),
    [
        ({"reviewer": 1}, "reviewer"),
        ({"reviewed_at": "2026-01-02T00:00:00Z"}, "reviewed_at"),
        ({"normalised_name": "zorblax"}, "normalised_name"),
        ({"substance": "1"}, "substance"),
        ({"substance": True}, "substance"),
        ({"substance": UNKNOWN}, "substance"),
        ({"substance": 10**30}, "substance"),
        ({"name": ""}, "name"),
        ({"name": "taken test name"}, "name"),
        ({"language": ""}, "language"),
        ({"language": "x" * 36}, "language"),
        ({"source": None}, "source"),
    ],
)
def test_refused_synonym_follows_the_contract(staff, substance, changes, key):
    add_synonym(substance, "Taken test name")
    body = {**synonym_body(substance), **changes}
    refused("POST", SYNONYMS, post(staff, SYNONYMS, body), key)
    assert SubstanceSynonym.objects.count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_synonym_body_that_is_not_an_object_follows_the_contract(staff):
    refused("POST", SYNONYMS, post(staff, SYNONYMS, "text"), "detail")


# --- GET /api/substances/review-queue/, POST .../resolve/ and .../reject/ -----------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_review_queue_follows_the_contract(staff, staff_user, substance):
    assert matches("GET", QUEUE, staff.get(QUEUE), 200) == []
    first, second, third = (add_item(f"zorblax {n}") for n in ("one", "two", "three"))
    opened = matches("GET", QUEUE, staff.get(QUEUE), 200)
    assert [row["id"] for row in opened] == [first.pk, second.pk, third.pk]
    assert opened[0]["resolved_by"] is None and opened[0]["language"] == ""

    path = url(ITEM_RESOLVE, item_id=first.pk)
    done = matches("POST", path, post(staff, path, {"substance": substance.pk}), 200)
    assert (done["status"], done["resolved_by"]) == ("resolved", staff_user.pk)
    assert done["resolved_substance"] == substance.pk
    path = url(ITEM_REJECT, item_id=second.pk)
    rejected = matches("POST", path, post(staff, path), 200)
    assert (rejected["status"], rejected["resolved_substance"]) == ("rejected", None)
    assert rejected["resolved_by"] == staff_user.pk
    assert not SubstanceSynonym.objects.exists()

    for status, row in (("open", third), ("resolved", first), ("rejected", second)):
        listed = matches("GET", QUEUE, staff.get(QUEUE, {"status": status}), 200)
        assert [r["id"] for r in listed] == [row.pk]
    assert set(matches("GET", QUEUE, staff.get(QUEUE, {"status": "x"}), 400)) == {
        "status"
    }
    matches("GET", QUEUE, staff.get(QUEUE, {"status": ""}), 400)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_review_item_with_candidates_follows_the_contract(member, staff, substance):
    add_synonym(substance, "quibblix")
    resolved(member, "quibblix")
    (row,) = matches("GET", QUEUE, staff.get(QUEUE), 200)
    assert row["candidate_substance_ids"] == [substance.pk]
    assert row["reason"] == "unreviewed_synonym"


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "substance"),
        ({"substance": "1"}, "substance"),
        ({"substance": False}, "substance"),
        ({"substance": UNKNOWN}, "substance"),
        ({"substance": 10**30}, "substance"),
        ([1], "detail"),
    ],
)
def test_refused_item_resolve_follows_the_contract(staff, substance, body, key):
    item = add_item()
    path = url(ITEM_RESOLVE, item_id=item.pk)
    refused("POST", path, post(staff, path, body), key)
    item.refresh_from_db()
    assert item.status == ReviewStatus.OPEN


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_closed_and_unknown_review_items_follow_the_contract(staff, substance):
    item = add_item()
    resolve_path = url(ITEM_RESOLVE, item_id=item.pk)
    reject_path = url(ITEM_REJECT, item_id=item.pk)
    matches("POST", reject_path, post(staff, reject_path), 200)
    refused("POST", reject_path, post(staff, reject_path), "detail")
    body = {"substance": substance.pk}
    refused("POST", resolve_path, post(staff, resolve_path, body), "detail")
    for template in (ITEM_RESOLVE, ITEM_REJECT):
        missing = url(template, item_id=UNKNOWN)
        matches("POST", missing, post(staff, missing, body), 404)


# --- every route: sign-in, staff, body ----------------------------------------------

OPERATIONS = [
    ("GET", LIST),
    ("POST", LIST),
    ("GET", DETAIL),
    ("PATCH", DETAIL),
    ("POST", CODES),
    ("PATCH", CODE),
    ("POST", RESOLVE),
    ("GET", SYNONYMS),
    ("POST", SYNONYMS),
    ("POST", APPROVE),
    ("GET", QUEUE),
    ("POST", ITEM_RESOLVE),
    ("POST", ITEM_REJECT),
]
# What a signed-in user who is not staff may call.
OPEN_TO_MEMBERS = {("GET", LIST), ("GET", DETAIL), ("POST", RESOLVE)}
STAFF_ONLY = [operation for operation in OPERATIONS if operation not in OPEN_TO_MEMBERS]
# Operations whose view reads the request body.
READ_A_BODY = [
    (method, template)
    for method, template in OPERATIONS
    if method != "GET" and template not in (APPROVE, ITEM_REJECT)
]


def rows() -> dict[str, int]:
    """One row of each kind; the ids that fill the path templates."""
    substance = Substance.objects.create(name="Test substance")
    code = SubstanceCode.objects.create(
        substance=substance,
        system=CodeSystem.RXCUI,
        code="TEST-CODE-1",
        source=SOURCE,
        fetched_on=date(2026, 1, 2),
    )
    return {
        "pk": substance.pk,
        "code_id": code.pk,
        "synonym_id": add_synonym(substance, "quibblix").pk,
        "item_id": add_item().pk,
    }


def fill(template: str, ids: dict[str, int]) -> str:
    wanted = re.findall(r"\{(\w+)\}", template)
    return template.format(**{name: ids[name] for name in wanted})


def call(client: APIClient, method: str, path: str, body: Any = None) -> Response:
    send = {"GET": client.get, "POST": client.post, "PATCH": client.patch}[method]
    response: Response = (
        send(path) if method == "GET" else send(path, body or {}, "json")
    )
    return response


def stored() -> list[int]:
    models = (Substance, SubstanceCode, SubstanceSynonym, SubstanceReviewItem)
    reviewed = SubstanceSynonym.objects.filter(reviewed_at__isnull=False).count()
    closed = SubstanceReviewItem.objects.exclude(status=ReviewStatus.OPEN).count()
    return [*(model.objects.count() for model in models), reviewed, closed]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), OPERATIONS)
def test_request_without_valid_credentials_follows_the_contract(method, template):
    path = fill(template, rows())
    before = stored()
    anonymous = APIClient()
    assert set(matches(method, path, call(anonymous, method, path), 401)) == {"detail"}
    anonymous.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refusal = matches(method, path, call(anonymous, method, path), 401)
    assert set(refusal) == {"detail", "code", "messages"}
    assert stored() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), STAFF_ONLY)
def test_staff_only_call_by_another_user_follows_the_contract(member, method, template):
    ids = rows()
    before = stored()
    path = fill(template, ids)
    assert set(matches(method, path, call(member, method, path), 403)) == {"detail"}
    # The permission is checked before the id: an unknown id is a 403 too.
    missing = fill(template, dict.fromkeys(ids, UNKNOWN))
    matches(method, missing, call(member, method, missing), 403)
    assert stored() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template"), [op for op in OPERATIONS if op[0] != "GET"]
)
def test_session_write_without_csrf_token_follows_the_contract(
    staff_user, method, template
):
    ids = rows()
    before = stored()
    browser = session_client(staff_user)
    path = fill(template, ids)
    refusal = matches(method, path, call(browser, method, path, {"name": "x"}), 403)
    assert refusal["detail"].startswith("CSRF Failed")
    assert stored() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template"), [op for op in OPERATIONS if op[0] == "GET"]
)
def test_browser_session_read_follows_the_contract(staff_user, method, template):
    """A GET signed in by session needs no CSRF token."""
    browser = session_client(staff_user)
    path = fill(template, rows())
    matches(method, path, browser.get(path), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), READ_A_BODY)
def test_unparseable_json_body_follows_the_contract(staff, method, template):
    ids = rows()
    before = stored()
    path = fill(template, ids)
    refusal = matches(method, path, send_raw(staff, method, path, "{"), 400)
    assert set(refusal) == {"detail"}
    assert refusal["detail"].startswith("JSON parse error")
    assert stored() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("template", [APPROVE, ITEM_REJECT])
def test_route_that_reads_no_body_accepts_an_unparseable_one(staff, template):
    path = fill(template, rows())
    matches("POST", path, send_raw(staff, "POST", path, "{"), 200)


# --- known defect, not in the contract ----------------------------------------------

SURROGATE_CODE = (
    f'{{"system": "unii", "code": "{SURROGATE}", "source": "s", '
    '"fetched_on": "2026-01-03"}'
)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template", "raw"),
    [
        ("POST", LIST, f'{{"name": "{SURROGATE}"}}'),
        ("PATCH", DETAIL, f'{{"name": "{SURROGATE}"}}'),
        ("POST", CODES, SURROGATE_CODE),
        ("PATCH", CODE, f'{{"source": "{SURROGATE}", "fetched_on": "2026-01-03"}}'),
        ("POST", RESOLVE, f'{{"name": "{SURROGATE}"}}'),
        (
            "POST",
            SYNONYMS,
            f'{{"substance": 0, "name": "{SURROGATE}", "language": "en", '
            '"source": "s"}',
        ),
    ],
)
def test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list(
    staff_user, member_user, method, template, raw
):
    """Q1725: a JSON text with a lone UTF-16 surrogate (the escape \\ud800) passes the
    text checks of backend/substances/services.py and cannot be encoded for the
    database, on SQLite and on PostgreSQL: a 500 with an HTML body, nothing stored.
    The contract lists no 500 on purpose. When these routes answer 400 instead, this
    test fails: move the cases to the refused-body tests above. The resolve route is
    called as a user who is not staff, the other five as staff."""
    ids = rows()
    before = stored()
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(member_user if template == RESOLVE else staff_user)
    path = fill(template, ids)
    body = raw.replace('"substance": 0', f'"substance": {ids["pk"]}')
    # The failed write marks the test's transaction; the savepoint clears the mark.
    with transaction.atomic():
        response = send_raw(client, method, path, body)
    assert response.status_code == 500
    assert "500" not in CONTRACT["paths"][template][method.lower()]["responses"]
    assert stored() == before
    assert Substance.objects.get(pk=ids["pk"]).name == "Test substance"
    assert SubstanceCode.objects.get(pk=ids["code_id"]).source == SOURCE


# --- the statuses -------------------------------------------------------------------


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
    ("GET", LIST, 200),
    ("GET", LIST, 401),
    ("POST", LIST, 201),
    ("POST", LIST, 400),
    ("POST", LIST, 401),
    ("POST", LIST, 403),
    ("GET", DETAIL, 200),
    ("GET", DETAIL, 401),
    ("GET", DETAIL, 404),
    ("PATCH", DETAIL, 200),
    ("PATCH", DETAIL, 400),
    ("PATCH", DETAIL, 401),
    ("PATCH", DETAIL, 403),
    ("PATCH", DETAIL, 404),
    ("POST", CODES, 201),
    ("POST", CODES, 400),
    ("POST", CODES, 401),
    ("POST", CODES, 403),
    ("POST", CODES, 404),
    ("PATCH", CODE, 200),
    ("PATCH", CODE, 400),
    ("PATCH", CODE, 401),
    ("PATCH", CODE, 403),
    ("PATCH", CODE, 404),
    ("POST", RESOLVE, 200),
    ("POST", RESOLVE, 400),
    ("POST", RESOLVE, 401),
    ("POST", RESOLVE, 403),
    ("POST", RESOLVE, 429),
    ("GET", SYNONYMS, 200),
    ("GET", SYNONYMS, 401),
    ("GET", SYNONYMS, 403),
    ("POST", SYNONYMS, 201),
    ("POST", SYNONYMS, 400),
    ("POST", SYNONYMS, 401),
    ("POST", SYNONYMS, 403),
    ("POST", APPROVE, 200),
    ("POST", APPROVE, 400),
    ("POST", APPROVE, 401),
    ("POST", APPROVE, 403),
    ("POST", APPROVE, 404),
    ("GET", QUEUE, 200),
    ("GET", QUEUE, 400),
    ("GET", QUEUE, 401),
    ("GET", QUEUE, 403),
    ("POST", ITEM_RESOLVE, 200),
    ("POST", ITEM_RESOLVE, 400),
    ("POST", ITEM_RESOLVE, 401),
    ("POST", ITEM_RESOLVE, 403),
    ("POST", ITEM_RESOLVE, 404),
    ("POST", ITEM_REJECT, 200),
    ("POST", ITEM_REJECT, 400),
    ("POST", ITEM_REJECT, 401),
    ("POST", ITEM_REJECT, 403),
    ("POST", ITEM_REJECT, 404),
}
