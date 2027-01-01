# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One analyte across all the owner's lab reports (M09 a2, design D8 and section 3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date
from decimal import Decimal
from typing import Any

from core.models import Biomarker, LabResult, LabResultValidation
from core.result_ranges import comparison_value
from terminology.selectors import Subject

from .decimals import decimal_text
from .ranges import load_ranges, ranges_for
from .subject import completed_years

EXCLUDED_STATES = frozenset(
    {LabResultValidation.RETRACTED, LabResultValidation.DISPUTED}
)


@dataclass(frozen=True)
class _Entry:
    result: LabResult
    day: date | None
    date_basis: str | None
    value: Decimal | None
    not_used: str | None


@dataclass(frozen=True)
class Series:
    """The used points and the results left out, with the latest and previous value."""

    biomarker: Biomarker
    points: list[dict[str, Any]]
    not_used: list[dict[str, Any]]

    @property
    def latest(self) -> dict[str, Any] | None:
        return self.points[-1]["result"] if self.points else None

    @property
    def previous(self) -> dict[str, Any] | None:
        return self.points[-2]["result"] if len(self.points) > 1 else None

    @property
    def status(self) -> str:
        return "ok" if self.points else "not_determinable"

    @property
    def reason(self) -> str | None:
        if self.points:
            return None
        if not self.not_used:
            return "no_results"
        reasons = {item["not_used"] for item in self.not_used}
        if reasons <= {"retracted", "disputed"}:
            return "all_results_excluded"
        if any(
            item["date"] is not None
            for item in self.not_used
            if item["not_used"] == "no_value_in_analyte_unit"
        ):
            return "no_value_in_analyte_unit"
        return "no_dated_result"


def _date_of(result: LabResult) -> tuple[date | None, str | None]:
    """The result date: collected_at, else reported_at (design D8)."""
    if result.collected_at is not None:
        return result.collected_at.astimezone(UTC).date(), "collected"
    if result.reported_at is not None:
        return result.reported_at.astimezone(UTC).date(), "reported"
    return None, None


def _classify(result: LabResult) -> _Entry:
    day, basis = _date_of(result)
    value = comparison_value(result).value
    if result.validation_state in EXCLUDED_STATES:
        not_used: str | None = str(result.validation_state)
    elif day is None:
        not_used = "no_dated_result"
    elif value is None:
        not_used = "no_value_in_analyte_unit"
    else:
        not_used = None
    return _Entry(result, day, basis, value, not_used)


def _payload(entry: _Entry, unit: str) -> dict[str, Any]:
    result = entry.result
    return {
        "id": result.pk,
        "report": result.report_id,
        "loinc_code": result.biomarker.loinc_code,
        "date": None if entry.day is None else entry.day.isoformat(),
        "date_basis": entry.date_basis,
        "value": None if entry.value is None else decimal_text(entry.value),
        "unit": unit,
        "reported_value": decimal_text(result.reported_value),
        "reported_unit": result.reported_unit,
        "laboratory": result.laboratory,
        "method": result.method,
        "state": result.validation_state,
        "not_used": entry.not_used,
    }


def _norm(value: str | None) -> str | None:
    return (value or "").strip().casefold() or None


def _change(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, bool]:
    return {
        "laboratory": _norm(previous["laboratory"]) != _norm(current["laboratory"]),
        "method": _norm(previous["method"]) != _norm(current["method"]),
    }


def series_for(
    owner: Any,
    biomarker: Biomarker,
    *,
    born: date | None = None,
    sex: str | None = None,
    ancestry: str | None = None,
) -> Series:
    """All results of `biomarker` for `owner`, points oldest first.

    The range rows are loaded once and each point uses the owner's age and sex at its
    own date (design D7 and the range requirement).
    """
    results = (
        LabResult.objects.filter(report__owner=owner, biomarker=biomarker)
        .select_related("biomarker__unit")
        .order_by("pk")
    )
    unit = biomarker.unit.ucum_code
    entries = [_classify(result) for result in results]
    used = sorted(
        (entry for entry in entries if entry.not_used is None),
        key=lambda entry: (entry.day, entry.result.pk),
    )
    unused = sorted(
        (entry for entry in entries if entry.not_used is not None),
        key=lambda entry: (entry.day or date.min, entry.result.pk),
        reverse=True,
    )

    loaded = load_ranges(biomarker)
    missing_birth_date = born is None
    missing_sex = not sex
    points: list[dict[str, Any]] = []
    for entry in used:
        result = _payload(entry, unit)
        age = (
            None
            if born is None or entry.day is None
            else completed_years(born, entry.day)
        )
        subject = Subject(
            age_years=age,
            sex=sex or None,
            ancestry=ancestry or None,
        )
        point: dict[str, Any] = {
            "result": result,
            "age": age,
            "ranges": ranges_for(
                entry.result,
                subject,
                loaded,
                missing_birth_date=missing_birth_date,
                missing_sex=missing_sex,
            ),
            "change": (None if not points else _change(points[-1]["result"], result)),
            "active": [],
        }
        points.append(point)
    not_used = [_payload(entry, unit) for entry in unused]
    return Series(biomarker=biomarker, points=points, not_used=not_used)
