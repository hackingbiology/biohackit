# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The planning keys of interventions and measures (M05 a2, design 2): typed schedule, first
day, "only when needed", catalog link, phase; interval and optional mark of a measure.
Every name, code, date and interval is invented."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from protocols.diffing import diff_snapshots
from protocols.models import Protocol, ProtocolVersion
from protocols.omop import intervention_to_omop_drug_exposure
from substances.models import Substance

URL = "/api/protocols/"
PUBLIC = "/api/public/protocols/"
FREE_TEXT = "with breakfast, more or less"
PLAIN = {
    "name": "Substance A",
    "amount": "1",
    "unit": "mg",
    "schedule": FREE_TEXT,
}
SECOND_DAY = {"mode": "interval", "interval_days": 2}
STORED_SECOND_DAY = {
    "mode": "interval",
    "times_per_day": 1,
    "days_of_week": None,
    "interval_days": 2,
}
START = "2026-03-02"
MEASURE = {"loinc_code": "0000-A", "purpose": "safety"}


def _user(email: str) -> APIClient:
    c = APIClient()
    c.force_authenticate(
        User.objects.create_user(email=email, password="correct-horse-9")
    )
    return c


@pytest.fixture
def client(db) -> APIClient:
    return _user("a@example.com")


@pytest.fixture
def substance(db) -> Substance:
    return Substance.objects.create(name="Substance A")


def _create(client: APIClient, **fields: Any) -> dict[str, Any]:
    body = {"title": "T", "level": "medical", "interventions": [PLAIN], **fields}
    r = client.post(URL, body, format="json")
    assert r.status_code == 201, r.content
    made: dict[str, Any] = r.json()
    return made


def _patch(client: APIClient, pid: int, **fields: Any) -> dict[str, Any]:
    r = client.patch(f"{URL}{pid}/", {"reason": "r", **fields}, format="json")
    assert r.status_code == 200, r.content
    changed: dict[str, Any] = r.json()
    return changed


def _refused(r: Any) -> dict[str, str]:
    assert r.status_code == 400, r.content
    body: dict[str, str] = r.json()
    return body


# scenario: daily-log-and-adherence::schedule-saved-with-the-protocol
def test_a_typed_schedule_is_returned_and_the_free_text_is_untouched(client):
    item = {**PLAIN, "cadence": SECOND_DAY, "cadence_start": START}
    pid = _create(client, interventions=[item])["id"]
    [read] = client.get(f"{URL}{pid}/").json()["interventions"]
    assert read["cadence"] == STORED_SECOND_DAY
    assert read["cadence_start"] == START
    assert read["schedule"] == FREE_TEXT
    for bad, word in (
        ({"mode": "hourly"}, "mode"),
        ({**SECOND_DAY, "note": "x"}, "unknown cadence key: note"),
    ):
        body = {"interventions": [PLAIN, {**item, "cadence": bad}]}
        error = _refused(client.patch(f"{URL}{pid}/", body, format="json"))
        assert set(error) == {"interventions[1].cadence"}
        assert word in error["interventions[1].cadence"]


@pytest.mark.parametrize(
    ("keys", "path"),
    [
        ({"cadence": "daily"}, "cadence"),
        ({"cadence": {}}, "cadence"),
        ({"cadence": {"mode": "days_of_week", "days_of_week": [8]}}, "cadence"),
        ({"cadence": {"mode": "daily", "times_per_day": 25}}, "cadence"),
        ({"cadence": {"mode": "interval", "interval_days": 0}}, "cadence"),
        ({"cadence": {"mode": "interval", "interval_days": 367}}, "cadence"),
        ({"cadence_start": START}, "cadence_start"),
        ({"as_needed": True, "cadence_start": START}, "cadence_start"),
        ({"cadence": SECOND_DAY, "cadence_start": "2026-02-30"}, "cadence_start"),
        ({"cadence": SECOND_DAY, "cadence_start": "20260302"}, "cadence_start"),
        ({"cadence": SECOND_DAY, "cadence_start": ""}, "cadence_start"),
        ({"cadence": SECOND_DAY, "cadence_start": 5}, "cadence_start"),
        ({"cadence": {"mode": "daily"}, "as_needed": True}, "as_needed"),
        ({"as_needed": "yes"}, "as_needed"),
        ({"as_needed": 1}, "as_needed"),
        ({"substance_id": 0}, "substance_id"),
        ({"substance_id": True}, "substance_id"),
        ({"substance_id": "1"}, "substance_id"),
        ({"substance_id": 999999}, "substance_id"),
        ({"substance_id": 2**63 - 1}, "substance_id"),
        ({"substance_id": 2**63}, "substance_id"),
        ({"phase": "loading"}, "phase"),
        ({"phase": 1}, "phase"),
    ],
)
def test_a_refused_planning_key_names_the_intervention(client, keys, path):
    items = [PLAIN, {**PLAIN, **keys}]
    pid = _create(client)["id"]
    expected = {f"interventions[1].{path}"}
    body = {"title": "T", "interventions": items}
    assert set(_refused(client.post(URL, body, format="json"))) == expected
    r = client.patch(f"{URL}{pid}/", {"interventions": items}, format="json")
    assert set(_refused(r)) == expected
    assert Protocol.objects.get().interventions == [PLAIN]


@pytest.mark.parametrize(
    ("keys", "path"),
    [
        ({"interval_days": 0}, "interval_days"),
        ({"interval_days": 367}, "interval_days"),
        ({"interval_days": True}, "interval_days"),
        ({"interval_days": "30"}, "interval_days"),
        ({"interval_days": 1.5}, "interval_days"),
        ({"optional": "no"}, "optional"),
    ],
)
def test_a_refused_planning_key_names_the_measure(client, keys, path):
    body = {"title": "T", "measures": [MEASURE, {**MEASURE, **keys}]}
    error = _refused(client.post(URL, body, format="json"))
    assert set(error) == {f"measures[1].{path}"}


def test_the_bounds_of_an_interval_are_accepted(client):
    measures = [{**MEASURE, "interval_days": n, "optional": True} for n in (1, 366)]
    items = [
        {**PLAIN, "cadence": {"mode": "interval", "interval_days": n}} for n in (1, 366)
    ]
    made = _create(client, measures=measures, interventions=items)
    assert made["measures"] == measures
    stored = [i["cadence"]["interval_days"] for i in made["interventions"]]
    assert stored == [1, 366]


def test_a_key_that_is_empty_or_false_is_not_stored(client):
    empty = dict.fromkeys(
        ("cadence", "cadence_start", "as_needed", "substance_id", "phase")
    )
    measure = {**MEASURE, "interval_days": None, "optional": False}
    pid = _create(client, interventions=[{**PLAIN, **empty}], measures=[measure])["id"]
    _patch(client, pid, interventions=[{**PLAIN, **empty, "as_needed": False}])
    stored = Protocol.objects.get(pk=pid)
    assert stored.interventions == [PLAIN]
    assert stored.measures == [MEASURE]


def test_only_when_needed_is_stored_without_a_cadence(client):
    pid = _create(client, interventions=[{**PLAIN, "as_needed": True}])["id"]
    assert _patch(client, pid, state="active")["state"] == "active"
    assert ProtocolVersion.objects.get().snapshot["interventions"] == [
        {**PLAIN, "as_needed": True}
    ]


def test_an_interval_needs_its_first_day_outside_draft(client):
    item = {**PLAIN, "cadence": SECOND_DAY}
    path = {"interventions[1].cadence_start"}
    pid = _create(client, interventions=[PLAIN, item])["id"]
    start = {"state": "active", "reason": "go"}
    assert set(_refused(client.patch(f"{URL}{pid}/", start, format="json"))) == path
    assert not ProtocolVersion.objects.exists()
    dated = {**item, "cadence_start": START}
    _patch(client, pid, state="active", interventions=[PLAIN, dated])
    again = {"interventions": [PLAIN, item], "reason": "r"}
    assert set(_refused(client.patch(f"{URL}{pid}/", again, format="json"))) == path
    running = {
        "title": "T",
        "level": "medical",
        "interventions": [PLAIN, item],
        "already_running": True,
        "in_effect_since": START,
    }
    assert set(_refused(client.post(URL, running, format="json"))) == path
    assert Protocol.objects.count() == 1


@pytest.mark.parametrize(
    "cadence", [{"mode": "daily"}, {"mode": "days_of_week", "days_of_week": [1, 4]}]
)
def test_other_schedules_need_no_first_day(client, cadence):
    pid = _create(client, interventions=[{**PLAIN, "cadence": cadence}])["id"]
    assert _patch(client, pid, state="active")["state"] == "active"


# scenario: daily-log-and-adherence::adding-a-schedule-does-not-restart-the-exposure
@pytest.mark.parametrize(
    "keys",
    [
        {"cadence": {"mode": "daily"}},
        {"cadence": SECOND_DAY, "cadence_start": START},
        {"as_needed": True},
        {"phase": "titration"},
        {"substance_id": None},
    ],
)
def test_a_planning_key_leaves_the_exported_start_date(client, substance, keys):
    if "substance_id" in keys:
        keys = {"substance_id": substance.pk}
    first = ProtocolVersion.objects.create(
        protocol=Protocol.objects.get(pk=_create(client)["id"]),
        number=1,
        snapshot={
            "title": "T",
            "level": "medical",
            "state": "active",
            "interventions": [PLAIN],
            "cycles": [],
            "measures": [],
            "goals": [],
        },
        created_at=datetime(2026, 1, 5, 9, 0, tzinfo=UTC),
        actor=User.objects.get(),
        reason="start",
    )
    protocol = first.protocol
    protocol.state = "active"
    protocol.save()
    _patch(client, protocol.pk, interventions=[{**PLAIN, **keys}])
    second = protocol.versions.get(number=2)
    [stored] = second.snapshot["interventions"]
    assert set(stored) == {*PLAIN, *keys}
    before = intervention_to_omop_drug_exposure(first, 0)
    assert before["drug_exposure_start_date"] == date(2026, 1, 5)
    assert intervention_to_omop_drug_exposure(second, 0) == before
    # Taking the key away again moves nothing either; a new dose does.
    _patch(client, protocol.pk, interventions=[PLAIN])
    third = protocol.versions.get(number=3)
    assert intervention_to_omop_drug_exposure(third, 0) == before
    _patch(client, protocol.pk, interventions=[{**PLAIN, "amount": "2"}])
    fourth = protocol.versions.get(number=4)
    row = intervention_to_omop_drug_exposure(fourth, 0)
    assert row["drug_exposure_start_date"] == fourth.created_at.date()


def test_the_diff_lists_the_planning_keys(client, substance):
    pid = _create(client, measures=[MEASURE])["id"]
    _patch(client, pid, state="active")
    keys = {
        "cadence": SECOND_DAY,
        "cadence_start": START,
        "substance_id": substance.pk,
        "phase": "initiation",
    }
    _patch(
        client,
        pid,
        interventions=[{**PLAIN, **keys}],
        measures=[{**MEASURE, "interval_days": 30, "optional": True}],
    )
    diff = client.get(f"{URL}{pid}/diff/?from=1&to=2").json()
    assert {c["field"]: c["new"] for c in diff["changes"]} == {
        "interventions[0].cadence": STORED_SECOND_DAY,
        "interventions[0].cadence_start": START,
        "interventions[0].phase": "initiation",
        "interventions[0].substance_id": substance.pk,
        "measures[0].interval_days": 30,
        "measures[0].optional": True,
    }
    assert diff["facets"]["interventions"]["changed"]
    assert not diff["facets"]["doses"]["changed"]


def test_a_stored_protocol_without_the_keys_reads_and_diffs_as_before(client):
    pid = _create(client, measures=[MEASURE])["id"]
    _patch(client, pid, state="active")
    body = client.get(f"{URL}{pid}/").json()
    assert body["interventions"] == [
        {
            **PLAIN,
            "basis": "absolute",
            "provenance": "",
            "provenance_source": "",
            "route": "",
            "formulation": "",
            "product_id": None,
            "units_per_day": "",
        }
    ]
    assert body["measures"] == [MEASURE]
    snapshot = ProtocolVersion.objects.get().snapshot
    assert snapshot["interventions"] == [PLAIN]
    renamed = {**snapshot, "interventions": [{**PLAIN, "name": "Substance B"}]}
    diff = diff_snapshots(snapshot, renamed, "v1", "v2")
    assert diff["facets"]["interventions"]["unified"] == [
        "--- v1",
        "+++ v2",
        "@@ -1,6 +1,6 @@",
        " [",
        "   {",
        '-    "name": "Substance A",',
        '+    "name": "Substance B",',
        f'     "schedule": "{FREE_TEXT}"',
        "   }",
        " ]",
    ]


# scenario: daily-log-and-adherence::a-copied-protocol-leaves-out-the-first-day-and-the-phase
@pytest.mark.usefixtures("public_after_trial")
def test_the_public_view_holds_the_first_day_and_the_phase_and_a_copy_does_not(
    client, substance
):
    item = {
        **PLAIN,
        "cadence": SECOND_DAY,
        "cadence_start": START,
        "phase": "maintenance",
        "substance_id": substance.pk,
    }
    measure = {**MEASURE, "interval_days": 90, "optional": True}
    pid = _create(client, interventions=[item], measures=[measure])["id"]
    _patch(client, pid, state="active")
    r = client.post(f"{URL}{pid}/publish/", {"reason": "share"}, format="json")
    assert r.status_code == 200, r.content
    public = APIClient().get(f"{PUBLIC}{pid}/").json()
    assert public["interventions"] == [{**item, "cadence": STORED_SECOND_DAY}]
    assert public["measures"] == [measure]
    other = _user("b@example.com")
    copy = other.post(f"{URL}{pid}/fork/", format="json").json()
    [stored] = Protocol.objects.get(pk=copy["id"]).interventions
    assert stored == {
        **PLAIN,
        "cadence": STORED_SECOND_DAY,
        "substance_id": substance.pk,
    }
    assert copy["measures"] == [measure]
    # The person who copies gives their own first day before starting.
    start = {"state": "active", "reason": "go"}
    error = _refused(other.patch(f"{URL}{copy['id']}/", start, format="json"))
    assert set(error) == {"interventions[0].cadence_start"}
