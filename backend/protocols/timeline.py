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

from collections.abc import Sequence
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


def _is_active(version: ProtocolVersion) -> bool:
    return bool(version.snapshot["state"] == State.ACTIVE)


def is_active_day(versions: Versions, since: date | None, day: date) -> bool:
    version = version_on(versions, since, day)
    return version is not None and _is_active(version)


def active_days(versions: Versions, since: date | None, first: date, last: date) -> int:
    """How many days from `first` to `last`, both included, are active days."""
    total = 0
    end = last
    for version in reversed(versions):
        start = max(effective_day(version, since), first)
        if start <= end:
            if _is_active(version):
                total += (end - start).days + 1
            end = start - timedelta(days=1)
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


def entry_day(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> date | None:
    """The effective day of the first version of the unbroken stretch, up to the version in
    effect on `day`, that holds the substance of `item`; None when that version does not.

    Each version is compared with the next one, so an item that was first linked and then
    renamed is still the same substance (Q2923)."""
    current = version_on(versions, since, day)
    if current is None:
        return None
    first = None
    held = [item]
    for version in reversed(versions):
        if version.number > current.number:
            continue
        held = [
            other
            for other in version.snapshot["interventions"]
            if any(same_substance(other, known) for known in held)
        ]
        if not held:
            break
        first = version
    return None if first is None else effective_day(first, since)


def days_active(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> int:
    """The active days of the substance of `item`, its entry day and `day` both included
    (Q2924)."""
    entry = entry_day(versions, since, item, day)
    return 0 if entry is None else active_days(versions, since, entry, day)
