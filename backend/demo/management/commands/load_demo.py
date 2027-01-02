# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py load_demo` (x05 a4b): the demo personas as demo users with lab series
and one draft protocol each for their therapies."""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from core.cadence import MAX_WINDOW_DAYS
from demo.load import LoadError, load_personas


class Command(BaseCommand):
    help = (
        "Load data/demo/personas.json into the current database as demo users "
        "(password from BIOHACKIT_DEMO_PASSWORD) with their lab series, their "
        "therapies as one draft protocol each, and provenance. Refuses a database "
        "that holds a non-demo user. For a file marked synthetic it creates the "
        "missing Unit, Biomarker and Substance rows, and loads the products, the "
        "active protocol, the intakes, the nutrition days, the exercise sessions and "
        "the therapy sessions of each persona, with unmarked ones for today and the "
        "next 14 days. An intervention that names a catalog entry gets the substance "
        "of that entry; a missing link is counted. Days too old for the services are "
        "left out and counted. A drafts.json beside the file gives a persona a draft "
        "to check. Idempotent."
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
        if summary.units_created or summary.biomarkers_created:
            self.stdout.write(
                f"load_demo: created {summary.units_created} units, "
                f"{summary.biomarkers_created} biomarkers (synthetic demo data)"
            )
        if summary.substances_created:
            self.stdout.write(
                f"load_demo: created {summary.substances_created} substances "
                "(name only, synthetic demo data)"
            )
        if summary.active_protocols:
            self.stdout.write(
                f"load_demo: {summary.products} products, "
                f"{summary.active_protocols} active protocols, "
                f"{summary.intakes} intakes"
            )
        if summary.catalog_links or summary.catalog_links_missing:
            self.stdout.write(
                f"load_demo: {summary.catalog_links} interventions linked to their "
                f"catalog entry, {summary.catalog_links_missing} links missing "
                "(entry absent, withdrawn or without a substance)"
            )
        if summary.habits:
            loaded = ", ".join(f"{n} {what}" for what, n in summary.habits.items())
            self.stdout.write(f"load_demo: {loaded}")
        if summary.drafts:
            self.stdout.write(f"load_demo: {summary.drafts} drafts to check")
        for what, count in summary.left_out.items():
            self.stdout.write(
                f"load_demo: left out {count} {what} "
                f"(more than {MAX_WINDOW_DAYS} days before the load day)"
            )
        for reason, count in sorted(summary.skipped.items()):
            self.stdout.write(f"load_demo: skipped {count} series ({reason})")
        self.stdout.write(
            f"load_demo: {summary.protocols} protocols, {summary.therapies} therapies"
        )
        for reason, count in sorted(summary.therapies_skipped.items()):
            self.stdout.write(f"load_demo: skipped {count} therapies ({reason})")
