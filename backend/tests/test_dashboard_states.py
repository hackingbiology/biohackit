# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""M09 a1: closed reason codes, the subject at a date, and owner isolation."""

from __future__ import annotations

import json
from datetime import date

import pytest
from rest_framework.test import APIClient

from accounts.models import Profile, User
from core.phenoage import (
    REASON_CRP_NOT_POSITIVE,
    REASON_MISSING,
    REASON_MORTALITY_OUT_OF_RANGE,
    REASON_NOT_FINITE,
)
from core.phenoage_binding import (
    REASON_AMBIGUOUS,
    REASON_NOT_MAPPED,
    REASON_UNIT_NOT_CONVERTIBLE,
)
from dashboards.states import REASON_CODES, SIGNAL_CODES
from dashboards.subject import completed_years, subject_at
from dashboards.views import dashboard_for
from protocols.models import Protocol

pytestmark = pytest.mark.django_db

DASHBOARD = "/api/dashboard/"


def make_user(
    email: str = "owner@example.com",
    name: str = "owner-person",
    born: date | None = None,
    sex: str = "",
) -> User:
    user = User.objects.create_user(email=email, password=None)
    Profile.objects.create(
        user=user,
        display_name=name,
        date_of_birth=born,
        sex=sex,
        ethnicity="synthetic",
    )
    return user


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_reason_and_signal_codes_are_the_closed_lists_of_the_design():
    expected = {
        "no_results",
        "no_dated_result",
        "no_value_in_analyte_unit",
        "all_results_excluded",
        "no_range",
        "no_reference_range",
        "no_range_for_person",
        "range_contested",
        "no_safety_threshold",
        "threshold_contested",
        "ambiguous_several_thresholds",
        "no_birth_date",
        "no_sex",
        "no_groups_defined",
        "no_clock_reading",
        "inputs_undated",
        "no_uncertainty_source",
        REASON_NOT_MAPPED,
        REASON_MISSING,
        REASON_NOT_FINITE,
        REASON_AMBIGUOUS,
        REASON_UNIT_NOT_CONVERTIBLE,
        REASON_CRP_NOT_POSITIVE,
        REASON_MORTALITY_OUT_OF_RANGE,
        "no_rule",
        "insufficient_points",
        "insufficient_span",
        "module_not_available",
    }
    assert REASON_CODES == expected
    assert SIGNAL_CODES == {"critical_value", "sustained_trend", "sudden_jump"}


def test_every_reason_in_the_empty_dashboard_is_in_the_closed_list():
    user = make_user()
    body = dashboard_for(user, today=date(2026, 12, 30))
    reasons = [
        body["groups_reason"],
        body["headline"]["reason"],
        *(part["reason"] for part in body["later"]),
    ]
    assert all(reason in REASON_CODES for reason in reasons if reason is not None)
    assert body["as_of"] == "2026-12-30"
    assert body["person"] == "owner-person"


# scenario: dashboards-and-doctor-view::a-module-that-is-not-present-is-reported-as-not-available
def test_a_module_that_is_not_present_is_reported_as_not_available():
    user = make_user()
    response = signed_in(user).get(DASHBOARD)
    assert response.status_code == 200
    body = response.json()
    assert body["later"] == [
        {"code": "cohort", "status": "unavailable", "reason": "module_not_available"},
        {
            "code": "percentile",
            "status": "unavailable",
            "reason": "module_not_available",
        },
        {"code": "evidence", "status": "unavailable", "reason": "module_not_available"},
    ]
    assert body["attention"] == {
        "items": [],
        "plan_status": "unavailable",
        "plan_gaps": None,
    }
    assert body["clocks"] == []


@pytest.mark.parametrize(
    ("born", "on", "years"),
    [
        (date(2000, 2, 29), date(2024, 2, 28), 23),
        (date(2000, 2, 29), date(2024, 2, 29), 24),
        (date(2000, 2, 29), date(2025, 2, 27), 24),
        (date(2000, 2, 29), date(2025, 2, 28), 25),
        (date(2000, 2, 29), date(2025, 3, 1), 25),
        (date(1990, 12, 31), date(2026, 12, 30), 35),
        (date(1990, 12, 31), date(2026, 12, 31), 36),
        (date(2000, 1, 1), date(1999, 12, 31), None),
    ],
)
def test_age_is_counted_in_completed_years(born: date, on: date, years: int | None):
    assert completed_years(born, on) == years


def test_subject_at_date_reads_the_stored_profile_without_guessing():
    user = make_user(born=date(2000, 2, 29), sex="F")
    subject = subject_at(user, date(2025, 2, 28))
    assert subject.age_years == 25
    assert subject.sex == "F"
    assert subject.ancestry == "synthetic"

    unknown = User.objects.create_user(email="unknown@example.com", password=None)
    nobody = subject_at(unknown, date(2025, 2, 28))
    assert nobody.age_years is None
    assert nobody.sex is None
    assert nobody.ancestry is None


def test_a_person_without_a_profile_is_never_shown_by_email():
    user = User.objects.create_user(
        email="unprofiled@example.com", username="unprofiled", password=None
    )
    body = dashboard_for(user, today=date(2026, 12, 30))
    assert body["person"] == "unprofiled"
    assert "unprofiled@example.com" not in json.dumps(body)


def test_another_user_never_sees_someone_elses_data():
    owner = make_user(email="owner@example.com", name="owner-person")
    other = make_user(email="other@example.com", name="other-person")
    Protocol.objects.create(
        owner=other,
        title="Other person's protocol",
        tracked_since=date(2026, 1, 1),
    )
    body = signed_in(owner).get(DASHBOARD).json()
    raw = json.dumps(body)
    assert body["person"] == "owner-person"
    assert body["protocols"] == []
    assert body["groups"] == []
    assert "other-person" not in raw
    assert "Other person's protocol" not in raw
    assert "owner@example.com" not in raw
    assert "other@example.com" not in raw
