# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py link_substances [--offline | [--dir PATH] [--limit N]]` (E01 t4a, t4b, t4c,
t8a, design 4)."""

import json
from collections import Counter
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction
from django.utils import timezone

from catalog import compounds, linking
from catalog.models import CompoundResult
from catalog.pubchem import (
    AskedToWaitError,
    LookupFailedError,
    PubChem,
    ServiceUnavailableError,
    address,
    valid_cids,
)
from catalog.wikidata import Item, Wikidata, query_url, valid_items
from substances.models import normalise_name

ANSWERS_FILE = "answers.jsonl"
WIKIDATA_FILE = "wikidata.jsonl"
# After this many lookups in a row without a reply the service is taken as down. A reply
# that refuses one name does not count.
MAX_FAILURES = 3


def _today() -> date:
    return timezone.now().date()


def _read_lines[Key, Value](
    path: Path, read: Callable[[Any], tuple[Key, Value]]
) -> dict[Key, tuple[Value, date]]:
    """Saved answers, one JSON object per line, each with its `fetched_on`."""
    answers: dict[Key, tuple[Value, date]] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
            key, value = read(row)
            fetched_on = date.fromisoformat(row["fetched_on"])
            if fetched_on > _today():
                raise ValueError("a date in the future")
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise CommandError(f"{path.name} line {number}: {exc!r}") from exc
        answers[key] = (value, fetched_on)
    return answers


def _name_answer(row: Any) -> tuple[str, list[int]]:
    """`{"name", "cids", "fetched_on"}`; [] = not found."""
    if not valid_cids(row["cids"]):
        raise ValueError("not a possible answer")
    return normalise_name(row["name"]), sorted(set(row["cids"]))


def _compound_answer(row: Any) -> tuple[int, list[Item]]:
    """`{"cid", "items", "fetched_on"}`; [] = no item."""
    if not valid_cids([row["cid"]]) or not valid_items(row["items"]):
        raise ValueError("not a possible answer")
    return row["cid"], row["items"]


class Command(BaseCommand):
    help = (
        "Link the substances of the evidence catalog, look up their compounds on "
        "PubChem, and the codes and names of these compounds on Wikidata. Link the "
        "marker rows to the biomarkers whose reviewed name they are."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dir",
            help=f"read {ANSWERS_FILE} and, if it is there, {WIKIDATA_FILE} from this "
            "folder, without the network",
        )
        parser.add_argument(
            "--limit",
            type=int,
            help="ask PubChem for at most this many names, and Wikidata for at most "
            "this many compounds",
        )
        parser.add_argument(
            "--offline",
            action="store_true",
            help="only the steps that need no service: substances, names and marker "
            "rows; ask nothing to PubChem or Wikidata",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        limit = options["limit"]
        if options["offline"] and (options["dir"] is not None or limit is not None):
            raise CommandError("--offline cannot be used with --dir or --limit")
        if limit is not None and limit < 0:
            raise CommandError("--limit must be 0 or more")
        names = items = None
        if options["dir"]:
            folder = Path(options["dir"])
            try:
                names = _read_lines(folder / ANSWERS_FILE, _name_answer)
                items = {}
                if (folder / WIKIDATA_FILE).exists():
                    items = _read_lines(folder / WIKIDATA_FILE, _compound_answer)
            except OSError as exc:
                raise CommandError(f"nothing was written: {exc}") from exc
        # Before the questions, which can be stopped: it does not depend on them.
        self._link()
        if options["offline"]:
            return
        silent = [
            service
            for service, stopped in (
                ("PubChem", self._compounds(names, limit)),
                ("Wikidata", self._codes_and_names(items, limit)),
            )
            if stopped
        ]
        if silent:
            raise CommandError(
                f"{' and '.join(silent)} does not answer; run the command again later"
            )

    def _link(self) -> None:
        """The steps that need no service."""
        links = linking.link_entries()
        accepted, withdrawn = linking.apply_name_rule()
        self.stdout.write(
            f"substances created: {links.created}, reused: {links.reused}\n"
            f"names added: {links.names}\n"
            f"names accepted by rule: {accepted}, no longer accepted: {withdrawn}"
        )
        self._list("names too long for a synonym", links.too_long)
        self.stdout.write(str(linking.apply_marker_rule()))

    def _compounds(
        self, saved: dict[str, tuple[list[int], date]] | None, limit: int | None
    ) -> bool:
        """The CID of each entry; True when PubChem does not answer."""
        ask, too_long = linking.names_to_ask()
        self._list("names too long to look up", too_long)
        failed: list[str] = []
        stopped = False
        if saved is not None:
            known = [key for key in ask if key in saved]
            for key in known:
                linking.store_answer(ask[key], *saved[key])
            stored = len(known)
        else:
            client = PubChem()
            stored, failed, stopped = self._ask(
                list(ask.values())[:limit],
                lambda name: linking.store_answer(
                    name, client.ask(address(name)), _today()
                ),
                linking.store_failure,
            )
        self.stdout.write(
            f"answers stored: {stored}, still to ask: {len(ask) - stored}"
        )
        self._list("no answer", failed)

        incomplete = linking.apply_code_rule()
        outcomes = Counter(CompoundResult.objects.values_list("outcome", flat=True))
        for outcome, count in sorted(outcomes.items()):
            self.stdout.write(f"{outcome}: {count}")
        self.stdout.write(f"entries not looked up yet: {incomplete}")
        return stopped

    def _codes_and_names(
        self, saved: dict[int, tuple[list[Item], date]] | None, limit: int | None
    ) -> bool:
        """What Wikidata gives for each CID; True when Wikidata does not answer."""
        # Before the questions, which can be stopped: a CID may just have changed.
        self._apply_wikidata()
        ask = compounds.cids_to_ask()
        failed: list[str] = []
        stopped = False
        if saved is not None:
            known = [cid for cid in ask if cid in saved]
            for cid in known:
                compounds.store_answer(cid, *saved[cid])
            stored = len(known)
        else:
            client = Wikidata()
            stored, failed, stopped = self._ask(
                ask[:limit],
                lambda cid: compounds.store_answer(
                    cid, client.ask(query_url(cid)), _today()
                ),
                compounds.store_failure,
            )
        self.stdout.write(
            f"Wikidata answers stored: {stored}, still to ask: {len(ask) - stored}"
        )
        self._list("no answer from Wikidata", failed)
        report = self._apply_wikidata()
        self._list("compounds without one clear item or UNII", report.unclear)
        self._list("Wikidata names and codes too long", report.too_long)
        return stopped

    @transaction.atomic
    def _apply_wikidata(self) -> compounds.WikidataReport:
        report = compounds.apply_wikidata()
        accepted, withdrawn = linking.apply_name_rule()
        self.stdout.write(
            f"from Wikidata: codes added: {report.codes}, names added: {report.names}, "
            f"withdrawn: {report.withdrawn}\n"
            f"names accepted by rule: {accepted}, no longer accepted: {withdrawn}"
        )
        return report

    def _list(self, label: str, rows: list[str]) -> None:
        self.stdout.write(f"{label}: {len(rows)}")
        for row in rows:
            self.stdout.write(f"  {row}")

    def _ask[Key: (str, int)](
        self,
        keys: list[Key],
        ask_and_store: Callable[[Key], None],
        store_failure: Callable[[Key, str], None],
    ) -> tuple[int, list[str], bool]:
        """Each answer is stored at once, so a stopped run asks nothing twice."""
        stored = unanswered_in_a_row = 0
        failed: list[str] = []
        for key in keys:
            try:
                ask_and_store(key)
            except LookupFailedError as exc:
                store_failure(key, str(exc))
                failed.append(f"{key}: {exc}")
                if not isinstance(exc, ServiceUnavailableError):
                    unanswered_in_a_row = 0
                    continue
                unanswered_in_a_row += 1
                if unanswered_in_a_row == MAX_FAILURES or isinstance(
                    exc, AskedToWaitError
                ):
                    return stored, failed, True
                continue
            unanswered_in_a_row = 0
            stored += 1
        return stored, failed, False
