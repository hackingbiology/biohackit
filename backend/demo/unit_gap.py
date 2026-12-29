# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only corpus counts: what would a unit seed unlock? (x05 b3a)

Counts, per source, the snapshots and posts the extractor reads, and how many
lines or table cells the lab recognizer of ``demo.patterns`` would keep if any
token without a space counted as a unit. The line, table-row, longest-name and
plain-number rules are the recognizer's own; only the unit slot is open. It
stores nothing and returns no pseudonym, post URL or value: only counts. A
token in the unit slot is text a poster wrote (it can be a number, a name, an
e-mail or a link), so it is returned as written only when it is a unit of the
kind the LOINC property names; every token is otherwise reported as its shape
(``token_shape``).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from demo.extract import (
    Terminology,
    _posts,
    _source_dirs,
    latest_snapshots,
    post_text,
    unit_fits_property,
)
from demo.patterns import REASON_NO_EXACT_MATCH, REASON_NON_ASCII, Dropped, _scan

# The recognizer's pattern after the analyte name, with any space-free token
# where it has the known units.
_TAIL = re.compile(
    r"(?:[ ]*[:=][ ]*|[ ]+)"
    r"(?>\d+(?:\.\d+)?)"
    r"[ ]*"
    r"(?P<unit>[^ ]+?)"
    r"[ ]*[.,;]?",
    re.ASCII,
)
_LETTERS = re.compile(r"[A-Za-z]+")
_DIGITS = re.compile(r"[0-9]+")


def token_shape(token: str) -> str:
    """The token with each run of letters as ``a`` and each run of digits as ``9``.

    Punctuation stays, so the format can be read (``a/a``, ``/9.9/9.9``) while
    no word and no number of the post is given back.
    """
    return _DIGITS.sub("9", _LETTERS.sub("a", token))


@dataclass(frozen=True)
class Candidate:
    name: str  # lowercase analyte name
    unit: str  # the token as written


def candidate(cell: str, tm: Terminology) -> Candidate | Dropped:
    """The cell as the recognizer would read it with every unit known."""
    if not cell.isascii():
        return Dropped(REASON_NON_ASCII)
    text = cell.strip(" ")
    lowered = text.lower()
    for end in range(len(text), 0, -1):
        if lowered[:end] in tm.codes_by_name:
            # Like the recognizer, the longest known name is final.
            tail = _TAIL.fullmatch(text, end)
            if tail is not None:
                return Candidate(name=lowered[:end], unit=tail["unit"])
            break
    return Dropped(REASON_NO_EXACT_MATCH)


@dataclass
class _Gap:
    cells: int = 0
    one_code: int = 0
    fitting: int = 0
    shapes: Counter[str] = field(default_factory=Counter)
    fitting_tokens: Counter[str] = field(default_factory=Counter)
    # (site, pseudonym, LOINC code, unit) -> values; only its sizes are reported.
    by_poster: Counter[tuple[str, str, str, str]] = field(default_factory=Counter)

    def add(self, found: Candidate, poster: tuple[str, str], tm: Terminology) -> None:
        self.cells += 1
        self.shapes[token_shape(found.unit)] += 1
        codes = tm.codes_by_name[found.name]
        if len(codes) != 1:
            return
        self.one_code += 1
        code = next(iter(codes))
        if unit_fits_property(found.unit, tm.properties.get(code, "")):
            self.fitting += 1
            self.fitting_tokens[found.unit] += 1
            self.by_poster[(*poster, code, found.unit)] += 1

    def report(self) -> dict[str, object]:
        return {
            "cells": self.cells,
            "one_loinc_code": self.one_code,
            "unit_fits_property": self.fitting,
            "code_unit_groups": len({key[2:] for key in self.by_poster}),
            "poster_series_of_two_or_more": sum(
                1 for count in self.by_poster.values() if count >= 2
            ),
            "unit_token_shapes": dict(sorted(self.shapes.items())),
            "fitting_unit_tokens": dict(sorted(self.fitting_tokens.items())),
        }


def unit_gap(
    snapshots: Path, tm: Terminology, removals: frozenset[str]
) -> dict[str, object]:
    """Per-source snapshot and post counts, and the any-unit recognizer counts."""
    gap = _Gap()
    sources: dict[str, dict[str, int]] = {}
    for source_dir in _source_dirs(snapshots):
        counts = {"snapshots": 0, "not_a_topic": 0, "posts": 0}
        sources[source_dir.name] = counts
        for snap in latest_snapshots(source_dir, Counter()).values():
            counts["snapshots"] += 1
            read = list(_posts(snap))
            posts = [p for p in read if p is not None]
            counts["not_a_topic"] += not read
            counts["posts"] += len(posts)
            for post in posts:
                if post.pseudonym.lower() in removals:
                    continue
                found, _ = _scan(post_text(post.html), lambda c: candidate(c, tm))
                for one in found:
                    gap.add(one, (source_dir.name, post.pseudonym), tm)
    return {"sources": sources, "any_unit": gap.report()}
