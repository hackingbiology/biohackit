# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py seed_reference [--dir PATH]`: load sourced JSON seed files (M01 TG5), then
print what the first set still lacks (MVP1 design 7). The report writes nothing."""

from collections import Counter
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from catalog.models import EVIPEDIA_KEY, Entry, EntryState
from core.models import Biomarker
from substances.models import normalise_name
from terminology import first_set
from terminology.first_set import FirstSet, StoredEntry
from terminology.models import LoincTerm
from terminology.seed_loader import SEED_DIR, SeedError, load_dir

# No table holds monitoring rules before task b1 of M05: until then none is in use.
SLUGS_WITH_RULE: frozenset[str] = frozenset()


def _stored_entries(wanted: FirstSet) -> dict[str, StoredEntry]:
    slugs = [s.slug for s in wanted.substances if s.slug]
    rows = Entry.objects.filter(source__key=EVIPEDIA_KEY, slug__in=slugs)
    return {
        slug: StoredEntry(state == EntryState.LIVE, kind, substance is not None)
        for slug, state, kind, substance in rows.values_list(
            "slug", "state", "kind", "substance_id"
        )
    }


def _coded_analytes(wanted: FirstSet) -> set[str]:
    """Analytes whose name is that of one biomarker only, with a code that is active in
    the imported LOINC release (design 4). Two of the same name give no answer (Q3552)."""
    rows = list(Biomarker.objects.values_list("name", "loinc_code"))
    holders = Counter(normalise_name(name) for name, _ in rows)
    active = set(
        LoincTerm.objects.filter(
            status="ACTIVE", loinc_num__in=[code for _, code in rows]
        ).values_list("loinc_num", flat=True)
    )
    coded = {
        normalise_name(name)
        for name, code in rows
        if code in active and holders[normalise_name(name)] == 1
    }
    analytes = (a for i in wanted.indicators for a in i.analytes)
    return {a for a in analytes if normalise_name(a) in coded}


class Command(BaseCommand):
    help = (
        "Idempotently load JSON seed files; every row must carry a complete Source. "
        "Then report what the first set of indicators and substances still lacks."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--dir", default=str(SEED_DIR), help="seed directory")

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            wanted = first_set.read_first_set(first_set.FIRST_SET_FILE)
            summary = load_dir(Path(options["dir"]))
        except SeedError as exc:
            raise CommandError(str(exc)) from exc
        report = first_set.gap_report(
            wanted, _stored_entries(wanted), _coded_analytes(wanted), SLUGS_WITH_RULE
        )
        for line in [*summary, *first_set.report_lines(report)]:
            self.stdout.write(line)
