# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M03 substance contract (x05 d03 parts 1 and 2): openspec/contracts/m03/api.json.

The eighteen routes of backend/substances/urls.py (ten of the registry, eight of
products and extractions) are called through the Django test client and the real
response is checked against the contract, for each status the contract lists.
PENDING_LATER_PARTS names the routes of that file not described yet (none). All rows
are hand-written synthetic fixtures (invented names, TEST- codes): no real substance,
code or synonym.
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
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from catalog.models import Entry
from substances import urls as substance_urls
from substances.models import (
    AmbiguityReason,
    CodeSystem,
    Extraction,
    ExtractionDecision,
    ExtractionItem,
    ExtractionItemStatus,
    Product,
    ProductIngredient,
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
from tests.test_catalog import load, review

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
PRODUCTS = PREFIX + "products/"
PRODUCT = PREFIX + "products/{pk}/"
INGREDIENTS = PREFIX + "products/{pk}/ingredients/"
INGREDIENT = PREFIX + "products/{pk}/ingredients/{ingredient_id}/"
EXTRACTIONS = PREFIX + "extractions/"
EXTRACTION = PREFIX + "extractions/{extraction_id}/"
DECIDE = PREFIX + "extractions/{extraction_id}/items/{item_id}/decide/"
COMMIT = PREFIX + "extractions/{extraction_id}/commit/"
# Routes of backend/substances/urls.py that a later part of d03 will describe: none.
PENDING_LATER_PARTS: dict[str, set[str]] = {}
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
    system URI for a substance code (Q1720, Q1721), so the contract writes none. The
    only mapping in the file is the OMOP one of a stored protocol intervention, stated
    in docs/omop/drug-exposure-mapping.md (Q1795, test_contract_m03_protocols.py)."""
    schemas = CONTRACT["components"]["schemas"]
    mapped = {name for name, schema in schemas.items() if "x-omop" in schema}
    assert mapped <= {"Intervention", "StoredIntervention"}
    assert all(
        schema["x-mapping"] == "none"
        for name, schema in schemas.items()
        if name not in mapped
    )
    keys = {key for node in _nodes(CONTRACT) for key in node}
    assert not keys & {"x-fhir", "x-coded", "x-code-system"}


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
        path: set(item) & check.METHODS
        for path, item in contract["paths"].items()
        if path.startswith(PREFIX)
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
    assert {path for path in CONTRACT["paths"] if path.startswith(PREFIX)} == {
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
        PRODUCTS,
        PRODUCT,
        INGREDIENTS,
        INGREDIENT,
        EXTRACTIONS,
        EXTRACTION,
        DECIDE,
        COMMIT,
    }
    assert len(substance_urls.urlpatterns) == 18 + len(PENDING_LATER_PARTS)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_route_comparison_names_what_is_in_neither_list_and_what_is_not_served():
    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][CODES]
    assert route_differences(no_route, PENDING_LATER_PARTS) == [
        f"POST {CODES}: neither in the contract nor pending"
    ]

    no_products = copy.deepcopy(CONTRACT)
    del no_products["paths"][PRODUCTS]
    assert route_differences(no_products, PENDING_LATER_PARTS) == [
        f"GET {PRODUCTS}: neither in the contract nor pending",
        f"POST {PRODUCTS}: neither in the contract nor pending",
    ]
    assert route_differences(no_products, {PRODUCTS: {"get", "post"}}) == []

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

    twice = {RESOLVE: {"post"}}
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
# scenario: evidence-catalog::from-a-category-to-an-entry-and-back
def test_a_substance_names_its_catalog_entries(member, substance):
    load(review("beta", "Beta review"), review("alpha", "Alpha review"))
    Entry.objects.update(substance=substance)
    Entry.objects.filter(slug="beta").update(state="withdrawn")
    bare = Entry.objects.get(slug="alpha")
    Entry.objects.create(
        source=bare.source,
        slug="no-version",
        name="No version",
        kind="substance",
        category=bare.category,
        substance=substance,
    )
    expected = [
        {"slug": "alpha", "name": "Alpha review", "state": "live"},
        {"slug": "beta", "name": "Beta review", "state": "withdrawn"},
    ]
    rows = matches("GET", LIST, member.get(LIST), 200)
    assert rows[0]["catalog_entries"] == expected
    path = url(DETAIL, pk=substance.pk)
    assert matches("GET", path, member.get(path), 200)["catalog_entries"] == expected


def test_the_list_needs_the_same_queries_for_one_and_thirty_linked_substances(
    member, django_assert_num_queries
):
    load(*(review(f"a{i}") for i in range(30)))

    def link(entry: Entry) -> None:
        entry.substance = Substance.objects.create(name=entry.name)
        entry.save()

    first, *others = Entry.objects.all()
    link(first)
    with CaptureQueriesContext(connection) as one:
        assert len(member.get(LIST).json()) == 1
    for entry in others:
        link(entry)
    with django_assert_num_queries(len(one)):
        rows = member.get(LIST).json()
    assert [len(row["catalog_entries"]) for row in rows] == [1] * 30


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
        ({"accepted_by": "rule"}, "accepted_by"),
        ({"accepted_on": "2026-01-02"}, "accepted_on"),
        ({"accepted_sources": ["x"]}, "accepted_sources"),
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


# --- products and ingredients (part 2) ----------------------------------------------

LABEL = {
    "name": "Test product",
    "label_source": SOURCE,
    "label_fetched_on": "2026-01-02",
}
LABELLED = {"label_source": SOURCE}


@pytest.fixture
def other_user() -> User:
    made: User = User.objects.create_user(email="other@example.com", password=None)
    return made


def make_product(owner: User) -> Product:
    made: Product = Product.objects.create(
        owner=owner,
        name="Test product",
        label_source=SOURCE,
        label_fetched_on=date(2026, 1, 2),
    )
    return made


def make_ingredient(product: Product, substance: Substance) -> ProductIngredient:
    made: ProductIngredient = ProductIngredient.objects.create(
        product=product, substance=substance, label_source=SOURCE
    )
    return made


def delete(client: APIClient, path: str) -> Response:
    response: Response = client.delete(path)
    return response


def deleted(path: str, response: Response) -> None:
    assert response.status_code == 204, response.content
    assert response.content == b""
    assert_matches_contract(CONTRACT, "DELETE", path, 204, None)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_product_list_and_create_follow_the_contract(member, other_user, substance):
    assert matches("GET", PRODUCTS, member.get(PRODUCTS), 200) == []
    made = matches("POST", PRODUCTS, post(member, PRODUCTS, LABEL), 201)
    assert made["ingredients"] == [] and made["label_fetched_on"] == "2026-01-02"
    padded = {**LABEL, "name": " Test product two "}
    assert matches("POST", PRODUCTS, post(member, PRODUCTS, padded), 201)["name"] == (
        "Test product two"
    )
    foreign = make_product(other_user)
    make_ingredient(Product.objects.get(pk=made["id"]), substance)
    listed = matches("GET", PRODUCTS, member.get(PRODUCTS), 200)
    assert [row["name"] for row in listed] == ["Test product", "Test product two"]
    assert foreign.pk not in [row["id"] for row in listed]
    assert listed[0]["ingredients"][0]["amount_per_unit"] is None


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "name"),
        ({**LABEL, "name": 1}, "name"),
        ({**LABEL, "name": "x" * 201}, "name"),
        ({**LABEL, "label_source": ""}, "label_source"),
        ({"name": "Test product", "label_source": SOURCE}, "label_fetched_on"),
        ({**LABEL, "label_fetched_on": "2999-01-01"}, "label_fetched_on"),
        ({**LABEL, "label_fetched_on": "x"}, "label_fetched_on"),
        ({**LABEL, "owner": 1}, "detail"),
        ([LABEL], "detail"),
        ("text", "detail"),
    ],
)
def test_refused_product_create_follows_the_contract(member, body, key):
    refused("POST", PRODUCTS, post(member, PRODUCTS, body), key)
    assert not Product.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_product_detail_and_edit_follow_the_contract(member, member_user, other_user):
    product = make_product(member_user)
    path = url(PRODUCT, pk=product.pk)
    assert matches("GET", path, member.get(path), 200)["name"] == "Test product"
    renamed = matches("PATCH", path, patch(member, path, {"name": "Renamed"}), 200)
    assert renamed["name"] == "Renamed"
    label = {"label_source": "Other label", "label_fetched_on": "2026-01-05"}
    relabelled = matches("PATCH", path, patch(member, path, label), 200)
    assert relabelled["label_fetched_on"] == "2026-01-05"
    foreign = url(PRODUCT, pk=make_product(other_user).pk)
    for missing in (foreign, url(PRODUCT, pk=UNKNOWN)):
        assert set(matches("GET", missing, member.get(missing), 404)) == {"detail"}
        matches("PATCH", missing, patch(member, missing, {"name": "x"}), 404)
    assert Product.objects.get(pk=int(foreign.split("/")[-2])).name == "Test product"


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({"name": ""}, "name"),
        ({"name": 1}, "name"),
        ({"label_source": SOURCE}, "label_fetched_on"),
        ({"label_fetched_on": "2999-01-01"}, "label_fetched_on"),
        ({"label_source": "", "label_fetched_on": "2026-01-05"}, "label_source"),
        ({"ingredients": []}, "detail"),
        ("text", "detail"),
    ],
)
def test_refused_product_edit_follows_the_contract(member, member_user, body, key):
    product = make_product(member_user)
    path = url(PRODUCT, pk=product.pk)
    refused("PATCH", path, patch(member, path, body), key)
    product.refresh_from_db()
    assert (product.name, product.label_fetched_on) == (
        "Test product",
        date(2026, 1, 2),
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ingredient_create_follows_the_contract(member, member_user, other_user, code):
    product = make_product(member_user)
    path = url(INGREDIENTS, pk=product.pk)
    bare = {"substance": code.substance_id, **LABELLED}
    none = matches("POST", path, post(member, path, bare), 201)
    assert (none["amount_per_unit"], none["unit"]) == (None, None)
    second = Substance.objects.create(name="Test substance two")
    full = {
        "substance": second.pk,
        "amount_per_unit": " 500 ",
        "unit": "mg",
        **LABELLED,
    }
    made = matches("POST", path, post(member, path, full), 201)
    assert (made["amount_per_unit"], made["unit"]) == ("500", "mg")
    third = Substance.objects.create(name="Test substance three")
    fine = {"substance": third.pk, "amount_per_unit": "0.250000000001", "unit": "mg"}
    precise = matches("POST", path, post(member, path, {**fine, **LABELLED}), 201)
    assert precise["amount_per_unit"] == "0.250000000001"
    foreign = url(INGREDIENTS, pk=make_product(other_user).pk)
    matches("POST", foreign, post(member, foreign, bare), 404)
    missing = url(INGREDIENTS, pk=UNKNOWN)
    matches("POST", missing, post(member, missing, bare), 404)
    assert ProductIngredient.objects.count() == 3


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("changes", "key"),
    [
        ({"substance": None}, "substance"),
        ({"substance": "1"}, "substance"),
        ({"substance": True}, "substance"),
        ({"substance": UNKNOWN}, "substance"),
        ({"amount_per_unit": "1e3", "unit": "mg"}, "amount_per_unit"),
        ({"amount_per_unit": 5, "unit": "mg"}, "amount_per_unit"),
        ({"amount_per_unit": "1" * 19, "unit": "mg"}, "amount_per_unit"),
        ({"amount_per_unit": "5"}, "unit"),
        ({"unit": 5}, "unit"),
        ({"label_source": ""}, "label_source"),
        ({"label_source": None}, "label_source"),
        ({"note": "x"}, "detail"),
    ],
)
def test_refused_ingredient_create_follows_the_contract(
    member, member_user, substance, changes, key
):
    path = url(INGREDIENTS, pk=make_product(member_user).pk)
    body = {"substance": substance.pk, **LABELLED, **changes}
    refused("POST", path, post(member, path, body), key)
    assert not ProductIngredient.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ingredient_refusals_that_need_a_stored_row_follow_the_contract(
    member, member_user, substance
):
    product = make_product(member_user)
    make_ingredient(product, substance)
    path = url(INGREDIENTS, pk=product.pk)
    twice = {"substance": substance.pk, **LABELLED}
    refused("POST", path, post(member, path, twice), "substance")
    refused("POST", path, post(member, path, [twice]), "detail")
    assert ProductIngredient.objects.count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ingredient_edit_follows_the_contract(
    member, member_user, other_user, substance
):
    product = make_product(member_user)
    row = make_ingredient(product, substance)
    path = url(INGREDIENT, pk=product.pk, ingredient_id=row.pk)
    both = {"amount_per_unit": "12.5", "unit": "mg"}
    changed = matches("PATCH", path, patch(member, path, both), 200)
    assert (changed["amount_per_unit"], changed["unit"]) == ("12.5", "mg")
    sourced = matches("PATCH", path, patch(member, path, {"label_source": "Box"}), 200)
    assert sourced["label_source"] == "Box"
    cleared = {"amount_per_unit": None, "unit": None}
    gone = matches("PATCH", path, patch(member, path, cleared), 200)
    assert (gone["amount_per_unit"], gone["unit"]) == (None, None)
    other = make_product(member_user)
    foreign = make_product(other_user)
    for missing in (
        url(INGREDIENT, pk=product.pk, ingredient_id=UNKNOWN),
        url(INGREDIENT, pk=other.pk, ingredient_id=row.pk),
        url(INGREDIENT, pk=foreign.pk, ingredient_id=row.pk),
        url(INGREDIENT, pk=UNKNOWN, ingredient_id=row.pk),
    ):
        matches("PATCH", missing, patch(member, missing, both), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({"substance": 1}, "detail"),
        ({"amount_per_unit": "abc"}, "amount_per_unit"),
        ({"amount_per_unit": "5"}, "unit"),
        ({"unit": 5}, "unit"),
        ({"label_source": ""}, "label_source"),
        ("text", "detail"),
    ],
)
def test_refused_ingredient_edit_follows_the_contract(
    member, member_user, substance, body, key
):
    product = make_product(member_user)
    row = make_ingredient(product, substance)
    path = url(INGREDIENT, pk=product.pk, ingredient_id=row.pk)
    refused("PATCH", path, patch(member, path, body), key)
    row.refresh_from_db()
    assert (row.amount_per_unit, row.unit, row.label_source) == (None, None, SOURCE)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ingredient_delete_follows_the_contract(
    member, member_user, other_user, substance
):
    product = make_product(member_user)
    row = make_ingredient(product, substance)
    foreign = make_product(other_user)
    for missing in (
        url(INGREDIENT, pk=product.pk, ingredient_id=UNKNOWN),
        url(INGREDIENT, pk=foreign.pk, ingredient_id=row.pk),
        url(INGREDIENT, pk=UNKNOWN, ingredient_id=row.pk),
    ):
        matches("DELETE", missing, delete(member, missing), 404)
    assert ProductIngredient.objects.count() == 1
    path = url(INGREDIENT, pk=product.pk, ingredient_id=row.pk)
    deleted(path, delete(member, path))
    assert not ProductIngredient.objects.exists()
    matches("DELETE", path, delete(member, path), 404)


# --- extractions (part 2) -----------------------------------------------------------


def entry(name: str, **more: Any) -> dict[str, Any]:
    return {"name": name, **more}


def extract(client: APIClient, *entries: dict[str, Any]) -> Any:
    return matches(
        "POST", EXTRACTIONS, post(client, EXTRACTIONS, {"entries": list(entries)}), 201
    )


@pytest.fixture
def known(code, staff_user) -> Substance:
    """A substance with a code and a reviewed synonym `zorblax`."""
    add_synonym(code.substance, "zorblax", staff_user)
    add_synonym(code.substance, "quibblix")
    substance: Substance = code.substance
    return substance


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_extraction_create_follows_the_contract(member, staff, known):
    asked = [
        entry("Zorblax", language="en"),
        entry("quibblix", proposed={"system": "unii", "notes": "label text"}),
        entry("vantrelloquist", proposed={"system": "nope", "code": 5, "colour": "x"}),
    ]
    seen = extract(member, *asked)
    assert (seen["submitted"], seen["recognised"], seen["not_understood"]) == (3, 1, 2)
    assert seen["committed_at"] is None
    first, second, third = seen["items"]
    assert (first["status"], first["substance"], first["candidates"]) == (
        "resolved",
        known.pk,
        [],
    )
    assert first["language"] == "en" and first["decision"] == ""
    assert second["accepted_fields"] == {"system": "unii"}
    assert (second["notes"], second["candidates"]) == ("label text", [])
    assert second["review_item_id"] is not None
    reasons = {a["field"]: a["reason"] for a in third["ambiguous"]}
    assert reasons == {
        "system": "not_in_enum",
        "code": "not_text",
        "colour": "unknown_field",
    }
    assert third["accepted_fields"] == {} and third["ambiguous"][0]["value"] == "nope"
    as_staff = extract(staff, *asked)
    assert as_staff["items"][1]["candidates"] == [known.pk]
    assert as_staff["items"][0]["candidates"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "entries"),
        ({"entries": []}, "entries"),
        ({"entries": "zorblax"}, "entries"),
        ({"entries": [entry("zorblax")] * 51}, "entries"),
        ({"entries": ["zorblax"]}, "entries"),
        ({"entries": [{}]}, "entries"),
        ({"entries": [entry(5)]}, "entries"),
        ({"entries": [entry("zorblax", proposed="x")]}, "entries"),
        ({"entries": [entry("zorblax", proposed={"notes": "a\x00b"})]}, "entries"),
        ({"entries": [entry("zorblax", language=5)]}, "entries"),
        ({"entries": [entry("")]}, "name"),
        ({"entries": [entry("x" * 201)]}, "name"),
        ({"entries": [entry("zorblax", language="x" * 36)]}, "language"),
        ([entry("zorblax")], "detail"),
        ("text", "detail"),
    ],
)
def test_refused_extraction_follows_the_contract(member, body, key):
    refused("POST", EXTRACTIONS, post(member, EXTRACTIONS, body), key)
    assert not Extraction.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_throttled_extraction_follows_the_contract(member, monkeypatch):
    monkeypatch.setattr(
        ScopedRateThrottle, "THROTTLE_RATES", {"substance_extraction": "2/min"}
    )
    extract(member, entry("vantrelloquist"), entry("zorblax"))
    again = post(member, EXTRACTIONS, {"entries": [entry("zorblax")]})
    assert set(matches("POST", EXTRACTIONS, again, 429)) == {"detail"}
    assert again["Retry-After"].isdigit()
    assert Extraction.objects.count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_extraction_detail_follows_the_contract(member, member_user, other_user, known):
    seen = extract(member, entry("zorblax"))
    path = url(EXTRACTION, extraction_id=seen["id"])
    assert matches("GET", path, member.get(path), 200) == seen
    foreign = Extraction.objects.create(owner=other_user)
    for missing in (
        url(EXTRACTION, extraction_id=foreign.pk),
        url(EXTRACTION, extraction_id=UNKNOWN),
    ):
        assert set(matches("GET", missing, member.get(missing), 404)) == {"detail"}


def stage(client: APIClient) -> tuple[int, list[dict[str, Any]]]:
    """An extraction of two names that are not understood and one that is."""
    seen = extract(
        client, entry("zorblax"), entry("vantrelloquist"), entry("Vantrelloquist")
    )
    return seen["id"], seen["items"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_extraction_decide_and_commit_follow_the_contract(member, staff_user, known):
    extraction_id, items = stage(member)
    resolved, unknown, same = items
    commit_path = url(COMMIT, extraction_id=extraction_id)
    undecided = matches("POST", commit_path, post(member, commit_path), 400)
    assert set(undecided) == {"detail"} and "2" in undecided["detail"]
    path = url(DECIDE, extraction_id=extraction_id, item_id=unknown["id"])
    done = matches(
        "POST",
        path,
        post(member, path, {"decision": "corrected", "substance": known.pk}),
        200,
    )
    assert (done["decision"], done["decided_substance"]) == ("corrected", known.pk)
    assert done["decided_at"] is not None
    # The same normalised name gets the same decision (Q120).
    twin = url(DECIDE, extraction_id=extraction_id, item_id=same["id"])
    assert (
        matches("POST", twin, post(member, twin, {"decision": "left_out"}), 200)[
            "decision"
        ]
        == "left_out"
    )
    assert ExtractionItem.objects.get(pk=unknown["id"]).decision == "left_out"
    committed = matches("POST", commit_path, post(member, commit_path), 200)
    assert committed["committed_at"] is not None
    assert committed["items"][1]["decision"] == "left_out"
    refused("POST", commit_path, post(member, commit_path), "detail")
    refused("POST", path, post(member, path, {"decision": "left_out"}), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ({}, "decision"),
        ({"decision": "maybe"}, "decision"),
        ({"decision": ["left_out"]}, "decision"),
        ({"decision": "corrected"}, "substance"),
        ({"decision": "corrected", "substance": "1"}, "substance"),
        ({"decision": "corrected", "substance": True}, "substance"),
        ({"decision": "corrected", "substance": UNKNOWN}, "substance"),
        (["left_out"], "detail"),
    ],
)
def test_refused_decision_follows_the_contract(member, known, body, key):
    extraction_id, items = stage(member)
    path = url(DECIDE, extraction_id=extraction_id, item_id=items[1]["id"])
    refused("POST", path, post(member, path, body), key)
    assert ExtractionItem.objects.get(pk=items[1]["id"]).decision == ""


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_decision_on_a_recognised_name_follows_the_contract(member, known):
    extraction_id, items = stage(member)
    path = url(DECIDE, extraction_id=extraction_id, item_id=items[0]["id"])
    refused("POST", path, post(member, path, {"decision": "left_out"}), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unknown_extraction_rows_follow_the_contract(member, other_user, known):
    extraction_id, items = stage(member)
    foreign = Extraction.objects.create(owner=other_user)
    body = {"decision": "left_out"}
    for missing in (
        url(DECIDE, extraction_id=extraction_id, item_id=UNKNOWN),
        url(DECIDE, extraction_id=foreign.pk, item_id=items[1]["id"]),
        url(DECIDE, extraction_id=UNKNOWN, item_id=items[1]["id"]),
    ):
        assert set(matches("POST", missing, post(member, missing, body), 404)) == {
            "detail"
        }
    for missing in (
        url(COMMIT, extraction_id=foreign.pk),
        url(COMMIT, extraction_id=UNKNOWN),
    ):
        matches("POST", missing, post(member, missing), 404)
    assert not Extraction.objects.get(pk=extraction_id).committed_at


# --- products and extractions: sign-in, CSRF, body ----------------------------------

PRODUCT_OPERATIONS = [
    ("GET", PRODUCTS),
    ("POST", PRODUCTS),
    ("GET", PRODUCT),
    ("PATCH", PRODUCT),
    ("POST", INGREDIENTS),
    ("PATCH", INGREDIENT),
    ("DELETE", INGREDIENT),
    ("POST", EXTRACTIONS),
    ("GET", EXTRACTION),
    ("POST", DECIDE),
    ("POST", COMMIT),
]
# Operations whose view reads the request body.
PRODUCT_READS_A_BODY = [
    (method, template)
    for method, template in PRODUCT_OPERATIONS
    if method not in ("GET", "DELETE") and template != COMMIT
]


def own_rows(owner: User) -> dict[str, int]:
    """One row of each kind of the user; the ids that fill the path templates."""
    substance = Substance.objects.create(name="Test substance")
    product = make_product(owner)
    extraction = Extraction.objects.create(owner=owner)
    item = ExtractionItem.objects.create(
        extraction=extraction,
        position=0,
        submitted_name="zorblax",
        normalised_name="zorblax",
        status="not_understood",
    )
    return {
        "pk": product.pk,
        "ingredient_id": make_ingredient(product, substance).pk,
        "extraction_id": extraction.pk,
        "item_id": item.pk,
    }


def call_any(client: APIClient, method: str, path: str) -> Response:
    send = {
        "GET": client.get,
        "POST": client.post,
        "PATCH": client.patch,
        "DELETE": client.delete,
    }[method]
    response: Response = (
        send(path) if method in ("GET", "DELETE") else send(path, {}, "json")
    )
    return response


def stored_rows() -> list[int]:
    models = (Product, ProductIngredient, Extraction, ExtractionItem)
    committed = Extraction.objects.filter(committed_at__isnull=False).count()
    return [*(model.objects.count() for model in models), committed]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), PRODUCT_OPERATIONS)
def test_product_route_without_valid_credentials_follows_the_contract(
    member_user, method, template
):
    path = fill(template, own_rows(member_user))
    before = stored_rows()
    anonymous = APIClient()
    bare = matches(method, path, call_any(anonymous, method, path), 401)
    assert set(bare) == {"detail"}
    anonymous.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refusal = matches(method, path, call_any(anonymous, method, path), 401)
    assert set(refusal) == {"detail", "code", "messages"}
    assert stored_rows() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template"), [op for op in PRODUCT_OPERATIONS if op[0] != "GET"]
)
def test_product_route_session_write_without_csrf_token_follows_the_contract(
    member_user, method, template
):
    path = fill(template, own_rows(member_user))
    before = stored_rows()
    browser = session_client(member_user)
    response = call_any(browser, method, path)
    refusal = matches(method, path, response, 403)
    assert refusal["detail"].startswith("CSRF Failed")
    assert stored_rows() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template"), [op for op in PRODUCT_OPERATIONS if op[0] == "GET"]
)
def test_product_route_browser_session_read_follows_the_contract(
    member_user, method, template
):
    path = fill(template, own_rows(member_user))
    matches(method, path, session_client(member_user).get(path), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), PRODUCT_READS_A_BODY)
def test_product_route_unparseable_json_body_follows_the_contract(
    member, member_user, method, template
):
    path = fill(template, own_rows(member_user))
    before = stored_rows()
    refusal = matches(method, path, send_raw(member, method, path, "{"), 400)
    assert set(refusal) == {"detail"}
    assert refusal["detail"].startswith("JSON parse error")
    assert stored_rows() == before


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_commit_route_reads_no_body(member, member_user):
    empty = Extraction.objects.create(owner=member_user)
    path = url(COMMIT, extraction_id=empty.pk)
    matches("POST", path, send_raw(member, "POST", path, "{"), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("client_name", ["member", "staff"])
@pytest.mark.parametrize(
    ("method", "template"),
    [op for op in PRODUCT_OPERATIONS if op[1] not in (PRODUCTS, EXTRACTIONS)],
)
def test_another_users_rows_are_not_found(
    request, client_name, other_user, method, template
):
    """Staff status gives no access either: the routes filter on the owner."""
    ids = own_rows(other_user)
    before = stored_rows()
    path = fill(template, ids)
    client = request.getfixturevalue(client_name)
    refusal = matches(method, path, call_any(client, method, path), 404)
    assert set(refusal) == {"detail"}
    assert stored_rows() == before


# --- known defect, not in the contract (part 2) -------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template", "raw"),
    [
        (
            "POST",
            PRODUCTS,
            f'{{"name": "{SURROGATE}", "label_source": "s", "label_fetched_on": "2026-01-02"}}',
        ),
        ("PATCH", PRODUCT, f'{{"name": "{SURROGATE}"}}'),
        ("POST", INGREDIENTS, f'{{"substance": 0, "label_source": "{SURROGATE}"}}'),
        ("PATCH", INGREDIENT, f'{{"label_source": "{SURROGATE}"}}'),
        ("POST", EXTRACTIONS, f'{{"entries": [{{"name": "{SURROGATE}"}}]}}'),
    ],
)
def test_known_defect_lone_surrogate_on_products_and_extractions(
    member_user, method, template, raw
):
    """Q1775: the text checks refuse only a NUL character, so a lone UTF-16 surrogate
    (the escape \\ud800) reaches the database, as on the registry routes (Q1725). The
    contract lists no 500. When these routes answer 400, move the cases to the refused
    tests above."""
    ids = own_rows(member_user)
    before = stored_rows()
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(member_user)
    path = fill(template, ids)
    fresh = Substance.objects.create(name="Test substance two")
    body = raw.replace('"substance": 0', f'"substance": {fresh.pk}')
    with transaction.atomic():
        response = send_raw(client, method, path, body)
    assert response.status_code == 500
    assert "500" not in CONTRACT["paths"][template][method.lower()]["responses"]
    assert stored_rows() == before


# --- drift is named (part 2) --------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_product_property_names_the_endpoint_and_the_property(
    member, member_user
):
    make_product(member_user)
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["Product"]
    del schema["properties"]["label_fetched_on"]
    schema["required"].remove("label_fetched_on")
    response = member.get(PRODUCTS)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", PRODUCTS, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {PRODUCTS} -> 200: response drifts from the contract:",
        "  $[0].label_fetched_on: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_ingredient_property_names_the_endpoint_and_the_property(
    member, member_user, substance
):
    product = make_product(member_user)
    make_ingredient(product, substance)
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["ProductIngredient"]
    del schema["properties"]["unit"]
    schema["required"].remove("unit")
    path = url(PRODUCT, pk=product.pk)
    response = member.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.ingredients[0].unit: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_extraction_property_names_the_endpoint_and_the_property(member, known):
    seen = extract(member, entry("zorblax"))
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["ExtractionItem"]
    del schema["properties"]["accepted_fields"]
    schema["required"].remove("accepted_fields")
    path = url(EXTRACTION, extraction_id=seen["id"])
    response = member.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.items[0].accepted_fields: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_missing_required_property_names_the_endpoint_and_the_property(
    member, member_user
):
    product = make_product(member_user)
    drifted = copy.deepcopy(CONTRACT)
    drifted["components"]["schemas"]["Product"]["required"].append("barcode")
    drifted["components"]["schemas"]["Product"]["properties"]["barcode"] = {
        "type": "string"
    }
    path = url(PRODUCT, pk=product.pk)
    response = member.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines()[0] == (
        f"GET {path} -> 200: response drifts from the contract:"
    )
    assert "$.barcode" in str(caught.value)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_part_two_enums_are_the_choices_of_the_models():
    schemas = CONTRACT["components"]["schemas"]
    item = schemas["ExtractionItem"]["properties"]
    assert item["status"]["enum"] == ExtractionItemStatus.values
    assert item["decision"]["enum"] == ["", *ExtractionDecision.values]
    assert schemas["ExtractionDecide"]["properties"]["decision"]["enum"] == (
        ExtractionDecision.values
    )
    assert schemas["ExtractionAmbiguity"]["properties"]["reason"]["enum"] == (
        AmbiguityReason.values
    )


# --- the statuses -------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` calls above, and its call are updated."""
    listed = {
        (method.upper(), path, int(status))
        for path, item in CONTRACT["paths"].items()
        if path.startswith(PREFIX)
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
    ("GET", PRODUCTS, 200),
    ("GET", PRODUCTS, 401),
    ("POST", PRODUCTS, 201),
    ("POST", PRODUCTS, 400),
    ("POST", PRODUCTS, 401),
    ("POST", PRODUCTS, 403),
    ("GET", PRODUCT, 200),
    ("GET", PRODUCT, 401),
    ("GET", PRODUCT, 404),
    ("PATCH", PRODUCT, 200),
    ("PATCH", PRODUCT, 400),
    ("PATCH", PRODUCT, 401),
    ("PATCH", PRODUCT, 403),
    ("PATCH", PRODUCT, 404),
    ("POST", INGREDIENTS, 201),
    ("POST", INGREDIENTS, 400),
    ("POST", INGREDIENTS, 401),
    ("POST", INGREDIENTS, 403),
    ("POST", INGREDIENTS, 404),
    ("PATCH", INGREDIENT, 200),
    ("PATCH", INGREDIENT, 400),
    ("PATCH", INGREDIENT, 401),
    ("PATCH", INGREDIENT, 403),
    ("PATCH", INGREDIENT, 404),
    ("DELETE", INGREDIENT, 204),
    ("DELETE", INGREDIENT, 401),
    ("DELETE", INGREDIENT, 403),
    ("DELETE", INGREDIENT, 404),
    ("POST", EXTRACTIONS, 201),
    ("POST", EXTRACTIONS, 400),
    ("POST", EXTRACTIONS, 401),
    ("POST", EXTRACTIONS, 403),
    ("POST", EXTRACTIONS, 429),
    ("GET", EXTRACTION, 200),
    ("GET", EXTRACTION, 401),
    ("GET", EXTRACTION, 404),
    ("POST", DECIDE, 200),
    ("POST", DECIDE, 400),
    ("POST", DECIDE, 401),
    ("POST", DECIDE, 403),
    ("POST", DECIDE, 404),
    ("POST", COMMIT, 200),
    ("POST", COMMIT, 400),
    ("POST", COMMIT, 401),
    ("POST", COMMIT, 403),
    ("POST", COMMIT, 404),
}
