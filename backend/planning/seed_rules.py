# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Monitoring rules and preparations from a file: the checks and the storing (M05
b2). Format: SEED-FORMAT.md. `seed_reference` reads these rows through `SEED_HANDLERS`.

As in `terminology.seed_loader`, a parser gives its answer, or a `str` that names the
field and says what is wrong. Nothing but a rule or a preparation is ever created."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time
from functools import partial
from typing import Any

from django.utils import timezone

from accounts.models import Sex
from catalog.linking import linked_substances
from catalog.models import EVIPEDIA_KEY, Entry, EntryState
from core.models import Biomarker
from substances.models import Substance
from terminology.models import Source
from terminology.seed_loader import SeedError
from terminology.seed_quotes import age_band, interval_days, quotation_sha256
from terminology.seed_registry import SeedHandler
from terminology.seed_review import (
    REVIEW_FIELDS,
    review_problem,
    review_values,
    usable,
)

from .inputs import AppliesTo
from .models import (
    PlanningRow,
    PreparationKind,
    PreparationRequirement,
    RuleArea,
    SafetyRule,
)
from .panel import specificity

RULE = "safety_rule"
PREPARATION = "preparation_requirement"
AGE_FIELDS = ("age_from", "age_from_included", "age_to", "age_to_included")
OWN_FIELDS = {
    RULE: frozenset(
        (
            "substance",
            "biomarker",
            "reason",
            "interval_start",
            "interval",
            *AGE_FIELDS,
            "sex",
            "area",
        )
    ),
    PREPARATION: frozenset(
        ("substance", "biomarker", "kind", "window_start", "window_end", "text")
    ),
}
RULE_SEXES = tuple(sex for sex in Sex.values if sex != Sex.PREFER_NOT)  # Q3626
MAX_DAYS = 32767  # what the column holds on every database

_CLOCK = re.compile(r"([01]?[0-9]|2[0-3]):([0-5][0-9])")
# "7:00 pm", "3:00 in the afternoon", "下午3:00", "晚8:00": a part of the day is named.
_PART_OF_DAY = re.compile(
    r"\d\s?[ap]\.?\s?m\b"
    r"|\b(?:mornings?|(?:after)?noons?|evenings?|(?:mid)?nights?)\b"
    r"|[上下中正]午|午[后夜]|[早晚]上|[早清凌]晨|傍晚|[夜晚]间|[半深]夜|[早晚]\s?\d",
    re.IGNORECASE,
)

type Columns = dict[str, Any]


@dataclass(frozen=True)
class ParsedRow:
    """A row that passed every check that needs only the file. `columns` are those of the
    table without the two links and the review."""

    table: type[PlanningRow]
    slug: str | None
    loinc_code: str
    columns: Columns
    review: Columns
    usable: bool


# --- the checks that need only the file ------------------------------------------------- #


def _blank(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _intervals(fields: dict[str, Any], quote: str) -> Columns | str:
    columns: Columns = {"interval_days_start": None, "interval_days": None}
    for name, column in (
        ("interval_start", "interval_days_start"),
        ("interval", "interval_days"),
    ):
        if fields[name] is None:
            continue
        days = interval_days(fields[name], quote)
        if isinstance(days, str):
            return f"fields.{name}: {days}"
        if days > MAX_DAYS:
            return f"fields.{name} is longer than {MAX_DAYS} days"
        columns[column] = days
    start, later = columns["interval_days_start"], columns["interval_days"]
    if start is not None and fields["substance"] is None:
        return "fields.interval_start must be null without a substance"
    if start is not None and later is not None and start > later:
        return "fields.interval_start must not be longer than fields.interval"
    return columns


def _rule_columns(fields: dict[str, Any], quote: str) -> Columns | str:
    if _blank(fields["reason"]):
        return "fields.reason must be a non-blank string"
    if fields["sex"] is not None and fields["sex"] not in RULE_SEXES:
        return f"fields.sex must be null or one of {', '.join(RULE_SEXES)}"
    if fields["area"] not in RuleArea.values:
        return f"fields.area must be one of {', '.join(RuleArea.values)}"
    intervals = _intervals(fields, quote)
    if isinstance(intervals, str):
        return intervals
    ages = age_band(fields, quote)
    if isinstance(ages, str):
        return ages
    return {
        "reason": fields["reason"].strip(),
        **intervals,
        "age_min_years": ages[0],
        "age_max_years": ages[1],
        "sex": fields["sex"],
        "area": fields["area"],
    }


def _clock(value: Any, quote: str) -> time | str:
    """A time of day as quoted, on the 24-hour clock (Q3802)."""
    found = _CLOCK.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        return "must be a time such as 7:00 or 19:30"
    text = quote.replace("：", ":")  # the full-width colon of Chinese text
    if _PART_OF_DAY.search(text):
        return (
            "the quotation uses am or pm, or names a part of the day such as evening or "
            "下午, which is not read"
        )
    if re.search(rf"(?<![\d.,])(?<!\d:){value}(?!:?\d)", text) is None:
        return f"{value} is not in the quotation"
    return time(int(found[1]), int(found[2]))


def _window(fields: dict[str, Any], quote: str) -> Columns | str:
    columns: Columns = {"window_start": None, "window_end": None}
    if fields["kind"] != PreparationKind.TIME_WINDOW:
        for name in columns:
            if fields[name] is not None:
                return f"fields.{name} must be null unless kind is time_window"
        return columns
    for name in columns:
        moment = _clock(fields[name], quote)
        if isinstance(moment, str):
            return f"fields.{name}: {moment}"
        columns[name] = moment
    if columns["window_start"] >= columns["window_end"]:
        return "fields.window_start must be before fields.window_end"
    return columns


def _preparation_columns(fields: dict[str, Any], quote: str) -> Columns | str:
    if fields["kind"] not in PreparationKind.values:
        return f"fields.kind must be one of {', '.join(PreparationKind.values)}"
    if (fields["kind"] == PreparationKind.WASHOUT) != (fields["substance"] is not None):
        return "fields.substance is set only and always when kind is washout"
    if _blank(fields["text"]):
        return "fields.text must be a non-blank string"
    if quotation_sha256(fields["text"], quote) is None:
        return "fields.text is not in the quotation, word for word"
    window = _window(fields, quote)
    if isinstance(window, str):
        return window
    return {"kind": fields["kind"], **window, "text": fields["text"].strip()}


type _Parser = Callable[[dict[str, Any], str], Columns | str]
_TABLES: dict[str, tuple[type[PlanningRow], _Parser]] = {
    RULE: (SafetyRule, _rule_columns),
    PREPARATION: (PreparationRequirement, _preparation_columns),
}


def _own_columns(model: str, fields: Any, others: frozenset[str]) -> Columns | str:
    """The columns of the row itself. Of `others` only the quotation is read."""
    if model not in _TABLES:
        return f"unknown model {model!r}"
    if not isinstance(fields, dict):
        return "missing fields"
    wrong = set(fields) ^ (OWN_FIELDS[model] | others)
    if wrong:
        return f"unknown or missing fields: {', '.join(sorted(wrong))}"
    for name in ("quote", "biomarker"):
        if _blank(fields[name]):
            return f"fields.{name} must be a non-blank string"
    if fields["substance"] is not None and _blank(fields["substance"]):
        return "fields.substance must be a non-blank string or null"
    return _TABLES[model][1](fields, fields["quote"])


def proposal_problem(model: str, fields: Any, text: str) -> str | None:
    """What is wrong with a proposal, before its review: the fields of the row and its
    quotation, against the text of the source."""
    columns = _own_columns(model, fields, frozenset({"quote"}))
    if isinstance(columns, str):
        return columns
    if quotation_sha256(fields["quote"], text) is None:
        return "fields.quote is not in the text of the source, word for word"
    return None


def parse_row(model: str, fields: Any) -> ParsedRow | str:
    """A whole row, with its review. The row itself is checked first."""
    columns = _own_columns(model, fields, REVIEW_FIELDS)
    if isinstance(columns, str):
        return columns
    problem = review_problem(fields)
    if problem:
        return problem
    return ParsedRow(
        table=_TABLES[model][0],
        slug=fields["substance"],
        loinc_code=fields["biomarker"],
        columns=columns,
        review=review_values(fields),
        usable=usable(fields),
    )


# --- the storing ------------------------------------------------------------------------ #


def _entry(slug: str, where: str, **state: EntryState) -> Entry:
    entry = (
        Entry.objects.filter(source__key=EVIPEDIA_KEY, slug=slug, **state)
        .select_related("substance")
        .first()
    )
    if entry is None:
        raise SeedError(f"{where}: fields.substance: no live catalog entry {slug!r}")
    return entry


def _substance(slug: str | None, where: str) -> Substance | None:
    """The substance of the entry, also of a withdrawn one: a row stored before the
    withdrawal is still the same row (Q3950)."""
    if slug is None:
        return None
    entry = _entry(slug, where)
    if entry.substance is None:
        raise SeedError(
            f"{where}: fields.substance: catalog entry {slug!r} is not linked"
        )
    return entry.substance


def _biomarker(code: str, where: str) -> Biomarker:
    row = Biomarker.objects.filter(loinc_code=code).first()
    if row is None:
        raise SeedError(f"{where}: fields.biomarker: {code!r} does not exist")
    return row


def _overlap(one: AppliesTo, two: AppliesTo) -> bool:
    """True if one person can match both."""
    if one.sex is not None and two.sex is not None and one.sex != two.sex:
        return False
    low = max(one.age_min_years or 0, two.age_min_years or 0)
    highs = (who.age_max_years for who in (one, two))
    return all(high is None or low < high for high in highs)


def _refuse_a_tie(links: Columns, columns: Columns, where: str) -> None:
    """Of two equally specific rules of one area in use for one person, neither would be
    the one that gives the interval (MVP1 design 6). Areas never tie: each gives its own."""
    new = AppliesTo(columns["age_min_years"], columns["age_max_years"], columns["sex"])
    for row in SafetyRule.objects.in_use().filter(**links, area=columns["area"]):
        other = AppliesTo(row.age_min_years, row.age_max_years, row.sex)
        if specificity(new) == specificity(other) and _overlap(new, other):
            raise SeedError(
                f"{where}: fields.age_from, age_to and sex: one person can match this "
                f"rule and the equally specific rule {row.pk} of the same area, which is "
                "in use"
            )


def _first_days(row: ParsedRow, today: date) -> Columns:
    if not row.usable:
        return {}
    if row.table is SafetyRule:
        return {"active_since": today, "first_active_on": today}
    return {"active_since": today}


def store_row(row: ParsedRow, source: Source, where: str) -> bool:
    """Store a new row; True when it was created. A stored row is never changed (versions:
    MVP1 0.0 part 2), and one that is not usable gets no `active_since`. Only a new row
    needs its catalog entry to be live.

    To be called in a transaction: a SeedError must undo what the file did before it."""
    links: Columns = {
        "substance": _substance(row.slug, where),
        "biomarker": _biomarker(row.loinc_code, where),
    }
    values = {**links, **row.columns, **row.review, "source": source}
    identity = {name: values[name] for name in row.table.IDENTITY}
    stored = list(row.table._default_manager.filter(**identity))
    for old in stored:
        same = all(getattr(old, name) == value for name, value in values.items())
        if same and (old.active_since is not None) == row.usable:
            return False
    if stored:
        raise SeedError(
            f"{where}: a different row with the same {', '.join(identity)} is already "
            "stored; new versions are not supported yet"
        )
    if row.slug is not None:
        _entry(row.slug, where, state=EntryState.LIVE)
    if row.usable and row.table is SafetyRule:
        _refuse_a_tie(links, row.columns, where)
    days = _first_days(row, timezone.now().date())
    row.table._default_manager.create(**values, **days)
    return True


# --- what `seed_reference` uses --------------------------------------------------------- #


def slugs_with_rule() -> set[str]:
    """The live catalog entries whose substance has a rule in use. A Safety Core rule is
    for everybody, so it counts for no substance."""
    with_rule = set(SafetyRule.objects.in_use().values_list("substance_id", flat=True))
    return {slug for slug, pk in linked_substances().items() if pk in with_rule}


SEED_HANDLERS = {
    RULE: SeedHandler(partial(parse_row, RULE), store_row, slugs_with_rule),
    PREPARATION: SeedHandler(partial(parse_row, PREPARATION), store_row),
}
