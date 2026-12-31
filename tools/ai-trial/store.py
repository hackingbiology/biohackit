# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Storage and checks of the AI onboarding trial (#718). SQLite, one file, no link with the site."""

import json
import re
import secrets
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

FORMAT = "biohackit-draft/1"
MAX_ROWS = 50
MAX_TEXT = 400
ORIGINS = ("read", "told", "unreadable")
NUMBER = re.compile(r"^[<>≤≥]?\s*\d+(?:[.,]\d+)?$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS draft (
  id TEXT PRIMARY KEY, tester TEXT, kind TEXT, via TEXT, body TEXT,
  state TEXT DEFAULT 'open', key TEXT, created TEXT, decided TEXT);
CREATE TABLE IF NOT EXISTS event (tester TEXT, at TEXT, client TEXT, action TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS answer (tester TEXT, at TEXT, body TEXT);
"""


class DraftError(ValueError):
    """What is wrong, in words that the AI can act on."""


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def text(value: Any, where: str) -> str:
    if value is None:
        return ""
    if isinstance(value, bool | dict | list):
        raise DraftError(f"{where}: write a text.")
    value = str(value).strip()
    if len(value) > MAX_TEXT:
        raise DraftError(f"{where}: too long, at most {MAX_TEXT} characters.")
    return value


def origin(value: Any, where: str) -> str:
    value = text(value, where) or "told"
    if value not in ORIGINS:
        raise DraftError(f"{where}: origin is one of {', '.join(ORIGINS)}.")
    return value


def rows(value: Any, where: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value:
        raise DraftError(f"{where}: send a list with at least one item.")
    if len(value) > MAX_ROWS:
        raise DraftError(
            f"{where}: at most {MAX_ROWS} items for each call. Send the rest in another call."
        )
    if not all(isinstance(item, dict) for item in value):
        raise DraftError(f"{where}: each item is an object.")
    return value


def amount_notes(number: str, unit: str, how: str) -> list[str]:
    if how == "unreadable" or not number:
        return ["number missing"]
    notes = [] if NUMBER.match(number) else ["check the number"]
    return notes if unit else [*notes, "unit missing"]


def clean_intakes(value: Any) -> list[dict[str, Any]]:
    out = []
    for i, item in enumerate(rows(value, "intakes"), 1):
        name = text(item.get("product") or item.get("name"), f"intake {i}, product")
        if not name:
            raise DraftError(
                f"intake {i}: the name of the product is missing. Ask the person."
            )
        action = text(item.get("action"), f"intake {i}, action") or "add"
        if action not in ("add", "change", "stop"):
            raise DraftError(f"intake {i}: action is add, change or stop.")
        ingredients = []
        for k, part in enumerate(item.get("ingredients") or [], 1):
            where = f"intake {i}, ingredient {k}"
            if not isinstance(part, dict):
                raise DraftError(f"{where}: each ingredient is an object.")
            how = origin(part.get("origin"), where)
            row = {
                f: text(part.get(f), f"{where}, {f}")
                for f in ("name", "amount", "unit", "per")
            }
            ingredients.append(
                {
                    **row,
                    "origin": how,
                    "notes": amount_notes(row["amount"], row["unit"], how),
                }
            )
        taken = item.get("taken") if isinstance(item.get("taken"), dict) else {}
        fields = ("amount", "unit", "times", "since", "until")
        kept = {f: text(taken.get(f), f"intake {i}, taken, {f}") for f in fields}
        still = taken.get("still_taking")
        notes = (
            [] if kept["amount"] and kept["times"] else ["how much and when: missing"]
        )
        if still is not True and action == "add":
            notes.append("the person has not said that they still take it")
        out.append(
            {
                "action": action,
                "product": name,
                "brand": text(item.get("brand"), f"intake {i}, brand"),
                "barcode": text(item.get("barcode"), f"intake {i}, barcode"),
                "ingredients": ingredients,
                "taken": {**kept, "still_taking": still is True},
                "notes": notes,
            }
        )
    return out


def clean_results(value: Any) -> list[dict[str, Any]]:
    out = []
    for i, item in enumerate(rows(value, "results"), 1):
        name = text(item.get("name"), f"result {i}, name")
        if not name:
            raise DraftError(f"result {i}: the name as printed is missing.")
        how = origin(item.get("origin") or "read", f"result {i}")
        row = {
            f: text(item.get(f), f"result {i}, {f}")
            for f in ("value", "unit", "range_as_printed")
        }
        out.append(
            {
                "name": name,
                **row,
                "origin": how,
                "notes": amount_notes(row["value"], row["unit"], how),
            }
        )
    return out


class Store:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def log(self, tester: str, client: str, action: str, note: str = "") -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO event VALUES (?,?,?,?,?)",
                (tester, now(), client, action, note),
            )

    def add(
        self, tester: str, kind: str, via: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        packed = json.dumps(body, ensure_ascii=False, sort_keys=True)
        same = self.db.execute(
            "SELECT * FROM draft WHERE tester=? AND kind=? AND body=? AND state='open'",
            (tester, kind, packed),
        ).fetchone()
        if same:
            return self.view(same)
        ident = secrets.token_hex(4)
        with self.db:
            self.db.execute(
                "INSERT INTO draft (id,tester,kind,via,body,key,created) VALUES (?,?,?,?,?,?,?)",
                (ident, tester, kind, via, packed, secrets.token_urlsafe(12), now()),
            )
        return self.get(tester, ident)

    def view(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            **{k: row[k] for k in ("id", "kind", "via", "state", "key", "created")},
            "body": json.loads(row["body"]),
        }

    def get(self, tester: str, ident: str) -> dict[str, Any]:
        row = self.db.execute(
            "SELECT * FROM draft WHERE tester=? AND id=?", (tester, ident)
        ).fetchone()
        if row is None:
            raise DraftError("This draft does not exist.")
        return self.view(row)

    def all(self, tester: str) -> list[dict[str, Any]]:
        found = self.db.execute(
            "SELECT * FROM draft WHERE tester=? ORDER BY created DESC, rowid DESC",
            (tester,),
        )
        return [self.view(row) for row in found]

    def decide(self, tester: str, ident: str, key: str, state: str) -> dict[str, Any]:
        draft = self.get(tester, ident)
        if not secrets.compare_digest(draft["key"], str(key)):
            raise DraftError(
                "Only the person can do this, with the button on the card or on the page."
            )
        allowed = {"confirmed": "open", "discarded": "open", "open": "confirmed"}
        if draft["state"] != allowed[state]:
            raise DraftError(f"This draft is already {draft['state']}.")
        with self.db:
            self.db.execute(
                "UPDATE draft SET state=?, decided=? WHERE id=?", (state, now(), ident)
            )
        return self.get(tester, ident)

    def paste(self, tester: str, raw: str) -> list[dict[str, Any]]:
        raw = re.sub(r"^\s*```(?:json)?|```\s*$", "", raw.strip())
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise DraftError(
                f"The text is not complete or was changed (line {exc.lineno}). Copy it again."
            ) from None
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise DraftError(f"The text does not start with the format {FORMAT}.")
        ready: list[tuple[str, dict[str, Any]]] = []
        if data.get("intakes"):
            ready.append(("intakes", {"rows": clean_intakes(data["intakes"])}))
        for report in data.get("lab_reports") or []:
            if not isinstance(report, dict):
                raise DraftError("lab_reports: each report is an object.")
            ready.append(("lab_report", lab_body(report)))
        if not ready:
            raise DraftError("There is no product and no result in the text.")
        return [self.add(tester, kind, "paste", body) for kind, body in ready]

    def erase(self, tester: str) -> None:
        with self.db:
            for table in ("draft", "event", "answer"):
                self.db.execute(f"DELETE FROM {table} WHERE tester=?", (tester,))


def lab_body(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "sample_date": text(report.get("sample_date"), "sample_date"),
        "laboratory": text(report.get("laboratory"), "laboratory"),
        "rows": clean_results(report.get("results")),
    }
