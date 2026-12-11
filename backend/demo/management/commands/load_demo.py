# SPDX-License-Identifier: AGPL-3.0-or-later
"""`manage.py load_demo` (x05 a4b1): the demo personas as demo users with lab series."""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from demo.load import LoadError, load_personas


class Command(BaseCommand):
    help = (
        "Load data/demo/personas.json into the current database as demo users "
        "(password from BIOHACKIT_DEMO_PASSWORD) with their lab series and "
        "provenance. Refuses a database that holds a non-demo user. Idempotent."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--personas", default="data/demo/personas.json")

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            summary = load_personas(Path(options["personas"]))
        except LoadError as exc:
            raise CommandError(f"load_demo: {exc}") from exc
        if not summary.users:
            self.stdout.write("load_demo: BIOHACKIT_DEMO_PASSWORD unset, skipping")
            return
        self.stdout.write(
            f"load_demo: {summary.users} users, {summary.reports} reports, "
            f"{summary.results} results"
        )
        for reason, count in sorted(summary.skipped.items()):
            self.stdout.write(f"load_demo: skipped {count} series ({reason})")
