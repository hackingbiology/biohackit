# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""M09 a3: three ranges per point with the owner's age and sex at that date.

Every range, bound and source here is a synthetic TEST FIXTURE, not reference data.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import pytest
from rest_framework.test import APIClient

from accounts.models import Profile, User
from core.models import (
    Biomarker,
    BiomarkerRole,
    LabReport,
    LabReportOrigin,
    LabResult,
)
from terminology.models import OptimalRange, ReferenceRange, Source, Unit
from tests.contracts import assert_matches_contract, check, load_contract
from tests.reviewed import in_use

CONTRACT = load_contract(check.DEFAULT_ROOT / "m09" / "api.json")
CODE = "0000-A"
PATH = f"/api/dashboard/biomarkers/{CODE}/"

pytestmark = pytest.mark.django_db


@pytest.fixture
def source() -> Source:
    return Source.objects.create(
        name="Synthetic range source",
        version="v1",
        licence="test only",
        url="https://example.org/synthetic-range",
        retrieved_at=date(2026, 1, 1),
    )


@pytest.fixture
def other_source() -> Source:
    return Source.objects.create(
        name="Synthetic other source",
        version="v2",
        licence="test only",
        url="https://example.org/synthetic-other",
        retrieved_at=date(2026, 1, 1),
    )


@pytest.fixture
def unit(source: Source) -> Unit:
    return Unit.objects.create(ucum_code="unit", display="unit", source=source)


@pytest.fixture
def marker(source: Source, unit: Unit) -> Biomarker:
    return Biomarker.objects.create(
        loinc_code=CODE,
        name="Marker A",
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )


def make_owner(born: date | None, sex: str = "F") -> User:
    owner = User.objects.create_user(email="owner@example.com", password=None)
    Profile.objects.create(
        user=owner,
        display_name="owner-person",
        date_of_birth=born,
        sex=sex,
    )
    return owner


def add_result(
    owner: User,
    marker: Biomarker,
    *,
    day: date,
    value: str = "5",
) -> LabResult:
    report = LabReport.objects.create(owner=owner, origin=LabReportOrigin.MANUAL)
    return LabResult.objects.create(
        report=report,
        biomarker=marker,
        reported_value=value,
        reported_unit="unit",
        collected_at=datetime(day.year, day.month, day.day, 8, tzinfo=UTC),
    )


def answer(owner: User) -> Any:
    client = APIClient()
    client.force_authenticate(owner)
    response = client.get(PATH)
    assert response.status_code == 200, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, "GET", PATH, 200, body)
    return body


def age_banded_reference(
    marker: Biomarker,
    unit: Unit,
    source: Source,
    *,
    sex: str,
    low: str = "1",
    high: str = "10",
) -> ReferenceRange:
    return in_use(
        ReferenceRange,
        biomarker=marker,
        unit=unit,
        low=low,
        high=high,
        source=source,
        sex=sex,
        age_min_years=40,
        age_max_years=60,
    )


# scenario: dashboards-and-doctor-view::stratified-range-applies-when-the-profile-is-complete
def test_stratified_range_applies_when_the_profile_is_complete(
    marker: Biomarker,
    unit: Unit,
    source: Source,
    other_source: Source,
):
    owner = make_owner(born=date(1976, 1, 1), sex="F")
    age_banded_reference(marker, unit, source, sex="F", low="1", high="10")
    age_banded_reference(marker, unit, other_source, sex="M", low="100", high="200")
    add_result(owner, marker, day=date(2026, 2, 1), value="5")

    body = answer(owner)
    range_answer = body["points"][0]["ranges"]["laboratory"]
    assert range_answer == {
        "status": "inside",
        "low": "1",
        "high": "10",
        "unit": "unit",
        "source": {
            "name": "Synthetic range source",
            "version": "v1",
            "url": "https://example.org/synthetic-range",
            "retrieved_at": "2026-01-01",
        },
    }


# scenario: dashboards-and-doctor-view::missing-birth-date-is-named
def test_missing_birth_date_is_named(
    marker: Biomarker,
    unit: Unit,
    source: Source,
):
    owner = make_owner(born=None, sex="F")
    age_banded_reference(marker, unit, source, sex="F")
    in_use(
        OptimalRange,
        biomarker=marker,
        unit=unit,
        low="2",
        high="4",
        source=source,
        sex="F",
        age_min_years=40,
        age_max_years=60,
        population="Synthetic population",
        endpoint="Synthetic endpoint",
        evidence_grade="Synthetic grade",
        last_reviewed=date(2026, 1, 1),
    )
    add_result(owner, marker, day=date(2026, 2, 1), value="5")

    body = answer(owner)
    ranges = body["points"][0]["ranges"]
    assert ranges["laboratory"] == {
        "status": "none",
        "reason": "no_birth_date",
    }
    assert ranges["optimal"] == {
        "status": "none",
        "reason": "no_birth_date",
    }
    assert ranges["safety"] == {"status": "none", "reason": "no_range"}
