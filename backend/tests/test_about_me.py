# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""About me (MVP1 1.2 part 1, design-about-me.md): the route, and what the plan, the ranges
and the demo personas do with it. Every person, rule, range and value is invented."""

import importlib.util
import json
from copy import deepcopy
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient

from accounts.about import FITTING_HEIGHT
from accounts.models import Profile, Sex, User
from terminology.models import ReferenceRange
from tests.reviewed import in_use
from tests.test_committed_demo_dataset import DATASET
from tests.test_planning_inputs import (
    NOON,
    marker,
    person,
    protocol,
    result,
    rule,
    source,
    substance,
    take,
)

URL = "/api/me/about"
PLAN = "/api/planner/plan/"
EMPTY = {"date_of_birth": None, "sex": "", "height_cm": None}
GIVEN = {"date_of_birth": "1990-01-31", "sex": "F", "height_cm": "170.5"}

pytestmark = pytest.mark.django_db


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def change(user: User, body: Any) -> Response:
    # Written here as JSON text, so that half a character can be sent too.
    return signed_in(user).patch(
        URL, data=json.dumps(body), content_type="application/json"
    )


def about(user: User) -> dict[str, Any]:
    response = signed_in(user).get(URL)
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


# --- giving, changing and clearing ------------------------------------------------------ #


# scenario: accounts-and-profiles::a-person-gives-birth-date-sex-and-height
def test_only_the_sent_fields_change():
    user = person(ethnicity="Invented ethnicity")
    assert about(user) == EMPTY

    first = change(user, {"date_of_birth": "1990-01-31", "sex": "F"})
    assert (first.status_code, first.json()) == (200, {**GIVEN, "height_cm": None})
    second = change(user, {"height_cm": "170.5"})
    assert (second.status_code, second.json()) == (200, GIVEN)

    assert about(user) == GIVEN
    stored = Profile.objects.get(user=user)
    assert (stored.date_of_birth, stored.height_cm) == (
        date(1990, 1, 31),
        Decimal("170.5"),
    )
    assert (stored.display_name, stored.ethnicity) == ("one", "Invented ethnicity")


@pytest.mark.parametrize("height", ["0.1", "9999.9", "0170"])
def test_a_height_that_fits_the_column_has_no_other_limit(height: str):
    answer = change(person(), {"height_cm": height})
    assert answer.status_code == 200
    assert Decimal(answer.json()["height_cm"]) == Decimal(height)


def test_the_first_and_the_last_possible_day_of_birth_are_accepted(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(timezone, "now", lambda: NOON)
    user = person()
    for day in ("0001-01-01", NOON.date().isoformat()):
        assert change(user, {"date_of_birth": day}).json()["date_of_birth"] == day


# scenario: accounts-and-profiles::a-field-left-empty-stays-unknown
@pytest.mark.parametrize(
    ("field", "empty"),
    [("date_of_birth", None), ("sex", None), ("sex", ""), ("height_cm", None)],
)
def test_a_cleared_field_is_unknown_and_the_others_stay(field: str, empty: str | None):
    user = person(**GIVEN)
    cleared = change(user, {field: empty})
    assert (cleared.status_code, cleared.json()) == (
        200,
        {**GIVEN, field: EMPTY[field]},
    )
    assert about(user) == cleared.json()


# scenario: accounts-and-profiles::a-field-left-empty-stays-unknown
def test_prefer_not_to_say_is_an_answer_and_an_empty_change_is_none():
    user = person()
    assert change(user, {"sex": "N"}).json() == {**EMPTY, "sex": "N"}
    assert change(user, {}).json() == {**EMPTY, "sex": "N"}


def test_an_account_without_a_profile_reads_nothing_and_gets_one_when_it_writes():
    user = User.objects.create_superuser("root@example.com", "invented-pass-9")
    assert about(user) == EMPTY
    assert change(user, {}).json() == EMPTY
    assert change(user, {"sex": "Z"}).status_code == 400
    assert not Profile.objects.filter(user=user).exists()
    assert change(user, GIVEN).json() == GIVEN
    assert Profile.objects.get(user=user).sex == "F"


# --- what is refused -------------------------------------------------------------------- #

NOT_TEXT: list[Any] = [1, True, ["F"], {"a": 1}, "a\x00b", "\ud800"]


# scenario: accounts-and-profiles::a-value-that-cannot-be-stored-is-refused-beside-its-field
@pytest.mark.parametrize(
    ("body", "code", "field"),
    [
        *(([body, "not_an_object", ""]) for body in ([GIVEN], "text", 1, None)),
        ({"ethnicity": "x"}, "unknown_field", "ethnicity"),
        ({"\ud800\x00é": "x"}, "unknown_field", "\\ud800\x00\\xe9"),
        ({"k" * 99: "x"}, "unknown_field", "k" * 60),
        *(({f: v}, "not_text", f) for f in GIVEN for v in NOT_TEXT),
        *(
            ({"date_of_birth": v}, "date_invalid", "date_of_birth")
            for v in ("", "1990", "19900131", "1990-W05-3", "1990-02-30", "0000-01-01")
        ),
        *(
            ({"date_of_birth": v}, "date_invalid", "date_of_birth")
            for v in (" 1990-01-31", "1990-01-31\n", "1990-01-31T00:00", "١٩٩٠-٠١-٣١")
        ),
        ({"date_of_birth": "2026-03-03"}, "date_in_future", "date_of_birth"),
        *(({"sex": v}, "sex_unknown", "sex") for v in ("f", "Female", " F", "MF")),
        *(
            ({"height_cm": v}, "height_invalid", "height_cm")
            for v in ("", "0", "0.0", "-170", "+170", "170,5", "1e2", "NaN", "170 ")
        ),
        *(
            ({"height_cm": v}, "height_does_not_fit", "height_cm")
            for v in ("170.55", "170.50", "10000", "0.01")
        ),
    ],
)
def test_a_refused_request_names_its_field_and_changes_nothing(
    monkeypatch: pytest.MonkeyPatch, body: Any, code: str, field: str
):
    monkeypatch.setattr(timezone, "now", lambda: NOON)
    user = person(**GIVEN)
    # A good value beside the bad one is not stored either.
    sent = {"sex": "M", "height_cm": "150", **body} if isinstance(body, dict) else body
    refused = change(user, sent)
    assert refused.status_code == 400
    assert refused.json() == {"code": code, "field": field}
    assert about(user) == GIVEN


def test_the_height_that_is_accepted_is_the_one_the_column_holds():
    column = Profile._meta.get_field("height_cm")
    whole = column.max_digits - column.decimal_places
    assert FITTING_HEIGHT.fullmatch("9" * whole + "." + "9" * column.decimal_places)
    assert not FITTING_HEIGHT.fullmatch("9" * (whole + 1))
    assert not FITTING_HEIGHT.fullmatch("9." + "9" * (column.decimal_places + 1))


# --- whose data ------------------------------------------------------------------------- #


# scenario: accounts-and-profiles::only-the-owner-reads-and-changes-about-me
def test_nobody_reads_or_changes_the_data_of_another_person():
    owner, other = person(**GIVEN), person("two")
    visitor = APIClient()
    assert visitor.get(URL).status_code == 401
    assert visitor.patch(URL, {"sex": "M"}, format="json").status_code == 401

    assert about(other) == EMPTY
    change(other, {"date_of_birth": "1970-07-07", "sex": "M", "height_cm": "180"})
    for key in ("user", "id", "display_name"):
        assert change(other, {key: owner.pk, "sex": "M"}).status_code == 400
    assert about(owner) == GIVEN


# --- the plan and the ranges ------------------------------------------------------------ #


def _missing(user: User) -> set[str]:
    gaps = signed_in(user).get(PLAN).json()["gaps"]
    return {g["profile_field"] for g in gaps if g["code"] == "missing_profile_field"}


# scenario: accounts-and-profiles::the-plan-and-the-ranges-use-the-saved-profile
def test_the_plan_and_the_range_follow_what_is_saved_and_cleared(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(timezone, "now", lambda: NOON)
    user, drug, mark = person(), substance(), marker()
    protocol(user, take(drug))
    group = {"age_min_years": 30, "age_max_years": 40, "sex": "F"}
    rule(drug, mark, interval_days=100, **group)
    bounds = {"low": Decimal("900"), "high": Decimal("1000")}
    in_use(
        ReferenceRange,
        biomarker=mark,
        unit=mark.unit,
        source=source(),
        **bounds,
        **group,
    )
    sample = result(user, mark, -10)

    def tests() -> list[str]:
        items = signed_in(user).get(PLAN).json()["items"]
        return [item["analyte"]["loinc_code"] for item in items]

    def range_status() -> dict[str, Any]:
        path = f"/api/labs/results/{sample.pk}/ranges/"
        found: dict[str, Any] = signed_in(user).get(path).json()["reference_range"]
        return found

    nothing = {"status": "no_range", "reason": "no_range_for_person"}
    assert (_missing(user), tests()) == ({"date_of_birth", "sex"}, [])
    assert range_status() == nothing

    change(user, {"date_of_birth": "1990-01-31", "sex": "F"})
    assert (_missing(user), tests()) == (set(), ["0000-A"])
    assert range_status()["status"] == "inside"

    change(user, {"sex": "N"})
    assert (_missing(user), tests()) == ({"sex"}, [])

    change(user, {"date_of_birth": None, "sex": None})
    assert (_missing(user), tests()) == ({"date_of_birth", "sex"}, [])
    assert range_status() == nothing


# --- the demo personas ------------------------------------------------------------------ #

ABOUT = {
    p["id"]: p["about"]
    for p in json.loads(DATASET.read_text(encoding="utf-8"))["personas"]
}


def _load() -> None:
    call_command("load_demo", personas=str(DATASET), stdout=StringIO())


def _stored() -> dict[str, dict[str, Any]]:
    return {user.username: about(user) for user in User.objects.filter(is_demo=True)}


# scenario: accounts-and-profiles::a-person-gives-birth-date-sex-and-height
def test_each_demo_persona_has_invented_data_that_a_new_load_restores(settings: Any):
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    settings.BIOHACKIT_DEMO_MODE = True
    assert {a["provenance"]["kind"] for a in ABOUT.values()} == {"synthetic"}
    expected = {
        name: {field: given[field] for field in EMPTY} for name, given in ABOUT.items()
    }
    _load()
    assert _stored() == expected
    _load()
    assert _stored() == expected

    for user in User.objects.filter(is_demo=True):
        assert change(user, {**EMPTY, "sex": "X"}).status_code == 200
    assert all(row == {**EMPTY, "sex": "X"} for row in _stored().values())
    _load()
    assert _stored() == expected


def _check() -> Any:
    path = Path(django_settings.BASE_DIR).parent / "tools" / "demo" / "check_dataset.py"
    spec = importlib.util.spec_from_file_location("check_dataset", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_dataset_check_knows_the_same_values_as_the_site():
    module = _check()
    assert list(module.SEXES) == Sex.values
    assert module.HEIGHT.pattern == FITTING_HEIGHT.pattern


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ({"weight_kg": "1"}, "persona about has an unknown key: weight_kg"),
        ({"date_of_birth": "1990-02-30"}, "persona about has a bad date_of_birth"),
        ({"date_of_birth": "19900131"}, "persona about has a bad date_of_birth"),
        ({"date_of_birth": "2026-12-31"}, "not before the first lab date"),
        ({"sex": "Z"}, "persona about has an unknown sex: Z"),
        ({"height_cm": 170}, "height_cm is not a positive decimal as text"),
        ({"height_cm": "0.0"}, "height_cm is not a positive decimal as text"),
        ({"height_cm": "170.55"}, "height_cm is not a positive decimal as text"),
        ({"provenance": None}, "a persona value has no provenance block"),
        (None, "persona about is not an object"),
    ],
)
def test_the_dataset_check_refuses_a_bad_about(
    bad: dict[str, Any] | None, message: str
):
    top = json.loads(DATASET.read_text(encoding="utf-8"))
    check = _check()
    assert check.persona_errors(json.dumps(top)) == []
    broken = deepcopy(top)
    broken["personas"][0]["about"] = (
        None if bad is None else {**broken["personas"][0]["about"], **bad}
    )
    errors = check.persona_errors(json.dumps(broken))
    assert len(errors) == 1
    assert message in errors[0]


def test_only_a_synthetic_file_may_hold_about():
    top = json.loads(DATASET.read_text(encoding="utf-8"))
    del top["synthetic"]
    errors = _check().persona_errors(json.dumps(top))
    assert "a persona has an unknown key: about" in errors
