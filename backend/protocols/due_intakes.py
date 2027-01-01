# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The intakes of one owner and day, computed (M05 design 3.2, D1 and D2), and their marks.

What is due comes from the protocol version in effect on the day and from the typed
schedule of each intervention in its snapshot: nothing is generated, and reading writes
nothing. Only marks are stored; a stored row without a state is ignored. An intervention
without a typed schedule, or taken only when needed, is never due. The first kind is named
apart, so that it is not silently missing; the second waits for its own records (M05 a11).

When the plan changes during a day, a mark answers the same intake of the version in
effect: same protocol, name, order among the items with that name, and occurrence. It is
shown once, at its own address and with the dose it was made for, and is not asked again. A
mark that answers nothing stays listed as made before the change.

A group of intakes is marked with one action (`mark_group`), which gives all its marks one
moment; `clear_group` undoes it by that moment, so a mark changed later stays (M05 a12).
"""

from collections import Counter
from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Any, NamedTuple

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.db.models import QuerySet

from core.cadence import Cadence, due_events
from substances.models import normalise_name

from .intake import set_all_done, set_intake_state
from .models import IntakeEvent, Protocol, ProtocolVersion
from .nutrition import _check_day
from .therapy import _lock_owner
from .timeline import first_day, is_active, version_on, versions_of_day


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


class SameIntake(NamedTuple):
    """What two intakes of one day share when they are one intake in two versions; `nth`
    is the order of the item among those of its version with the same name."""

    protocol: int
    name: str
    nth: int
    occurrence: int


class AlreadyMarkedError(Exception):
    """The same intake has a mark under another version of the day, at `address`."""

    def __init__(self, address: IntakeAddress) -> None:
        super().__init__("this intake is already marked on this day")
        self.address = address


@dataclass(frozen=True)
class Intake:
    """One intake of a day: due, marked, or both. `mark` is None until it is marked.
    `before_change`: marked under an earlier version, and not asked by the one in effect."""

    version: ProtocolVersion
    key: int
    day: date
    occurrence: int
    mark: IntakeEvent | None = None
    before_change: bool = False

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


@dataclass(frozen=True)
class Unscheduled:
    """An intervention of the version in effect with no typed schedule: it is never due."""

    protocol: Protocol
    key: int
    item: dict[str, Any]


@dataclass(frozen=True)
class IntakeDay:
    """The intakes of a day, each once and in no stated order, and the interventions that
    have no schedule, by protocol and position. `has_schedule`: an active protocol holds a
    typed schedule, also when nothing is due on the day."""

    intakes: list[Intake]
    no_schedule: list[Unscheduled]
    has_schedule: bool


def _protocols(owner: AbstractBaseUser) -> QuerySet[Protocol]:
    return Protocol.objects.filter(owner_id=owner.pk).prefetch_related("versions")


def _active_since(
    protocol: Protocol, version: ProtocolVersion, day: date
) -> date | None:
    """The first day of the protocol; None when `version` asks nothing on `day`, because
    it is not active or the day is before the first one."""
    versions = list(protocol.versions.all())
    first = first_day(versions, protocol.in_effect_since, protocol.tracked_since)
    if first is None or day < first or not is_active(version):
        return None
    return first


def _planned(
    protocol: Protocol, version: ProtocolVersion, day: date
) -> Iterator[Intake]:
    """The intakes that `version` asks on `day`; none when it is not active."""
    first = _active_since(protocol, version, day)
    if first is None:
        return
    for key, item in enumerate(version.snapshot["interventions"]):
        if "cadence" not in item:
            continue
        start = item.get("cadence_start")
        counted_from = first if start is None else date.fromisoformat(start)
        cadence = Cadence.from_dict(item["cadence"])
        for _, occurrence in due_events(cadence, counted_from, day, day):
            yield Intake(version, key, day, occurrence)


def _marked(owner: AbstractBaseUser, day: date) -> list[Intake]:
    """The marks of `day`, those of the newest version first."""
    events = (
        IntakeEvent.objects.filter(owner_id=owner.pk, due_date=day)
        .filter(state__isnull=False)
        .select_related("version")
        .order_by("-version__number", "pk")
    )
    return [
        Intake(
            event.version,
            int(event.intervention_key),
            day,
            event.occurrence_index,
            event,
        )
        for event in events
    ]


def _names(version: ProtocolVersion) -> list[tuple[str, int]]:
    """For each item of the version, its name and its order among the equal names."""
    seen: Counter[str] = Counter()
    names = []
    for item in version.snapshot["interventions"]:
        name = normalise_name(item["name"])
        seen[name] += 1
        names.append((name, seen[name]))
    return names


def _same(intakes: Iterable[Intake]) -> dict[IntakeAddress, SameIntake]:
    """What each intake shares with the same one in another version, by address."""
    names: dict[int, list[tuple[str, int]]] = {}
    found = {}
    for intake in intakes:
        version = intake.version
        if version.pk not in names:
            names[version.pk] = _names(version)
        name, nth = names[version.pk][intake.key]
        found[intake.address] = SameIntake(
            version.protocol_id, name, nth, intake.occurrence
        )
    return found


def intake_day(owner: AbstractBaseUser, day: date) -> IntakeDay:
    """The intakes due on `day` and those marked on it, and what has no schedule on it.
    Three queries, whatever the number of protocols, versions and intakes."""
    due: list[Intake] = []
    active: list[tuple[Protocol, list[dict[str, Any]]]] = []
    in_effect: dict[int, int] = {}
    for protocol in _protocols(owner):
        versions = list(protocol.versions.all())
        version = version_on(versions, protocol.in_effect_since, day)
        if version is not None:
            in_effect[protocol.pk] = version.number
            due.extend(_planned(protocol, version, day))
            if _active_since(protocol, version, day) is not None:
                active.append((protocol, version.snapshot["interventions"]))
    marked = _marked(owner, day)
    same = _same([*due, *marked])
    unmarked = {same[intake.address]: intake for intake in due}
    listed = []
    for intake in marked:
        answers = unmarked.pop(same[intake.address], None) is not None
        earlier = intake.version.number < in_effect.get(intake.version.protocol_id, 0)
        listed.append(replace(intake, before_change=earlier and not answers))
    return IntakeDay(
        intakes=[*listed, *unmarked.values()],
        no_schedule=_without_schedule(active),
        has_schedule=any("cadence" in item for _, items in active for item in items),
    )


def _without_schedule(
    active: list[tuple[Protocol, list[dict[str, Any]]]],
) -> list[Unscheduled]:
    """One taken only when needed has no schedule to add, so it is left out."""
    return [
        Unscheduled(protocol, key, item)
        for protocol, items in sorted(active, key=lambda pair: pair[0].pk)
        for key, item in enumerate(items)
        if "cadence" not in item and "as_needed" not in item
    ]


def _listed(owner: AbstractBaseUser, address: IntakeAddress) -> Intake | None:
    """The intake at `address`, or None when the day does not list it."""
    for intake in intake_day(owner, address.day).intakes:
        if intake.address == address:
            return intake
    return None


def _asked_on(
    owner: AbstractBaseUser, day: date, addresses: Collection[IntakeAddress]
) -> dict[IntakeAddress, IntakeAddress | None]:
    """Those of `addresses` that a version of `day` asks for, or did before the plan
    changed, each with where the same intake is already marked, or None."""
    protocols = {address.protocol for address in addresses}
    planned = [
        intake
        for protocol in _protocols(owner)
        if protocol.pk in protocols
        for version in versions_of_day(
            list(protocol.versions.all()), protocol.in_effect_since, day
        )
        for intake in _planned(protocol, version, day)
        if intake.address in addresses
    ]
    if not planned:
        return {}
    marked = _marked(owner, day)
    same = _same([*planned, *marked])
    marks: dict[SameIntake, IntakeAddress] = {}
    for intake in marked:
        marks.setdefault(same[intake.address], intake.address)
    return {intake.address: marks.get(same[intake.address]) for intake in planned}


def _to_mark(owner: AbstractBaseUser, address: IntakeAddress) -> Intake:
    intake = _listed(owner, address)
    if intake is not None:
        return intake
    elsewhere = _asked_on(owner, address.day, {address}).get(address)
    if elsewhere is not None:
        raise AlreadyMarkedError(elsewhere)
    raise LookupError("no such intake is due or marked")


def _rows_to_mark(
    owner: AbstractBaseUser, day: date, intakes: list[Intake]
) -> list[IntakeEvent]:
    """The row of each unmarked intake of `day`: the one stored without a state, or a new
    one. One query, whatever the number of intakes."""
    stored = {
        (event.version_id, event.intervention_key, event.occurrence_index): event
        for event in IntakeEvent.objects.filter(
            owner_id=owner.pk, due_date=day, state__isnull=True
        )
    }
    return [
        stored.get((intake.version.pk, str(intake.key), intake.occurrence))
        or IntakeEvent(
            owner_id=owner.pk,
            protocol_id=intake.version.protocol_id,
            version=intake.version,
            intervention_key=str(intake.key),
            due_date=day,
            occurrence_index=intake.occurrence,
        )
        for intake in intakes
    ]


def mark_intake(
    owner: AbstractBaseUser,
    address: IntakeAddress,
    state: Any,
    amount: Any,
    unit: Any,
) -> IntakeEvent:
    """Store the owner's mark of one intake, or change it. Raises ValueError for a day
    out of bounds or a wrong mark, AlreadyMarkedError when the same intake is marked
    under another version of the day, and LookupError when it is neither due nor marked;
    nothing is stored then."""
    _check_day(address.day)
    with transaction.atomic():
        _lock_owner(owner)
        intake = _to_mark(owner, address)
        row = intake.mark or _rows_to_mark(owner, address.day, [intake])[0]
        return set_intake_state(row, owner, state, amount, unit)


def change_mark(
    owner: AbstractBaseUser, pk: int, state: Any, amount: Any, unit: Any
) -> IntakeEvent:
    """Change the owner's stored mark with this id. It never makes a first mark: only
    `mark_intake` does, because it looks for a mark under another version. Raises
    ValueError for a wrong mark, and LookupError when the owner has no mark with this
    id, also when a row without a state has it."""
    with transaction.atomic():
        _lock_owner(owner)
        mark = IntakeEvent.objects.filter(
            pk=pk, owner_id=owner.pk, state__isnull=False
        ).first()
        if mark is None:
            raise LookupError("no such mark")
        return set_intake_state(mark, owner, state, amount, unit)


def clear_intake(owner: AbstractBaseUser, address: IntakeAddress) -> None:
    """Remove the owner's mark, so the intake has no state again; an intake that is due
    and not marked stays as it is. Raises ValueError for a day out of bounds, and
    LookupError when the day does not list an intake at this address."""
    _check_day(address.day)
    with transaction.atomic():
        _lock_owner(owner)
        intake = _listed(owner, address)
        if intake is None:
            raise LookupError("no such intake is due or marked")
        if intake.mark is not None:
            intake.mark.delete()


def _listed_group(
    owner: AbstractBaseUser, day: date, addresses: Collection[IntakeAddress]
) -> tuple[dict[IntakeAddress, Intake], dict[IntakeAddress, IntakeAddress | None]]:
    """The intakes of `day` by address, and what `_asked_on` says of the addresses that
    the day does not list. Raises LookupError when one is not known at all."""
    listed = {intake.address: intake for intake in intake_day(owner, day).intakes}
    unlisted = {address for address in addresses if address not in listed}
    asked = _asked_on(owner, day, unlisted) if unlisted else {}
    if len(asked) < len(unlisted):
        raise LookupError("no such intake is due or marked")
    return listed, asked


def mark_group(
    owner: AbstractBaseUser, day: date, addresses: Collection[IntakeAddress]
) -> tuple[datetime | None, list[IntakeAddress]]:
    """Mark as done those of `addresses` (all of `day`) that are due and not marked.
    Returns the one moment all these marks have, None when there is none, and their
    addresses. One already marked, also under another version of the day, is left alone.
    Raises ValueError for a day out of bounds, and LookupError when one is neither due
    nor marked; nothing is stored then."""
    _check_day(day)
    with transaction.atomic():
        _lock_owner(owner)
        listed, asked = _listed_group(owner, day, addresses)
        if None in asked.values():
            raise LookupError("no such intake is due or marked")
        unmarked = [
            listed[address]
            for address in addresses
            if address in listed and listed[address].mark is None
        ]
        if not unmarked:
            return None, []
        marked_at = set_all_done(_rows_to_mark(owner, day, unmarked), owner)
    return marked_at, [intake.address for intake in unmarked]


def clear_group(
    owner: AbstractBaseUser,
    day: date,
    addresses: Collection[IntakeAddress],
    marked_at: datetime,
) -> list[IntakeAddress]:
    """Undo `mark_group`: remove the marks at `addresses` that were set at `marked_at`,
    and return their addresses. A mark made or changed at another moment stays, and one
    already cleared is passed over, also when the plan has changed since. Raises
    ValueError for a day out of bounds, and LookupError when one is not marked and no
    version of the day ever asked for it; nothing is removed then."""
    _check_day(day)
    with transaction.atomic():
        _lock_owner(owner)
        listed, _ = _listed_group(owner, day, addresses)
        undone = {
            address: mark.pk
            for address in addresses
            if address in listed
            and (mark := listed[address].mark) is not None
            and mark.state_set_at == marked_at
        }
        IntakeEvent.objects.filter(pk__in=undone.values()).delete()
    return list(undone)
