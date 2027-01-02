# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The person chooses the marker of a drafted lab result (MVP1 4.2c2a). Invented names,
codes and values only; every answer is checked against the contract."""

from datetime import date
from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from core.models import Biomarker, BiomarkerRole
from drafts.models import DraftLine
from terminology.models import BiomarkerSynonym, Source, Unit
from tests.test_drafts import (
    URL,
    client_for,
    codes,
    correct,
    expire,
    matches,
    person,
    read,
    send,
)
from tests.test_drafts_confirm import (
    FIRST,
    REPORT,
    block,
    confirm,
    lab,
    lab_report,
    result,
    stored,
)

MARKERS = f"{URL}markers/"
NOT_MATCHED = ("name_not_matched", "name")

pytestmark = pytest.mark.django_db


@pytest.fixture
def api() -> APIClient:
    return client_for(person("owner@example.com"))


@pytest.fixture(autouse=True)
def markers() -> dict[str, Biomarker]:
    """Marker A and B without any reviewed name: no pasted name is found."""
    source = Source.objects.create(
        name="synthetic fixture",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 1, 2),
    )
    unit = Unit.objects.create(ucum_code="u-test", display="u test", source=source)
    return {
        letter: Biomarker.objects.create(
            loinc_code=f"0000-{letter}",
            name=f"Marker {letter}",
            role=BiomarkerRole.BASELINE,
            unit=unit,
            source=source,
        )
        for letter in "BA"
    }


def choose(
    api: APIClient,
    draft: Any,
    code: Any,
    line: int = FIRST,
    status: int = 200,
    **b: Any,
) -> Any:
    target = f"{URL}{draft['id']}/lines/{draft['lines'][line]['id']}/"
    body = {"version": draft["version"], "loinc_code": code, **b}
    return matches("PATCH", target, api.patch(target, body, format="json"), status)


def chosen(draft: Any, line: int = FIRST) -> str | None:
    found = draft["lines"][line]["biomarker"]
    return found["loinc_code"] if found else None


def one(**fields: Any) -> dict[str, Any]:
    return block(lab({**result("X", "4.50"), **fields}))


def accept_name(marker: Biomarker, name: str) -> None:
    BiomarkerSynonym.objects.create(
        biomarker=marker,
        name=name,
        language="en",
        source=marker.source,
        reviewed_at=timezone.now(),
    )


def test_the_list_has_every_marker_by_name_for_signed_in_people(api, monkeypatch):
    assert matches("GET", MARKERS, api.get(MARKERS), 200) == [
        {"loinc_code": "0000-A", "name": "Marker A"},
        {"loinc_code": "0000-B", "name": "Marker B"},
    ]
    matches("GET", MARKERS, APIClient().get(MARKERS), 401)
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"drafts": "0/min"})
    matches("GET", MARKERS, api.get(MARKERS), 429)


# scenario: agent-access::a-person-chooses-the-marker-of-a-result
def test_a_chosen_marker_lets_the_result_enter_the_record(api):
    draft = send(api, one())
    assert codes(draft["lines"][FIRST]) == [NOT_MATCHED]
    confirm(api, draft, FIRST, status=400)
    new = choose(api, draft, "0000-A")
    line = new["lines"][FIRST]
    assert line["biomarker"] == {"loinc_code": "0000-A", "name": "Marker A"}
    assert (codes(line), new["warning_count"]) == ([], 0)
    assert line["values"] == draft["lines"][FIRST]["values"]
    assert (line["values"]["name"], line["origin"]) == ("Marker X", "read")
    assert new["version"] == draft["version"] + 1
    [pk] = confirm(api, new, FIRST)["confirmation"]["lab_reports"]
    [kept] = stored(lab_report(api, pk))
    assert (kept[0], str(kept[1]), kept[2]) == ("0000-A", "4.500000", "u-test")


# scenario: agent-access::a-chosen-marker-teaches-the-catalog-nothing
def test_a_choice_is_of_one_line_only(api):
    choose(api, send(api, one()), "0000-A")
    assert not BiomarkerSynonym.objects.exists()
    other = send(api, one(range_as_printed="another draft"))
    assert codes(other["lines"][FIRST]) == [NOT_MATCHED]
    assert chosen(other) is None


def test_a_choice_stays_with_the_value_and_goes_with_the_name(api, markers):
    draft = choose(api, send(api, one()), "0000-A")
    draft = correct(api, draft, FIRST, {"value": "5", "unit": "", "name": "Marker X"})
    line = draft["lines"][FIRST]
    assert (chosen(draft), line["origin"]) == ("0000-A", "told")
    assert codes(line) == [("unit_missing", "unit")]
    # a name accepted later does not replace what the person chose
    accept_name(markers["B"], "Marker X")
    draft = correct(api, draft, FIRST, {"unit": "u-test"})
    assert chosen(draft) == "0000-A"
    unknown = correct(api, draft, FIRST, {"name": "Marker Y"})
    assert chosen(unknown) is None
    assert codes(unknown["lines"][FIRST]) == [NOT_MATCHED]
    found = correct(api, unknown, FIRST, {"name": "Marker X"})
    assert chosen(found) == "0000-B"


def test_marker_and_values_are_corrected_together(api):
    draft = send(api, one(value="", origin="unreadable"))
    draft = choose(api, draft, "0000-B", values={"name": "Marker Z", "value": " 7"})
    line = draft["lines"][FIRST]
    assert (chosen(draft), line["origin"], codes(line)) == ("0000-B", "told", [])
    assert (line["values"]["name"], line["values"]["value"]) == ("Marker Z", " 7")
    # another choice replaces the first one; a missing name stays a warning
    draft = choose(api, draft, "0000-A", values={"name": ""})
    assert chosen(draft) == "0000-A"
    assert codes(draft["lines"][FIRST]) == [("name_missing", "name")]


@pytest.mark.parametrize(
    ("line", "code", "body", "expected"),
    [
        (FIRST, "0000-X", {}, ("unknown_marker", "loinc_code")),
        (FIRST, None, {}, ("unknown_marker", "loinc_code")),
        (FIRST, 1, {}, ("not_text", "loinc_code")),
        (FIRST, "\x00", {}, ("bad_text", "loinc_code")),
        (REPORT, "0000-A", {}, ("unknown_key", "loinc_code")),
        (FIRST, "0000-A", {"values": {}}, ("empty", "values")),
        (FIRST, "0000-A", {"values": {"value": 1}}, ("not_text", "values.value")),
    ],
)
def test_a_wrong_choice_changes_nothing(api, line, code, body, expected):
    draft = send(api, one())
    refused = choose(api, draft, code, line, 400, **body)
    assert (refused["code"], refused["path"]) == expected
    assert read(api, draft["id"]) == draft


def test_a_choice_follows_the_rules_of_a_correction(api):
    draft = send(api, one())
    other = client_for(person("b@example.com"))
    choose(other, draft, "0000-A", status=404)
    mine = send(other, one())
    choose(other, {**mine, "lines": draft["lines"]}, "0000-A", status=404)
    choose(APIClient(), draft, "0000-A", status=401)
    assert not DraftLine.objects.exclude(biomarker=None).exists()
    new = choose(api, draft, "0000-A")
    old = choose(api, draft, "0000-B", status=409)
    assert old == {"code": "version_changed"}
    done = confirm(api, new, FIRST)["draft"]
    there = choose(api, done, "0000-B", status=409)
    assert there == {"code": "already_confirmed"}
    late = send(api, one(range_as_printed="late"))
    expire(late["id"])
    assert choose(api, late, "0000-A", status=409) == {"code": "expired"}
