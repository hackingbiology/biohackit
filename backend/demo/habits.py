# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The habits of a synthetic persona (x05 b3c2b): its nutrition plan with the logged days,
its exercise profile with the marked sessions, and its therapies with their sessions,
written through the same services as the API.

A state is set only where the file gives one, and only this loader dates a mark in the
past. The services refuse a day more than MAX_WINDOW_DAYS back: such a day is left out and
counted, the limit is never bypassed. A due exercise session is computed on read, so only
marked ones are stored; therapy sessions are rows, so the unmarked ones of the load day and
of the PENDING_DAYS after it are made here. A therapy has no setting. The shape of the file
and its dates were checked by tools/demo/check_dataset.py.
"""

from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from django.utils import timezone

from accounts.models import User
from core.cadence import MAX_WINDOW_DAYS, Cadence, due_events
from protocols import exercise, nutrition, therapy
from protocols.models import (
    ExerciseProfile,
    ExerciseSessionEvent,
    NutritionAdherence,
    NutritionPlan,
    Therapy,
    TherapySessionEvent,
    TherapyType,
)

from .load_common import (
    BATCH,
    PENDING_DAYS,
    LoadError,
    LoadSummary,
    Persona,
    noon,
    provenance_row,
    vouch,
)

Block = Mapping[str, Any]
# One due occurrence: its day and its number within the day.
Due = tuple[date, int]


def clear_habits(user: User) -> None:
    """Remove the nutrition, exercise and therapy records; a therapy before its type."""
    NutritionAdherence.objects.filter(owner=user).delete()
    NutritionPlan.objects.filter(owner=user).delete()
    ExerciseSessionEvent.objects.filter(owner=user).delete()
    ExerciseProfile.objects.filter(owner=user).delete()
    Therapy.objects.filter(owner=user).delete()
    TherapyType.objects.filter(owner=user).delete()


def load_habits(user: User, persona: Persona, summary: LoadSummary) -> None:
    parts = {
        "nutrition": _load_nutrition,
        "exercise": _load_exercise,
        "therapy_sessions": _load_therapies,
    }
    for part, load in parts.items():
        if part not in persona:
            continue
        try:
            load(user, persona[part], summary)
        except ValueError as exc:
            raise LoadError(f"{persona['id']}: {part} cannot be stored: {exc}") from exc


def _body(node: Block) -> dict[str, Any]:
    """What the service is given: the object of the file without its provenance."""
    return {key: value for key, value in node.items() if key != "provenance"}


def _span(run: Block) -> tuple[date, date]:
    first, last = (date.fromisoformat(run[key]) for key in ("first_date", "last_date"))
    if last >= timezone.localdate():
        raise ValueError("the days of the file must end before the load day")
    return first, last


def _recent(due: Sequence[Due], what: str, summary: LoadSummary) -> list[Due]:
    """The occurrences the services accept; the days of the others are counted."""
    earliest = timezone.localdate() - timedelta(days=MAX_WINDOW_DAYS)
    old = {day for day, _ in due if day < earliest}
    if old:
        summary.left_out[what] += len(old)
    return [pair for pair in due if pair[0] >= earliest]


def _load_nutrition(user: User, node: Block, summary: LoadSummary) -> None:
    plan = nutrition.save_plan(user, _body(node["plan"]))
    provenance_row(node["plan"]["provenance"], nutrition_plan=plan).save()
    summary.habits["nutrition plans"] += 1
    for run in node["days"]:
        first, last = _span(run)
        if run["state"] is None:
            continue
        days = [(first + timedelta(days=i), 1) for i in range((last - first).days + 1)]
        rows = []
        for day, _ in _recent(days, "nutrition days", summary):
            row = nutrition.set_adherence(user, day, run["state"], None)
            row.state_set_at = noon(day)
            rows.append(row)
        NutritionAdherence.objects.bulk_update(rows, ["state_set_at"], BATCH)
        summary.habits["nutrition days"] += vouch(
            "nutrition_day", rows, run["provenance"]
        )


def _load_exercise(user: User, node: Block, summary: LoadSummary) -> None:
    body = _body(node["profile"])
    profile = exercise.save_profile(user, body)
    provenance_row(node["profile"]["provenance"], exercise_profile=profile).save()
    summary.habits["exercise profiles"] += 1
    start = date.fromisoformat(body["start_date"])
    for run in node["sessions"]:
        kind = run["kind"]
        cadence = Cadence.from_dict(body[f"{kind}_cadence"])
        due = due_events(cadence, start, *_span(run))
        if run["state"] is None:
            continue
        rows = []
        for day, index in _recent(due, "exercise days", summary):
            key = (day, kind, index)
            row = exercise.set_session_state(user, key, run["state"], None)
            row.state_set_at = noon(day)
            rows.append(row)
        ExerciseSessionEvent.objects.bulk_update(rows, ["state_set_at"], BATCH)
        summary.habits["exercise sessions"] += vouch(
            "exercise_session", rows, run["provenance"]
        )


def _load_therapies(user: User, nodes: Sequence[Block], summary: LoadSummary) -> None:
    for node in nodes:
        _load_therapy(user, node, summary)


def _load_therapy(user: User, node: Block, summary: LoadSummary) -> None:
    cadence = Cadence.from_dict(node["cadence"])
    start = date.fromisoformat(node["start_date"])
    therapy_type = therapy.create_therapy_type(user, node["name"], [])
    stored = therapy.configure_therapy(user, therapy_type, cadence, start, [])
    provenance_row(node["provenance"], therapy=stored).save()
    summary.habits["therapies"] += 1
    for run in node["runs"]:
        due = due_events(cadence, start, *_span(run))
        kept = _recent(due, "therapy days", summary)
        if not kept:
            continue
        events = therapy.generate_therapy_sessions(stored, kept[0][0], kept[-1][0])
        _mark(user, events, run["state"])
        summary.habits["therapy sessions"] += vouch(
            "therapy_session", events, run["provenance"]
        )
    today = timezone.localdate()
    pending = therapy.generate_therapy_sessions(
        stored, today, today + timedelta(days=PENDING_DAYS)
    )
    summary.habits["therapy sessions"] += vouch(
        "therapy_session", pending, node["provenance"]
    )


def _mark(user: User, events: Sequence[TherapySessionEvent], state: str | None) -> None:
    if state is None:
        return
    for event in events:
        therapy.set_session_state(event, user, state)
        event.state_set_at = noon(event.due_date)
    TherapySessionEvent.objects.bulk_update(events, ["state_set_at"], BATCH)
