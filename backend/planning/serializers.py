# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The plan and its setting in the shape of openspec/contracts/m05/api.json: codes, never
sentences. A missing value is null, never a left-out key."""

from dataclasses import asdict
from datetime import date, time
from typing import Any

from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs

from .due import DatedReason, DueItem, ResultGap
from .inputs import Analyte, AppliesTo, Result, Review, Rule, Source, Substance
from .models import MAX_WINDOW_DAYS
from .panel import Gap, InterventionRef
from .projection import TYPES, projected_dates, type_of
from .selectors import Requirement
from .services import Plan

type Json = dict[str, Any]


def _day(day: date | None) -> str | None:
    return None if day is None else day.isoformat()


def _clock(moment: time | None) -> str | None:
    return None if moment is None else moment.strftime("%H:%M")


def _or_null(
    row: Substance | Analyte | AppliesTo | InterventionRef | None,
) -> Json | None:
    return None if row is None else asdict(row)


def _source(source: Source) -> Json:
    return {
        **asdict(source),
        "version": source.version or None,
        "retrieved_on": _day(source.retrieved_on),
    }


def _review(review: Review) -> Json:
    return {
        **asdict(review),
        "reviewed_on": _day(review.reviewed_on),
        "resolved_on": _day(review.resolved_on),
    }


def _cited(row: Rule | Requirement) -> Json:
    """Where a stored row comes from, the same for a rule and a preparation."""
    return {
        "quote": row.quote,
        "origin": row.origin,
        "origin_tool": row.origin_tool or None,
        "source": _source(row.source),
        "review": _review(row.review),
    }


def _rule(rule: Rule) -> Json:
    return {
        "id": rule.id,
        "area": rule.area,
        "reason": rule.reason,
        **_cited(rule),
        "applies_to": asdict(rule.applies_to),
    }


def _requirement(row: Requirement) -> Json:
    return {
        "kind": row.kind,
        "window_start": _clock(row.window_start),
        "window_end": _clock(row.window_end),
        "substance": _or_null(row.substance),
        "text": row.text,
        **_cited(row),
    }


def _result(result: Result | None) -> Json | None:
    if result is None:
        return None
    return {
        "date": _day(result.day),
        "validation_state": result.validation_state,
        "flag": result.getbased_flag,
        "report": result.report_id,
    }


def _panel_gap(gap: Gap) -> Json:
    return {
        "code": gap.code,
        "interventions": [asdict(ref) for ref in gap.interventions],
        "substance": _or_null(gap.substance),
        "as_ingredient": gap.as_ingredient,
        "analyte": _or_null(gap.analyte),
        "reason": gap.reason or None,
        "loinc_code": gap.loinc_code or None,
        "profile_field": gap.profile_field or None,
        "review_text": gap.review_text or None,
        "applies_to": _or_null(gap.applies_to),
        "area": gap.area or None,
        "result": None,
    }


def _result_gap(gap: ResultGap) -> Json:
    shape = _panel_gap(Gap(gap.code, analyte=gap.analyte))
    return {**shape, "result": _result(gap.result)}


def _protocol(protocol_id: int | None, plan: Plan) -> Json | None:
    if protocol_id is None:
        return None
    return {"id": protocol_id, "title": plan.titles[protocol_id]}


def _reason(dated: DatedReason, plan: Plan) -> Json:
    reason = dated.reason
    return {
        "code": reason.code,
        "type": type_of(reason),
        "protocol": _protocol(reason.protocol_id, plan),
        "measure_position": reason.measure_position,
        "intervention": _or_null(reason.intervention),
        "phase": reason.phase,
        "substance": _or_null(reason.substance),
        "as_ingredient": reason.as_ingredient,
        "rule": None if reason.rule is None else _rule(reason.rule),
        "optional": reason.optional,
        "interval_days": reason.interval_days,
        "gives_interval": reason.gives_interval,
        "start": _day(dated.start),
        "status": dated.status,
        "due_on": _day(dated.due_on),
        "days_overdue": dated.days_overdue,
        "days_active": dated.days_active,
    }


def _item(item: DueItem, plan: Plan) -> Json:
    types = {type_of(dated.reason) for dated in item.reasons}
    needed = plan.requirements.get(item.analyte.loinc_code, ())
    return {
        "analyte": asdict(item.analyte),
        "types": sorted(types, key=TYPES.index),
        "status": item.status,
        "due_on": _day(item.due_on),
        "days_overdue": item.days_overdue,
        "reasons": [_reason(dated, plan) for dated in item.reasons],
        "last_result": _result(item.last_result),
        "requirements": [_requirement(row) for row in needed],
        "projected_dates": [
            {**asdict(later), "date": _day(later.date)}
            for later in projected_dates(item, plan.due.day)
        ],
    }


def plan_body(plan: Plan) -> Json:
    """The gaps of the panel come first, then those of the results: the order of
    `GapCode`."""
    return {
        "as_of": _day(plan.due.day),
        "gaps": [
            *(_panel_gap(gap) for gap in plan.gaps),
            *(_result_gap(gap) for gap in plan.due.gaps),
        ],
        "items": [_item(item, plan) for item in plan.due.items],
    }


def setting_body(window_days: int | None) -> Json:
    return {"window_days": window_days}


def stated_window_days(body: Json) -> int:
    """The days of a request body. Null is refused: nobody goes back to "not chosen"
    (Q3649). An unknown key is not repeated in the answer: it can hold any character."""
    if set(body) - {"window_days"}:
        raise ValidationError({"detail": "the only key is window_days."})
    days = body.get("window_days")
    if isinstance(days, str) and "\x00" in days:
        raise ValidationError({"detail": "must not contain NUL characters."})
    # `True` is an `int` in Python.
    if isinstance(days, int) and not isinstance(days, bool):
        if 0 <= days <= MAX_WINDOW_DAYS:
            return days
    raise ValidationError(
        {"window_days": f"must be a whole number from 0 to {MAX_WINDOW_DAYS}."}
    )
