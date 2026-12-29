# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only daily intake schedule for one owner and day (M04 TG-e part 1).

Nothing here writes: a state is only ever set by `protocols.intake.set_intake_state`. The
dose is copied from the version snapshot; absent in the snapshot, it stays empty. The slot is
the snapshot's own `schedule` text (Q162); nothing is invented. A reminder is data for the
app to show: nothing is pushed or mailed (Q144).
"""

from datetime import date
from typing import Any

from django.contrib.auth.models import AbstractBaseUser

from .facets import is_per_weight
from .models import IntakeEvent

UNSCHEDULED = ""


def _dose(item: dict[str, Any]) -> dict[str, Any]:
    """Dose as stored. A per-weight item has no absolute dose: none is derived from it."""
    dose: dict[str, Any] = {
        "amount": item.get("amount", ""),
        "unit": item.get("unit", ""),
        "basis": item.get("basis", "absolute"),
        "provenance": item.get("provenance", ""),
        "provenance_source": item.get("provenance_source", ""),
    }
    if is_per_weight(dose):
        dose["absolute_dose"] = None
    return dose


def _row(event: IntakeEvent) -> dict[str, Any]:
    item = event.version.snapshot["interventions"][int(event.intervention_key)]
    return {
        "id": event.pk,
        "protocol": event.protocol_id,
        "intervention_key": event.intervention_key,
        "intervention": item["name"],
        "occurrence_index": event.occurrence_index,
        "dose": _dose(item),
        "slot": item.get("schedule", UNSCHEDULED),
        "state": event.state,
    }


def _sort_key(row: dict[str, Any]) -> tuple[Any, ...]:
    # A named slot sorts before the unscheduled bucket; ties broken by stable ids.
    return (
        row["slot"] == UNSCHEDULED,
        row["slot"],
        row["intervention"],
        row["protocol"],
        int(row["intervention_key"]),
        row["occurrence_index"],
        row["id"],
    )


def _reminder(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "event_id": row["id"],
        "intervention": row["intervention"],
        "slot": row["slot"],
        "message": f"{row['intervention']} is due and not marked yet.",
    }


def daily_intake_schedule(owner: AbstractBaseUser, day: date) -> dict[str, Any]:
    """Due intakes of `owner` on `day`, grouped by slot, plus a reminder per unmarked one."""
    events = IntakeEvent.objects.filter(owner=owner, due_date=day).select_related(
        "version"
    )
    rows = sorted((_row(e) for e in events), key=_sort_key)
    groups: list[dict[str, Any]] = []
    for row in rows:
        if not groups or groups[-1]["slot"] != row["slot"]:
            groups.append({"slot": row["slot"], "intakes": []})
        groups[-1]["intakes"].append(row)
    return {
        "date": day.isoformat(),
        "groups": groups,
        "reminders": [_reminder(r) for r in rows if r["state"] is None],
    }
