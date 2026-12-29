# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Therapy catalog, typed parameters and session events (M04 TG-g).

Parameter names come from openspec/specs/therapeutics-management/spec.md. Every value,
unit pairing and cadence below is fictitious test data, not a recommendation.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from decimals import write_wide
from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.cadence import Cadence
from protocols import therapy as therapy_services
from protocols.models import (
    Therapy,
    TherapyParameter,
    TherapyParameterValue,
    TherapySessionEvent,
    TherapyType,
)
from protocols.therapy import (
    SESSION_HORIZON_DAYS,
    SESSION_PAST_DAYS,
    configure_therapy,
    create_therapy_type,
    generate_therapy_sessions,
    set_session_state,
)
from protocols.therapy_views import TherapySessionPagination

START = date(2026, 1, 5)  # a Monday
END = date(2026, 1, 18)
TODAY = date(2026, 2, 1)  # frozen, so the fixed dates stay inside the session window
WEEKLY = Cadence(mode="days_of_week", days_of_week=(1, 4))
HBOT = [{"name": "pressure", "unit": "[atm]"}, {"name": "duration", "unit": "min"}]
COLD = [{"name": "temperature", "unit": "Cel"}, {"name": "duration", "unit": "min"}]
RED = [{"name": "wavelength", "unit": "nm"}, {"name": "duration", "unit": "min"}]
CATALOG_MODELS = (
    TherapyType,
    TherapyParameter,
    Therapy,
    TherapyParameterValue,
    TherapySessionEvent,
)


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _frozen_today(monkeypatch) -> None:
    monkeypatch.setattr(timezone, "localdate", lambda: TODAY)


@pytest.fixture
def owner(db) -> User:
    return User.objects.create_user(email="o@example.com", password="correct-horse-9")


@pytest.fixture
def other(db) -> User:
    return User.objects.create_user(email="p@example.com", password="correct-horse-9")


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _hbot(owner: User) -> Therapy:
    hbot = create_therapy_type(owner, "HBOT hypoxia-hyperoxia", HBOT)
    values = [
        {"parameter": "pressure", "value": "1.5", "unit": "[atm]"},
        {"parameter": "duration", "value": "60", "unit": "min"},
    ]
    return configure_therapy(owner, hbot, WEEKLY, START, values)


def test_nothing_is_seeded(db) -> None:
    for model in CATALOG_MODELS:
        assert model.objects.count() == 0, model.__name__


def test_parameter_has_no_default_or_range(owner) -> None:
    # scenario: therapeutics-management::no-default-dose-or-range
    fields = {f.name for f in TherapyParameter._meta.get_fields()}
    assert fields == {"id", "therapy_type", "name", "unit"}
    created = create_therapy_type(owner, "sauna", [{"name": "duration", "unit": "min"}])
    row = _client(owner).get("/api/protocols/therapy-types/").json()[0]
    assert row == {
        "id": created.pk,
        "name": "sauna",
        "parameters": [{"name": "duration", "unit": "min"}],
    }
    assert TherapyParameterValue.objects.count() == 0
    for extra in ("default", "min", "max", "range"):
        with pytest.raises(ValueError, match=f"unknown parameters key: {extra}"):
            create_therapy_type(
                owner, "x", [{"name": "duration", "unit": "min", extra: "1"}]
            )
    assert TherapyType.objects.count() == 1


def test_value_stored_with_its_unit(owner) -> None:
    # scenario: therapeutics-management::value-stored-with-its-unit
    therapy = _hbot(owner)
    stored = {v.parameter.name: (v.value, v.unit) for v in therapy.values.all()}
    assert stored == {
        "pressure": (Decimal("1.5"), "[atm]"),
        "duration": (Decimal("60"), "min"),
    }
    hbot = therapy.therapy_type
    for unit in ("", "   ", None):
        with pytest.raises(ValueError, match="the value of pressure needs a unit"):
            configure_therapy(
                owner,
                hbot,
                WEEKLY,
                START,
                [{"parameter": "pressure", "value": "1.5", "unit": unit}],
            )
    with pytest.raises(ValueError, match="needs a unit"):
        configure_therapy(
            owner, hbot, WEEKLY, START, [{"parameter": "pressure", "value": "1.5"}]
        )
    assert Therapy.objects.count() == 1
    assert TherapyParameterValue.objects.count() == 2


def test_db_refuses_value_without_unit(owner) -> None:
    value = _hbot(owner).values.first()
    with pytest.raises(IntegrityError), transaction.atomic():
        TherapyParameterValue.objects.filter(pk=value.pk).update(unit="")


def test_db_refuses_blank_names_and_units(owner) -> None:
    hbot = create_therapy_type(owner, "HBOT", HBOT)
    with pytest.raises(IntegrityError), transaction.atomic():
        TherapyType.objects.create(owner=owner, name="")
    for blank in ({"name": "", "unit": "min"}, {"name": "n", "unit": ""}):
        with pytest.raises(IntegrityError), transaction.atomic():
            TherapyParameter.objects.create(therapy_type=hbot, **blank)


def test_hbot_protocol_captured(owner) -> None:
    # scenario: therapeutics-management::hbot-protocol-captured
    client = _client(owner)
    body = {"name": "HBOT hypoxia-hyperoxia", "parameters": HBOT}
    r = client.post("/api/protocols/therapy-types/", body, format="json")
    assert r.status_code == 201, r.content
    cadence = {"mode": "days_of_week", "days_of_week": [1, 4]}
    configure = {
        "therapy_type": r.json()["id"],
        "cadence": cadence,
        "start_date": "2026-01-05",
        "values": [
            {"parameter": "pressure", "value": "1.5", "unit": "[atm]"},
            {"parameter": "duration", "value": "60", "unit": "min"},
        ],
    }
    r = client.post("/api/protocols/therapies/", configure, format="json")
    assert r.status_code == 201, r.content
    expected = {
        "id": r.json()["id"],
        "therapy_type": configure["therapy_type"],
        "therapy_type_name": "HBOT hypoxia-hyperoxia",
        "cadence": {**cadence, "times_per_day": 1, "interval_days": None},
        "start_date": "2026-01-05",
        "values": configure["values"],
    }
    assert r.json() == expected
    assert client.get(f"/api/protocols/therapies/{expected['id']}/").json() == expected
    assert client.get("/api/protocols/therapies/").json() == [expected]
    # The others are represented the same way: same tables, only rows differ.
    for name, parameters in (("red light", RED), ("cold plunge", COLD)):
        r = client.post(
            "/api/protocols/therapy-types/",
            {"name": name, "parameters": parameters},
            format="json",
        )
        assert r.status_code == 201, r.content
    assert TherapyType.objects.count() == 3


def test_parameters_differ_by_therapy(owner) -> None:
    # scenario: therapeutics-management::parameters-differ-by-therapy
    cold = create_therapy_type(owner, "cold plunge", COLD)
    red = create_therapy_type(owner, "red light", RED)
    listed = _client(owner).get("/api/protocols/therapy-types/").json()
    assert [t["parameters"] for t in listed] == [COLD, RED]
    with pytest.raises(ValueError, match="wavelength is not a parameter of this"):
        configure_therapy(
            owner,
            cold,
            WEEKLY,
            START,
            [{"parameter": "wavelength", "value": "1", "unit": "nm"}],
        )
    with pytest.raises(ValueError, match="temperature is not a parameter of this"):
        configure_therapy(
            owner,
            red,
            WEEKLY,
            START,
            [{"parameter": "temperature", "value": "1", "unit": "Cel"}],
        )
    # "duration" exists on both types as two separate rows.
    plunge = configure_therapy(
        owner,
        cold,
        WEEKLY,
        START,
        [{"parameter": "duration", "value": "1", "unit": "min"}],
    )
    assert plunge.values.get().parameter.therapy_type == cold
    assert Therapy.objects.count() == 1


def test_add_a_new_therapy(owner) -> None:
    # scenario: therapeutics-management::add-a-new-therapy
    new = create_therapy_type(
        owner, "a therapy added later", [{"name": "session length", "unit": "min"}]
    )
    therapy = configure_therapy(
        owner,
        new,
        Cadence(mode="interval", interval_days=7),
        START,
        [{"parameter": "session length", "value": "1", "unit": "min"}],
    )
    assert therapy.cadence == {
        "mode": "interval",
        "times_per_day": 1,
        "days_of_week": None,
        "interval_days": 7,
    }
    due = [e.due_date for e in generate_therapy_sessions(therapy, START, END)]
    assert due == [date(2026, 1, 5), date(2026, 1, 12)]


def test_session_logged(owner) -> None:
    # scenario: therapeutics-management::session-logged
    therapy = _hbot(owner)
    client = _client(owner)
    window = {"from": "2026-01-05", "to": "2026-01-18"}
    url = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    sessions = client.post(url, window, format="json").json()
    assert [s["due_date"] for s in sessions] == [
        "2026-01-05",
        "2026-01-08",
        "2026-01-12",
        "2026-01-15",
    ]
    for session, state in zip(sessions, ("done", "partial", "skipped", "missed")):
        r = client.post(
            f"/api/protocols/therapy-sessions/{session['id']}/state/",
            {"state": state},
            format="json",
        )
        assert r.status_code == 200, r.content
        assert r.json()["state"] == state and r.json()["state_set_at"]
    logged = TherapySessionEvent.objects.all()
    assert [e.state for e in logged] == ["done", "partial", "skipped", "missed"]
    assert all(e.state_set_by == owner and e.state_set_at for e in logged)
    listed = client.get(url).json()
    assert listed["count"] == 4
    assert [s["state"] for s in listed["results"]] == [e.state for e in logged]


def test_pending_session_has_no_state_and_generation_never_sets_one(owner) -> None:
    therapy = _hbot(owner)
    events = generate_therapy_sessions(therapy, START, END)
    assert len(events) == 4
    for e in TherapySessionEvent.objects.all():
        assert (e.state, e.state_set_by, e.state_set_at) == (None, None, None)
        assert (e.owner, e.occurrence_index) == (owner, 1)
    set_session_state(events[0], owner, "skipped")
    generate_therapy_sessions(therapy, START, END)
    assert TherapySessionEvent.objects.count() == 4
    states = [e.state for e in TherapySessionEvent.objects.all()]
    assert states == ["skipped", None, None, None]


def test_set_state_refusals(owner, other) -> None:
    event = generate_therapy_sessions(_hbot(owner), START, END)[0]
    with pytest.raises(PermissionError):
        set_session_state(event, other, "done")
    for bad in ("taken", "", None, 1):
        with pytest.raises(ValueError, match="state must be one of done, partial"):
            set_session_state(event, owner, bad)
    event.refresh_from_db()
    assert event.state is None
    r = _client(owner).post(
        f"/api/protocols/therapy-sessions/{event.pk}/state/", {"state": "taken"}
    )
    assert r.status_code == 400
    assert "state must be one of" in r.json()["detail"]


def test_db_refuses_state_without_actor(owner) -> None:
    event = generate_therapy_sessions(_hbot(owner), START, END)[0]
    with pytest.raises(IntegrityError), transaction.atomic():
        TherapySessionEvent.objects.filter(pk=event.pk).update(state="done")


def test_second_user_cannot_read_or_change(owner, other) -> None:
    therapy = _hbot(owner)
    event = generate_therapy_sessions(therapy, START, END)[0]
    client = _client(other)
    assert client.get("/api/protocols/therapy-types/").json() == []
    assert client.get("/api/protocols/therapies/").json() == []
    assert client.get(f"/api/protocols/therapies/{therapy.pk}/").status_code == 404
    sessions = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    assert client.get(sessions).status_code == 404
    window = {"from": "2026-02-01", "to": "2026-02-28"}
    assert client.post(sessions, window, format="json").status_code == 404
    state = f"/api/protocols/therapy-sessions/{event.pk}/state/"
    assert client.post(state, {"state": "done"}, format="json").status_code == 404
    body = {
        "therapy_type": therapy.therapy_type_id,
        "cadence": {"mode": "daily"},
        "start_date": "2026-01-05",
    }
    r = client.post("/api/protocols/therapies/", body, format="json")
    assert r.status_code == 400 and "therapy_type" in r.json()
    with pytest.raises(PermissionError):
        configure_therapy(other, therapy.therapy_type, WEEKLY, START, [])
    event.refresh_from_db()
    assert event.state is None
    assert Therapy.objects.count() == 1
    assert TherapySessionEvent.objects.count() == 4
    assert APIClient().get("/api/protocols/therapies/").status_code == 401


def test_same_type_name_is_private_per_owner(owner, other) -> None:
    create_therapy_type(owner, "sauna", [])
    create_therapy_type(other, " sauna ", [])
    with pytest.raises(ValueError, match="already have a therapy type"):
        create_therapy_type(owner, "sauna", [])
    assert TherapyType.objects.filter(name="sauna").count() == 2


def test_type_refusals(owner) -> None:
    unit = {"name": "duration", "unit": "min"}
    cases = [
        ("", [unit], "name is required"),
        (None, [unit], "name is required"),
        ("n" * 201, [unit], "name must be at most 200"),
        ("a\x00b", [unit], "without NUL"),
        ("x", "duration", "parameters must be a list"),
        ("x", ["duration"], "parameters must hold objects"),
        ("x", [{"name": "duration"}], "parameter unit is required"),
        ("x", [{"name": "duration", "unit": " "}], "parameter unit is required"),
        ("x", [{"unit": "min"}], "parameter name is required"),
        ("x", [{"name": "d", "unit": "u" * 101}], "unit must be at most 100"),
        ("x", [unit, unit], "parameter names must be unique"),
    ]
    for name, parameters, message in cases:
        with pytest.raises(ValueError, match=message):
            create_therapy_type(owner, name, parameters)
    assert TherapyType.objects.count() == 0
    assert TherapyParameter.objects.count() == 0
    create_therapy_type(owner, "n" * 200, [{"name": "d", "unit": "u" * 100}])


def test_value_refusals(owner) -> None:
    hbot = create_therapy_type(owner, "HBOT", HBOT)
    ok = {"parameter": "pressure", "value": "1.5", "unit": "[atm]"}
    cases = [
        ("pressure", "values must be a list"),
        (["pressure"], "values must hold objects"),
        ([{**ok, "source": "x"}], "unknown values key: source"),
        ([{"value": "1", "unit": "min"}], "parameter is required"),
        ([ok, ok], "pressure has more than one value"),
        ([{**ok, "unit": "bar"}], r"the unit of pressure must be \[atm\]"),
        ([{**ok, "value": 1.5}], "value must be a plain decimal"),
        ([{**ok, "value": "1e3"}], "value must be a plain decimal"),
        ([{**ok, "value": "+1"}], "value must be a plain decimal"),
        ([{**ok, "value": "--1"}], "value must be a plain decimal"),
        ([{**ok, "value": "-"}], "value must be a plain decimal"),
        ([{**ok, "value": "- 1"}], "value must be a plain decimal"),
        ([{**ok, "value": "-.5"}], "value must be a plain decimal"),
        ([{**ok, "value": "-" + "1" * 21}], "value must be a plain decimal"),
        ([{**ok, "value": "-0.00000000001"}], "value must be a plain decimal"),
        ([{**ok, "value": "1" * 31}], "value must be a plain decimal"),
        ([{**ok, "value": "1" * 5000}], "value must be a plain decimal"),
        ([{**ok, "value": "1" * 21}], "value must be a plain decimal"),
        ([{**ok, "value": "0.00000000001"}], "value must be a plain decimal"),
    ]
    for values, message in cases:
        with pytest.raises(ValueError, match=message):
            configure_therapy(owner, hbot, WEEKLY, START, values)
    assert Therapy.objects.count() == 0
    msg = "value must be a plain decimal"
    edge = "1" * 19 + "." + "1" * 10
    therapy = write_wide(
        lambda: configure_therapy(
            owner,
            hbot,
            WEEKLY,
            START,
            [{**ok, "value": f" {edge} ", "unit": " [atm] "}],
        ),
        edge,
        msg,
    )
    if therapy is not None:
        value = therapy.values.get()
        assert value.value == Decimal(edge)
        assert value.unit == "[atm]"
    whole = write_wide(
        lambda: configure_therapy(
            owner, hbot, WEEKLY, START, [{**ok, "value": "1" * 20}]
        ),
        "1" * 20,
        msg,
    )
    if whole is not None:
        assert whole.values.get().value == Decimal("1" * 20)
    widest = "-" + "1" * 20 + "." + "1" * 10
    low = write_wide(
        lambda: configure_therapy(
            owner, hbot, WEEKLY, START, [{**ok, "value": widest}]
        ),
        widest,
        msg,
    )
    if low is not None:
        assert low.values.get().value == Decimal(widest)


def test_value_of_15_digits_is_stored_exactly_on_every_engine(owner) -> None:
    hbot = create_therapy_type(owner, "HBOT", HBOT)
    exact = "-12345.1234567890"
    therapy = configure_therapy(
        owner,
        hbot,
        WEEKLY,
        START,
        [{"parameter": "pressure", "value": exact, "unit": "[atm]"}],
    )
    assert therapy.values.get().value == Decimal(exact)


def test_value_wider_than_the_engine_is_refused_not_rounded(owner) -> None:
    hbot = create_therapy_type(owner, "HBOT", HBOT)
    wide = "1" * 16 + ".1"
    body = [{"parameter": "pressure", "value": wide, "unit": "[atm]"}]
    result = write_wide(
        lambda: configure_therapy(owner, hbot, WEEKLY, START, body),
        wide,
        "value must be a plain decimal",
    )
    if result is None:
        assert not Therapy.objects.exists()
    else:
        assert result.values.get().value == Decimal(wide)


def test_negative_value_is_stored(owner) -> None:
    # No sign limit: a floor of 0 would be a range without a source (Q209).
    cold = create_therapy_type(owner, "cold chamber", COLD)
    body = {
        "therapy_type": cold.pk,
        "cadence": {"mode": "daily"},
        "start_date": "2026-01-05",
        "values": [{"parameter": "temperature", "value": "-1.5", "unit": "Cel"}],
    }
    r = _client(owner).post("/api/protocols/therapies/", body, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["values"] == body["values"]
    stored = TherapyParameterValue.objects.get()
    assert (stored.value, stored.unit) == (Decimal("-1.5"), "Cel")


def test_sessions_are_not_created_beyond_the_horizon(owner) -> None:
    today = timezone.localdate()
    therapy = configure_therapy(
        owner, create_therapy_type(owner, "sauna", []), Cadence(mode="daily"), today, []
    )
    horizon = today + timedelta(days=SESSION_HORIZON_DAYS)
    late = horizon + timedelta(days=1)
    with pytest.raises(ValueError, match=f"up to {SESSION_HORIZON_DAYS} days ahead"):
        generate_therapy_sessions(therapy, horizon, late)
    url = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    window = {"from": horizon.isoformat(), "to": late.isoformat()}
    r = _client(owner).post(url, window, format="json")
    assert r.status_code == 400 and "days ahead" in r.json()["detail"]
    far = {"from": "9000-01-01", "to": "9000-01-02"}
    assert _client(owner).post(url, far, format="json").status_code == 400
    assert TherapySessionEvent.objects.count() == 0
    last = generate_therapy_sessions(therapy, horizon, horizon)
    assert [e.due_date for e in last] == [horizon]


def test_sessions_are_not_created_before_the_past_limit(owner) -> None:
    old = date(2000, 1, 1)
    therapy = configure_therapy(
        owner, create_therapy_type(owner, "sauna", []), Cadence(mode="daily"), old, []
    )
    earliest = TODAY - timedelta(days=SESSION_PAST_DAYS)
    before = earliest - timedelta(days=1)
    with pytest.raises(ValueError, match=f"up to {SESSION_PAST_DAYS} days back"):
        generate_therapy_sessions(therapy, before, earliest)
    url = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    for start, end in ((before, earliest), (date(1, 1, 1), date(1, 1, 2)), (old, old)):
        window = {"from": start.isoformat(), "to": end.isoformat()}
        r = _client(owner).post(url, window, format="json")
        assert r.status_code == 400 and "days back" in r.json()["detail"], r.content
    assert TherapySessionEvent.objects.count() == 0
    first = generate_therapy_sessions(therapy, earliest, earliest)
    assert [e.due_date for e in first] == [earliest]


def test_sessions_per_therapy_are_capped(owner, monkeypatch) -> None:
    monkeypatch.setattr(therapy_services, "MAX_SESSIONS_PER_THERAPY", 5)
    therapy = _hbot(owner)
    assert len(generate_therapy_sessions(therapy, START, END)) == 4
    later = (END + timedelta(days=1), END + timedelta(days=7))  # two more due days
    with pytest.raises(ValueError, match="can store at most 5 sessions"):
        generate_therapy_sessions(therapy, *later)
    url = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    window = {"from": later[0].isoformat(), "to": later[1].isoformat()}
    r = _client(owner).post(url, window, format="json")
    assert r.status_code == 400 and "at most 5 sessions" in r.json()["detail"]
    assert TherapySessionEvent.objects.count() == 4
    # Asking again for sessions that already exist is not refused, and one more fits.
    assert len(generate_therapy_sessions(therapy, START, END)) == 4
    one = END + timedelta(days=1)  # a Monday
    assert len(generate_therapy_sessions(therapy, one, one)) == 1
    assert TherapySessionEvent.objects.count() == 5


def test_types_parameters_and_therapies_per_user_are_capped(
    owner, other, monkeypatch
) -> None:
    monkeypatch.setattr(therapy_services, "MAX_THERAPY_TYPES_PER_USER", 1)
    monkeypatch.setattr(therapy_services, "MAX_THERAPIES_PER_USER", 2)
    monkeypatch.setattr(therapy_services, "MAX_PARAMETERS_PER_TYPE", 2)
    three = [{"name": f"p{i}", "unit": "min"} for i in range(3)]
    with pytest.raises(ValueError, match="at most 2 parameters"):
        create_therapy_type(owner, "sauna", three)
    sauna = create_therapy_type(owner, "sauna", three[:2])
    client = _client(owner)
    r = client.post("/api/protocols/therapy-types/", {"name": "x"}, format="json")
    assert r.status_code == 400 and "at most 1 therapy types" in r.json()["detail"]
    body = {
        "therapy_type": sauna.pk,
        "cadence": {"mode": "daily"},
        "start_date": "2026-01-05",
    }
    codes = [
        client.post("/api/protocols/therapies/", body, format="json").status_code
        for _ in range(3)
    ]
    assert codes == [201, 201, 400]
    with pytest.raises(ValueError, match="at most 2 therapies"):
        configure_therapy(owner, sauna, WEEKLY, START, [])
    assert (TherapyType.objects.count(), Therapy.objects.count()) == (1, 2)
    # The caps count each user's own rows.
    _hbot(other)
    assert Therapy.objects.filter(owner=other).count() == 1


def test_sessions_are_listed_in_pages(owner) -> None:
    therapy = _hbot(owner)
    generate_therapy_sessions(therapy, START, END)
    client = _client(owner)
    url = f"/api/protocols/therapies/{therapy.pk}/sessions/"
    first = client.get(url, {"page_size": 3}).json()
    assert (first["count"], len(first["results"])) == (4, 3)
    assert first["previous"] is None and first["next"]
    second = client.get(url, {"page_size": 3, "page": 2}).json()
    assert [s["due_date"] for s in second["results"]] == ["2026-01-15"]
    assert second["next"] is None
    assert TherapySessionPagination.page_size == 100
    assert TherapySessionPagination.max_page_size == 500


def test_session_creation_is_rate_limited_per_user(owner, other, monkeypatch) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["therapy_sessions"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "therapy_sessions": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    url = f"/api/protocols/therapies/{_hbot(owner).pk}/sessions/"
    window = {"from": "2026-01-05", "to": "2026-01-18"}
    codes = [client.post(url, window, format="json").status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert TherapySessionEvent.objects.count() == 4
    # Reading is not charged to the creation limit, and each user has their own count.
    assert client.get(url).status_code == 200
    mine = f"/api/protocols/therapies/{_hbot(other).pk}/sessions/"
    assert _client(other).post(mine, window, format="json").status_code == 200


def test_api_refusals(owner) -> None:
    client = _client(owner)
    types = "/api/protocols/therapy-types/"
    assert client.post(types, ["x"], format="json").status_code == 400
    r = client.post(types, {"name": "sauna", "parameters": [{}]}, format="json")
    assert r.json() == {"detail": "parameter name is required"}
    type_id = client.post(types, {"name": "sauna"}, format="json").json()["id"]
    therapies = "/api/protocols/therapies/"
    good = {
        "therapy_type": type_id,
        "cadence": {"mode": "daily"},
        "start_date": "2026-01-05",
    }
    cases = [
        ({**good, "start_date": "soon"}, "start_date"),
        ({**good, "start_date": 5}, "start_date"),
        ({**good, "therapy_type": "1"}, "therapy_type"),
        ({**good, "therapy_type": True}, "therapy_type"),
        ({**good, "therapy_type": type_id + 1}, "therapy_type"),
        ({**good, "cadence": {"mode": "hourly"}}, "detail"),
        ({**good, "cadence": None}, "detail"),
        (
            {**good, "values": [{"parameter": "heat", "value": "1", "unit": "Cel"}]},
            "detail",
        ),
    ]
    for body, key in cases:
        r = client.post(therapies, body, format="json")
        assert r.status_code == 400 and list(r.json()) == [key], r.content
    assert Therapy.objects.count() == 0
    r = client.post(therapies, good, format="json")
    assert r.status_code == 201 and r.json()["values"] == []
    sessions = f"{therapies}{r.json()['id']}/sessions/"
    for window, key in (
        ({"from": "x", "to": "2026-01-18"}, "from"),
        ({"from": "2026-01-05"}, "to"),
        ({"from": "2026-01-01", "to": "2027-06-01"}, "detail"),
    ):
        r = client.post(sessions, window, format="json")
        assert r.status_code == 400 and list(r.json()) == [key], r.content
    assert TherapySessionEvent.objects.count() == 0
    r = client.post(sessions, {"from": "2026-01-05", "to": "2026-01-06"}, format="json")
    assert [(s["due_date"], s["state"], s["state_set_at"]) for s in r.json()] == [
        ("2026-01-05", None, None),
        ("2026-01-06", None, None),
    ]


def test_account_erasure_deletes_therapy_rows(owner) -> None:
    therapy = _hbot(owner)
    set_session_state(generate_therapy_sessions(therapy, START, END)[0], owner, "done")
    body = {"choice": "delete_everything", "confirm": True}
    r = _client(owner).post("/api/auth/me/erase/", body, format="json")
    assert r.status_code == 200, r.content
    for model in CATALOG_MODELS:
        assert model.objects.count() == 0, model.__name__
