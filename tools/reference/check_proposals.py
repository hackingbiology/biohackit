# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check proposed monitoring rules against the stored text of their source (M05 r1,
MVP1 design 5 step 3).

Usage: backend/.venv/bin/python tools/reference/check_proposals.py [FILE]

The texts come from fetch_label.py, which must run first. The checks of a row are those of
`proposal_problem` and `quotation_sha256`, the same as for a seed file. This program
reads only: it never writes a verdict, which belongs to a separate review. Exit code 1 if
a row has a problem or its text is missing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import django

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(Path(__file__).resolve().parent)]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "biohackit.settings")
django.setup()

from fetch_label import LABELS, NotReadError, check_address, load
from planning.seed_rules import proposal_problem
from terminology.seed_quotes import quotation_sha256

PROPOSALS = ROOT / "docs" / "research" / "m05-rules" / "first-slice.json"
LISTS = {
    # Rows that wait for their review.
    "rows": {"model", "source", "fields", "text_sha256", "origin", "origin_tool"},
    # Sentences that cannot be a row yet, and what each one waits for.
    "waiting": {"substance", "waits_for", "source", "quote", "text_sha256"},
}
SOURCE_KEYS = {"name", "version", "licence", "url", "retrieved_at"}


def _blank(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _keys_problem(row: Any, expected: set[str], where: str) -> str | None:
    """A verdict or a resolution is an unknown key here, so it is refused too."""
    if not isinstance(row, dict):
        return f"{where} must be an object"
    wrong = sorted(set(row) ^ expected)
    return f"{where}: unknown or missing keys: {', '.join(wrong)}" if wrong else None


def _form_problem(kind: str, row: Any) -> str | None:
    problem = _keys_problem(row, LISTS[kind], "row") or _keys_problem(
        row["source"], SOURCE_KEYS, "source"
    )
    if problem:
        return problem
    for key in sorted(SOURCE_KEYS):
        if _blank(row["source"][key]):
            return f"source.{key} must be a non-blank string"
    if kind == "waiting":
        blank = [key for key in ("substance", "waits_for", "quote") if _blank(row[key])]
        return f"{blank[0]} must be a non-blank string" if blank else None
    if row["origin"] != "ai":
        return "origin must be ai"
    return "origin_tool must name the model" if _blank(row["origin_tool"]) else None


def row_problem(kind: str, row: Any, folder: Path) -> str | None:
    """The first thing that is wrong with a row, with its field; None if nothing is."""
    problem = _form_problem(kind, row)
    if problem:
        return problem
    source = row["source"]
    try:
        check_address(source["url"])
    except NotReadError as exc:
        return f"source.url: {exc}"
    found = load(source["url"], folder)
    if found is None:
        return "source.url: its text is missing; run fetch_label.py with this address"
    text, stored = found
    if source["version"] != stored.version:
        return f"source.version: the stored text is version {stored.version}"
    if kind == "rows":
        problem = proposal_problem(row["model"], row["fields"], text)
        if problem:
            return problem
    quote = row["fields"]["quote"] if kind == "rows" else row["quote"]
    digest = quotation_sha256(quote, text)
    if digest is None:
        return "quote is not in the text of the source, word for word"
    if digest != row["text_sha256"]:
        return f"text_sha256 is not the hash of the stored text, {digest}"
    return None


def _name(kind: str, number: int, row: Any) -> str:
    about = row.get("fields", row) if isinstance(row, dict) else {}
    about = about if isinstance(about, dict) else {}
    what = [about.get("substance"), about.get("biomarker") or about.get("waits_for")]
    if "area" in about:  # two areas may each have a rule for one analyte
        what.append(about["area"])
    return f"{kind} {number} ({', '.join(str(part) for part in what)})"


def check(proposals: Any, folder: Path) -> tuple[list[str], list[str]]:
    """The lines about the rows that passed, and those about the rows that did not."""
    problem = _keys_problem(proposals, {"about", *LISTS}, "file")
    if problem:
        return [], [problem]
    passed, failed = [], []
    for kind in LISTS:
        for number, row in enumerate(proposals[kind], start=1):
            problem = row_problem(kind, row, folder)
            name = _name(kind, number, row)
            if problem:
                failed.append(f"{name}: {problem}")
            else:
                passed.append(f"{name}: found in its source")
    return passed, failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check proposed monitoring rules.")
    parser.add_argument("file", nargs="?", type=Path, default=PROPOSALS)
    parser.add_argument("--folder", type=Path, default=LABELS)
    args = parser.parse_args(argv)
    proposals = json.loads(args.file.read_text(encoding="utf-8"))
    passed, failed = check(proposals, args.folder)
    for line in passed:
        print(f"ok: {line}")
    for line in failed:
        print(f"problem: {line}", file=sys.stderr)
    print(
        f"{len(passed)} passed, {len(failed)} with a problem; no row is reviewed here"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
