# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py link_substances [--dir PATH] [--limit N]` (E01 t4a, design 4)."""

import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from catalog import linking
from catalog.models import CompoundResult
from catalog.pubchem import (
    LookupFailedError,
    PubChem,
    ServiceUnavailableError,
    address,
    valid_cids,
)
from substances.models import normalise_name

ANSWERS_FILE = "answers.jsonl"
# After this many names in a row without a reply the service is taken as down. A reply
# that refuses one name does not count.
MAX_FAILURES = 3


def read_answers(folder: Path) -> dict[str, tuple[list[int], date]]:
    """Saved answers, one `{"name", "cids", "fetched_on"}` per line; [] = not found."""
    answers: dict[str, tuple[list[int], date]] = {}
    lines = (folder / ANSWERS_FILE).read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
            name, cids = normalise_name(row["name"]), row["cids"]
            fetched_on = date.fromisoformat(row["fetched_on"])
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise CommandError(f"{ANSWERS_FILE} line {number}: {exc!r}") from exc
        if not valid_cids(cids) or fetched_on > timezone.now().date():
            raise CommandError(f"{ANSWERS_FILE} line {number}: not a possible answer")
        answers[name] = (sorted(set(cids)), fetched_on)
    return answers


class Command(BaseCommand):
    help = "Link the substances of the evidence catalog and look up their compounds."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dir", help=f"read {ANSWERS_FILE} from this folder, without the network"
        )
        parser.add_argument(
            "--limit", type=int, help="ask PubChem for at most this many names"
        )

    def handle(self, *args: Any, **options: Any) -> None:
        limit = options["limit"]
        if limit is not None and limit < 0:
            raise CommandError("--limit must be 0 or more")
        saved = None
        if options["dir"]:
            try:
                saved = read_answers(Path(options["dir"]))
            except OSError as exc:
                raise CommandError(f"nothing was written: {exc}") from exc
        links = linking.link_entries()
        accepted, withdrawn = linking.apply_name_rule()
        self.stdout.write(
            f"substances created: {links.created}, reused: {links.reused}\n"
            f"names added: {links.names}\n"
            f"main names accepted by rule: {accepted}, no longer accepted: {withdrawn}"
        )
        self._list("names too long for a synonym", links.too_long)

        ask, too_long = linking.names_to_ask()
        self._list("names too long to look up", too_long)
        failed: list[str] = []
        stopped = False
        if saved is not None:
            stored = self._from_folder(ask, saved)
        else:
            stored, failed, stopped = self._from_pubchem(list(ask.values())[:limit])
        self.stdout.write(
            f"answers stored: {stored}, still to ask: {len(ask) - stored}"
        )
        self._list("no answer", failed)

        incomplete = linking.apply_code_rule()
        outcomes = Counter(CompoundResult.objects.values_list("outcome", flat=True))
        for outcome, count in sorted(outcomes.items()):
            self.stdout.write(f"{outcome}: {count}")
        self.stdout.write(f"entries not looked up yet: {incomplete}")
        if stopped:
            raise CommandError("PubChem does not answer; run the command again later")

    def _list(self, label: str, rows: list[str]) -> None:
        self.stdout.write(f"{label}: {len(rows)}")
        for row in rows:
            self.stdout.write(f"  {row}")

    def _from_folder(
        self, ask: dict[str, str], saved: dict[str, tuple[list[int], date]]
    ) -> int:
        known = [key for key in ask if key in saved]
        for key in known:
            linking.store_answer(ask[key], *saved[key])
        return len(known)

    def _from_pubchem(self, names: list[str]) -> tuple[int, list[str], bool]:
        """Each answer is stored at once, so a stopped run asks nothing twice."""
        client = PubChem()
        stored = unanswered_in_a_row = 0
        failed: list[str] = []
        for name in names:
            try:
                cids = client.ask(address(name))
            except LookupFailedError as exc:
                linking.store_failure(name, str(exc))
                failed.append(f"{name}: {exc}")
                if not isinstance(exc, ServiceUnavailableError):
                    unanswered_in_a_row = 0
                    continue
                unanswered_in_a_row += 1
                if unanswered_in_a_row == MAX_FAILURES:
                    return stored, failed, True
                continue
            unanswered_in_a_row = 0
            linking.store_answer(name, cids, timezone.now().date())
            stored += 1
        return stored, failed, False
