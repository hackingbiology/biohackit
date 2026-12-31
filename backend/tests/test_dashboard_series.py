# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""M09 a2: one analyte across all the owner's reports, and its route."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from accounts.models import Profile, User
from core.models import (
    Biomarker,
    BiomarkerRole,
    LabReport,
    LabReportOrigin,
    LabResult,
    LabResultValidation,
)
from dashboards.series import series_for
from terminology.models import Source, Unit
from tests.contracts import assert_matches_contract, check, load_contract

CONTRACT = load_contract(check.DEFAULT_ROOT / "m09" / "api.json")
URL = "/api/dashboard/biomarkers/{}/"
CODE = "0000-A"
PATH = URL.format(CODE)

pytestmark = pytest.mark.django_db


@pytest.fixture
def source() -> Source:
    return Source.objects.create(
        name="synthetic fixture",
        version="1",
        licence="test only",
        url="https://example.org/synthetic",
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


def make_user(
    email: str = "owner@example.com",
    name: str = "owner-person",
    born: date | None = date(1976, 1, 1),
) -> User:
    user = User.objects.create_user(email=email, password=None)
    Profile.objects.create(user=user, display_name=name, date_of_birth=born, sex="F")
    return user


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def make_report(owner: User, laboratory: str | None = None) -> LabReport:
    return LabReport.objects.create(
        owner=owner, origin=LabReportOrigin.MANUAL, laboratory=laboratory
    )


def at(day: date | None) -> datetime | None:
    return (
        None if day is None else datetime(day.year, day.month, day.day, 8, tzinfo=UTC)
    )


def add_result(
    owner: User,
    marker: Biomarker,
    *,
    day: date | None,
    value: str = "10",
    unit: str = "unit",
    laboratory: str | None = "Lab A",
    method: str | None = "Method A",
    state: str = LabResultValidation.USER_CONFIRMED,
    report: LabReport | None = None,
) -> LabResult:
    report = report or make_report(owner)
    return LabResult.objects.create(
        report=report,
        biomarker=marker,
        reported_value=value,
        reported_unit=unit,
        collected_at=at(day),
        laboratory=laboratory,
        method=method,
        validation_state=state,
    )


def marker_answer(response: Any, status: int, path: str = PATH) -> Any:
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, "GET", path, status, body)
    return body


# scenario: dashboards-and-doctor-view::series-across-reports
def test_series_lists_three_reports_in_date_order_and_never_another_person(
    marker: Biomarker,
):
    owner = make_user()
    other = make_user(email="other@example.com", name="other-person")
    first_report = make_report(owner, "Lab A")
    second_report = make_report(owner, "Lab A")
    third_report = make_report(owner, "Lab A")
    other_report = make_report(other, "Other Lab")
    late = add_result(
        owner,
        marker,
        day=date(2026, 6, 1),
        value="14",
        report=third_report,
        state=LabResultValidation.ENTERED,
    )
    early = add_result(
        owner,
        marker,
        day=date(2026, 1, 1),
        value="10",
        report=first_report,
        state=LabResultValidation.SOURCE_VERIFIED,
    )
    middle = add_result(
        owner,
        marker,
        day=date(2026, 3, 1),
        value="12",
        report=second_report,
        state=LabResultValidation.USER_CONFIRMED,
    )
    secret = add_result(
        other, marker, day=date(2026, 2, 1), value="99", report=other_report
    )

    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    points = body["points"]
    assert [point["result"]["id"] for point in points] == [
        early.pk,
        middle.pk,
        late.pk,
    ]
    assert [point["result"]["report"] for point in points] == [
        first_report.pk,
        second_report.pk,
        third_report.pk,
    ]
    assert [point["result"]["laboratory"] for point in points] == [
        "Lab A",
        "Lab A",
        "Lab A",
    ]
    assert [point["result"]["method"] for point in points] == [
        "Method A",
        "Method A",
        "Method A",
    ]
    assert [point["result"]["state"] for point in points] == [
        "source_verified",
        "user_confirmed",
        "entered",
    ]
    assert [point["result"]["value"] for point in points] == ["10", "12", "14"]
    assert [point["result"]["date"] for point in points] == [
        "2026-01-01",
        "2026-03-01",
        "2026-06-01",
    ]
    assert all(point["age"] == 50 for point in points)
    assert body["status"] == "ok"
    assert body["reason"] is None
    assert body["person"] == "owner-person"
    assert body["loinc_code"] == CODE
    assert body["name"] == "Marker A"
    assert body["unit"] == "unit"
    assert body["not_used"] == []
    assert secret.pk not in [
        point["result"]["id"] for point in points
    ] and secret.pk not in [result["id"] for result in body["not_used"]]
    assert "99" not in [point["result"]["value"] for point in points]


# scenario: dashboards-and-doctor-view::retracted-and-disputed-results-are-left-out-of-the-computations
def test_retracted_and_disputed_are_listed_but_not_used(marker: Biomarker):
    owner = make_user()
    old = add_result(owner, marker, day=date(2026, 1, 1), value="10")
    newest_used = add_result(owner, marker, day=date(2026, 2, 1), value="12")
    disputed = add_result(
        owner,
        marker,
        day=date(2026, 3, 1),
        value="13",
        state=LabResultValidation.DISPUTED,
    )
    retracted = add_result(
        owner,
        marker,
        day=date(2026, 4, 1),
        value="20",
        state=LabResultValidation.RETRACTED,
    )

    series = series_for(owner, marker, born=date(1976, 1, 1))
    assert series.latest is not None and series.latest["id"] == newest_used.pk
    assert series.latest["value"] == "12"
    assert series.previous is not None and series.previous["id"] == old.pk

    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    assert [point["result"]["id"] for point in body["points"]] == [
        old.pk,
        newest_used.pk,
    ]
    assert [result["id"] for result in body["not_used"]] == [
        retracted.pk,
        disputed.pk,
    ]
    assert body["not_used"][0]["state"] == "retracted"
    assert body["not_used"][0]["not_used"] == "retracted"
    assert body["not_used"][1]["state"] == "disputed"
    assert body["not_used"][1]["not_used"] == "disputed"


# scenario: dashboards-and-doctor-view::a-change-of-laboratory-is-flagged
def test_change_of_laboratory_or_method_is_flagged_between_consecutive_points(
    marker: Biomarker,
):
    owner = make_user()
    first = add_result(
        owner, marker, day=date(2026, 1, 1), laboratory="Lab A", method="Method A"
    )
    same = add_result(
        owner, marker, day=date(2026, 2, 1), laboratory="lab a", method="method a"
    )
    new_lab = add_result(
        owner, marker, day=date(2026, 3, 1), laboratory="Lab B", method="Method A"
    )
    new_method = add_result(
        owner, marker, day=date(2026, 4, 1), laboratory="Lab B", method="Method B"
    )

    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    points = body["points"]
    assert [point["result"]["id"] for point in points] == [
        first.pk,
        same.pk,
        new_lab.pk,
        new_method.pk,
    ]
    assert points[0]["change"] is None
    assert points[1]["change"] == {"laboratory": False, "method": False}
    assert points[2]["change"] == {"laboratory": True, "method": False}
    assert points[3]["change"] == {"laboratory": False, "method": True}


# scenario: dashboards-and-doctor-view::a-result-in-another-unit-is-listed-not-plotted
def test_result_in_another_unit_is_listed_with_reason_and_not_fitted(
    marker: Biomarker,
):
    owner = make_user()
    used = add_result(owner, marker, day=date(2026, 1, 1), value="5", unit="unit")
    other_unit = add_result(
        owner, marker, day=date(2026, 2, 1), value="7", unit="other"
    )

    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    assert [point["result"]["id"] for point in body["points"]] == [used.pk]
    assert len(body["not_used"]) == 1
    listed = body["not_used"][0]
    assert listed["id"] == other_unit.pk
    assert listed["date"] == "2026-02-01"
    assert listed["value"] is None
    assert listed["reported_value"] == "7"
    assert listed["reported_unit"] == "other"
    assert listed["not_used"] == "no_value_in_analyte_unit"
    assert body["trend"]["status"] == "not_determinable"
    assert body["trend"]["points"] == 1
    assert body["trend"]["result"] is None


def test_marker_without_results_is_200_no_results(marker: Biomarker):
    owner = make_user()
    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    assert body["status"] == "not_determinable"
    assert body["reason"] == "no_results"
    assert body["points"] == []
    assert body["not_used"] == []
    assert body["spans"] == []
    assert body["signals"] == []
    assert body["reasons"] == []


def test_unknown_code_is_404(marker: Biomarker):
    owner = make_user()
    path = URL.format("0000-Z")
    response = signed_in(owner).get(path)
    assert response.status_code == 404
    assert_matches_contract(CONTRACT, "GET", path, 404, response.json())


def test_marker_route_needs_sign_in(marker: Biomarker):
    response = APIClient().get(URL.format(CODE))
    assert response.status_code == 401
    assert_matches_contract(CONTRACT, "GET", PATH, 401, response.json())


def test_dated_results_without_value_and_without_date_are_classified(
    marker: Biomarker,
):
    owner = make_user()
    no_value = add_result(owner, marker, day=date(2026, 1, 1), value="7", unit="other")
    no_date = add_result(owner, marker, day=None, value="8")
    body = marker_answer(signed_in(owner).get(URL.format(CODE)), 200)
    assert body["reason"] == "no_value_in_analyte_unit"
    assert {result["id"]: result["not_used"] for result in body["not_used"]} == {
        no_value.pk: "no_value_in_analyte_unit",
        no_date.pk: "no_dated_result",
    }


def test_marker_route_uses_a_fixed_number_of_queries(marker: Biomarker):
    owner = make_user()
    add_result(owner, marker, day=date(2026, 1, 1))
    client = signed_in(owner)
    with CaptureQueriesContext(connection) as few:
        response = client.get(URL.format(CODE))
    assert response.status_code == 200
    for month in range(2, 8):
        add_result(owner, marker, day=date(2026, month, 1))
    with CaptureQueriesContext(connection) as many:
        response = client.get(URL.format(CODE))
    assert response.status_code == 200
    assert len(many) == len(few)
