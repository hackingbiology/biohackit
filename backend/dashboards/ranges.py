# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Three ranges for each point of a series with the owner's profile at that date.

A variant of `core/result_ranges.py` for M09: the stored rows of one analyte are loaded
once and reused for every point, so the number of queries does not grow with the series.
The three ranges stay separate and never merge into one answer (design D5 and section 4).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from core.models import Biomarker, LabResult
from core.result_ranges import Comparison, comparison_value, status_of
from terminology.models import (
    OptimalRange,
    ReferenceRange,
    SafetyThreshold,
    Source,
    StratifiedRange,
)
from terminology.selectors import (
    Subject,
    _age_applies,
    _applies,
    _complete,
    _has_age_band,
    _most_specific,
    _norm,
)

from .decimals import decimal_text


@dataclass(frozen=True)
class LoadedRanges:
    """The active rows of one analyte, read once for a whole series."""

    laboratory: list[ReferenceRange]
    optimal: list[OptimalRange]
    safety: list[SafetyThreshold]


def load_ranges(biomarker: Biomarker) -> LoadedRanges:
    unit_id = biomarker.unit_id
    laboratory = list(
        ReferenceRange.objects.in_use()
        .filter(biomarker=biomarker, unit_id=unit_id)
        .select_related("source")
    )
    optimal = [
        row
        for row in OptimalRange.objects.in_use()
        .filter(biomarker=biomarker)
        .select_related("source")
        if row.unit_id == unit_id and _complete(row, biomarker)
    ]
    safety = list(
        SafetyThreshold.objects.in_use()
        .filter(biomarker=biomarker, unit_id=unit_id)
        .select_related("source")
    )
    return LoadedRanges(laboratory=laboratory, optimal=optimal, safety=safety)


def _source(source: Source) -> dict[str, str]:
    return {
        "name": source.name,
        "version": source.version,
        "url": source.url,
        "retrieved_at": source.retrieved_at.isoformat(),
    }


def _absent(reason: str) -> dict[str, str]:
    return {"status": "none", "reason": reason}


def _found(row: object, unit: str, cmp: Comparison) -> dict[str, object]:
    low = getattr(row, "low")
    high = getattr(row, "high")
    source = getattr(row, "source")
    status = "not_comparable" if cmp.value is None else status_of(cmp.value, low, high)
    return {
        "status": status,
        "low": None if low is None else decimal_text(low),
        "high": None if high is None else decimal_text(high),
        "unit": unit,
        "source": _source(source),
    }


def _absent_reason(
    rows: Sequence[StratifiedRange],
    subject: Subject,
    *,
    missing_birth_date: bool,
    missing_sex: bool,
) -> str:
    """Why no row applies: a missing stratum is named when it blocks a row."""
    if not rows:
        return "no_range"
    birth_blocked = False
    sex_blocked = False
    for row in rows:
        blocked_birth = False
        blocked_sex = False
        if subject.age_years is not None:
            if _has_age_band(row) and not _age_applies(row, subject.age_years):
                continue
        elif _has_age_band(row):
            if not missing_birth_date:
                continue
            blocked_birth = True
        if row.sex is not None:
            if subject.sex is None:
                if not missing_sex:
                    continue
                blocked_sex = True
            elif row.sex != subject.sex:
                continue
        if _norm(row.ancestry) is not None and _norm(subject.ancestry) != _norm(
            row.ancestry
        ):
            continue
        birth_blocked = birth_blocked or blocked_birth
        sex_blocked = sex_blocked or blocked_sex
    if birth_blocked:
        return "no_birth_date"
    if sex_blocked:
        return "no_sex"
    return "no_range"


def _lab_method_match(row: ReferenceRange) -> int:
    return int(_norm(row.lab) is not None) + int(_norm(row.method) is not None)


def _laboratory(
    result: LabResult,
    subject: Subject,
    cmp: Comparison,
    rows: list[ReferenceRange],
    *,
    missing_birth_date: bool,
    missing_sex: bool,
) -> dict[str, object]:
    unit = result.biomarker.unit.ucum_code
    lab, method = _norm(result.laboratory), _norm(result.method)
    candidates = [
        row
        for row in rows
        if _norm(row.lab) in (None, lab) and _norm(row.method) in (None, method)
    ]
    if not candidates:
        return _absent("no_range")
    applicable = [row for row in candidates if _applies(row, subject)]
    if not applicable:
        reason = _absent_reason(
            candidates,
            subject,
            missing_birth_date=missing_birth_date,
            missing_sex=missing_sex,
        )
        return _absent(reason)
    top = max(_lab_method_match(row) for row in applicable)
    row = _most_specific(
        [row for row in applicable if _lab_method_match(row) == top], subject
    )
    if row is None:
        return _absent("no_range")
    return _found(row, unit, cmp)


def _optimal(
    subject: Subject,
    cmp: Comparison,
    unit: str,
    rows: list[OptimalRange],
    *,
    missing_birth_date: bool,
    missing_sex: bool,
) -> dict[str, object]:
    applicable = [row for row in rows if _applies(row, subject)]
    if not applicable:
        reason = _absent_reason(
            rows,
            subject,
            missing_birth_date=missing_birth_date,
            missing_sex=missing_sex,
        )
        return _absent(reason)
    row = _most_specific(rows, subject)
    if row is None:
        return _absent("no_range")
    return _found(row, unit, cmp)


def _safety(
    cmp: Comparison, unit: str, rows: list[SafetyThreshold]
) -> dict[str, object]:
    if not rows:
        return _absent("no_range")
    if len(rows) > 1:
        return _absent("ambiguous_several_thresholds")
    return _found(rows[0], unit, cmp)


def ranges_for(
    result: LabResult,
    subject: Subject,
    loaded: LoadedRanges,
    *,
    missing_birth_date: bool = False,
    missing_sex: bool = False,
) -> dict[str, object]:
    """The three ranges for one result with the subject of its own date."""
    cmp = comparison_value(result)
    unit = result.biomarker.unit.ucum_code
    return {
        "laboratory": _laboratory(
            result,
            subject,
            cmp,
            loaded.laboratory,
            missing_birth_date=missing_birth_date,
            missing_sex=missing_sex,
        ),
        "optimal": _optimal(
            subject,
            cmp,
            unit,
            loaded.optimal,
            missing_birth_date=missing_birth_date,
            missing_sex=missing_sex,
        ),
        "safety": _safety(cmp, unit, loaded.safety),
    }
