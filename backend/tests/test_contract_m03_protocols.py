# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M03 protocol contract (x05 d03 part 3): openspec/contracts/m03/api.json.

The twelve protocol routes (ten owner routes of backend/protocols/urls.py and the two
public routes of backend/protocols/public_urls.py) are called through the Django test
client and the real response is checked against the contract, for each status the
contract lists. The therapy and daily-log routes belong to the M04 contract
(test_contract_m04.py) and are left out here, as are the nutrition and exercise routes
(test_contract_m04_nutrition_exercise.py). PENDING names the routes of the URL files that
no part of d03 describes yet: none. All rows are hand-written synthetic fixtures (invented names, TEST- labels): no real
substance, dose, code or citation.
"""

from __future__ import annotations

import copy
import re
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection, transaction
from django.forms.models import model_to_dict
from django.urls import Resolver404, URLPattern, path, resolve
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from protocols import public_urls, views
from protocols import urls as protocol_urls
from protocols.models import Protocol
from substances.models import Product, ProductIngredient, Substance
from tests.contracts import (
    assert_matches_contract,
    check,
    load_contract,
)

CONTRACT_PATH = check.DEFAULT_ROOT / "m03" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
PREFIX = "/api/protocols/"
PUBLIC_PREFIX = "/api/public/protocols/"
LIST = PREFIX
DETAIL = PREFIX + "{pk}/"
VERSIONS = PREFIX + "{pk}/versions/"
VERSION = PREFIX + "{pk}/versions/{number}/"
TOTALS = PREFIX + "{pk}/ingredient-totals/"
TAKING = PREFIX + "taking/"
PUBLISH = PREFIX + "{pk}/publish/"
UNPUBLISH = PREFIX + "{pk}/unpublish/"
FORK = PREFIX + "{pk}/fork/"
DIFF = PREFIX + "{pk}/diff/"
PUBLIC = PUBLIC_PREFIX
PUBLIC_DETAIL = PUBLIC_PREFIX + "{pk}/"
DESCRIBED = {
    LIST,
    DETAIL,
    VERSIONS,
    VERSION,
    TOTALS,
    TAKING,
    PUBLISH,
    UNPUBLISH,
    FORK,
    DIFF,
    PUBLIC,
    PUBLIC_DETAIL,
}
# Routes of the URL files that a later part of d03 will describe: none left.
PENDING: dict[str, set[str]] = {}
SOURCE = "synthetic contract fixture"
UNKNOWN = 999999
PW = "correct-horse-battery-9"
FULL = {
    "title": "Test protocol",
    "level": "medical",
    "interventions": [
        {
            "name": "Test substance",
            "amount": "1",
            "unit": "mg",
            "schedule": "daily",
            "route": "oral",
            "formulation": "test capsule",
        },
        {"name": "Test hidden", "genomic": True},
    ],
    "cycles": [{"label": "Test cycle", "on_days": 5, "off_days": 2}],
    "measures": [
        {"loinc_code": "TEST-1", "purpose": "efficacy"},
        {"loinc_code": "TEST-2", "purpose": "safety"},
    ],
    "goals": ["Test goal"],
}

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("public_after_trial"),
]


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


def signed_in(user: User) -> APIClient:
    api = APIClient()
    api.force_authenticate(user)
    return api


@pytest.fixture
def owner_user() -> User:
    made: User = User.objects.create_user(email="owner@example.com", password=None)
    return made


@pytest.fixture
def owner(owner_user: User) -> APIClient:
    return signed_in(owner_user)


@pytest.fixture
def other_user() -> User:
    made: User = User.objects.create_user(email="other@example.com", password=None)
    return made


@pytest.fixture
def other(other_user: User) -> APIClient:
    return signed_in(other_user)


@pytest.fixture
def staff() -> APIClient:
    return signed_in(
        User.objects.create_user(
            email="staff@example.com", password=None, is_staff=True
        )
    )


def session_client(user: User) -> APIClient:
    """Signed in by browser session, with CSRF enforced as in a real browser."""
    user.set_password(PW)
    user.save()
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=user.email, password=PW)
    return browser


def url(template: str, **ids: int) -> str:
    return template.format(**ids)


def post(client: APIClient, target: str, body: Any = None) -> Response:
    response: Response = client.post(target, body, format="json")
    return response


def patch(client: APIClient, target: str, body: Any) -> Response:
    response: Response = client.patch(target, body, format="json")
    return response


def send_raw(client: APIClient, method: str, target: str, raw: str) -> Response:
    send = client.patch if method == "PATCH" else client.post
    response: Response = send(target, data=raw, content_type="application/json")
    return response


def matches(method: str, target: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body."""
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, method, target, status, body)
    return body


def refused(method: str, target: str, response: Response, key: str) -> None:
    """A 400 that follows the contract and holds one message under `key`."""
    body = matches(method, target, response, 400)
    assert set(body) == {key}, body


def draft(client: APIClient, **extra: Any) -> dict[str, Any]:
    made: dict[str, Any] = matches(
        "POST", LIST, post(client, LIST, {**FULL, **extra}), 201
    )
    return made


def active(client: APIClient, **extra: Any) -> int:
    """A protocol made active: one version."""
    pid = int(draft(client, **extra)["id"])
    matches(
        "PATCH",
        url(DETAIL, pk=pid),
        patch(client, url(DETAIL, pk=pid), {"state": "active", "reason": "start"}),
        200,
    )
    return pid


def published(client: APIClient, **extra: Any) -> int:
    pid = active(client, **extra)
    matches(
        "POST",
        url(PUBLISH, pk=pid),
        post(client, url(PUBLISH, pk=pid), {"reason": "share"}),
        200,
    )
    return pid


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_with_the_protocol_routes():
    assert check.check_file(CONTRACT_PATH) == []
    files, problems = check.discover(check.DEFAULT_ROOT)
    assert CONTRACT_PATH in files
    assert problems == []


def _nodes(node: Any) -> list[dict[str, Any]]:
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
def test_only_the_stored_intervention_states_a_mapping():
    """docs/omop/drug-exposure-mapping.md maps a stored intervention to OMOP
    DRUG_EXPOSURE and nothing else of a protocol (Q1795): the two schemas of a stored
    intervention say so, every other schema says `x-mapping: none`, and no FHIR key,
    coded field or code system is written."""
    schemas = CONTRACT["components"]["schemas"]
    mapped = {name for name, schema in schemas.items() if "x-omop" in schema}
    assert mapped == {"Intervention", "StoredIntervention"}
    for name, schema in schemas.items():
        assert (schema.get("x-omop") == "DRUG_EXPOSURE") == (name in mapped), name
        assert (schema.get("x-mapping") == "none") == (name not in mapped), name
    keys = {key for node in _nodes(CONTRACT) for key in node}
    assert not keys & {"x-fhir", "x-coded", "x-code-system"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_enums_are_the_choices_of_the_models_and_the_facets():
    from core.cadence import MODES
    from protocols.facets import BASES, PHASES, PROVENANCES, PURPOSES, ROUTES
    from protocols.models import History, Level, Origin, State

    schemas = CONTRACT["components"]["schemas"]
    protocol = schemas["Protocol"]["properties"]
    assert protocol["state"]["enum"] == State.values
    assert protocol["origin"]["enum"] == Origin.values
    assert protocol["level"]["enum"] == ["", *Level.values]
    assert protocol["history"]["enum"] == History.values
    item = schemas["Intervention"]["properties"]
    assert item["basis"]["enum"] == list(BASES)
    assert item["provenance"]["enum"] == ["", *PROVENANCES]
    assert item["route"]["enum"] == ["", *ROUTES]
    assert schemas["Cadence"]["properties"]["mode"]["enum"] == list(MODES)
    for name in ("Intervention", "StoredIntervention", "PublicIntervention"):
        assert schemas[name]["properties"]["phase"]["enum"] == list(PHASES), name
    assert schemas["Measure"]["properties"]["purpose"]["enum"] == list(PURPOSES)
    assert schemas["ProtocolCreate"]["properties"]["level"]["enum"] == Level.values


# --- routes -------------------------------------------------------------------------


def _contract_path(prefix: str, route: str) -> str:
    return prefix + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


def _methods(view_class: type) -> set[str]:
    allowed: list[str] = view_class().allowed_methods
    return {name.lower() for name in allowed} - {"options"}


def _concrete(target: str) -> str:
    return re.sub(r"\{\w+\}", "1", target)


def _resolves(target: str) -> bool:
    try:
        resolve(_concrete(target))
    except Resolver404:
        return False
    return True


Routes = list[tuple[str, list[URLPattern]]]


M04_VIEW_MODULES = {
    "protocols.therapy_views",
    "protocols.daily_log_views",
    "protocols.nutrition_views",
    "protocols.exercise_views",
}


def served_routes() -> Routes:
    """The routes of the protocols and public URL files and the prefix each is mounted
    under (backend/biohackit/api_urls.py:15,17), without the therapy routes: those are
    the M04 contract's (test_contract_m04.py)."""
    owner = [
        pattern
        for pattern in protocol_urls.urlpatterns
        if pattern.callback.view_class.__module__ not in M04_VIEW_MODULES  # type: ignore[attr-defined]
    ]
    return [
        (PREFIX, owner),
        (PUBLIC_PREFIX, list(public_urls.urlpatterns)),
    ]


def route_differences(
    contract: dict[str, Any], pending: dict[str, set[str]], routes: Routes
) -> list[str]:
    """What differs between the routes of the URL files and the contract's paths plus
    the routes left for a later part."""
    routed: dict[str, set[str]] = {}
    for prefix, patterns in routes:
        for pattern in patterns:
            target = _contract_path(prefix, str(pattern.pattern))
            routed[target] = _methods(pattern.callback.view_class)
    prefixes = tuple(prefix for prefix, _ in routes)
    described = {
        target: set(item) & check.METHODS
        for target, item in contract["paths"].items()
        if target.startswith(prefixes)
    }
    differences = [
        f"{target}: the contract path does not resolve to a route"
        for target in sorted(described)
        if not _resolves(target)
    ]
    for target in sorted(set(described) & set(pending)):
        differences.append(f"{target}: in the contract and still listed as pending")
    known = {**pending, **described}
    for target in sorted(set(routed) | set(known)):
        for method in sorted(routed.get(target, set()) - known.get(target, set())):
            differences.append(
                f"{method.upper()} {target}: neither in the contract nor pending"
            )
        for method in sorted(known.get(target, set()) - routed.get(target, set())):
            differences.append(f"{method.upper()} {target}: not served by the route")
    return differences


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_protocol_route_and_method_is_in_the_contract_or_pending():
    assert route_differences(CONTRACT, PENDING, served_routes()) == []
    scoped = {
        target
        for target in CONTRACT["paths"]
        if target.startswith((PREFIX, PUBLIC_PREFIX))
    }
    assert scoped == DESCRIBED
    assert len(protocol_urls.urlpatterns) == 10 + 12  # ten owner routes, twelve M04
    assert PENDING == {}
    assert len(public_urls.urlpatterns) == 2
    owner = served_routes()[0][1]
    assert (
        len(owner) == 10
    )  # the ten owner routes; the other twelve are the M04 contract's


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_each_route_is_served_by_its_view_under_its_prefix():
    for prefix, patterns in served_routes():
        for pattern in patterns:
            target = _contract_path(prefix, str(pattern.pattern))
            found = resolve(_concrete(target)).func
            assert found.view_class is pattern.callback.view_class, target  # type: ignore[attr-defined]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_route_added_without_a_contract_entry_is_named():
    added = path("<int:pk>/archive/", views.PublishView.as_view())
    routes = served_routes()
    routes[0] = (PREFIX, [*routes[0][1], added])
    assert route_differences(CONTRACT, PENDING, routes) == [
        f"POST {PREFIX}{{pk}}/archive/: neither in the contract nor pending"
    ]
    public = path("<int:pk>/copy/", views.PublicProtocolDetailView.as_view())
    routes = served_routes()
    routes[1] = (PUBLIC_PREFIX, [*routes[1][1], public])
    assert route_differences(CONTRACT, PENDING, routes) == [
        f"GET {PUBLIC_PREFIX}{{pk}}/copy/: neither in the contract nor pending"
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_deleted_route_or_method_is_named():
    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][TOTALS]
    assert route_differences(no_route, PENDING, served_routes()) == [
        f"GET {TOTALS}: neither in the contract nor pending"
    ]
    no_method = copy.deepcopy(CONTRACT)
    del no_method["paths"][DETAIL]["patch"]
    assert route_differences(no_method, PENDING, served_routes()) == [
        f"PATCH {DETAIL}: neither in the contract nor pending"
    ]
    no_public = copy.deepcopy(CONTRACT)
    del no_public["paths"][PUBLIC_DETAIL]
    assert route_differences(no_public, PENDING, served_routes()) == [
        f"GET {PUBLIC_DETAIL}: neither in the contract nor pending"
    ]
    wrong = copy.deepcopy(CONTRACT)
    wrong["paths"][FORK]["get"] = wrong["paths"][FORK]["post"]
    assert route_differences(wrong, PENDING, served_routes()) == [
        f"GET {FORK}: not served by the route"
    ]
    dead = copy.deepcopy(CONTRACT)
    dead["paths"][PREFIX + "{pk}/archive/"] = dead["paths"][FORK]
    assert route_differences(dead, PENDING, served_routes()) == [
        f"{PREFIX}{{pk}}/archive/: the contract path does not resolve to a route",
        f"POST {PREFIX}{{pk}}/archive/: not served by the route",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_pending_route_that_is_not_served_or_is_described_is_named():
    gone = {**PENDING, PREFIX + "therapies/archive/": {"get"}}
    assert route_differences(CONTRACT, gone, served_routes()) == [
        f"GET {PREFIX}therapies/archive/: not served by the route"
    ]
    twice = {**PENDING, FORK: {"post"}}
    assert route_differences(CONTRACT, twice, served_routes()) == [
        f"{FORK}: in the contract and still listed as pending"
    ]


# --- drift is named -----------------------------------------------------------------


def drift_lines(
    contract: dict[str, Any], method: str, target: str, resp: Response
) -> list[str]:
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(contract, method, target, resp.status_code, resp.json())
    return str(caught.value).splitlines()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(owner):
    pid = draft(owner)["id"]
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["Protocol"]
    del schema["properties"]["latest_version"]
    schema["required"].remove("latest_version")
    target = url(DETAIL, pk=pid)
    assert drift_lines(drifted, "GET", target, owner.get(target)) == [
        f"GET {target} -> 200: response drifts from the contract:",
        "  $.latest_version: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_added_required_property_names_the_endpoint_and_the_property(owner):
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["Protocol"]
    schema["properties"]["archived"] = {"type": "boolean"}
    schema["required"].append("archived")
    draft(owner)
    assert drift_lines(drifted, "GET", LIST, owner.get(LIST)) == [
        f"GET {LIST} -> 200: response drifts from the contract:",
        "  $[0].archived: required property is missing",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(owner):
    pid = published(owner)
    drifted = copy.deepcopy(CONTRACT)
    drifted["components"]["schemas"]["PublicProtocol"]["properties"]["id"] = {
        "type": "string"
    }
    target = url(PUBLIC_DETAIL, pk=pid)
    assert drift_lines(drifted, "GET", target, APIClient().get(target)) == [
        f"GET {target} -> 200: response drifts from the contract:",
        "  $.id: expected string, got integer",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_undeclared_status_names_the_endpoint_and_the_status(other):
    drifted = copy.deepcopy(CONTRACT)
    del drifted["paths"][FORK]["post"]["responses"]["404"]
    target = url(FORK, pk=UNKNOWN)
    response = post(other, target)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "POST", target, response.status_code, response.json()
        )
    assert str(caught.value) == (
        f"POST {target} -> 404: status 404 is not in the contract "
        "(documented: 201, 401, 403)"
    )


# --- GET and POST /api/protocols/ ---------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_list_follows_the_contract(owner, other):
    assert matches("GET", LIST, owner.get(LIST), 200) == []
    first = draft(owner)
    second = active(owner, title="Test protocol two")
    draft(other, title="Test protocol of another user")
    rows = matches("GET", LIST, owner.get(LIST), 200)
    assert [row["id"] for row in rows] == [first["id"], second]
    assert rows[0]["state"] == "draft" and rows[0]["latest_version"] is None
    assert "missing" not in rows[1] and rows[1]["latest_version"] == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_create_follows_the_contract(owner, staff):
    bare = matches("POST", LIST, post(owner, LIST, {"title": " Test protocol "}), 201)
    assert bare["title"] == "Test protocol" and bare["level"] == ""
    assert bare["missing"][0] == "No interventions yet."
    assert "version" not in bare and "notes" not in bare
    made = draft(owner)
    assert made["interventions"][0]["basis"] == "absolute"
    assert made["interventions"][0]["product_id"] is None
    assert made["interventions"][1]["genomic"] is True
    per_weight = draft(
        owner,
        interventions=[
            {
                "name": "Test weight",
                "amount": "2",
                "unit": "mg/kg",
                "basis": "per_body_weight",
                "provenance": "animal-derived",
                "provenance_source": SOURCE,
            }
        ],
    )
    assert per_weight["interventions"][0]["absolute_dose"] is None
    synthesized = draft(owner, history="synthesized", lineage_note="Test note")
    assert synthesized["history"] == "synthesized"
    curated = matches(
        "POST", LIST, post(staff, LIST, {**FULL, "origin": "curated"}), 201
    )
    assert curated["origin"] == "curated"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_create_of_a_running_protocol_returns_version_and_notes(owner):
    made = matches(
        "POST",
        LIST,
        post(
            owner,
            LIST,
            {**FULL, "already_running": True, "in_effect_since": "2026-01-01"},
        ),
        201,
    )
    assert made["state"] == "active" and made["latest_version"] == 1
    assert made["version"]["number"] == 1
    assert made["version"]["reason"] == "imported as already running"
    assert made["version"]["events"][0]["field"]
    assert len(made["notes"]) == 1
    assert made["in_effect_since"] == "2026-01-01"


def own_product(user: User) -> Product:
    product = Product.objects.create(
        owner=user,
        name="Test product",
        label_source=SOURCE,
        label_fetched_on="2026-01-02",
    )
    return product


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_create_with_a_product_link_follows_the_contract(owner, owner_user):
    product = own_product(owner_user)
    made = draft(
        owner,
        interventions=[
            {"name": "Test box", "product_id": product.pk, "units_per_day": "2"}
        ],
    )
    assert made["interventions"][0]["product_id"] == product.pk
    assert made["interventions"][0]["units_per_day"] == "2"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_the_planning_keys_follow_the_contract_in_every_view(owner, other):
    """The owner's view, the version, the diff, the public view and the copy (M05 a2)."""
    substance = Substance.objects.create(name="Test substance")
    interval = {"mode": "interval", "interval_days": 2}
    weekly = {"mode": "days_of_week", "days_of_week": [1, 4], "times_per_day": 2}
    pid = active(owner)
    target = url(DETAIL, pk=pid)
    items = [
        {
            "name": "Test planned",
            "cadence": interval,
            "cadence_start": "2026-03-02",
            "substance_id": substance.pk,
            "phase": "titration",
        },
        {"name": "Test weekly", "cadence": weekly},
        {"name": "Test when needed", "as_needed": True},
    ]
    measures = [
        {
            "loinc_code": "TEST-1",
            "purpose": "safety",
            "interval_days": 30,
            "optional": True,
        }
    ]
    body = {"interventions": items, "measures": measures, "reason": "plan"}
    changed = matches("PATCH", target, patch(owner, target, body), 200)
    keys = {"cadence", "cadence_start", "substance_id", "phase"}
    assert keys <= set(changed["interventions"][0])
    assert keys <= set(changed["version"]["snapshot"]["interventions"][0])
    diff = url(DIFF, pk=pid)
    matches("GET", diff, owner.get(diff, {"from": 1, "to": 2}), 200)
    share = url(PUBLISH, pk=pid)
    matches("POST", share, post(owner, share, {"reason": "share"}), 200)
    shown = url(PUBLIC_DETAIL, pk=pid)
    public = matches("GET", shown, APIClient().get(shown), 200)
    assert keys <= set(public["interventions"][0])
    assert public["interventions"][2]["as_needed"] is True
    assert public["measures"] == measures
    fork = url(FORK, pk=pid)
    copied = matches("POST", fork, post(other, fork), 201)
    assert keys & set(copied["interventions"][0]) == {"cadence", "substance_id"}


RESEARCH_RUNNING = {
    "title": "Test",
    "level": "research",
    "already_running": True,
    "in_effect_since": "2026-01-01",
}
BAD_CREATE = [
    ({}, "title"),
    ({"title": 1}, "title"),
    ({"title": "x" * 201}, "title"),
    ({"title": "a\x00b"}, "title"),
    ({"title": "T", "state": "active"}, "state"),
    ({"title": "T", "origin": "x"}, "origin"),
    ({"title": "T", "already_running": "yes"}, "already_running"),
    ({"title": "T", "already_running": True}, "in_effect_since"),
    (
        {"title": "T", "already_running": True, "in_effect_since": "2999-01-01"},
        "in_effect_since",
    ),
    ({"title": "T", "in_effect_since": "not a date"}, "in_effect_since"),
    ({"title": "T", "bogus": 1}, "detail"),
    ({"title": "T", "level": "x"}, "level"),
    ({"title": "T", "history": "x"}, "history"),
    ({"title": "T", "lineage_note": "note"}, "lineage_note"),
    ({"title": "T", "reason": 1}, "reason"),
    ({"title": "T", "acknowledge": "yes"}, "acknowledge"),
    ({"title": "T", "interventions": "x"}, "interventions"),
    ({"title": "T", "interventions": [1]}, "interventions[0]"),
    ({"title": "T", "interventions": [{}]}, "interventions[0]"),
    ({"title": "T", "interventions": [{"name": ""}]}, "interventions[0].name"),
    (
        {"title": "T", "interventions": [{"name": "A", "amount": "1"}]},
        "interventions[0].unit",
    ),
    (
        {"title": "T", "interventions": [{"name": "A", "product_id": UNKNOWN}]},
        "interventions[0].product_id",
    ),
    (
        {"title": "T", "interventions": [{"name": "A", "cadence": {"mode": "x"}}]},
        "interventions[0].cadence",
    ),
    (
        {"title": "T", "interventions": [{"name": "A", "substance_id": UNKNOWN}]},
        "interventions[0].substance_id",
    ),
    ({"title": "T", "cycles": [{"label": "x"}]}, "cycles[0]"),
    (
        {
            "title": "T",
            "measures": [
                {"loinc_code": "a", "purpose": "safety", "interval_days": 367}
            ],
        },
        "measures[0].interval_days",
    ),
    (
        {"title": "T", "measures": [{"loinc_code": "a", "purpose": "x"}]},
        "measures[0].purpose",
    ),
    ({"title": "T", "goals": [1]}, "goals[0]"),
    (RESEARCH_RUNNING, "acknowledge"),
    ([1], "detail"),
    ("text", "detail"),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("body", "key"), BAD_CREATE)
def test_refused_protocol_create_follows_the_contract(owner, body, key):
    refused("POST", LIST, post(owner, LIST, body), key)
    assert not Protocol.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unparseable_create_body_is_a_refusal(owner):
    refused("POST", LIST, send_raw(owner, "POST", LIST, "{not json"), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_list_and_create_need_a_sign_in():
    matches("GET", LIST, APIClient().get(LIST), 401)
    matches("POST", LIST, post(APIClient(), LIST, FULL), 401)
    bad = APIClient()
    bad.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    body = matches("GET", LIST, bad.get(LIST), 401)
    assert "messages" in body


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_create_403_for_curated_and_for_a_missing_csrf_token(
    owner, owner_user
):
    curated = matches(
        "POST", LIST, post(owner, LIST, {**FULL, "origin": "curated"}), 403
    )
    assert curated["detail"].startswith("Only staff")
    browser = session_client(owner_user)
    assert matches("POST", LIST, post(browser, LIST, FULL), 403)["detail"].startswith(
        "CSRF"
    )
    assert not Protocol.objects.exists()


# --- GET and PATCH /api/protocols/{pk}/ ---------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_detail_follows_the_contract(owner):
    pid = draft(owner)["id"]
    body = matches("GET", url(DETAIL, pk=pid), owner.get(url(DETAIL, pk=pid)), 200)
    assert body["id"] == pid and body["forked_from"] is None
    assert body["missing"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_detail_of_a_fork_and_a_published_protocol(owner, other):
    source = published(owner)
    copy_ = matches(
        "POST", url(FORK, pk=source), post(other, url(FORK, pk=source)), 201
    )
    target = url(DETAIL, pk=copy_["id"])
    body = matches("GET", target, other.get(target), 200)
    assert body["forked_from"]["protocol"] == source
    assert body["forked_from"]["version"] == 1
    mine = url(DETAIL, pk=source)
    assert matches("GET", mine, owner.get(mine), 200)["published"] is True


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_detail_of_another_users_or_a_missing_protocol_is_404(owner, other):
    pid = draft(owner)["id"]
    for client, target in (
        (other, url(DETAIL, pk=pid)),
        (owner, url(DETAIL, pk=UNKNOWN)),
    ):
        body = matches("GET", target, client.get(target), 404)
        assert set(body) == {"detail"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_detail_needs_a_sign_in(owner):
    pid = draft(owner)["id"]
    target = url(DETAIL, pk=pid)
    matches("GET", target, APIClient().get(target), 401)
    matches("PATCH", target, patch(APIClient(), target, {"title": "x"}), 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_edit_follows_the_contract(owner):
    pid = draft(owner)["id"]
    target = url(DETAIL, pk=pid)
    in_place = matches(
        "PATCH", target, patch(owner, target, {"title": "Test renamed"}), 200
    )
    assert in_place["title"] == "Test renamed" and "version" not in in_place
    started = matches(
        "PATCH",
        target,
        patch(owner, target, {"state": "active", "reason": "start"}),
        200,
    )
    assert started["version"]["number"] == 1
    assert started["version"]["snapshot"]["state"] == "active"
    renamed = matches(
        "PATCH",
        target,
        patch(owner, target, {"title": "Test again", "reason": "rename"}),
        200,
    )
    assert renamed["latest_version"] == 2
    events = renamed["version"]["events"]
    assert [e["field"] for e in events] == ["title"]
    assert events[0]["old"] == "Test renamed" and events[0]["new"] == "Test again"
    assert events[0]["actor"] == renamed["version"]["actor"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_edit_that_changes_a_list_records_each_event(owner):
    pid = active(owner)
    target = url(DETAIL, pk=pid)
    body = matches(
        "PATCH",
        target,
        patch(
            owner,
            target,
            {
                "goals": ["Test goal", "Test second goal"],
                "cycles": [],
                "reason": "tune",
            },
        ),
        200,
    )
    fields = [e["field"] for e in body["version"]["events"]]
    assert fields == ["cycles[0]", "goals[1]"]
    assert body["version"]["events"][1]["old"] is None


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_edit_that_activates_a_research_protocol_needs_the_acknowledgment(
    owner,
):
    pid = int(draft(owner, level="research")["id"])
    target = url(DETAIL, pk=pid)
    refused(
        "PATCH",
        target,
        patch(owner, target, {"state": "active", "reason": "go"}),
        "acknowledge",
    )
    done = matches(
        "PATCH",
        target,
        patch(owner, target, {"state": "active", "reason": "go", "acknowledge": True}),
        200,
    )
    assert done["state"] == "active"


EDIT_DRAFT = [
    ({"title": ""}, "title"),
    ({"level": "x"}, "level"),
    ({"state": "x"}, "state"),
    ({"bogus": 1}, "detail"),
    ({"in_effect_since": "x"}, "in_effect_since"),
    ({"history": "x"}, "history"),
    ({"lineage_note": "note"}, "lineage_note"),
    ({"interventions": [{"name": ""}]}, "interventions[0].name"),
    (
        {"interventions": [{"name": "A", "product_id": UNKNOWN}]},
        "interventions[0].product_id",
    ),
    ({"goals": "x"}, "goals"),
    ({"reason": 1}, "reason"),
    ({"acknowledge": "yes"}, "acknowledge"),
    ({"state": "paused"}, "reason"),
    ({"state": "paused", "reason": "r"}, "state"),
    ({"state": "completed", "reason": "r"}, "state"),
    (
        {
            "interventions": [
                {
                    "name": "A",
                    "amount": "1",
                    "unit": "mg/kg",
                    "basis": "per_body_weight",
                }
            ],
            "state": "active",
            "reason": "r",
        },
        "interventions",
    ),
    ([1], "detail"),
    ("text", "detail"),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("body", "key"), EDIT_DRAFT)
def test_refused_edit_of_a_draft_follows_the_contract(owner, body, key):
    pid = draft(owner)["id"]
    target = url(DETAIL, pk=pid)
    refused("PATCH", target, patch(owner, target, body), key)
    assert matches("GET", target, owner.get(target), 200)["state"] == "draft"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_edit_of_a_draft_without_a_level_cannot_leave_draft(owner):
    no_level = {key: value for key, value in FULL.items() if key != "level"}
    pid = int(matches("POST", LIST, post(owner, LIST, no_level), 201)["id"])
    target = url(DETAIL, pk=pid)
    refused(
        "PATCH",
        target,
        patch(owner, target, {"state": "active", "reason": "go"}),
        "level",
    )


EDIT_ACTIVE = [
    ({"title": "Test again"}, "reason"),
    ({"title": "Test protocol", "reason": "r"}, "detail"),
    ({"in_effect_since": "2026-01-01", "reason": "r"}, "detail"),
    ({"state": "draft", "reason": "r"}, "state"),
    ({"state": "bogus", "reason": "r"}, "state"),
    ({"level": "research"}, "reason"),
    ({"level": "research", "reason": "r"}, "acknowledge"),
    (
        {
            "interventions": [
                {"name": "A", "cadence": {"mode": "interval", "interval_days": 2}}
            ],
            "reason": "r",
        },
        "interventions[0].cadence_start",
    ),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("body", "key"), EDIT_ACTIVE)
def test_refused_edit_of_an_active_protocol_follows_the_contract(owner, body, key):
    pid = active(owner)
    target = url(DETAIL, pk=pid)
    refused("PATCH", target, patch(owner, target, body), key)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unparseable_edit_body_is_a_refusal(owner):
    pid = draft(owner)["id"]
    target = url(DETAIL, pk=pid)
    refused("PATCH", target, send_raw(owner, "PATCH", target, "{not json"), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_edit_of_a_missing_or_another_users_protocol_is_404(owner, other):
    pid = draft(owner)["id"]
    for target in (url(DETAIL, pk=pid), url(DETAIL, pk=UNKNOWN)):
        matches("PATCH", target, patch(other, target, {"title": "x"}), 404)
    assert Protocol.objects.get(pk=pid).title == "Test protocol"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_protocol_write_without_a_csrf_token_is_403(owner_user, owner):
    pid = draft(owner)["id"]
    browser = session_client(owner_user)
    for method, target, body in (
        ("PATCH", url(DETAIL, pk=pid), {"title": "x"}),
        ("POST", url(PUBLISH, pk=pid), {"reason": "r"}),
        ("POST", url(UNPUBLISH, pk=pid), {"reason": "r"}),
        ("POST", url(FORK, pk=pid), None),
    ):
        send = browser.patch if method == "PATCH" else browser.post
        refused_csrf = send(target, body, format="json")
        assert matches(method, target, refused_csrf, 403)["detail"].startswith("CSRF")
    assert Protocol.objects.get(pk=pid).title == "Test protocol"


# --- versions -----------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_version_list_follows_the_contract(owner):
    pid = draft(owner)["id"]
    target = url(VERSIONS, pk=pid)
    assert matches("GET", target, owner.get(target), 200) == []
    patch(owner, url(DETAIL, pk=pid), {"state": "active", "reason": "start"})
    patch(owner, url(DETAIL, pk=pid), {"title": "Test again", "reason": "rename"})
    rows = matches("GET", target, owner.get(target), 200)
    assert [row["number"] for row in rows] == [1, 2]
    assert rows[1]["snapshot"]["title"] == "Test again"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_version_list_of_another_users_or_a_missing_protocol_is_404(owner, other):
    pid = draft(owner)["id"]
    for target in (url(VERSIONS, pk=pid), url(VERSIONS, pk=UNKNOWN)):
        matches("GET", target, other.get(target), 404)
    matches("GET", url(VERSIONS, pk=pid), APIClient().get(url(VERSIONS, pk=pid)), 401)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_version_detail_follows_the_contract(owner, other):
    pid = active(owner)
    target = url(VERSION, pk=pid, number=1)
    body = matches("GET", target, owner.get(target), 200)
    assert body["number"] == 1 and body["origin"] == "community"
    assert body["snapshot"]["interventions"][1] == {
        "name": "Test hidden",
        "amount": "",
        "unit": "",
        "schedule": "",
        "genomic": True,
    }
    matches("GET", target, other.get(target), 404)
    missing = url(VERSION, pk=pid, number=2)
    matches("GET", missing, owner.get(missing), 404)
    matches("GET", target, APIClient().get(target), 401)


# --- ingredient totals --------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ingredient_totals_follow_the_contract(owner, owner_user, other):
    product = own_product(owner_user)
    counted = Substance.objects.create(name="Test counted")
    blank = Substance.objects.create(name="Test blank")
    ProductIngredient.objects.create(
        product=product,
        substance=counted,
        amount_per_unit="2.5",
        unit="mg",
        label_source=SOURCE,
    )
    ProductIngredient.objects.create(
        product=product, substance=blank, label_source=SOURCE
    )
    empty = draft(owner)["id"]
    target = url(TOTALS, pk=empty)
    bare = matches("GET", target, owner.get(target), 200)
    assert bare["substances"] == [] and bare["kind"] == "label-contents-total"
    pid = draft(
        owner,
        interventions=[
            {"name": "Test box", "product_id": product.pk, "units_per_day": "2"},
            {"name": "Test box again", "product_id": product.pk, "units_per_day": "1"},
            {"name": "Test no units", "product_id": product.pk},
        ],
    )["id"]
    target = url(TOTALS, pk=pid)
    body = matches("GET", target, owner.get(target), 200)
    by_name = {row["name"]: row for row in body["substances"]}
    assert by_name["Test counted"]["totals"][0]["amount"] == "7.5"
    assert len(by_name["Test counted"]["totals"][0]["contributions"]) == 2
    assert by_name["Test blank"]["without_amount"][0]["amount"] is None
    assert body["items_without_units_per_day"] == [
        {"intervention_index": 2, "product": product.pk}
    ]
    matches("GET", target, other.get(target), 404)
    matches("GET", url(TOTALS, pk=UNKNOWN), owner.get(url(TOTALS, pk=UNKNOWN)), 404)
    matches("GET", target, APIClient().get(target), 401)


# --- what a person takes ------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_what_a_person_takes_follows_the_contract(owner, owner_user):
    """More cases, each checked against the contract too: test_taking.py."""
    day = {"date": timezone.localdate().isoformat()}
    empty = matches("GET", TAKING, owner.get(TAKING, day), 200)
    assert empty["in_use"] == empty["totals"] == []
    product = own_product(owner_user)
    substance = Substance.objects.create(name="Test counted")
    blank = Substance.objects.create(name="Test blank")
    for found, amount, unit in ((substance, "2.5", "mg"), (blank, None, None)):
        ProductIngredient.objects.create(
            product=product,
            substance=found,
            amount_per_unit=amount,
            unit=unit,
            label_source=SOURCE,
        )
    box = {"name": "Test box", "product_id": product.pk, "units_per_day": "2"}
    active(owner, interventions=[{**box, "substance_id": substance.pk}])
    body = matches("GET", TAKING, owner.get(TAKING, day), 200)
    assert body["totals"][0]["amounts"][0]["amount"] == "5"
    assert [row["reason"] for row in body["not_counted"]] == ["no_label_amount"]
    refused("GET", TAKING, owner.get(TAKING), "date")
    matches("GET", TAKING, APIClient().get(TAKING, day), 401)


# --- publish, unpublish, fork -------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_publish_follows_the_contract(owner):
    pid = active(owner)
    target = url(PUBLISH, pk=pid)
    body = matches("POST", target, post(owner, target, {"reason": "share"}), 200)
    assert body["published_version"] == 1 and body["forked_from"] is None
    assert [i["name"] for i in body["interventions"]] == ["Test substance"]
    assert "product_id" not in body["interventions"][0]
    again = matches(
        "POST",
        target,
        post(owner, target, {"reason": "again", "withheld_items": ["measures[1]"]}),
        200,
    )
    assert [m["loinc_code"] for m in again["measures"]] == ["TEST-1"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_publish_of_a_fork_shows_its_lineage_while_the_source_is_public(owner, other):
    source = published(owner)
    copy_ = post(other, url(FORK, pk=source)).json()["id"]
    patch(other, url(DETAIL, pk=copy_), {"state": "active", "reason": "start"})
    body = matches(
        "POST",
        url(PUBLISH, pk=copy_),
        post(other, url(PUBLISH, pk=copy_), {"reason": "share"}),
        200,
    )
    assert body["forked_from"] == {"protocol": source, "version": 1}


BAD_PUBLISH = [
    ({}, "reason"),
    ({"reason": 1}, "reason"),
    ({"reason": "r", "bogus": 1}, "detail"),
    ({"reason": "r", "withheld_items": "x"}, "withheld_items"),
    ({"reason": "r", "withheld_items": ["measures[9]"]}, "withheld_items"),
    ({"reason": "r", "withheld_items": [1]}, "withheld_items"),
    ([1], "detail"),
    ("text", "detail"),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("body", "key"), BAD_PUBLISH)
def test_refused_publish_follows_the_contract(owner, body, key):
    pid = active(owner)
    target = url(PUBLISH, pk=pid)
    refused("POST", target, post(owner, target, body), key)
    assert (
        matches("GET", url(DETAIL, pk=pid), owner.get(url(DETAIL, pk=pid)), 200)[
            "published"
        ]
        is False
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_publish_of_a_draft_and_with_stale_withholds_is_refused(owner):
    pid = draft(owner)["id"]
    target = url(PUBLISH, pk=pid)
    refused("POST", target, post(owner, target, {"reason": "share"}), "detail")
    refused("POST", target, send_raw(owner, "POST", target, "{not json"), "detail")
    live = active(owner)
    live_target = url(PUBLISH, pk=live)
    post(owner, live_target, {"reason": "share", "withheld_items": ["measures[1]"]})
    patch(
        owner,
        url(DETAIL, pk=live),
        {
            "measures": [{"loinc_code": "TEST-9", "purpose": "efficacy"}],
            "reason": "swap",
        },
    )
    refused(
        "POST",
        live_target,
        post(owner, live_target, {"reason": "again"}),
        "withheld_items",
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_publish_of_another_users_or_a_missing_protocol_is_404(owner, other):
    pid = active(owner)
    for target in (url(PUBLISH, pk=pid), url(PUBLISH, pk=UNKNOWN)):
        matches("POST", target, post(other, target, {"reason": "r"}), 404)
    matches(
        "POST",
        url(PUBLISH, pk=pid),
        post(APIClient(), url(PUBLISH, pk=pid), {"reason": "r"}),
        401,
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unpublish_follows_the_contract(owner, other):
    pid = published(owner)
    target = url(UNPUBLISH, pk=pid)
    assert matches(
        "POST", target, post(owner, target, {"reason": "withdraw"}), 200
    ) == {
        "id": pid,
        "published": False,
    }
    refused("POST", target, post(owner, target, {"reason": "again"}), "detail")
    matches("POST", target, post(other, target, {"reason": "r"}), 404)
    matches(
        "POST",
        url(UNPUBLISH, pk=UNKNOWN),
        post(owner, url(UNPUBLISH, pk=UNKNOWN), {"reason": "r"}),
        404,
    )
    matches("POST", target, post(APIClient(), target, {"reason": "r"}), 401)


BAD_UNPUBLISH = [
    ({}, "reason"),
    ({"reason": 1}, "reason"),
    ({"reason": "r", "withheld_items": []}, "detail"),
    ([1], "detail"),
    ("text", "detail"),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("body", "key"), BAD_UNPUBLISH)
def test_refused_unpublish_follows_the_contract(owner, body, key):
    pid = published(owner)
    target = url(UNPUBLISH, pk=pid)
    refused("POST", target, post(owner, target, body), key)
    assert matches(
        "GET",
        url(PUBLIC_DETAIL, pk=pid),
        APIClient().get(url(PUBLIC_DETAIL, pk=pid)),
        200,
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unparseable_unpublish_body_is_a_refusal(owner):
    pid = published(owner)
    target = url(UNPUBLISH, pk=pid)
    refused("POST", target, send_raw(owner, "POST", target, "{not json"), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_fork_follows_the_contract(owner, other, owner_user):
    product = own_product(owner_user)
    source = published(
        owner,
        interventions=[
            {"name": "Test box", "product_id": product.pk, "units_per_day": "1"}
        ],
    )
    target = url(FORK, pk=source)
    made = matches("POST", target, post(other, target), 201)
    assert made["state"] == "draft" and made["id"] != source
    assert made["forked_from"] == {
        "protocol": source,
        "version": 1,
        "version_id": made["forked_from"]["version_id"],
    }
    assert made["interventions"][0] == {
        **made["interventions"][0],
        "product_id": None,
        "units_per_day": "",
    }
    mine = matches("POST", target, post(owner, target), 201)
    assert mine["forked_from"]["protocol"] == source


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_fork_of_what_is_not_public_is_404(owner, other):
    private = active(owner)
    pid = published(owner)
    post(owner, url(UNPUBLISH, pk=pid), {"reason": "withdraw"})
    for pk in (private, pid, UNKNOWN):
        body = matches("POST", url(FORK, pk=pk), post(other, url(FORK, pk=pk)), 404)
        assert set(body) == {"detail"}
    matches("POST", url(FORK, pk=pid), post(APIClient(), url(FORK, pk=pid)), 401)


# --- diff ---------------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_diff_follows_the_contract(owner, other):
    pid = active(owner)
    patch(
        owner,
        url(DETAIL, pk=pid),
        {
            "interventions": [{"name": "Test substance", "amount": "2", "unit": "mg"}],
            "reason": "double",
        },
    )
    target = url(DIFF, pk=pid) + "?from=1&to=2"
    body = matches("GET", target, owner.get(target), 200)
    assert (body["from"], body["to"]) == (1, 2)
    assert body["facets"]["doses"]["changed"] is True
    assert body["facets"]["cycles"]["changed"] is False
    assert body["facets"]["doses"]["unified"][0] == "--- v1"
    assert {c["field"] for c in body["changes"]} >= {"doses[0].amount"}
    same = url(DIFF, pk=pid) + "?from=1&to=1"
    assert matches("GET", same, owner.get(same), 200)["changes"] == []
    matches("GET", target, other.get(target), 404)
    matches("GET", target, APIClient().get(target), 401)


BAD_DIFF = [
    ("", "from"),
    ("?to=1", "from"),
    ("?from=1", "to"),
    ("?from=x&to=1", "from"),
    ("?from=1&to=-1", "to"),
    ("?from=1.5&to=1", "from"),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("query", "key"), BAD_DIFF)
def test_refused_diff_follows_the_contract(owner, query, key):
    pid = active(owner)
    target = url(DIFF, pk=pid) + query
    refused("GET", target, owner.get(target), key)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_diff_of_a_missing_version_or_protocol_is_404(owner):
    pid = active(owner)
    for target in (
        url(DIFF, pk=pid) + "?from=1&to=2",
        url(DIFF, pk=pid) + "?from=0&to=1",
        url(DIFF, pk=UNKNOWN) + "?from=1&to=1",
    ):
        body = matches("GET", target, owner.get(target), 404)
        assert set(body) == {"detail"}


# --- the public routes --------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_public_list_follows_the_contract(owner, other):
    anonymous = APIClient()
    assert matches("GET", PUBLIC, anonymous.get(PUBLIC), 200) == []
    first = published(owner)
    active(owner, title="Test private")
    second = published(other, title="Test protocol two")
    rows = matches("GET", PUBLIC, anonymous.get(PUBLIC), 200)
    assert [row["id"] for row in rows] == [first, second]
    assert "owner" not in rows[0] and "missing" not in rows[0]
    assert matches("GET", PUBLIC, owner.get(PUBLIC), 200) == rows


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_public_detail_follows_the_contract(owner, other):
    source = published(owner)
    copy_ = post(other, url(FORK, pk=source)).json()["id"]
    patch(other, url(DETAIL, pk=copy_), {"state": "active", "reason": "start"})
    post(other, url(PUBLISH, pk=copy_), {"reason": "share"})
    anonymous = APIClient()
    root = matches(
        "GET",
        url(PUBLIC_DETAIL, pk=source),
        anonymous.get(url(PUBLIC_DETAIL, pk=source)),
        200,
    )
    assert root["forked_from"] is None and root["state"] == "active"
    assert [m["loinc_code"] for m in root["measures"]] == ["TEST-1", "TEST-2"]
    fork_target = url(PUBLIC_DETAIL, pk=copy_)
    assert matches("GET", fork_target, anonymous.get(fork_target), 200)[
        "forked_from"
    ] == {
        "protocol": source,
        "version": 1,
    }
    post(owner, url(UNPUBLISH, pk=source), {"reason": "withdraw"})
    assert (
        matches("GET", fork_target, anonymous.get(fork_target), 200)["forked_from"]
        is None
    )
    own = url(DETAIL, pk=copy_)
    assert matches("GET", own, other.get(own), 200)["forked_from"]["protocol"] == source


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_public_detail_of_what_is_not_public_is_404(owner):
    private = active(owner)
    draft_id = draft(owner)["id"]
    gone = published(owner)
    post(owner, url(UNPUBLISH, pk=gone), {"reason": "withdraw"})
    anonymous = APIClient()
    for pk in (private, draft_id, gone, UNKNOWN):
        body = matches(
            "GET",
            url(PUBLIC_DETAIL, pk=pk),
            anonymous.get(url(PUBLIC_DETAIL, pk=pk)),
            404,
        )
        assert set(body) == {"detail"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_public_routes_ignore_a_bad_token(owner):
    pid = published(owner)
    bad = APIClient()
    bad.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    matches("GET", PUBLIC, bad.get(PUBLIC), 200)
    matches("GET", url(PUBLIC_DETAIL, pk=pid), bad.get(url(PUBLIC_DETAIL, pk=pid)), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_throttled_public_routes_follow_the_contract(owner, monkeypatch):
    pid = published(owner)
    monkeypatch.setattr(
        ScopedRateThrottle, "THROTTLE_RATES", {"public_protocols": "2/min"}
    )
    anonymous = APIClient()
    matches("GET", PUBLIC, anonymous.get(PUBLIC), 200)
    matches(
        "GET",
        url(PUBLIC_DETAIL, pk=pid),
        anonymous.get(url(PUBLIC_DETAIL, pk=pid)),
        200,
    )
    limited = anonymous.get(PUBLIC)
    assert set(matches("GET", PUBLIC, limited, 429)) == {"detail"}
    assert limited["Retry-After"].isdigit()
    matches(
        "GET",
        url(PUBLIC_DETAIL, pk=UNKNOWN),
        anonymous.get(url(PUBLIC_DETAIL, pk=UNKNOWN)),
        429,
    )


# --- known defect -------------------------------------------------------------------

# A lone UTF-16 surrogate, written as a JSON escape: valid JSON, not valid text.
SURROGATE = "\\ud800"


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("method", "template", "raw"),
    [
        ("POST", LIST, f'{{"title": "{SURROGATE}"}}'),
        ("PATCH", DETAIL, f'{{"title": "{SURROGATE}"}}'),
        ("PATCH", DETAIL, f'{{"interventions": [{{"name": "{SURROGATE}"}}]}}'),
        (
            "PATCH",
            DETAIL,
            f'{{"measures": [{{"loinc_code": "{SURROGATE}", "purpose": "safety"}}]}}',
        ),
        ("PATCH", DETAIL, f'{{"state": "active", "reason": "{SURROGATE}"}}'),
        ("POST", PUBLISH, f'{{"reason": "{SURROGATE}"}}'),
        ("POST", UNPUBLISH, f'{{"reason": "{SURROGATE}"}}'),
    ],
)
def test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list(
    owner_user, method, template, raw
):
    """Q1800: the text checks refuse only a NUL character, so a lone surrogate reaches
    the database and cannot be encoded: a 500 with an HTML body, as on the substance
    routes (Q1725, Q1775). The contract lists no 500 on purpose. When these routes
    answer 400, move the cases to the refused-body tests above."""
    owner = signed_in(owner_user)
    # An edit of a Draft is the case that reaches the database without a reason.
    pid = published(owner) if template in (PUBLISH, UNPUBLISH) else draft(owner)["id"]
    before = Protocol.objects.get(pk=pid)
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(owner_user)
    # The failed write marks the test's transaction; the savepoint clears the mark.
    with transaction.atomic():
        response = send_raw(client, method, url(template, pk=pid), raw)
    assert response.status_code == 500
    assert "500" not in CONTRACT["paths"][template][method.lower()]["responses"]
    after = Protocol.objects.get(pk=pid)
    # The whole stored row, so a write to any field (interventions, measures, cycles,
    # reasons) is caught, not only the three the cases name. model_to_dict leaves out
    # non-editable fields, so the creation time is compared on its own.
    stored, expected = model_to_dict(after), model_to_dict(before)
    # SQLite's JSON column escapes the character, so for these two fields the write
    # succeeds and the 500 comes when the response is rendered (Q1800): it is stored.
    json_fields = [f for f in ("interventions", "measures") if f'"{f}"' in raw]
    if connection.vendor == "sqlite":
        for field in json_fields:
            assert any(
                "\ud800" in str(v) for row in stored.pop(field) for v in row.values()
            )
            expected.pop(field)
    assert stored == expected
    assert after.created_at == before.created_at
    assert Protocol.objects.count() == 1


# --- the statuses -------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` calls above, and its call are updated."""
    listed = {
        (method.upper(), target, int(status))
        for target, item in CONTRACT["paths"].items()
        if target in DESCRIBED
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
    ("GET", VERSIONS, 200),
    ("GET", VERSIONS, 401),
    ("GET", VERSIONS, 404),
    ("GET", VERSION, 200),
    ("GET", VERSION, 401),
    ("GET", VERSION, 404),
    ("GET", TOTALS, 200),
    ("GET", TOTALS, 401),
    ("GET", TOTALS, 404),
    ("GET", TAKING, 200),
    ("GET", TAKING, 400),
    ("GET", TAKING, 401),
    ("POST", PUBLISH, 200),
    ("POST", PUBLISH, 400),
    ("POST", PUBLISH, 401),
    ("POST", PUBLISH, 403),
    ("POST", PUBLISH, 404),
    ("POST", UNPUBLISH, 200),
    ("POST", UNPUBLISH, 400),
    ("POST", UNPUBLISH, 401),
    ("POST", UNPUBLISH, 403),
    ("POST", UNPUBLISH, 404),
    ("POST", FORK, 201),
    ("POST", FORK, 401),
    ("POST", FORK, 403),
    ("POST", FORK, 404),
    ("GET", DIFF, 200),
    ("GET", DIFF, 400),
    ("GET", DIFF, 401),
    ("GET", DIFF, 404),
    ("GET", PUBLIC, 200),
    ("GET", PUBLIC, 429),
    ("GET", PUBLIC_DETAIL, 200),
    ("GET", PUBLIC_DETAIL, 404),
    ("GET", PUBLIC_DETAIL, 429),
}
