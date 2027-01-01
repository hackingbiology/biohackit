# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The intakes of one owner and day, computed (M05 design 3.2, D1 and D2), and their marks.

What is due comes from the protocol version in effect on the day and from the typed
schedule of each intervention in its snapshot: nothing is generated, and reading writes
nothing. Only marks are stored; a stored row without a state is ignored. An intervention
without a typed schedule, or taken only when needed, is never due.

A mark whose intake is no longer due, because the plan changed on the same day, stays
listed with the dose it was made for (Q3773).
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from typing import Any, NamedTuple

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from core.cadence import Cadence, due_events

from .intake import set_intake_state
from .models import IntakeEvent, Protocol, ProtocolVersion
from .nutrition import _check_day
from .therapy import _lock_owner
from .timeline import first_day, is_active_day, version_on


class IntakeAddress(NamedTuple):
    """What names one intake; `version` is the number of the version (Q3772) and `key`
    the position of the intervention in its snapshot."""

    protocol: int
    version: int
    key: int
    day: date
    occurrence: int

    @property
    def url(self) -> str:
        return (
            f"/api/daily-log/intakes/{self.protocol}/{self.version}/{self.key}"
            f"/{self.day.isoformat()}/{self.occurrence}/"
        )


@dataclass(frozen=True)
class Intake:
    """One intake of a day: due, marked, or both. `mark` is None until it is marked."""

    version: ProtocolVersion
    key: int
    day: date
    occurrence: int
    mark: IntakeEvent | None = None

    @property
    def address(self) -> IntakeAddress:
        return IntakeAddress(
            self.version.protocol_id,
            self.version.number,
            self.key,
            self.day,
            self.occurrence,
        )

    @property
    def item(self) -> dict[str, Any]:
        """The intervention as it is in the version the intake belongs to."""
        found: dict[str, Any] = self.version.snapshot["interventions"][self.key]
        return found


def _due(protocol: Protocol, day: date) -> Iterator[Intake]:
    versions = list(protocol.versions.all())
    since = protocol.in_effect_since
    first = first_day(versions, since, protocol.tracked_since)
    version = version_on(versions, since, day)
    if first is None or version is None or day < first:
        return
    if not is_active_day(versions, since, day):
        return
    for key, item in enumerate(version.snapshot["interventions"]):
        if "cadence" not in item:
            continue
        start = item.get("cadence_start")
        counted_from = first if start is None else date.fromisoformat(start)
        cadence = Cadence.from_dict(item["cadence"])
        for _, occurrence in due_events(cadence, counted_from, day, day):
            yield Intake(version, key, day, occurrence)


def _marked(owner: AbstractBaseUser, day: date) -> Iterator[Intake]:
    events = IntakeEvent.objects.filter(
        owner_id=owner.pk, due_date=day, state__isnull=False
    ).select_related("version")
    for event in events:
        yield Intake(
            event.version,
            int(event.intervention_key),
            day,
            event.occurrence_index,
            event,
        )


def intakes_on(owner: AbstractBaseUser, day: date) -> list[Intake]:
    """The intakes due on `day` and those marked on it, each once, in no stated order.
    Three queries, whatever the number of protocols, versions and intakes."""
    protocols = Protocol.objects.filter(owner_id=owner.pk).prefetch_related("versions")
    due = {
        intake.address: intake
        for protocol in protocols
        for intake in _due(protocol, day)
    }
    marked = {intake.address: intake for intake in _marked(owner, day)}
    return list({**due, **marked}.values())


def _listed(owner: AbstractBaseUser, address: IntakeAddress) -> Intake:
    """The intake at `address`; LookupError when it is neither due nor marked."""
    for intake in intakes_on(owner, address.day):
        if intake.address == address:
            return intake
    raise LookupError("no such intake is due or marked")


def _row_to_mark(owner: AbstractBaseUser, intake: Intake) -> IntakeEvent:
    """The stored row of the intake, also one without a state, or a new one."""
    if intake.mark is not None:
        return intake.mark
    names = {
        "version": intake.version,
        "intervention_key": str(intake.key),
        "due_date": intake.day,
        "occurrence_index": intake.occurrence,
    }
    stored = IntakeEvent.objects.filter(**names).first()
    return stored or IntakeEvent(
        owner_id=owner.pk, protocol_id=intake.version.protocol_id, **names
    )


def mark_intake(
    owner: AbstractBaseUser,
    address: IntakeAddress,
    state: Any,
    amount: Any,
    unit: Any,
) -> IntakeEvent:
    """Store the owner's mark of one intake, or change it. Raises ValueError for a day
    out of bounds or a wrong mark, and LookupError when the intake is neither due nor
    marked; nothing is stored then."""
    _check_day(address.day)
    with transaction.atomic():
        _lock_owner(owner)
        row = _row_to_mark(owner, _listed(owner, address))
        return set_intake_state(row, owner, state, amount, unit)


def clear_intake(owner: AbstractBaseUser, address: IntakeAddress) -> None:
    """Remove the owner's mark, so the intake has no state again; an intake that is due
    and not marked stays as it is. Raises like `mark_intake`."""
    _check_day(address.day)
    with transaction.atomic():
        _lock_owner(owner)
        mark = _listed(owner, address).mark
        if mark is not None:
            mark.delete()
