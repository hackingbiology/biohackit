# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What the parts of load_demo share: the error, the counts, the registry, the provenance
rows, the time of a mark and the closed list of timings."""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from typing import Any

from django.db.models import Model

from substances.models import normalise_name

from .extract import FREQUENCIES
from .models import DemoProvenance

TIMING_KEYS = {"frequency", "period", "periodUnit"}
# FHIR Timing (frequency, period, periodUnit) -> the one wording that stands for it.
TIMING_WORDING = {timing: wording for wording, timing in FREQUENCIES.items()}

# Unmarked therapy sessions are made for the load day and this many days after it.
PENDING_DAYS = 14
BATCH = 200

Persona = Mapping[str, Any]


class LoadError(Exception):
    """The file or the database cannot be loaded; the message names the problem."""


@dataclass
class LoadSummary:
    users: int = 0
    reports: int = 0
    results: int = 0
    skipped: Counter[str] = field(default_factory=Counter)
    protocols: int = 0
    therapies: int = 0
    therapies_skipped: Counter[str] = field(default_factory=Counter)
    units_created: int = 0
    biomarkers_created: int = 0
    substances_created: int = 0
    products: int = 0
    active_protocols: int = 0
    intakes: int = 0
    drafts: int = 0
    # Interventions that name a catalog entry, with and without its substance.
    catalog_links: int = 0
    catalog_links_missing: int = 0
    habits: Counter[str] = field(default_factory=Counter)
    # Days with a record in the file that are too old for the services, by kind.
    left_out: Counter[str] = field(default_factory=Counter)


@dataclass(frozen=True)
class Registry:
    """What a therapy may refer to: registry substances and terminology units."""

    ids_by_code: Mapping[tuple[str, str], frozenset[int]]
    ids_by_name: Mapping[str, frozenset[int]]
    names: Mapping[int, str]
    units: frozenset[str]
    # The substance of each live and linked catalog entry, by slug.
    ids_by_entry: Mapping[str, int]

    def substance_named(self, name: str) -> int | None:
        """The oldest substance whose own name is this one: the rule for the products
        and the protocol of a synthetic file. A synonym does not count, so that linking
        the catalog never changes what a name of the file means."""
        key = normalise_name(name)
        found = self.ids_by_name.get(key, frozenset())
        own = [pk for pk in found if normalise_name(self.names[pk]) == key]
        return min(own, default=None)


def provenance_row(block: Mapping[str, Any], **target: Any) -> DemoProvenance:
    """The row of one target, named by its field in `DemoProvenance` (`result=`,
    `intake=`, ...); `protocol=` goes with `intervention_index=` and
    `intervention_hash=`."""
    if block["kind"] != "post":
        return DemoProvenance(kind=block["kind"], note=block["note"], **target)
    return DemoProvenance(
        kind="post",
        pseudonym=str(block["pseudonym"]),
        site=str(block["site"]),
        post_url=str(block["post_url"]),
        post_date=date.fromisoformat(str(block["post_date"])),
        snapshot_hash=str(block["snapshot_hash"]),
        **target,
    )


def vouch(target: str, rows: Iterable[Model], block: Mapping[str, Any]) -> int:
    """One provenance row for each of `rows`, all with the same origin; their number."""
    made = [provenance_row(block, **{target: row}) for row in rows]
    DemoProvenance.objects.bulk_create(made, batch_size=BATCH)
    return len(made)


def noon(day: date) -> datetime:
    """The time of a mark of the file: noon (UTC) of its day."""
    return datetime.combine(day, time(12), tzinfo=UTC)


def timing_wording(timing: Mapping[str, Any]) -> str | None:
    """The closed-list wording of a FHIR Timing, or None when it is not in the list."""
    if set(timing) != TIMING_KEYS:
        return None
    frequency, period, unit = (
        timing["frequency"],
        timing["period"],
        timing["periodUnit"],
    )
    if type(frequency) is not int or type(period) is not int:  # a bool is not a count
        return None
    if not isinstance(unit, str):
        return None
    return TIMING_WORDING.get((frequency, period, unit))
