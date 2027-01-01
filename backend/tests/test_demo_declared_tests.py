# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The tests the demo personas declare (M05 b10 part 2): in the committed file, in the
dataset check and in the plan route after load_demo. The expected plan is read from the file,
whose personas are invented."""

import json
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from protocols.facets import MAX_INTERVAL_DAYS, PURPOSES
from tests.test_committed_demo_dataset import DATASET, DOC

CHECK = Path(django_settings.BASE_DIR).parent / "tools" / "demo" / "check_dataset.py"
# After the last day of the file and the day its labels were read.
LOAD_DAY = date(2026, 12, 31)
REASONS = {
    "efficacy": "declared_efficacy",
    "safety": "declared_safety",
    "baseline": "baseline",
}
Data = dict[str, Any]


def committed() -> Data:
    data: Data = json.loads(DATASET.read_text(encoding="utf-8"))
    return data


PERSONAS: dict[str, Data] = {p["id"]: p for p in committed()["personas"]}


def measures(persona: Data) -> list[Data]:
    declared: list[Data] = persona["protocol"]["measures"]
    return declared


def lab_days(persona: Data, code: str) -> list[date]:
    [lab] = [lab for lab in persona["labs"] if lab["loinc_code"] == code]
    return sorted(date.fromisoformat(point["date"]) for point in lab["points"])


# --- the committed file ------------------------------------------------------------------ #


@pytest.mark.parametrize("persona", PERSONAS.values(), ids=PERSONAS)
def test_each_rhythm_is_a_distance_between_the_persona_s_own_lab_dates(persona):
    for item in measures(persona):
        days = lab_days(persona, item["loinc_code"])
        if "interval_days" in item:
            assert item["interval_days"] in {(b - a).days for a, b in pairwise(days)}


def test_the_personas_together_show_every_kind_of_declared_test():
    items = [item for persona in PERSONAS.values() for item in measures(persona)]
    assert {item["purpose"] for item in items} == set(PURPOSES)
    assert any(item.get("optional") for item in items)
    # A baseline is asked once, so only the other purposes lack a rhythm.
    assert any("interval_days" not in i for i in items if i["purpose"] != "baseline")


def test_the_docs_list_each_declared_test():
    text = DOC.read_text(encoding="utf-8")
    section = text.split("### Declared tests\n")[1].split("\n## ")[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")]
    names = committed()["analytes"]
    expected = [
        f"| {names[item['loinc_code']]} | {item['loinc_code']} | {item['purpose']}"
        f"{', optional' if item.get('optional') else ''} "
        f"| {item.get('interval_days', 'none')} |"
        for persona in PERSONAS.values()
        for item in measures(persona)
    ]
    assert [row for row in rows if "LOINC" not in row and "---" not in row] == expected


# --- the plan ---------------------------------------------------------------------------- #


@pytest.fixture
def on_day(monkeypatch: pytest.MonkeyPatch) -> Callable[[date], None]:
    def set_day(day: date) -> None:
        noon = datetime(day.year, day.month, day.day, 12, tzinfo=UTC)
        monkeypatch.setattr(timezone, "now", lambda: noon)

    return set_day


@pytest.fixture
def load(db: None, settings: Any, on_day: Callable[[date], None]) -> Callable[[], None]:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    on_day(LOAD_DAY)
    return lambda: call_command("load_demo", personas=str(DATASET), verbosity=0)


def plan_of(persona_id: str) -> Data:
    client = APIClient()
    client.force_authenticate(User.objects.get(username=persona_id))
    response = client.get("/api/planner/plan/")
    assert response.status_code == 200, response.content
    body: Data = response.json()
    return body


def summary(body: Data) -> dict[str, Data]:
    """What the plan says of each test, without the ids of the rows."""
    return {
        item["analyte"]["loinc_code"]: {
            "types": item["types"],
            "status": item["status"],
            "due_on": item["due_on"],
            "last": item["last_result"] and item["last_result"]["date"],
            "reasons": [
                (r["code"], r["optional"], r["interval_days"]) for r in item["reasons"]
            ],
        }
        for item in body["items"]
    }


def expected_line(persona: Data, item: Data) -> Data:
    """The line of one declared test on the load day, worked out from the file."""
    last = lab_days(persona, item["loinc_code"])[-1]
    days, baseline = item.get("interval_days"), item["purpose"] == "baseline"
    optional = item.get("optional", False)
    undated = "done" if baseline else "no_date"
    return {
        "types": ["optional" if optional else item["purpose"]],
        "status": "planned" if days else undated,
        "due_on": (last + timedelta(days=days)).isoformat() if days else None,
        "last": last.isoformat(),
        "reasons": [(REASONS[item["purpose"]], optional, days)],
    }


# scenario: product-walkthrough::the-demo-personas-have-a-plan
# scenario: measurement-planning::declared-measures-join-the-panel
def test_each_plan_holds_the_declared_tests_with_their_last_result(load):
    load()
    for persona in PERSONAS.values():
        body = plan_of(persona["id"])
        lines = summary(body)
        assert lines
        assert lines == {
            item["loinc_code"]: expected_line(persona, item)
            for item in measures(persona)
        }
        codes = [gap["code"] for gap in body["gaps"]]
        assert "no_safety_rules" in codes
        assert "unknown_code" not in codes
        untimed = {g["analyte"]["loinc_code"] for g in body["gaps"] if g["reason"]}
        assert untimed == {
            item["loinc_code"]
            for item in measures(persona)
            if item["purpose"] != "baseline" and "interval_days" not in item
        }


# scenario: product-walkthrough::the-demo-personas-have-a-plan
def test_a_second_load_gives_the_same_plans(load):
    load()
    first = {name: summary(plan_of(name)) for name in PERSONAS}
    assert all(first.values())
    load()
    assert {name: summary(plan_of(name)) for name in PERSONAS} == first


def test_the_statuses_move_with_the_calendar(load, on_day):
    load()
    on_day(date(2027, 3, 1))
    lines = summary(plan_of("clinician-guided-protocol"))
    assert {code: line["status"] for code, line in lines.items()} == {
        "13457-7": "late",
        "4548-4": "late",
        "1742-6": "overdue",
        "2160-0": "overdue",
        "1884-6": "done",
    }


# --- the dataset check ------------------------------------------------------------------- #


def check(tmp_path: Path, data: Data) -> subprocess.CompletedProcess[str]:
    (tmp_path / "personas.json").write_text(json.dumps(data), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(CHECK), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )


def _first(**values: object) -> Callable[[Data], None]:
    """Set keys of the first declared test."""
    return lambda protocol: protocol["measures"][0].update(values)


def _lacks(key: str) -> Callable[[Data], None]:
    return lambda protocol: protocol["measures"][0].pop(key)


def _declares(value: object) -> Callable[[Data], None]:
    return lambda protocol: protocol.update(measures=value)


def _repeat(protocol: Data) -> None:
    again = {**protocol["measures"][0], "interval_days": 5}
    protocol["measures"].append(again)


SAMPLED = {"kind": "sampled", "note": "sampled from distribution 9999-1/mg/L"}
BAD_INTERVAL = "interval_days is not a whole number from 1 to 366"


def test_the_check_has_the_purposes_and_the_limit_of_the_protocol(tmp_path):
    for purpose in PURPOSES:
        for days in (1, MAX_INTERVAL_DAYS):
            data = committed()
            _first(purpose=purpose, interval_days=days)(data["personas"][2]["protocol"])
            result = check(tmp_path, data)
            assert result.returncode == 0, result.stdout


def test_a_protocol_without_declared_tests_passes_the_check(tmp_path):
    data = committed()
    for persona in data["personas"]:
        del persona["protocol"]["measures"]
    assert check(tmp_path, data).returncode == 0


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_first(source="x"), "a protocol measure has an unknown key: source"),
        (_lacks("loinc_code"), "a protocol measure lacks the key loinc_code"),
        (_lacks("purpose"), "a protocol measure lacks the key purpose"),
        (_lacks("provenance"), "no provenance block"),
        (_first(provenance=SAMPLED), "a value of another origin"),
        (_first(purpose="curiosity"), "has an unknown purpose: curiosity"),
        (_first(purpose=["safety"]), "has an unknown purpose: ['safety']"),
        (_first(interval_days=0), BAD_INTERVAL),
        (_first(interval_days=MAX_INTERVAL_DAYS + 1), BAD_INTERVAL),
        (_first(interval_days="70"), BAD_INTERVAL),
        (_first(interval_days=7.5), BAD_INTERVAL),
        (_first(interval_days=True), BAD_INTERVAL),
        (_first(interval_days=None), BAD_INTERVAL),
        (_first(optional=False), "optional can only be true, or left out"),
        (_first(optional="yes"), "optional can only be true, or left out"),
        # In the labs of another persona, but not of this one.
        (_first(loinc_code="2160-0"), "measure 2160-0 is not among the labs"),
        (_first(loinc_code=["1989-3"]), "is not among the labs"),
        (_repeat, "measure 1989-3 is declared twice with the purpose efficacy"),
        (_declares([]), "measures must be a list that is not empty"),
        (_declares({}), "measures must be a list that is not empty"),
        (_declares(["x"]), "measures holds something that is not an object"),
    ],
)
def test_a_malformed_declared_test_is_refused(tmp_path, change, message):
    data = committed()
    change(data["personas"][0]["protocol"])
    result = check(tmp_path, data)
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


def test_declared_tests_are_only_for_a_synthetic_protocol(tmp_path):
    data = committed()
    del data["synthetic"]
    result = check(tmp_path, data)
    assert result.returncode == 1
    assert "a persona has an unknown key: protocol" in result.stdout
