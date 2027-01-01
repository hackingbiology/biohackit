# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""A stored lab result placed against its three ranges (M02 TG-m part 1).

The laboratory reference range, the longevity-optimal range and the safety threshold are
returned separately and never merged. Status rule, per range: `below` if value < low,
`above` if value > high, `inside` otherwise (bounds inclusive, a null bound is open);
`no_range` if no range applies (no bounds returned), with the code of what is missing as its
`reason` (MVP1 design 8); `not_comparable` if the result has no value in the analyte's unit.
A safety threshold with one bound never says `inside`: it names the side that is not
checked. Nothing is converted here: only a stored normalised value is used (Q82)."""

from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any

from terminology.models import ReferenceRange, SafetyThreshold, Source
from terminology.selectors import (
    Subject,
    _applies,
    _most_specific,
    _norm,
    displayable_optimal_range,
)
from terminology.services import THRESHOLD_ONE_SIDE_ONLY, unchecked_side

from .models import LabResult

NO_VALUE_REASON = "no_value_in_analyte_unit"
NO_REFERENCE_RANGE = "no_reference_range"
NO_RANGE_FOR_PERSON = "no_range_for_person"
RANGE_CONTESTED = "range_contested"
NO_SAFETY_THRESHOLD = "no_safety_threshold"
THRESHOLD_CONTESTED = "threshold_contested"
AMBIGUOUS_THRESHOLDS = "ambiguous_several_thresholds"


@dataclass(frozen=True)
class Comparison:
    value: Decimal | None
    unit: str | None
    converted: bool = False
    source: Source | None = None


def comparison_value(result: LabResult) -> Comparison:
    """reported_value if reported in the analyte's unit, else the stored normalised
    value if it is in that unit, else nothing."""
    unit = result.biomarker.unit
    if result.reported_unit_ref_id == unit.pk:
        return Comparison(result.reported_value, unit.ucum_code)
    if result.normalised_value is not None and result.normalised_unit == unit.ucum_code:
        return Comparison(
            result.normalised_value, unit.ucum_code, True, result.normalised_source
        )
    return Comparison(None, None)


def status_of(value: Decimal, low: Decimal | None, high: Decimal | None) -> str:
    if low is not None and value < low:
        return "below"
    if high is not None and value > high:
        return "above"
    return "inside"


def _source(source: Source) -> dict[str, Any]:
    return {"name": source.name, "version": source.version, "url": source.url}


def _bounds(row: Any, unit: str) -> dict[str, Any]:
    return {
        "low": None if row.low is None else str(row.low),
        "high": None if row.high is None else str(row.high),
        "unit": unit,
        "source": _source(row.source),
    }


def _no_range(reason: str | None = None) -> dict[str, Any]:
    body = {"status": "no_range"}
    return body if reason is None else {**body, "reason": reason}


def _with_status(body: dict[str, Any], row: Any, cmp: Comparison) -> dict[str, Any]:
    if cmp.value is None:
        body["status"] = "not_comparable"
        body["reason"] = NO_VALUE_REASON
    else:
        body["status"] = status_of(cmp.value, row.low, row.high)
    return body


def _lab_method_match(row: ReferenceRange) -> int:
    return int(_norm(row.lab) is not None) + int(_norm(row.method) is not None)


def _fits_result(row: ReferenceRange, result: LabResult) -> bool:
    """The laboratory and the method of the range are empty or those of the result."""
    lab, method = _norm(result.laboratory), _norm(result.method)
    return _norm(row.lab) in (None, lab) and _norm(row.method) in (None, method)


def _best_reference(
    rows: list[ReferenceRange], subject: Subject
) -> ReferenceRange | None:
    top = max(_lab_method_match(r) for r in rows)
    return _most_specific([r for r in rows if _lab_method_match(r) == top], subject)


def _contested_range_fits(result: LabResult, subject: Subject) -> bool:
    """A contested range that would apply waits for a person. Only its identity is read,
    so the rows built here hold no bound."""
    waiting = ReferenceRange.objects.awaiting_resolution().filter(
        biomarker=result.biomarker, unit=result.biomarker.unit
    )
    rows = (
        ReferenceRange(**{k: v for k, v in identity.items() if k != "biomarker"})
        for identity in waiting
    )
    return any(_fits_result(r, result) and _applies(r, subject) for r in rows)


def _only_age_is_missing(row: ReferenceRange, subject: Subject) -> bool:
    """The range would apply to this sex and ancestry at an age inside its own band."""
    return _applies(row, replace(subject, age_years=row.age_min_years or 0))


def _reference(
    result: LabResult, subject: Subject, cmp: Comparison, age_needs_date: bool
) -> dict[str, Any]:
    rows = [
        r
        for r in ReferenceRange.objects.in_use()
        .filter(biomarker=result.biomarker, unit=result.biomarker.unit)
        .select_related("source")
        if _fits_result(r, result)
    ]
    applicable = [r for r in rows if _applies(r, subject)]
    if not applicable:
        if _contested_range_fits(result, subject):
            return _no_range(RANGE_CONTESTED)
        if age_needs_date and any(_only_age_is_missing(r, subject) for r in rows):
            return _no_range()  # the date is missing, not the range (Q3880)
        return _no_range(NO_RANGE_FOR_PERSON if rows else NO_REFERENCE_RANGE)
    row = _best_reference(applicable, subject)
    if row is None:
        return _no_range()  # several apply equally; design 8 has no code (Q3875)
    body = _bounds(row, result.biomarker.unit.ucum_code)
    body.update(
        lab=row.lab,
        method=row.method,
        population=row.population,
        evidence_grade=row.evidence_grade,
    )
    return _with_status(body, row, cmp)


def _optimal(result: LabResult, subject: Subject, cmp: Comparison) -> dict[str, Any]:
    row = displayable_optimal_range(result.biomarker, subject)
    if row is None:
        return _no_range()
    body = _bounds(row, result.biomarker.unit.ucum_code)
    body.update(
        population=row.population,
        endpoint=row.endpoint,
        evidence_grade=row.evidence_grade,
        last_reviewed=row.last_reviewed.isoformat() if row.last_reviewed else None,
    )
    return _with_status(body, row, cmp)


def _safety(result: LabResult, cmp: Comparison) -> dict[str, Any]:
    rows = list(
        SafetyThreshold.objects.in_use()
        .filter(biomarker=result.biomarker, unit=result.biomarker.unit)
        .select_related("source")
    )
    if not rows:
        waiting = SafetyThreshold.objects.awaiting_resolution().filter(
            biomarker=result.biomarker, unit=result.biomarker.unit
        )
        return _no_range(
            THRESHOLD_CONTESTED if waiting.exists() else NO_SAFETY_THRESHOLD
        )
    if len(rows) > 1:
        return _no_range(AMBIGUOUS_THRESHOLDS)
    row = rows[0]
    side = unchecked_side(row.low, row.high)
    body = _with_status(_bounds(row, result.biomarker.unit.ucum_code), row, cmp)
    if side is not None and body["status"] == "inside":
        body["status"] = THRESHOLD_ONE_SIDE_ONLY
    return {**body, "unchecked_side": side}


def result_ranges(
    result: LabResult, subject: Subject, *, age_needs_date: bool
) -> dict[str, Any]:
    """The three ranges for one result, each with provenance and a computed status.
    A result with no value in the analyte's unit is `not_comparable` for every range that
    exists; a missing range stays `no_range`, with its reason. `age_needs_date`: the date
    of birth is stored, but the result has no date to compute the age at."""
    cmp = comparison_value(result)
    return {
        "reference_range": _reference(result, subject, cmp, age_needs_date),
        "optimal_range": _optimal(result, subject, cmp),
        "safety_threshold": _safety(result, cmp),
        "comparison_value": None if cmp.value is None else str(cmp.value),
        "comparison_unit": cmp.unit,
        "converted": cmp.converted,
        "conversion_source": None if cmp.source is None else _source(cmp.source),
    }
