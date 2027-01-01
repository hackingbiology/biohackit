# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""During the trial a person's data are for that person only, and its end publishes nothing
(MVP1 1.0, accounts/visibility.py). Every row here is invented.

The guard walks the URL configuration: a new route open to visitors, or a new route with a
parameter, fails here until somebody reads it and adds it to one of the lists below.
"""

import re
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.http import HttpRequest, HttpResponse
from django.test import Client
from django.urls import get_resolver, path
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView

from accounts.models import Profile, SocialHandle, User
from accounts.visibility import can_read
from biohackit.frontend_views import BACKEND_PREFIX_PATTERN
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from drafts.models import Confirmation, Draft, DraftLine
from protocols.models import (
    IntakeEvent,
    Protocol,
    Therapy,
    TherapySessionEvent,
    TherapyType,
)
from substances.models import (
    Extraction,
    ExtractionItem,
    Product,
    ProductIngredient,
    Substance,
)
from terminology.models import Source, Unit
from tests.contracts import assert_matches_contract, check, load_contract

PW = "correct-horse-9"
SLUG = "invented-person"
PROFILE = "/api/profiles/"
PROTOCOLS = "/api/protocols/"
PUBLIC = "/api/public/protocols/"
ABSENT = 999999
# Each one is stored in the rows of `hidden`, and nowhere else.
MARKS = (
    SLUG,
    "invented-username",
    "invented@example.com",
    "Invented ethnicity",
    "@invented-handle",
    "Invented title",
    "Invented item",
    "Invented laboratory",
    "Invented product",
    "Invented therapy",
)

pytestmark = pytest.mark.django_db

# --- the reviewed lists ---------------------------------------------------------------

# Every route that answers a visitor, and why it holds no data of a person in the trial.
ENTRY = "sign-in or sign-up: answers about the caller's own account"
DEMO = "invented demo accounts only, and only in demo mode"
CATALOG = "reference data, not data of a person"
RULE = "data of a person: accounts/visibility.py decides"
REDIRECT = "redirect to a page of the sign-in library"
OPEN_TO_VISITORS = {
    "api/auth/register/": ENTRY,
    "api/auth/token/": ENTRY,
    "api/auth/token/refresh/": ENTRY,
    "accounts/discourse_connect/login/": ENTRY,
    "accounts/discourse_connect/callback/": ENTRY,
    "accounts/social/login/cancelled/": REDIRECT,
    "accounts/social/login/error/": REDIRECT,
    "accounts/social/signup/": REDIRECT,
    "accounts/social/connections/": REDIRECT,
    "api/demo/personas": DEMO,
    "api/demo/login": DEMO,
    "api/profiles/<slug:display_name>/": RULE,
    "api/public/protocols/": RULE,
    "api/public/protocols/<int:pk>/": RULE,
    "api/catalog/": CATALOG,
    "api/catalog/entries/": CATALOG,
    "api/catalog/entries/<str:slug>/": CATALOG,
    "api/catalog/entries/<str:slug>/versions/": CATALOG,
    "api/catalog/entries/<str:slug>/versions/<int:number>/": CATALOG,
    "api/catalog/findings/": CATALOG,
    "api/catalog/markers/": CATALOG,
    "api/catalog/studies/<int:pk>/": CATALOG,
}
# Mounted only when a built frontend is configured; it serves the files of the export.
STATIC_EXPORT = rf"^(?!{BACKEND_PREFIX_PATTERN})(?P<path>.*)$"

# Signed-in routes that name a row of a person -> which row fills each parameter.
PERSONAL = {
    "api/labs/reports/<int:pk>/": ("report",),
    "api/labs/reports/<int:pk>/fhir/": ("report",),
    "api/labs/reports/<int:pk>/omop/": ("report",),
    "api/labs/reports/<int:pk>/calculated/": ("report",),
    "api/labs/reports/<int:pk>/phenoage/": ("report",),
    "api/labs/results/<int:pk>/convert/": ("result",),
    "api/labs/results/<int:pk>/ranges/": ("result",),
    "api/labs/results/<int:pk>/validation/": ("result",),
    "api/protocols/<int:pk>/": ("protocol",),
    "api/protocols/<int:pk>/versions/": ("protocol",),
    "api/protocols/<int:pk>/versions/<int:number>/": ("protocol", "number"),
    "api/protocols/<int:pk>/ingredient-totals/": ("protocol",),
    "api/protocols/<int:pk>/publish/": ("protocol",),
    "api/protocols/<int:pk>/unpublish/": ("protocol",),
    "api/protocols/<int:pk>/fork/": ("protocol",),
    "api/protocols/<int:pk>/diff/": ("protocol",),
    "api/protocols/therapies/<int:pk>/": ("therapy",),
    "api/protocols/therapies/<int:pk>/sessions/": ("therapy",),
    "api/protocols/therapy-sessions/<int:pk>/state/": ("session",),
    "api/daily-log/intakes/<int:pk>/state/": ("intake",),
    "api/daily-log/intakes/<int:protocol>/<int:version>/<int:key>/<str:day>"
    "/<int:occurrence>/": ("protocol", "number", "key", "day", "occurrence"),
    "api/substances/products/<int:pk>/": ("product",),
    "api/substances/products/<int:pk>/ingredients/": ("product",),
    "api/substances/products/<int:pk>/ingredients/<int:ingredient_id>/": (
        "product",
        "ingredient",
    ),
    "api/substances/extractions/<int:extraction_id>/": ("extraction",),
    "api/substances/extractions/<int:extraction_id>/items/<int:item_id>/decide/": (
        "extraction",
        "item",
    ),
    "api/substances/extractions/<int:extraction_id>/commit/": ("extraction",),
    "api/drafts/<int:draft_id>/": ("draft",),
    "api/drafts/<int:draft_id>/lines/<int:line_id>/": ("draft", "line"),
    "api/drafts/<int:draft_id>/confirm/": ("draft",),
    "api/drafts/confirmations/<int:confirmation_id>/undo/": ("confirmation",),
}
# Signed-in routes whose parameter cannot name a row of another person.
OWN_ROWS = "reads the caller's rows only; the parameter is a day or a code"
STAFF_WRITES = "reference data, written by staff"
NOT_PERSONAL = {
    "api/terminology/biomarkers/<str:loinc_code>/ranges/": "reference data",
    "api/protocols/nutrition/adherence/<str:day>/": OWN_ROWS,
    "api/protocols/exercise/sessions/<str:day>/<str:kind>/<int:occurrence>/": OWN_ROWS,
    "api/dashboard/biomarkers/<str:loinc_code>/": OWN_ROWS,
    "api/substances/synonyms/<int:synonym_id>/approve/": STAFF_WRITES,
    "api/substances/review-queue/<int:item_id>/resolve/": STAFF_WRITES,
    "api/substances/review-queue/<int:item_id>/reject/": STAFF_WRITES,
    "api/substances/<int:pk>/": STAFF_WRITES,
    "api/substances/<int:pk>/codes/": STAFF_WRITES,
    "api/substances/<int:pk>/codes/<int:code_id>/": STAFF_WRITES,
}

# --- walking the URL configuration ----------------------------------------------------

Routes = dict[str, Any]
PARAMETER = re.compile(r"<(?:(\w+):)?(\w+)>")


def walk(patterns: list[Any], prefix: str = "") -> Iterator[tuple[str, Any]]:
    for pattern in patterns:
        route = prefix + str(pattern.pattern)
        if hasattr(pattern, "url_patterns"):
            yield from walk(pattern.url_patterns, route)
        else:
            yield route, pattern.callback


def served(extra: list[Any] | None = None) -> Routes:
    return dict(walk([*get_resolver().url_patterns, *(extra or [])]))


def methods(view: Any) -> list[str]:
    allowed = view.cls(**view.initkwargs).allowed_methods
    return [name.lower() for name in allowed if name not in ("OPTIONS", "HEAD")]


def answers_visitors(route: str, view: Any) -> bool:
    """Asked, not read from the code: some method does not ask the visitor to sign in."""
    if not hasattr(view, "cls"):
        return True  # not a REST view: nothing declares who may read it
    kwargs = {
        name: 1 if kind == "int" else "x" for kind, name in PARAMETER.findall(route)
    }
    asked = [
        getattr(APIRequestFactory(), method)("/", {}, format="json")
        for method in methods(view)
    ]
    return any(view(r, **kwargs).status_code not in (401, 403) for r in asked)


def of_a_library(route: str, view: Any) -> bool:
    """The admin (staff only) and the pages of allauth, which answer about the caller.
    `test_no_answer_to_a_visitor_holds_a_persons_data` asks them too."""
    return route.startswith("admin/") or view.__module__.startswith("allauth.")


def open_routes(routes: Routes) -> set[str]:
    return {
        route
        for route, view in routes.items()
        if not of_a_library(route, view) and answers_visitors(route, view)
    } - {STATIC_EXPORT}


def test_every_route_open_to_visitors_is_reviewed() -> None:
    assert open_routes(served()) == set(OPEN_TO_VISITORS)


class Invented(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request: Any) -> Response:
        return Response({})


class InventedClosed(Invented):
    permission_classes = [IsAuthenticated]


def invented_page(request: HttpRequest) -> HttpResponse:
    return HttpResponse("")


def test_the_guard_names_a_route_nobody_reviewed() -> None:
    added = [
        path("api/invented/", Invented.as_view()),
        path("api/invented-closed/", InventedClosed.as_view()),
        path("invented-page/", invented_page),
    ]
    assert open_routes(served(added)) - set(OPEN_TO_VISITORS) == {
        "api/invented/",
        "invented-page/",
    }


def test_every_signed_in_route_with_a_parameter_is_classified() -> None:
    found = {
        route
        for route, view in served().items()
        if route.startswith("api/")
        and PARAMETER.search(route)
        and not answers_visitors(route, view)
    }
    assert found == set(PERSONAL) | set(NOT_PERSONAL)


# --- the invented person --------------------------------------------------------------


def person(email: str, slug: str, **extra: Any) -> User:
    user: User = User.objects.create_user(email=email, password=PW, **extra)
    Profile.objects.create(user=user, display_name=slug, ethnicity="Invented ethnicity")
    return user


def signed_in(user: User) -> APIClient:
    """By browser session, so that routes that read no credential read none here too."""
    client = APIClient()
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def publish(client: APIClient, pk: int) -> Any:
    body = {"state": "active", "reason": "start"}
    done = client.patch(f"{PROTOCOLS}{pk}/", body, format="json")
    assert done.status_code == 200, done.content
    done = client.post(f"{PROTOCOLS}{pk}/publish/", {"reason": "share"}, format="json")
    assert done.status_code == 200, done.content
    return done.json()


def published(client: APIClient) -> int:
    body = {
        "title": "Invented title",
        "level": "medical",
        "interventions": [
            {
                "name": "Invented item",
                "amount": "1",
                "unit": "u-test",
                "cadence": {"mode": "daily", "times_per_day": 1},
            }
        ],
        "measures": [{"loinc_code": "0000-A", "purpose": "efficacy"}],
    }
    made = client.post(PROTOCOLS, body, format="json")
    assert made.status_code == 201, made.content
    publish(client, made.json()["id"])
    return int(made.json()["id"])


@pytest.fixture
def owner() -> User:
    user = person("invented@example.com", SLUG, username="invented-username")
    SocialHandle.objects.create(
        profile=user.profile, platform="telegram", handle="@invented-handle"
    )
    return user


@pytest.fixture
def other() -> User:
    user: User = User.objects.create_user(email="other@example.com", password=PW)
    Profile.objects.create(user=user, display_name="other-person")
    return user


@pytest.fixture
def protocol(owner: User) -> int:
    """A published protocol of a person whose profile is marked as public."""
    assert owner.is_public and owner.profile.is_public
    return published(signed_in(owner))


def lab_rows(owner: User) -> dict[str, int]:
    source = Source.objects.create(
        name="synthetic fixture",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 1, 2),
    )
    unit = Unit.objects.create(ucum_code="u-test", display="u test", source=source)
    marker = Biomarker.objects.create(
        loinc_code="0000-A",
        name="Marker A",
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )
    report = LabReport.objects.create(
        owner=owner, origin="manual", laboratory="Invented laboratory"
    )
    result = LabResult.objects.create(
        report=report,
        biomarker=marker,
        reported_value="1",
        reported_unit="u-test",
        method="synthetic method",
        collected_at=timezone.now(),
    )
    return {"report": report.pk, "result": result.pk}


def taken_rows(owner: User, protocol: int) -> dict[str, int]:
    version = Protocol.objects.get(pk=protocol).versions.get()
    intake = IntakeEvent.objects.create(
        owner=owner,
        protocol_id=protocol,
        version=version,
        intervention_key="0",
        due_date=date(2026, 1, 2),
        occurrence_index=0,
        state="done",  # the route by id answers for stored marks only
        state_set_by=owner,
        state_set_at=timezone.now(),
    )
    therapy = Therapy.objects.create(
        owner=owner,
        therapy_type=TherapyType.objects.create(owner=owner, name="Invented therapy"),
        cadence={"mode": "daily", "times_per_day": 1},
        start_date=date(2026, 1, 2),
    )
    session = TherapySessionEvent.objects.create(
        owner=owner, therapy=therapy, due_date=date(2026, 1, 2), occurrence_index=0
    )
    product = Product.objects.create(
        owner=owner,
        name="Invented product",
        label_source="synthetic label",
        label_fetched_on=date(2026, 1, 2),
    )
    ingredient = ProductIngredient.objects.create(
        product=product,
        substance=Substance.objects.create(name="Substance A"),
        label_source="synthetic label",
    )
    return {
        "protocol": protocol,
        "number": version.number,
        "intake": intake.pk,
        "therapy": therapy.pk,
        "session": session.pk,
        "product": product.pk,
        "ingredient": ingredient.pk,
    }


def prepared_rows(owner: User) -> dict[str, int]:
    now = timezone.now()
    later = now + timedelta(hours=1)
    extraction = Extraction.objects.create(owner=owner)
    item = ExtractionItem.objects.create(
        extraction=extraction, position=0, submitted_name="Invented item"
    )
    draft = Draft.objects.create(
        owner=owner, digest="0", line_count=1, created_at=now, expires_at=later
    )
    line = DraftLine.objects.create(
        draft=draft,
        position=0,
        kind="intake",
        values={"product": "Invented product"},
        original={"product": "Invented product"},
    )
    confirmation = Confirmation.objects.create(
        owner=owner, draft=draft, confirmed_at=now, undo_until=later
    )
    return {
        "extraction": extraction.pk,
        "item": item.pk,
        "draft": draft.pk,
        "line": line.pk,
        "confirmation": confirmation.pk,
    }


@pytest.fixture
def hidden(owner: User, protocol: int) -> dict[str, Any]:
    return {
        **lab_rows(owner),
        **taken_rows(owner, protocol),
        **prepared_rows(owner),
        # With the protocol and its version: the address of an intake that is due today.
        "key": 0,
        "day": timezone.localdate().isoformat(),
        "occurrence": 1,
    }


def filled(route: str, values: list[Any]) -> str:
    rest = iter(values)
    return "/" + PARAMETER.sub(lambda _: str(next(rest)), route)


def holds(response: Any) -> list[str]:
    if response.streaming:
        return []
    text = response.content.decode() + response.headers.get("Location", "")
    return [mark for mark in MARKS if mark in text]


# --- during the trial -----------------------------------------------------------------


def nothing_is_shown(client: APIClient, protocol: int) -> None:
    """Profile, public list and public detail answer as if the person did not exist."""
    for shown, absent in (
        (f"{PROFILE}{SLUG}/", f"{PROFILE}nobody/"),
        (f"{PUBLIC}{protocol}/", f"{PUBLIC}{ABSENT}/"),
    ):
        found, missing = client.get(shown), client.get(absent)
        assert (found.status_code, missing.status_code) == (404, 404)
        assert found.content == missing.content
    listed = client.get(PUBLIC)
    assert listed.status_code == 200 and listed.json() == []


def test_the_trial_is_on_by_default(settings: Any) -> None:
    assert settings.BIOHACKIT_TRIAL is True


# scenario: accounts-and-profiles::nothing-is-public-during-the-trial
def test_a_visitor_finds_neither_the_profile_nor_the_protocol(protocol: int) -> None:
    nothing_is_shown(APIClient(), protocol)


# scenario: accounts-and-profiles::nothing-is-public-during-the-trial
def test_no_answer_to_a_visitor_holds_a_persons_data(
    hidden: dict[str, int], settings: Any
) -> None:
    settings.BIOHACKIT_DEMO_MODE = True  # so that the demo routes answer too
    # A provider of sign-in that is not configured here is an error page of the library.
    client = Client(raise_request_exception=False)
    asked = 0
    for route in served():
        if "(?P" in route:
            continue  # the catch-all of the admin, the key of a password reset
        kinds = [kind for kind, _ in PARAMETER.findall(route)]
        names = PERSONAL.get(route)
        # A slug is the person's own: the answer must not repeat it either.
        values = (
            [hidden[name] for name in names]
            if names
            else [SLUG if kind == "slug" else hidden["protocol"] for kind in kinds]
        )
        assert holds(client.get(filled(route, values))) == [], route
        asked += 1
    assert asked > len(OPEN_TO_VISITORS)


# scenario: accounts-and-profiles::trial-data-are-not-shown-to-others
def test_another_account_finds_neither_the_profile_nor_the_protocol(
    protocol: int, other: User
) -> None:
    nothing_is_shown(signed_in(other), protocol)


# scenario: accounts-and-profiles::trial-data-are-not-shown-to-others
@pytest.mark.parametrize("route", PERSONAL)
def test_another_account_gets_the_404_of_an_absent_row(
    route: str, hidden: dict[str, int], owner: User, other: User
) -> None:
    allowed = methods(served()[route])
    target = filled(route, [hidden[name] for name in PERSONAL[route]])
    # A day names no row: an absent address holds a real day too.
    absent = filled(
        route, [hidden[n] if n == "day" else ABSENT for n in PERSONAL[route]]
    )
    client = signed_in(other)
    for method in allowed:
        refused = getattr(client, method)(target, {}, format="json")
        missing = getattr(client, method)(absent, {}, format="json")
        assert (refused.status_code, missing.status_code) == (404, 404), method
        assert refused.content == missing.content, method
    # The row is there: its owner reaches it.
    reached = getattr(signed_in(owner), allowed[0])(target, {}, format="json")
    assert reached.status_code != 404, reached.content


# Signed-in routes that name rows of a person in the body, not in the address.
NAMED_IN_BODY = "api/daily-log/intakes/bulk/"


# scenario: accounts-and-profiles::trial-data-are-not-shown-to-others
def test_another_account_gets_the_404_of_an_absent_row_named_in_the_body(
    hidden: dict[str, Any], owner: User, other: User
) -> None:
    assert methods(served()[NAMED_IN_BODY]) == ["post", "delete"]
    target = f"/{NAMED_IN_BODY}"

    def named(protocol: int) -> dict[str, Any]:
        item = {"protocol": protocol, "version": 1, "key": 0, "occurrence": 1}
        return {"date": hidden["day"], "items": [item]}

    mine = signed_in(owner).post(target, named(hidden["protocol"]), format="json")
    assert mine.status_code == 200 and len(mine.json()["items"]) == 1
    marks = list(IntakeEvent.objects.order_by("pk").values())
    client = signed_in(other)
    for method, extra in (
        ("post", {}),
        ("delete", {"marked_at": mine.json()["marked_at"]}),
    ):
        ask = getattr(client, method)
        refused = ask(target, {**named(hidden["protocol"]), **extra}, format="json")
        missing = ask(target, {**named(ABSENT), **extra}, format="json")
        assert (refused.status_code, missing.status_code) == (404, 404), method
        assert refused.content == missing.content, method
    assert list(IntakeEvent.objects.order_by("pk").values()) == marks


# scenario: accounts-and-profiles::trial-data-are-not-shown-to-others
def test_no_list_of_another_account_holds_the_data(
    hidden: dict[str, int], owner: User, other: User
) -> None:
    lists = [r for r in served() if r.startswith("api/") and not PARAMETER.search(r)]
    client = signed_in(other)
    for route in lists:
        assert holds(client.get(f"/{route}")) == [], route
    mine = signed_in(owner)
    assert any(holds(mine.get(f"/{route}")) for route in lists)


# scenario: accounts-and-profiles::trial-data-are-not-shown-to-others
def test_a_fork_of_another_persons_protocol_creates_nothing(
    protocol: int, owner: User, other: User
) -> None:
    client = signed_in(other)
    refused = client.post(f"{PROTOCOLS}{protocol}/fork/")
    missing = client.post(f"{PROTOCOLS}{ABSENT}/fork/")
    assert (refused.status_code, missing.status_code) == (404, 404)
    assert refused.content == missing.content
    assert Protocol.objects.count() == 1


def test_the_trial_answers_follow_the_contracts(protocol: int, other: User) -> None:
    m00 = load_contract(check.DEFAULT_ROOT / "m00" / "api.json")
    m03 = load_contract(check.DEFAULT_ROOT / "m03" / "api.json")
    client = signed_in(other)
    for contract, method, target, status in (
        (m00, "GET", f"{PROFILE}{SLUG}/", 404),
        (m03, "GET", PUBLIC, 200),
        (m03, "GET", f"{PUBLIC}{protocol}/", 404),
        (m03, "POST", f"{PROTOCOLS}{protocol}/fork/", 404),
    ):
        answer = getattr(client, method.lower())(target)
        assert answer.status_code == status
        assert_matches_contract(contract, method, target, status, answer.json())


def test_the_owner_still_reads_edits_and_copies_their_own(
    protocol: int, owner: User
) -> None:
    client = signed_in(owner)
    assert client.get("/api/auth/me/").json()["profile"]["display_name"] == SLUG
    mine = f"{PROTOCOLS}{protocol}/"
    assert client.get(mine).json()["published"] is True
    renamed = {"title": "Renamed", "reason": "r"}
    assert client.patch(mine, renamed, format="json").json()["title"] == "Renamed"
    copied = client.post(f"{mine}fork/")
    assert copied.status_code == 201
    shown = publish(client, copied.json()["id"])
    assert shown["forked_from"] == {"protocol": protocol, "version": 1}


# --- after the trial ------------------------------------------------------------------


def accept(user: User) -> None:
    """The acceptance of the public text, which can only be given after the trial (Q3679)."""
    User.objects.filter(pk=user.pk).update(public_accepted_at=timezone.now())


# scenario: accounts-and-profiles::the-end-of-the-trial-publishes-nothing
def test_the_end_of_the_trial_shows_nothing_without_an_acceptance(
    protocol: int, owner: User, other: User, settings: Any
) -> None:
    settings.BIOHACKIT_TRIAL = False
    nothing_is_shown(APIClient(), protocol)
    client = signed_in(other)
    nothing_is_shown(client, protocol)
    assert client.post(f"{PROTOCOLS}{protocol}/fork/").status_code == 404
    accept(other)  # somebody else's acceptance opens nothing of this person
    nothing_is_shown(APIClient(), protocol)
    assert signed_in(owner).get(f"{PROTOCOLS}{protocol}/").status_code == 200


# scenario: accounts-and-profiles::the-end-of-the-trial-publishes-nothing
def test_an_acceptance_opens_the_data_only_after_the_trial(
    protocol: int, owner: User, other: User, settings: Any
) -> None:
    settings.BIOHACKIT_TRIAL = False
    visitor = APIClient()
    nothing_is_shown(visitor, protocol)
    accept(owner)
    assert visitor.get(f"{PROFILE}{SLUG}/").json()["username"] == "invented-username"
    assert visitor.get(f"{PUBLIC}{protocol}/").json()["title"] == "Invented title"
    assert [row["id"] for row in visitor.get(PUBLIC).json()] == [protocol]
    assert signed_in(other).post(f"{PROTOCOLS}{protocol}/fork/").status_code == 201
    settings.BIOHACKIT_TRIAL = True  # the trial closes everything, whatever is stored
    nothing_is_shown(visitor, protocol)


def test_an_account_that_is_not_public_stays_closed_after_an_acceptance(
    protocol: int, owner: User, settings: Any
) -> None:
    settings.BIOHACKIT_TRIAL = False
    accept(owner)
    User.objects.filter(pk=owner.pk).update(is_public=False)
    nothing_is_shown(APIClient(), protocol)


def test_a_copy_does_not_name_a_source_that_others_cannot_read(
    protocol: int, owner: User, other: User, settings: Any
) -> None:
    settings.BIOHACKIT_TRIAL = False
    accept(owner)
    accept(other)
    client = signed_in(other)
    copied = client.post(f"{PROTOCOLS}{protocol}/fork/").json()["id"]
    named = {"protocol": protocol, "version": 1}
    assert publish(client, copied)["forked_from"] == named
    shown = f"{PUBLIC}{copied}/"
    assert APIClient().get(shown).json()["forked_from"] == named
    User.objects.filter(pk=owner.pk).update(public_accepted_at=None)
    assert APIClient().get(shown).json()["forked_from"] is None
    again = client.post(
        f"{PROTOCOLS}{copied}/publish/", {"reason": "again"}, format="json"
    )
    assert again.json()["forked_from"] is None


def test_the_check_for_one_viewer_and_one_owner(
    owner: User, other: User, settings: Any
) -> None:
    settings.BIOHACKIT_TRIAL = False
    accept(owner)
    assert can_read(other, owner) and can_read(AnonymousUser(), owner)
    assert not can_read(owner, other)
    settings.BIOHACKIT_TRIAL = True
    assert can_read(owner, owner)
    assert not can_read(other, owner) and not can_read(AnonymousUser(), owner)


# --- the stored acceptance ------------------------------------------------------------


def test_a_new_account_has_not_accepted_and_cannot_say_so_at_sign_up() -> None:
    body = {
        "email": "new@example.com",
        "password": PW,
        "public_accepted_at": "2026-01-02T00:00:00Z",
    }
    assert APIClient().post("/api/auth/register/", body).status_code == 201
    assert User.objects.get(email="new@example.com").public_accepted_at is None


@pytest.mark.django_db(transaction=True)
def test_the_migration_leaves_existing_accounts_without_an_acceptance() -> None:
    before = [("accounts", "0004_user_username_unique")]
    executor = MigrationExecutor(connection)
    executor.migrate(before)
    old_user = executor.loader.project_state(before).apps.get_model("accounts", "User")
    old_user.objects.create(email="old@example.com", password="x", is_public=True)
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())
    assert User.objects.get(email="old@example.com").public_accepted_at is None
