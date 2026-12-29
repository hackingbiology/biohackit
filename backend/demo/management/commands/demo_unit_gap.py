# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py demo_unit_gap --snapshots DIR` (x05 b3a). Read-only counts."""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from demo.extract import dumps, load_removals, load_terminology
from demo.unit_gap import unit_gap


class Command(BaseCommand):
    help = (
        "Print, per source, the snapshots and posts read, and how many lab "
        "values the recognizer would keep if any token counted as a unit. "
        "Writes no file and no database row; prints counts, token shapes and fitting units only."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--snapshots", required=True, help="crawl output dir")

    def handle(self, *args: Any, **options: Any) -> None:
        snapshots = Path(options["snapshots"])
        if not snapshots.is_dir():
            raise CommandError(f"snapshots directory not found: {snapshots}")
        report = unit_gap(snapshots, load_terminology(), load_removals())
        self.stdout.write(dumps(report))
