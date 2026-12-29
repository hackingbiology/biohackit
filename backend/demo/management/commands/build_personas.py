# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py build_personas` (x05 a4a): the three demo personas as one JSON file."""

import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from demo.extract import dumps, load_removals
from demo.personas import build_personas


def _read(path: Path) -> Any:
    if not path.is_file():
        raise CommandError(f"file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise CommandError(f"{path} is not valid JSON: {exc}") from exc


class Command(BaseCommand):
    help = (
        "Build the three demo personas from the extract_demo records, therapies "
        "and distributions files. Deterministic for one seed; writes no database rows."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--records", required=True, help="records file (.json)")
        parser.add_argument("--therapies", required=True, help="therapy records file")
        parser.add_argument("--distributions", required=True, help="distributions file")
        parser.add_argument("--seed", type=int, default=0, help="sampling seed")
        parser.add_argument("--out", default="data/vendor/demo/personas.json")

    def handle(self, *args: Any, **options: Any) -> None:
        records = _read(Path(options["records"]))
        therapies = _read(Path(options["therapies"]))
        distributions = _read(Path(options["distributions"]))
        if not isinstance(records, list) or not isinstance(therapies, list):
            raise CommandError("records and therapies files must be JSON arrays")
        if not isinstance(distributions, dict):
            raise CommandError("the distributions file must be a JSON object")
        try:
            data = build_personas(
                records, therapies, distributions, load_removals(), options["seed"]
            )
        except ValueError as exc:
            raise CommandError(f"build_personas: {exc}") from exc
        out = Path(options["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(dumps(data), encoding="utf-8")
