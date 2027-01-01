# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Why a result has no range or no critical limit (MVP1 0.0b part 1, design 8).

Every row, value and person is invented ("Marker B", `0000-A`)."""

from datetime import UTC, date, datetime
from decimal import Decimal
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from rest_framework.test import APIClient

from accounts.models import Profile, User
from core.models import (
    Biomarker,
    BiomarkerRole,
    GetbasedFlag,
    LabReport,
    LabReportOrigin,
    LabResult,
    LabResultGetbasedProvenance,
)
from terminology.models import (
    OptimalRange,
    ReferenceRange,
    SafetyThreshold,
    Source,
    Unit,
)
from tests.reviewed import CONTESTED, REVIEW, in_use

RANGES = "/api/terminology/biomarkers/0000-A/ranges/"
LOW, HIGH = Decimal("31.25"), Decimal("47.75")
PERSONAS = Path(django_settings.BASE_DIR).parent / "data" / "demo" / "personas.json"
SAMPLED = datetime(2026, 6, 15, 12, tzinfo=UTC)


@pytest.fixture
def marker(db: None) -> Biomarker:
    source = Source.objects.create(
        name="INVENTED SOURCE",
        licence="test only",
        url="https://example.org/invented",
        retrieved_at=date(2026, 1, 1),
    )
    return Biomarker.objects.create(
        name="Marker B",
        loinc_code="0000-A",
        role=BiomarkerRole.SAFETY,
        unit=Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source),
        source=source,
    )


@pytest.fixture
def owner(db: None) -> User:
    user: User = User.objects.create_user(email="o@example.com", password=None)
    return user


def signed_in(user: User) -> APIClient:
    api = APIClient()
    api.force_authenticate(user)
    return api


def row(marker: Biomarker, **fields: Any) -> dict[str, Any]:
    base = {"biomarker": marker, "unit": marker.unit, "source": marker.source}
    return {**base, "low": LOW, "high": HIGH, **fields}


def contested(model: Any, marker: Biomarker, **fields: Any) -> None:
    model.objects.create(**row(marker, **fields), **CONTESTED)


def profile(user: User, born: date | None = None, sex: str = "") -> None:
    Profile.objects.create(
        user=user, display_name="invented-person", date_of_birth=born, sex=sex
    )


def answer(
    user: User, marker: Biomarker, value: str = "40", **fields: Any
) -> dict[str, Any]:
    """The whole M02 answer for a new result of this person."""
    unit = fields.pop("reported_unit", "xa/L")
    result = LabResult.objects.create(
        report=LabReport.objects.create(owner=user, origin=LabReportOrigin.MANUAL),
        biomarker=marker,
        reported_value=value,
        reported_unit=unit,
        **{"collected_at": SAMPLED, **fields},
    )
    response = signed_in(user).get(f"/api/labs/results/{result.pk}/ranges/")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def absent(reason: str) -> dict[str, str]:
    return {"status": "no_range", "reason": reason}


# --- nothing stored ------------------------------------------------------------------


# scenario: terminology-reference-data::a-value-without-a-range-is-still-shown
# scenario: terminology-reference-data::critical-values-that-are-not-checked-are-named
def test_a_result_without_any_row_keeps_its_value_and_says_what_is_missing(
    owner: User, marker: Biomarker
) -> None:
    body = answer(owner, marker)
    assert (body["reported_value"], body["reported_unit"]) == ("40.000000", "xa/L")
    assert body["reference_range"] == absent("no_reference_range")
    assert body["safety_threshold"] == absent("no_safety_threshold")
    assert body["optimal_range"] == {"status": "no_range"}


# scenario: terminology-reference-data::a-value-without-a-range-is-still-shown
# scenario: terminology-reference-data::critical-values-that-are-not-checked-are-named
def test_every_result_of_the_demo_personas_says_what_is_missing(
    db: None, settings: Any
) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    call_command("load_demo", personas=str(PERSONAS), stdout=StringIO())
    people = User.objects.filter(is_demo=True)
    assert people.count() == 3
    for person in people:
        result = LabResult.objects.filter(report__owner=person).first()
        assert result is not None
        path = f"/api/labs/results/{result.pk}/ranges/"
        body = signed_in(person).get(path).json()
        assert body["reference_range"] == absent("no_reference_range")
        assert body["safety_threshold"] == absent("no_safety_threshold")


# --- contested rows ------------------------------------------------------------------


# scenario: terminology-reference-data::a-contested-range-is-not-used
# scenario: terminology-reference-data::critical-values-that-are-not-checked-are-named
def test_a_contested_row_is_named_and_its_numbers_are_in_no_answer(
    owner: User, marker: Biomarker
) -> None:
    for model in (ReferenceRange, SafetyThreshold):
        contested(model, marker)
    body = answer(owner, marker, "99")
    assert body["reference_range"] == absent("range_contested")
    assert body["safety_threshold"] == absent("threshold_contested")

    api = signed_in(owner)
    listed = api.get(RANGES, {"value": "99"})
    assert (listed.json()["reference"], listed.json()["safety"]) == ([], [])
    item = {"loinc_code": "0000-A", "reported_value": "99", "reported_unit": "xa/L"}
    posted = api.post("/api/labs/reports/", {"results": [item]}, format="json")
    plausibility = posted.json()["results"][0]["plausibility"]
    assert plausibility == {"status": "not_checked", "range_source": None}
    for text in (str(body), listed.content.decode(), posted.content.decode()):
        for secret in ("31.25", "47.75", REVIEW["quote"], CONTESTED["review_text"]):
            assert secret not in text


def test_a_row_in_use_wins_over_a_contested_one(owner: User, marker: Biomarker) -> None:
    for model in (ReferenceRange, SafetyThreshold):
        in_use(model, **row(marker, low=Decimal("1"), high=Decimal("50")))
        contested(model, marker)
    body = answer(owner, marker)
    for key in ("reference_range", "safety_threshold"):
        assert (body[key]["status"], body[key]["low"]) == ("inside", "1.000000")


@pytest.mark.parametrize(
    "other",
    [{"sex": "M"}, {"age_max_years": 18}, {"lab": "Lab Z"}, {"method": "Method Z"}],
)
def test_a_contested_range_that_would_not_apply_is_not_named(
    owner: User, marker: Biomarker, other: dict[str, Any]
) -> None:
    profile(owner, born=date(1990, 1, 1), sex="F")
    contested(ReferenceRange, marker, **other)
    body = answer(owner, marker, laboratory="Lab A", method="Method A")
    assert body["reference_range"] == absent("no_reference_range")


def test_a_contested_range_that_would_apply_is_named_beside_one_for_others(
    owner: User, marker: Biomarker
) -> None:
    profile(owner, born=date(1990, 1, 1), sex="F")
    in_use(ReferenceRange, **row(marker, sex="M"))
    assert answer(owner, marker)["reference_range"] == absent("no_range_for_person")
    contested(ReferenceRange, marker, sex="F", age_min_years=18, lab=" lab a ")
    body = answer(owner, marker, laboratory="Lab A")
    assert body["reference_range"] == absent("range_contested")


# --- the person ----------------------------------------------------------------------


# scenario: terminology-reference-data::a-range-for-other-people-is-not-borrowed
@pytest.mark.parametrize(
    "other",
    [{"sex": "M"}, {"age_max_years": 36}, {"age_min_years": 37}, {"ancestry": "Z"}],
)
def test_a_range_for_other_people_is_not_used(
    owner: User, marker: Biomarker, other: dict[str, Any]
) -> None:
    profile(owner, born=date(1990, 1, 1), sex="F")
    in_use(ReferenceRange, **row(marker, **other))
    assert answer(owner, marker)["reference_range"] == absent("no_range_for_person")


# scenario: terminology-reference-data::a-range-for-other-people-is-not-borrowed
@pytest.mark.parametrize("stratum", [{"sex": "F"}, {"age_min_years": 18}])
def test_an_unknown_age_or_sex_gets_no_range_with_that_condition(
    owner: User, marker: Biomarker, stratum: dict[str, Any]
) -> None:
    in_use(ReferenceRange, **row(marker, **stratum))
    without_profile = answer(owner, marker)
    profile(owner)
    with_empty_profile = answer(owner, marker)
    for body in (without_profile, with_empty_profile):
        assert body["reference_range"] == absent("no_range_for_person")


@pytest.mark.parametrize("stratum", [{"sex": "F"}, {"age_min_years": 36}])
def test_a_range_that_fits_the_stored_age_and_sex_is_used(
    owner: User, marker: Biomarker, stratum: dict[str, Any]
) -> None:
    profile(owner, born=date(1990, 1, 1), sex="F")
    in_use(ReferenceRange, **row(marker, **stratum))
    body = answer(owner, marker)
    assert body["reference_range"]["status"] == "inside"
    assert body["reference_range"]["low"] == "31.250000"


def test_an_optimal_range_uses_the_same_person(owner: User, marker: Biomarker) -> None:
    profile(owner, sex="F")
    provenance = {
        "population": "invented",
        "endpoint": "invented",
        "evidence_grade": "invented",
        "last_reviewed": date(2026, 1, 1),
    }
    in_use(OptimalRange, **row(marker, sex="F"), **provenance)
    assert answer(owner, marker)["optimal_range"]["status"] == "inside"


@pytest.mark.parametrize(
    ("dates", "status"),
    [
        # 36 years old from 15 June 2026.
        ({"collected_at": datetime(2026, 6, 14, 23, 59, tzinfo=UTC)}, "no_range"),
        ({"collected_at": datetime(2026, 6, 15, tzinfo=UTC)}, "inside"),
        ({"collected_at": None, "reported_at": SAMPLED}, "inside"),
        (
            {
                "collected_at": datetime(2026, 6, 14, tzinfo=UTC),
                "reported_at": SAMPLED,
            },
            "no_range",
        ),
    ],
)
def test_the_age_is_that_of_the_sample_else_of_the_report(
    owner: User, marker: Biomarker, dates: dict[str, Any], status: str
) -> None:
    profile(owner, born=date(1990, 6, 15), sex="F")
    in_use(ReferenceRange, **row(marker, age_min_years=36))
    assert answer(owner, marker, **dates)["reference_range"]["status"] == status


# Only the date is missing, so neither the ranges nor the profile are blamed (Q3880).
@pytest.mark.parametrize(
    "band",
    [
        {"age_min_years": 36},
        {"age_max_years": 50},
        {"age_min_years": 18, "age_max_years": 50, "sex": "F"},
    ],
)
def test_without_a_date_a_range_by_age_gives_no_reason(
    owner: User, marker: Biomarker, band: dict[str, Any]
) -> None:
    profile(owner, born=date(1990, 6, 15), sex="F")
    in_use(ReferenceRange, **row(marker, sex="M"))
    in_use(ReferenceRange, **row(marker, **band))
    body = answer(owner, marker, collected_at=None)
    assert body["reference_range"] == {"status": "no_range"}


@pytest.mark.parametrize(
    ("born", "stratum"),
    [
        (None, {"age_min_years": 36}),
        (date(1990, 6, 15), {"age_min_years": 36, "sex": "M"}),
        (date(1990, 6, 15), {"age_min_years": 36, "ancestry": "Z"}),
    ],
)
def test_without_a_date_another_missing_condition_is_still_named(
    owner: User, marker: Biomarker, born: date | None, stratum: dict[str, Any]
) -> None:
    profile(owner, born=born, sex="F")
    in_use(ReferenceRange, **row(marker, **stratum))
    body = answer(owner, marker, collected_at=None)
    assert body["reference_range"] == absent("no_range_for_person")


@pytest.mark.parametrize(
    ("entry", "dates", "fits"),
    [
        # 36 years old from 15 June 2026.
        (date(2026, 6, 15), {}, True),
        (date(2026, 6, 14), {}, False),
        (date(2026, 6, 14), {"reported_at": SAMPLED}, False),
        (date(2026, 6, 14), {"collected_at": SAMPLED}, True),
    ],
)
def test_the_age_of_a_getbased_result_is_that_of_its_entry_date(
    owner: User, marker: Biomarker, entry: date, dates: dict[str, Any], fits: bool
) -> None:
    profile(owner, born=date(1990, 6, 15), sex="F")
    in_use(ReferenceRange, **row(marker, age_min_years=36))
    result = LabResult.objects.create(
        report=LabReport.objects.create(owner=owner, origin=LabReportOrigin.MANUAL),
        biomarker=marker,
        reported_value="40",
        reported_unit="xa/L",
        **dates,
    )
    LabResultGetbasedProvenance.objects.create(
        result=result,
        has_marker_sources=False,
        manually_edited=False,
        imported_with_present=False,
        flag=GetbasedFlag.ORIGIN_UNKNOWN,
        entry_date=entry,
    )
    body = signed_in(owner).get(f"/api/labs/results/{result.pk}/ranges/").json()
    found = body["reference_range"]
    if fits:
        assert found["status"] == "inside"
    else:
        assert found == absent("no_range_for_person")


def test_without_a_date_the_sex_still_counts(owner: User, marker: Biomarker) -> None:
    profile(owner, born=date(1990, 6, 15), sex="F")
    in_use(ReferenceRange, **row(marker, sex="F"))
    body = answer(owner, marker, collected_at=None)
    assert body["reference_range"]["status"] == "inside"


# --- safety thresholds ---------------------------------------------------------------


# scenario: terminology-reference-data::a-threshold-with-a-low-and-a-high-bound
@pytest.mark.parametrize(
    ("value", "status", "listed"),
    [
        ("31.24", "below", "below"),
        ("31.25", "inside", "within"),
        ("47.75", "inside", "within"),
        ("47.76", "above", "above"),
    ],
)
def test_a_threshold_with_two_bounds_checks_both(
    owner: User, marker: Biomarker, value: str, status: str, listed: str
) -> None:
    in_use(SafetyThreshold, **row(marker))
    found = answer(owner, marker, value)["safety_threshold"]
    assert (found["status"], found["unchecked_side"]) == (status, None)
    safety = signed_in(owner).get(RANGES, {"value": value}).json()["safety"][0]
    assert (safety["status"], safety["unchecked_side"]) == (listed, None)


# scenario: terminology-reference-data::a-value-beyond-the-missing-side-is-not-called-inside
@pytest.mark.parametrize(
    ("bounds", "value", "status", "side"),
    [
        ({"high": None}, "100000", "threshold_one_side_only", "high"),
        ({"high": None}, "31.25", "threshold_one_side_only", "high"),
        ({"high": None}, "1", "below", "high"),
        ({"low": None}, "0.001", "threshold_one_side_only", "low"),
        ({"low": None}, "47.75", "threshold_one_side_only", "low"),
        ({"low": None}, "100", "above", "low"),
    ],
)
def test_a_threshold_with_one_bound_never_says_inside(
    owner: User,
    marker: Biomarker,
    bounds: dict[str, None],
    value: str,
    status: str,
    side: str,
) -> None:
    in_use(SafetyThreshold, **row(marker, **bounds))
    found = answer(owner, marker, value)["safety_threshold"]
    assert (found["status"], found["unchecked_side"]) == (status, side)
    api = signed_in(owner)
    safety = api.get(RANGES, {"value": value}).json()["safety"][0]
    assert (safety["status"], safety["unchecked_side"]) == (status, side)
    plain = api.get(RANGES).json()["safety"][0]
    assert (plain["status"], plain["unchecked_side"]) == (None, side)


def test_a_value_that_cannot_be_compared_still_names_the_unchecked_side(
    owner: User, marker: Biomarker
) -> None:
    in_use(SafetyThreshold, **row(marker, high=None))
    found = answer(owner, marker, reported_unit="as written")["safety_threshold"]
    assert found["status"] == "not_comparable"
    assert found["reason"] == "no_value_in_analyte_unit"
    assert found["unchecked_side"] == "high"


def test_a_reference_range_with_one_bound_still_says_inside(
    owner: User, marker: Biomarker
) -> None:
    in_use(ReferenceRange, **row(marker, high=None))
    found = answer(owner, marker, "1000")["reference_range"]
    assert found["status"] == "inside"
    assert "unchecked_side" not in found
    listed = signed_in(owner).get(RANGES, {"value": "1000"}).json()["reference"][0]
    assert listed["status"] == "within"
    assert "unchecked_side" not in listed
