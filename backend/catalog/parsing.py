# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read the fixed shape of an Evipedia review (E01). Pure functions, no AI, no database.

Anything that is not the expected shape raises ShapeError: the caller then keeps the text
whole and derives nothing from it.
"""

import re
from dataclasses import dataclass

SECTION_TITLES = (
    "Motivation",
    "Recommended Reading",
    "Grokipedia",
    "Examine",
    "ConsumerLab",
    "Systematic Reviews",
    "Mechanism of Action",
    "Historical Context & Evolution",
    "Expected Benefits",
    "Benefit-Modifying Factors",
    "Potential Risks & Side Effects",
    "Risk-Modifying Factors",
    "Key Interactions & Contraindications",
    "Risk Mitigation Strategies",
    "Therapeutic Protocol",
    "Discontinuation & Cycling",
    "Sourcing and Quality",
    "Practical Considerations",
    "Interaction with Foundational Habits",
    "Monitoring Protocol & Defining Success",
    "Emerging Research",
    "Conclusion",
)
SIDES = {"Expected Benefits": "benefit", "Potential Risks & Side Effects": "risk"}
LEVELS = {
    "High": "high",
    "Medium": "medium",
    "Low": "low",
    "Speculative": "speculative",
}
MARKER_SECTION = "Monitoring Protocol & Defining Success"
MARKER_HEADER = [
    "Biomarker",
    "Optimal Functional Range",
    "Why Measure It?",
    "Context/Notes",
]
CONFLICTED = "Conflicted"
NOT_CENTRAL = "Not Central to "

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_CELL = re.compile(r"(?<!\\)\|")
# Emoji the source uses as marks in headings, with their variation selector.
_MARKS = re.compile("[\U0001f7e8\U0001f7e9\U0001f7e5⚠⭕️]")


class ShapeError(ValueError):
    """The review does not have the shape this parser knows."""


@dataclass(frozen=True)
class ParsedSection:
    key: str
    title: str
    text: str


@dataclass(frozen=True)
class ParsedFinding:
    side: str
    level: str
    title: str
    text: str
    conflicted: bool
    not_central_to: str  # the goal the source names, or empty


@dataclass(frozen=True)
class ParsedMarker:
    marker: str
    range_text: str
    why: str
    notes: str


@dataclass(frozen=True)
class ParsedReview:
    sections: list[ParsedSection]
    findings: list[ParsedFinding]
    markers: list[ParsedMarker]


def section_key(title: str) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", title.lower()))


def _split(text: str, marker: str) -> tuple[str, list[tuple[str, str]]]:
    """Text before the first heading of this depth, then (heading, body) pairs."""
    parts = re.split(rf"^{marker} (.+)$", text, flags=re.M)
    pairs = zip(parts[1::2], parts[2::2], strict=True)
    return parts[0], [(head.strip(), body) for head, body in pairs]


def _heading(raw: str) -> tuple[str, bool, str]:
    """Title, conflict mark, and the goal the finding is not central to."""
    title, *marks = re.split("[\u26a0\u2b55]\ufe0f?", raw)
    conflicted, goal = False, ""
    for mark in (m.strip() for m in marks):
        if mark == CONFLICTED:
            conflicted = True
        elif mark.startswith(NOT_CENTRAL):
            goal = mark.removeprefix(NOT_CENTRAL).strip()
        else:
            raise ShapeError(f"unknown mark {mark!r}")
    return " ".join(title.split()), conflicted, goal


def _findings(side: str, text: str) -> list[ParsedFinding]:
    found = []
    seen: set[str] = set()
    before, levels = _split(text, "###")
    if re.search(r"^#### ", before, re.M):
        raise ShapeError(f"a {side} stands under no level")
    for heading, body in levels:
        name = _MARKS.sub("", heading).strip()
        if name not in LEVELS or name in seen:
            raise ShapeError(f"unknown or repeated level {heading!r}")
        seen.add(name)
        for raw, finding_text in _split(body, "####")[1]:
            title, conflicted, not_central_to = _heading(raw)
            if not title:
                raise ShapeError(f"a {side} has no title")
            found.append(
                ParsedFinding(
                    side=side,
                    level=LEVELS[name],
                    title=title,
                    text=finding_text.strip(),
                    conflicted=conflicted,
                    not_central_to=not_central_to,
                )
            )
    if not seen:
        raise ShapeError(f"no level under {side}")
    return found


def _cells(line: str) -> list[str]:
    inner = line.strip().removeprefix("|")
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return [cell.strip().replace("\\|", "|") for cell in _CELL.split(inner)]


def _markers(text: str) -> list[ParsedMarker]:
    lines = [line for line in text.splitlines() if line.lstrip().startswith("|")]
    if len(lines) < 2 or _cells(lines[0]) != MARKER_HEADER:
        raise ShapeError("the table of markers is missing or has other columns")
    rows = []
    for line in lines[2:]:
        cells = _cells(line)
        if len(cells) != len(MARKER_HEADER) or not cells[0]:
            raise ShapeError("a row of the table of markers has other columns")
        rows.append(ParsedMarker(*cells))
    return rows


def parse_review(markdown: str) -> ParsedReview:
    text = _COMMENT.sub("", markdown.replace("\r\n", "\n"))
    _, pairs = _split(text, "##")
    if sorted(title for title, _ in pairs) != sorted(SECTION_TITLES):
        raise ShapeError("the sections are not the expected ones")
    bodies = dict(pairs)
    findings: list[ParsedFinding] = []
    for title, side in SIDES.items():
        findings += _findings(side, bodies[title])
    return ParsedReview(
        sections=[ParsedSection(section_key(t), t, b.strip()) for t, b in pairs],
        findings=findings,
        markers=_markers(bodies[MARKER_SECTION]),
    )
