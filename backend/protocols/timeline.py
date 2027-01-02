# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One timeline of the versions of a protocol (M05 design 3.1): which version was in effect
on a day, and since when a substance is taken. Pure functions, no query of their own.

`versions` are the versions of one protocol ordered by number, as `Protocol.versions`
gives them; `since` is its `in_effect_since`. A Draft has no version, so nothing is in
effect. Days are UTC dates (Q2633).
"""

from collections.abc import Iterable, Iterator, Sequence
from datetime import UTC, date, timedelta
from typing import Any

from substances.models import normalise_name

from .models import ProtocolVersion, State

Versions = Sequence[ProtocolVersion]
LINK_KEYS = ("substance_id", "product_id")


def effective_day(version: ProtocolVersion, since: date | None) -> date:
    """The creation day; for version 1 `since`, when set and not after the creation day
    (a Draft edit does not check that date, so a future one is never trusted)."""
    created = version.created_at.astimezone(UTC).date()
    if version.number == 1 and since is not None and since <= created:
        return since
    return created


def version_on(
    versions: Versions, since: date | None, day: date
) -> ProtocolVersion | None:
    """The version in effect on `day`: the highest number effective on or before it."""
    for version in reversed(versions):
        if effective_day(version, since) <= day:
            return version
    return None


def versions_of_day(
    versions: Versions, since: date | None, day: date
) -> list[ProtocolVersion]:
    """Each version in effect at some moment of `day`: the one the day began with, and
    those that took effect on it."""
    began = version_on(versions, since, day - timedelta(days=1))
    return [v for v in versions if v is began or effective_day(v, since) == day]


def is_active(version: ProtocolVersion) -> bool:
    return bool(version.snapshot["state"] == State.ACTIVE)


def is_active_day(versions: Versions, since: date | None, day: date) -> bool:
    version = version_on(versions, since, day)
    return version is not None and is_active(version)


def _active_spans(
    versions: Versions, since: date | None, first: date, last: date
) -> Iterator[tuple[date, date]]:
    """The stretches of active days from `first` to `last`, each with both its ends."""
    end = last
    for version in reversed(versions):
        start = max(effective_day(version, since), first)
        if start <= end:
            if is_active(version):
                yield start, end
            end = start - timedelta(days=1)


def active_days(versions: Versions, since: date | None, first: date, last: date) -> int:
    """How many days from `first` to `last`, both included, are active days."""
    spans = _active_spans(versions, since, first, last)
    return sum((end - start).days + 1 for start, end in spans)


def days_with_any_active(
    protocols: Iterable[tuple[Versions, date | None]], first: date, last: date
) -> int:
    """How many days from `first` to `last`, both included, are active days of at least
    one protocol, each given as its versions and its `in_effect_since`."""
    spans = [
        span
        for versions, since in protocols
        for span in _active_spans(versions, since, first, last)
    ]
    total = 0
    uncounted = first
    for start, end in sorted(spans):
        start = max(start, uncounted)
        if start <= end:
            total += (end - start).days + 1
            uncounted = end + timedelta(days=1)
    return total


def first_day(
    versions: Versions, since: date | None, tracked_since: date
) -> date | None:
    """The first day of the protocol, or None while it is a Draft."""
    if not versions:
        return None
    return max(tracked_since, effective_day(versions[0], since))


def same_substance(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Whether two interventions share a catalog substance, a product or a name."""
    linked = any(a.get(k) is not None and a.get(k) == b.get(k) for k in LINK_KEYS)
    return linked or normalise_name(a["name"]) == normalise_name(b["name"])


def _newest_first(
    versions: Versions, since: date | None, day: date
) -> Iterator[ProtocolVersion]:
    """The version in effect on `day`, then each one before it."""
    current = version_on(versions, since, day)
    if current is not None:
        yield from (v for v in reversed(versions) if v.number <= current.number)


def measure_entry_day(
    versions: Versions, since: date | None, loinc_code: str, day: date
) -> date | None:
    """The effective day of the first version of the unbroken stretch, up to the version in
    effect on `day`, that declares a measure of the analyte; None when that version does
    not. The purpose, the interval and the optional mark do not count (Q3597)."""
    first = None
    for version in _newest_first(versions, since, day):
        codes = {measure["loinc_code"] for measure in version.snapshot["measures"]}
        if loinc_code not in codes:
            break
        first = version
    return None if first is None else effective_day(first, since)


def _stretch(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> Iterator[tuple[ProtocolVersion, list[dict[str, Any]]]]:
    """The unbroken stretch of versions that hold the substance of `item`, from the version
    in effect on `day` backwards, each with its interventions of that substance.

    Each version is compared with the next one, so an item that was first linked and then
    renamed is still the same substance (Q2923)."""
    held = [item]
    for version in _newest_first(versions, since, day):
        held = [
            other
            for other in version.snapshot["interventions"]
            if any(same_substance(other, known) for known in held)
        ]
        if not held:
            return
        yield version, held


def entry_day(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> date | None:
    """The effective day of the first version of the unbroken stretch, up to the version in
    effect on `day`, that holds the substance of `item`; None when that version does not."""
    first = None
    for version, _ in _stretch(versions, since, item, day):
        first = version
    return None if first is None else effective_day(first, since)


def start_of(item: dict[str, Any]) -> date | None:
    """The first day that the owner gave to the schedule of `item`, if any."""
    start = item.get("cadence_start")
    return None if start is None else date.fromisoformat(start)


def started_day(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> date | None:
    """The first day, up to `day`, of the unbroken stretch of `entry_day` on which the
    version then in effect was active and had started the substance of `item`; None when
    none had, as for a first day that came during a pause not yet over.

    So a later first day given by the owner counts, and a new first day given with a
    change of dose does not move the day on which the substance was first taken (Q4205)."""
    first = None
    last = day
    for version, held in _stretch(versions, since, item, day):
        effective = effective_day(version, since)
        begun = min(max(effective, start_of(i) or effective) for i in held)
        if is_active(version) and begun <= last:
            first = begun
        last = min(last, effective - timedelta(days=1))
    return first


def days_active(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> int:
    """The active days of the substance of `item`, its entry day and `day` both included
    (Q2924)."""
    entry = entry_day(versions, since, item, day)
    return 0 if entry is None else active_days(versions, since, entry, day)
