# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py extract_demo --snapshots DIR --out FILE` (x05 a3b)."""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from demo.distributions import build_distributions
from demo.extract import dumps, extract, load_removals, load_terminology, write_records


class Command(BaseCommand):
    help = (
        "Extract demo lab records and therapy records from crawl snapshots into "
        "JSON arrays (one record per value, with pseudonym, post URL, date and "
        "snapshot hash). "
        "Skipped counts and corpus provenance go to stdout, or to --summary."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--snapshots", required=True, help="crawl output dir")
        parser.add_argument("--out", required=True, help="records file (.json)")
        parser.add_argument(
            "--therapies-out",
            help="therapy records file (.json); default: <out stem>.therapies.json",
        )
        parser.add_argument(
            "--distributions-out",
            help="distributions file (.json); default: <out stem>.distributions.json",
        )
        parser.add_argument("--summary", help="write skipped/corpus JSON here")

    def handle(self, *args: Any, **options: Any) -> None:
        snapshots = Path(options["snapshots"])
        if not snapshots.is_dir():
            raise CommandError(f"snapshots directory not found: {snapshots}")
        records, therapies, result = extract(
            snapshots, load_terminology(), load_removals()
        )
        out = Path(options["out"])
        write_records(records, out)
        write_records(
            therapies,
            Path(options["therapies_out"] or out.with_suffix(".therapies.json")),
        )
        distributions = Path(
            options["distributions_out"] or out.with_suffix(".distributions.json")
        )
        distributions.parent.mkdir(parents=True, exist_ok=True)
        distributions.write_text(
            dumps(build_distributions(records, therapies, result["corpus"])),
            encoding="utf-8",
        )
        summary = dumps(result)
        if options["summary"]:
            Path(options["summary"]).write_text(summary, encoding="utf-8")
        else:
            self.stdout.write(summary)
