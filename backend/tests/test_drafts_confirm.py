# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Confirming the lab results of a draft and undoing it (MVP1 c1 part 2a).

Invented names, codes and values only. Every answer goes through `matches`, which checks
it against the contract.
"""

import logging
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from core.models import (
    AnalyteCategory,
    Biomarker,
    BiomarkerRole,
    LabReport,
    LabResult,
    LabResultGetbasedProvenance,
)
from drafts import confirm as confirm_module
from drafts.models import Confirmation, Draft, Receipt
from terminology.models import BiomarkerSynonym, Source, Unit
from tests.test_drafts import (
    PW,
    URL,
    client_for,
    correct,
    discard,
    expire,
    matches,
    person,
    read,
    record,
    send,
)

DAY = "2026-02-03"
REPORT, FIRST, SECOND, THIRD = range(4)

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> User:
    return person("owner@example.com")


@pytest.fixture
def api(owner: User) -> APIClient:
    return client_for(owner)


@pytest.fixture(autouse=True)
def markers() -> dict[str, Biomarker]:
    """Marker A, B and C, each found by its reviewed name."""
    source = Source.objects.create(
        name="synthetic fixture",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 1, 2),
    )
    unit = Unit.objects.create(ucum_code="u-test", display="u test", source=source)
    made = {}
    for letter in "ABC":
        made[letter] = Biomarker.objects.create(
            loinc_code=f"0000-{letter}",
            name=f"Marker {letter}",
            role=BiomarkerRole.BASELINE,
            unit=unit,
            source=source,
        )
        BiomarkerSynonym.objects.create(
            biomarker=made[letter],
            name=f"Marker {letter}",
            language="en",
            source=source,
            reviewed_at=timezone.now(),
        )
    return made


def result(letter: str, value: str, **fields: Any) -> dict[str, Any]:
    made = {"name": f"Marker {letter}", "value": value, "unit": "u-test"}
    return {**made, "origin": "read", **fields}


def lab(*results: dict[str, Any], **fields: Any) -> dict[str, Any]:
    made = {"sample_date": DAY, "laboratory": "Laboratory L", "results": list(results)}
    return {**made, **fields}


def block(*reports: dict[str, Any], **sections: Any) -> dict[str, Any]:
    return {"format": "biohackit-draft/1", "lab_reports": list(reports), **sections}


def three() -> dict[str, Any]:
    told = result("B", "-0.75", origin="told", range_as_printed="printed range")
    return block(lab(result("A", "4.50"), told, result("C", "12")))


def ids(draft: Any, *indexes: int) -> list[int]:
    return [draft["lines"][index]["id"] for index in indexes]


def confirm(
    api: APIClient, draft: Any, *indexes: int, status: int = 201, **body: Any
) -> Any:
    target = f"{URL}{draft['id']}/confirm/"
    sent = {"version": draft["version"], "lines": ids(draft, *indexes), **body}
    response = api.post(target, sent, format="json")
    return matches("POST", target, response, status)


def undo(api: APIClient, confirmation_id: int, status: int = 200) -> Any:
    target = f"{URL}confirmations/{confirmation_id}/undo/"
    return matches("POST", target, api.post(target), status)


def lab_report(api: APIClient, pk: int, status: int = 200) -> Any:
    response = api.get(f"/api/labs/reports/{pk}/")
    assert response.status_code == status
    return response.json()


def stored(report: Any) -> list[tuple[str, Decimal, str]]:
    return [
        (r["loinc_code"], Decimal(r["reported_value"]), r["reported_unit"])
        for r in report["results"]
    ]


def counts() -> list[int]:
    tables = (LabReport, LabResult, Confirmation, Receipt)
    return [table.objects.count() for table in tables]


def problems(answer: Any) -> list[tuple[str, str | None]]:
    assert answer["code"] == "lines_blocked"
    return [(row["code"], row["field"]) for row in answer["lines"]]


def at(monkeypatch: pytest.MonkeyPatch, moment: datetime) -> None:
    clock = SimpleNamespace(now=lambda: moment)
    monkeypatch.setattr(confirm_module, "timezone", clock)


# scenario: agent-access::confirmed-results-enter-the-record
def test_confirmed_results_are_a_new_report(api, owner):
    before = record(owner)[1]
    draft = send(api, three())
    done = confirm(api, draft, FIRST, SECOND, THIRD)
    [pk] = done["confirmation"]["lab_reports"]
    report = lab_report(api, pk)
    assert stored(report) == [
        ("0000-A", Decimal("4.50"), "u-test"),
        ("0000-B", Decimal("-0.75"), "u-test"),
        ("0000-C", Decimal("12"), "u-test"),
    ]
    assert (report["origin"], report["import_name"]) == ("import", "biohackit-draft/1")
    assert report["laboratory"] == "Laboratory L"
    assert {r["validation_state"] for r in report["results"]} == {"user_confirmed"}
    moments = LabResult.objects.values_list("collected_at", flat=True)
    assert set(moments) == {datetime(2026, 2, 3, 12, tzinfo=UTC)}
    assert done["same_day"] == []
    assert done["draft"] == read(api, draft["id"])
    assert done["draft"]["version"] == draft["version"] + 1
    assert record(owner)[1] == before
    # the receipt keeps what the record has no field for
    receipts = Receipt.objects.order_by("line__position")
    assert [r.origin for r in receipts] == ["read", "told", "read"]
    assert {r.sample_date for r in receipts} == {DAY}
    assert receipts[0].values["value"] == "4.50"
    assert receipts[1].values["range_as_printed"] == "printed range"


# scenario: agent-access::confirmed-results-enter-the-record
def test_a_confirmation_sent_again_or_late_stores_nothing_more(api):
    draft = send(api, three())
    new = confirm(api, draft, FIRST)["draft"]
    after = counts()
    assert after == [1, 1, 1, 1]
    # the same request, an old version with other lines, and the new version again
    old = {"code": "version_changed"}
    assert confirm(api, draft, FIRST, status=409) == old
    assert confirm(api, draft, SECOND, status=409) == old
    again = confirm(api, new, FIRST, SECOND, status=409)
    assert again == {"code": "already_confirmed"}
    assert read(api, draft["id"]) == new
    expire(draft["id"])
    assert confirm(api, new, SECOND, status=409) == {"code": "expired"}
    assert counts() == after


def test_each_drafted_report_becomes_its_own_report(api):
    other = lab(result("A", "5"), sample_date="2026-03-04", laboratory=" ")
    draft = send(api, block(lab(result("A", "4")), other))
    done = confirm(api, draft, 1, 3)
    first, second = done["confirmation"]["lab_reports"]
    assert stored(lab_report(api, first)) == [("0000-A", Decimal("4"), "u-test")]
    assert stored(lab_report(api, second)) == [("0000-A", Decimal("5"), "u-test")]
    assert lab_report(api, second)["laboratory"] is None
    undone = undo(api, done["confirmation"]["id"])
    assert undone["lab_reports"] == [first, second]
    assert counts() == [0, 0, 0, 0]


# scenario: agent-access::only-the-chosen-lines-are-confirmed
def test_two_of_three_results(api):
    draft = send(api, three())
    done = confirm(api, draft, THIRD, FIRST)
    [pk] = done["confirmation"]["lab_reports"]
    assert stored(lab_report(api, pk)) == [
        ("0000-A", Decimal("4.50"), "u-test"),
        ("0000-C", Decimal("12"), "u-test"),
    ]
    now = done["draft"]
    lines = now["lines"]
    for index in (FIRST, THIRD):
        shown = lines[index]["confirmation"]
        assert (shown["id"], shown["lab_report"]) == (done["confirmation"]["id"], pk)
        assert shown["undo_until"] == done["confirmation"]["undo_until"]
        refused = correct(api, now, index, {"value": "1"}, 409)
        assert refused == {"code": "already_confirmed"}
    assert lines[REPORT]["confirmation"] is lines[SECOND]["confirmation"] is None
    # the date of a report that is partly in the record cannot move
    refused = correct(api, now, REPORT, {"sample_date": "2026-02-04"}, 409)
    assert refused == {"code": "already_confirmed"}
    # the open one is corrected, then confirmed into a report of its own
    now = correct(api, now, SECOND, {"value": "0.80"})
    later = confirm(api, now, SECOND)
    [other] = later["confirmation"]["lab_reports"]
    assert other != pk
    assert stored(lab_report(api, other)) == [("0000-B", Decimal("0.80"), "u-test")]
    assert len(lab_report(api, pk)["results"]) == 2


# scenario: agent-access::a-line-that-cannot-be-stored-is-named-and-nothing-is-stored
@pytest.mark.parametrize(
    ("line", "report", "expected"),
    [
        ({"name": "Marker X"}, {}, ("name_not_matched", "name")),
        ({"name": ""}, {}, ("name_missing", "name")),
        ({"value": " "}, {}, ("value_missing", "value")),
        ({"origin": "unreadable"}, {}, ("value_unreadable", "value")),
        ({"unit": ""}, {}, ("unit_missing", "unit")),
        ({"value": "<0.10"}, {}, ("value_not_plain", "value")),
        ({"value": "1,50"}, {}, ("value_not_plain", "value")),
        ({"value": "1e3"}, {}, ("value_not_plain", "value")),
        ({"value": "+1"}, {}, ("value_not_plain", "value")),
        ({"value": "١"}, {}, ("value_not_plain", "value")),
        ({"value": "0.1234567"}, {}, ("refused_by_record", "value")),
        ({"unit": "u" * 65}, {}, ("refused_by_record", "unit")),
        ({}, {"sample_date": None}, ("date_missing", "sample_date")),
        ({}, {"sample_date": "2026-02"}, ("date_not_full", "sample_date")),
    ],
)
def test_one_blocked_line_stores_nothing(api, line, report, expected):
    good = lab(result("A", "4"))
    draft = send(api, block(good, lab({**result("B", "1"), **line}, **report)))
    refused = confirm(api, draft, 1, 3, status=400)
    assert problems(refused) == [expected]
    assert refused["lines"][0]["line"] == draft["lines"][3]["id"]
    assert counts() == [0, 0, 0, 0]
    assert read(api, draft["id"]) == draft
    confirm(api, draft, 1)


# scenario: agent-access::a-line-that-cannot-be-stored-is-named-and-nothing-is-stored
def test_every_blocked_line_is_named(api, markers):
    markers["C"].category = AnalyteCategory.BODY_COMPOSITION
    markers["C"].category_source = markers["C"].source
    markers["C"].save()
    bad = result("X", "<1", unit="u-test")
    draft = send(api, block(lab(bad, result("B", "0.1234567"), result("C", "3"))))
    refused = confirm(api, draft, FIRST, SECOND, THIRD, status=400)
    assert problems(refused) == [
        ("name_not_matched", "name"),
        ("value_not_plain", "value"),
        ("refused_by_record", "value"),
        ("refused_by_record", None),  # it needs a method, which a draft cannot state
    ]
    named = [row["line"] for row in refused["lines"]]
    assert named == ids(draft, FIRST, FIRST, SECOND, THIRD)
    assert counts() == [0, 0, 0, 0]


# scenario: agent-access::a-line-that-cannot-be-stored-is-named-and-nothing-is-stored
def test_only_lab_results_can_be_confirmed(api, owner):
    product = {"action": "add", "product": "Product Y"}
    product["ingredients"] = [{"name": "Substance A", "origin": "read"}]
    sections = {"profile": {"height": "111"}, "intakes": [product]}
    draft = send(api, block(lab(result("A", "4")), **sections))
    before = record(owner)
    refused = confirm(api, draft, 0, 1, 2, 3, 4, status=400)
    assert problems(refused) == [("not_a_lab_result", None)] * 4
    assert [row["line"] for row in refused["lines"]] == ids(draft, 0, 1, 2, 3)
    assert record(owner) == before


def test_an_unknown_unit_is_kept_as_written(api):
    draft = send(api, block(lab(result("A", "4", unit="Unit U"))))
    [pk] = confirm(api, draft, FIRST)["confirmation"]["lab_reports"]
    [kept] = lab_report(api, pk)["results"]
    assert (kept["reported_unit"], kept["normalised_value"]) == ("Unit U", None)


# scenario: agent-access::a-result-already-in-the-record-is-asked-about
def test_a_result_already_there_is_stored_only_if_accepted(api, owner):
    typed = {"loinc_code": "0000-A", "reported_value": "4.5", "reported_unit": "u-test"}
    typed["collected_at"] = f"{DAY}T23:30:00Z"
    body = {"results": [typed]}
    there = api.post("/api/labs/reports/", body, format="json").json()
    # the same result of another person is not named
    other = client_for(person("b@example.com"))
    other.post("/api/labs/reports/", body, format="json")
    before = counts()
    draft = send(api, three())
    asked = confirm(api, draft, FIRST, SECOND, status=409)
    [line] = ids(draft, FIRST)
    assert asked == {
        "code": "already_in_record",
        "duplicates": [
            {
                "line": line,
                "lab_report": there["id"],
                "lab_result": there["results"][0]["id"],
                "validation_state": "entered",
                "same_as_line": None,
            }
        ],
        "same_day": [],
    }
    assert counts() == before
    assert read(api, draft["id"]) == draft
    # accepting another line is not accepting this one
    wrong = ids(draft, SECOND)
    confirm(api, draft, FIRST, SECOND, status=409, accept_duplicates=wrong)
    assert counts() == before
    confirm(api, draft, FIRST, SECOND, accept_duplicates=[line])
    assert LabResult.objects.filter(report__owner=owner).count() == 3


# scenario: agent-access::a-result-already-in-the-record-is-asked-about
def test_another_value_or_unit_on_the_same_day_is_shown(api):
    first = confirm(api, send(api, block(lab(result("A", "4")))), FIRST)
    [pk] = first["confirmation"]["lab_reports"]
    for value, unit in (("5", "u-test"), ("4", "Unit U")):
        draft = send(api, block(lab(result("A", value, unit=unit))))
        shown = confirm(api, draft, FIRST)["same_day"]
        assert (shown[0]["lab_report"], shown[0]["unit"]) == (pk, "u-test")
        assert Decimal(shown[0]["value"]) == 4
        assert shown[0]["line"] == draft["lines"][FIRST]["id"]
    # another day is not the same sample
    draft = send(api, block(lab(result("A", "4"), sample_date="2026-02-04")))
    assert confirm(api, draft, FIRST)["same_day"] == []


def test_two_equal_lines_chosen_together_are_asked_about(api):
    draft = send(api, block(lab(result("A", "4"), result("A", "4.0"))))
    asked = confirm(api, draft, FIRST, SECOND, status=409)
    first, second = ids(draft, FIRST, SECOND)
    [row] = asked["duplicates"]
    assert (row["line"], row["same_as_line"], row["lab_report"]) == (
        second,
        first,
        None,
    )
    assert counts() == [0, 0, 0, 0]
    confirm(api, draft, FIRST, SECOND, accept_duplicates=[second])


def test_a_get_based_result_is_compared_by_its_entry_date(api, owner, markers):
    report = LabReport.objects.create(
        owner=owner, origin="import", import_name="synthetic"
    )
    there = LabResult.objects.create(
        report=report,
        biomarker=markers["A"],
        reported_value=Decimal("4"),
        reported_unit="u-test",
    )
    LabResultGetbasedProvenance.objects.create(
        result=there,
        has_marker_sources=False,
        manually_edited=False,
        imported_with_present=False,
        flag="origin_unknown",
        entry_date=date(2026, 2, 3),
    )
    draft = send(api, block(lab(result("A", "4"))))
    asked = confirm(api, draft, FIRST, status=409)
    assert [row["lab_result"] for row in asked["duplicates"]] == [there.pk]


# scenario: agent-access::a-confirmation-is-undone-within-24-hours
def test_undo_until_24_hours_have_passed(api, monkeypatch):
    kept = confirm(api, send(api, block(lab(result("C", "9")))), FIRST)
    draft = send(api, three())
    earlier = confirm(api, draft, THIRD)
    done = confirm(api, earlier["draft"], FIRST, SECOND)
    [pk] = done["confirmation"]["lab_reports"]
    start = Confirmation.objects.get(pk=done["confirmation"]["id"]).confirmed_at
    at(monkeypatch, start + timedelta(hours=24))
    refused = undo(api, done["confirmation"]["id"], 409)
    assert refused == {"code": "undo_expired"}
    assert len(lab_report(api, pk)["results"]) == 2
    at(monkeypatch, start + timedelta(hours=23, minutes=59))
    undone = undo(api, done["confirmation"]["id"])
    assert undone["lab_reports"] == [pk]
    lab_report(api, pk, 404)
    for other in (kept, earlier):
        [still] = other["confirmation"]["lab_reports"]
        assert len(lab_report(api, still)["results"]) == 1
    now = undone["draft"]
    assert now["version"] == done["draft"]["version"] + 1
    assert [bool(line["confirmation"]) for line in now["lines"]] == [
        False,
        False,
        False,
        True,
    ]
    undo(api, done["confirmation"]["id"], 404)
    monkeypatch.undo()
    # the lines are open: they can be corrected and confirmed again
    now = correct(api, now, FIRST, {"value": "4.60"})
    confirm(api, now, FIRST, SECOND)


def test_a_result_changed_since_stops_the_undo(api):
    done = confirm(api, send(api, three()), FIRST, SECOND)
    [pk] = done["confirmation"]["lab_reports"]
    changed = lab_report(api, pk)["results"][0]["id"]
    state = {"validation_state": "disputed"}
    target = f"/api/labs/results/{changed}/validation/"
    assert api.patch(target, state, format="json").status_code == 200
    before = counts()
    refused = undo(api, done["confirmation"]["id"], 409)
    assert refused == {"code": "changed_since"}
    assert counts() == before


def test_a_report_deleted_elsewhere_opens_its_lines(api):
    draft = send(api, three())
    done = confirm(api, draft, FIRST)
    [pk] = done["confirmation"]["lab_reports"]
    assert api.delete(f"/api/labs/reports/{pk}/").status_code == 204
    now = read(api, draft["id"])
    assert now["lines"][FIRST]["confirmation"] is None
    again = confirm(api, now, FIRST)
    # undoing the first one removes nothing of the second
    assert undo(api, done["confirmation"]["id"])["lab_reports"] == []
    [still] = again["confirmation"]["lab_reports"]
    assert len(lab_report(api, still)["results"]) == 1


def test_a_discarded_draft_leaves_the_record_and_the_undo(api):
    draft = send(api, three())
    done = confirm(api, draft, FIRST)
    [pk] = done["confirmation"]["lab_reports"]
    discard(api, draft["id"])
    assert len(lab_report(api, pk)["results"]) == 1
    receipt = Receipt.objects.get()
    assert (receipt.line, receipt.origin) == (None, "read")
    assert undo(api, done["confirmation"]["id"]) == {"lab_reports": [pk], "draft": None}
    assert counts() == [0, 0, 0, 0]


def test_an_expired_draft_can_still_be_undone(api):
    draft = send(api, three())
    done = confirm(api, draft, FIRST)
    expire(draft["id"])
    undone = undo(api, done["confirmation"]["id"])
    assert undone["draft"]["state"] == "expired"
    assert undone["draft"]["lines"][FIRST]["confirmation"] is None


# scenario: agent-access::a-draft-is-confirmed-only-by-its-person
def test_others_get_404_and_visitors_401(api):
    draft = send(api, three())
    other = client_for(person("b@example.com"))
    visitor = APIClient()
    confirm(other, draft, FIRST, status=404)
    confirm(other, {**draft, "id": 999999}, FIRST, status=404)
    confirm(visitor, draft, FIRST, status=401)
    assert counts() == [0, 0, 0, 0]
    # a line of somebody else is not reached through one's own draft
    mine = send(other, three())
    refused = confirm(other, mine, status=400, lines=ids(draft, FIRST))
    assert refused == {"code": "unknown_line", "path": "lines[0]"}
    done = confirm(api, draft, FIRST)
    after = counts()
    undo(other, done["confirmation"]["id"], 404)
    undo(other, 999999, 404)
    undo(visitor, done["confirmation"]["id"], 401)
    assert counts() == after == [1, 1, 1, 1]


def test_a_browser_session_needs_its_csrf_token(api, owner):
    draft = send(api, three())
    done = confirm(api, draft, FIRST)
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=owner.email, password=PW)
    confirm(browser, done["draft"], SECOND, status=403)
    undo(browser, done["confirmation"]["id"], 403)
    assert counts() == [1, 1, 1, 1]


@pytest.mark.parametrize(
    ("body", "code", "path"),
    [
        ({"lines": []}, "empty", "lines"),
        ({"lines": None}, "empty", "lines"),
        ({"lines": "all"}, "not_a_list", "lines"),
        ({"lines": [True]}, "not_a_line", "lines[0]"),
        ({"lines": ["1"]}, "not_a_line", "lines[0]"),
        ({"lines": [10**30]}, "unknown_line", "lines[0]"),
        ({"lines": [5, 5]}, "repeated_line", "lines[1]"),
        ({"lines": list(range(501))}, "too_many", "lines"),
        ({"version": "1"}, "not_a_version", "version"),
        ({"accept_duplicates": [-1]}, "unknown_line", "accept_duplicates[0]"),
        ({"all": True}, "unknown_key", "all"),
    ],
)
def test_a_wrong_request_stores_nothing(api, body, code, path):
    draft = send(api, three())
    refused = confirm(api, draft, FIRST, status=400, **body)
    assert refused == {"code": code, "path": path}
    assert counts() == [0, 0, 0, 0]
    assert read(api, draft["id"]) == draft


def test_erasing_the_account_removes_its_receipts(api):
    confirm(api, send(api, three()), FIRST)
    other = client_for(person("b@example.com"))
    kept = confirm(other, send(other, three()), FIRST)
    body = {"choice": "delete_everything", "confirm": True}
    assert api.post("/api/auth/me/erase/", body, format="json").status_code == 200
    assert counts() == [1, 1, 1, 1]
    assert Confirmation.objects.get().pk == kept["confirmation"]["id"]
    assert Draft.objects.count() == 1


def test_no_value_is_written_to_a_log(api, caplog):
    caplog.set_level(logging.DEBUG)
    secret = result("A", "987.654", unit="Unit U")
    draft = send(api, block(lab(secret, result("X", "<987.654"))))
    caplog.clear()  # the queries of the fixtures and of the draft itself
    confirm(api, draft, FIRST, SECOND, status=400)
    done = confirm(api, draft, FIRST)
    undo(api, done["confirmation"]["id"])
    ours = [r for r in caplog.records if not r.name.startswith("django.db")]
    assert "987.654" not in "\n".join(r.getMessage() for r in ours)
