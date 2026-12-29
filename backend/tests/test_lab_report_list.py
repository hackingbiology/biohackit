# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""GET /api/labs/reports/: the owner's own lab reports (M02 TG-o part 5). Synthetic rows."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabReportOrigin, LabResult
from terminology.models import Source, Unit

URL = "/api/labs/reports/"


@pytest.fixture
def user(db):
    return User.objects.create_user(email="a@example.com", password="correct-horse-9")


@pytest.fixture
def other(db):
    return User.objects.create_user(email="b@example.com", password="correct-horse-9")


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def marker(db):
    source = Source.objects.create(
        name="synthetic fixture",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 12, 25),
    )
    unit = Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source)
    return Biomarker.objects.create(
        loinc_code="0000-0",
        name="Synthetic marker",
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )


def make_report(owner, marker, collected, results=1, laboratory="Lab"):
    report = LabReport.objects.create(
        owner=owner, origin=LabReportOrigin.MANUAL, laboratory=laboratory
    )
    for _ in range(results):
        LabResult.objects.create(
            report=report,
            biomarker=marker,
            reported_value=Decimal("1"),
            reported_unit="xa/L",
            collected_at=collected,
        )
    return report


def day(n):
    return datetime(2026, 1, n, 8, 0, tzinfo=UTC)


def test_owner_lists_own_reports_newest_first_and_never_others(
    client, user, other, marker
):
    # scenario: biomarkers-and-labs::owner-lists-own-lab-reports-newest-first
    old = make_report(user, marker, day(1), results=2, laboratory="Old lab")
    new = make_report(user, marker, day(9), results=1, laboratory="New lab")
    undated = make_report(user, marker, None, results=3)
    make_report(other, marker, day(20), results=1, laboratory="Secret lab")
    body = client.get(URL).json()
    assert [r["id"] for r in body["results"]] == [new.pk, old.pk, undated.pk]
    assert body["count"] == 3
    first = body["results"][0]
    assert set(first) == {"id", "collected_at", "laboratory", "origin", "result_count"}
    assert first["laboratory"] == "New lab"
    assert first["origin"] == "manual"
    assert body["results"][1]["result_count"] == 2
    assert body["results"][2]["collected_at"] is None
    assert "Secret lab" not in str(body)


def test_same_collected_date_orders_by_highest_id_first(client, user, marker):
    a = make_report(user, marker, day(5))
    b = make_report(user, marker, day(5))
    assert [r["id"] for r in client.get(URL).json()["results"]] == [b.pk, a.pk]


def test_list_costs_a_fixed_number_of_queries(client, user, marker):
    make_report(user, marker, day(1), results=2)
    with CaptureQueriesContext(connection) as few:
        client.get(URL)
    for n in range(2, 8):
        make_report(user, marker, day(n), results=3)
    with CaptureQueriesContext(connection) as many:
        client.get(URL)
    assert len(many) == len(few)


def test_anonymous_cannot_list_reports(db, user, marker):
    # scenario: biomarkers-and-labs::anonymous-cannot-list-lab-reports
    make_report(user, marker, day(1))
    response = APIClient().get(URL)
    assert response.status_code == 401
    assert "results" not in response.json()


def test_list_is_paged(client, user, marker):
    # scenario: biomarkers-and-labs::lab-report-list-is-paged
    for n in range(1, 26):
        make_report(user, marker, day(n))
    first = client.get(URL).json()
    assert first["count"] == 25
    assert len(first["results"]) == 20
    assert first["previous"] is None
    assert first["next"] is not None
    second = client.get(URL, {"page": 2}).json()
    assert len(second["results"]) == 5
    assert second["next"] is None
    ids = [r["id"] for r in first["results"] + second["results"]]
    assert len(set(ids)) == 25


def test_empty_list_is_an_empty_page(client):
    # scenario: biomarkers-and-labs::empty-lab-report-list-in-plain-words
    body = client.get(URL).json()
    assert body["count"] == 0
    assert body["results"] == []
