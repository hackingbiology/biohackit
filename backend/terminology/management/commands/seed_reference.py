# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py seed_reference [--dir PATH]`: load sourced JSON seed files (M01 TG5), then
print what the first set still lacks (MVP1 design 7). The report writes nothing."""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from catalog.models import EVIPEDIA_KEY, Entry, EntryState
from terminology import first_set
from terminology.first_set import FirstSet, StoredEntry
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
            left_out = first_set.read_left_out(first_set.LEFT_OUT_FILE, wanted)
            loadable = set(wanted.analytes) - set(left_out.reasons)
            result = load_dir(Path(options["dir"]), loadable)
        except SeedError as exc:
            raise CommandError(str(exc)) from exc
        report = first_set.gap_report(
            wanted, _stored_entries(wanted), result.codes, left_out, SLUGS_WITH_RULE
        )
        for line in [*result.lines, *first_set.report_lines(report)]:
            self.stdout.write(line)
