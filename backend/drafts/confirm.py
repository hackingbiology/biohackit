# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Move chosen lab results of a draft into the record, and undo it for 24 hours
(design-drafts.md, section 7).

This is the only module of the app that writes to the record. The value and the unit go
through the same rules as a typed result; nothing is converted, rounded or completed.
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs

from core.models import LabReport, LabReportOrigin, LabResult, LabResultValidation
from core.views import _create_result, _field_errors

from .models import Confirmation, Draft, DraftLine, LineKind, Receipt
from .parsing import FORMAT, DraftError, parse_line_ids, read_object
from .services import DraftConflictError, lock_person, take_version

UNDO_TIME = timedelta(hours=24)  # ai-chat-design.md, section 5
PLAIN_DECIMAL = re.compile(r"-?[0-9]+(\.[0-9]+)?")
FULL_DAY = len("YYYY-MM-DD")
# Field of a result in the record -> field of the line.
LINE_FIELD = {"reported_value": "value", "reported_unit": "unit"}

Row = dict[str, Any]
SampleKey = tuple[int | None, date]  # indicator, sample day


class LinesBlockedError(Exception):
    """Some chosen lines cannot be stored, so none is."""

    def __init__(self, lines: list[Row]) -> None:
        super().__init__("lines_blocked")
        self.lines = lines


class AlreadyInRecordError(Exception):
    """Some chosen results are already there and the person has not accepted them."""

    def __init__(self, duplicates: list[Row], same_day: list[Row]) -> None:
        super().__init__("already_in_record")
        self.duplicates = duplicates
        self.same_day = same_day


@dataclass(frozen=True)
class Confirmed:
    confirmation: Confirmation
    lab_reports: list[int]
    same_day: list[Row]


def _report_line(line: DraftLine) -> DraftLine:
    """The report a result belongs to: the parser gives one to every result."""
    if line.parent is None:
        raise ValueError(f"draft line {line.pk} has no report")
    return line.parent


def _value(line: DraftLine) -> str:
    return str(line.values["value"]).strip()


def _unit(line: DraftLine) -> str:
    return str(line.values["unit"]).strip()


def _sample_day(line: DraftLine) -> date:
    return date.fromisoformat(_report_line(line).values["sample_date"])


def _sample_moment(line: DraftLine) -> datetime:
    """The record holds a moment and the report states a day: noon UTC (Q3403)."""
    return datetime.combine(_sample_day(line), time(12), UTC)


def _chosen(draft: Draft, ids: list[int]) -> list[DraftLine]:
    """The lines of these ids, in the order of the draft."""
    lines = draft.lines.select_related("parent", "biomarker", "receipt")
    known = {line.pk: line for line in lines}
    for index, pk in enumerate(ids):
        if pk not in known:
            raise DraftError("unknown_line", f"lines[{index}]")
    return [line for pk, line in known.items() if pk in ids]


def _blocked(line: DraftLine, code: str, field: str | None) -> Row:
    return {"line": line.pk, "code": code, "field": field}


def _obstacles(line: DraftLine) -> list[Row]:
    """Why this line cannot be stored, before the rules of the record are asked."""
    if line.kind != LineKind.LAB_RESULT:
        return [_blocked(line, "not_a_lab_result", None)]
    # The record keeps a unit that the site does not know, as written (Q3401).
    found = [
        _blocked(line, warning["code"], warning["field"])
        for warning in line.warnings
        if warning["code"] != "unit_unknown"
    ]
    if line.biomarker is None and not any(row["field"] == "name" for row in found):
        found.append(_blocked(line, "name_not_matched", "name"))
    if _value(line) and not PLAIN_DECIMAL.fullmatch(_value(line)):
        found.append(_blocked(line, "value_not_plain", "value"))
    sample_date = _report_line(line).values["sample_date"]
    if len(sample_date) != FULL_DAY:
        code = "date_not_full" if sample_date else "date_missing"
        found.append(_blocked(line, code, "sample_date"))
    return found


def _recorded(
    owner_id: int, lines: list[DraftLine]
) -> dict[SampleKey, list[LabResult]]:
    """What the record holds for these indicators on these days. A get-based result has
    an entry date instead of a moment."""
    days = {_sample_day(line) for line in lines}
    results = (
        LabResult.objects.filter(
            report__owner_id=owner_id,
            biomarker_id__in={line.biomarker_id for line in lines},
        )
        .filter(
            Q(collected_at__date__in=days)
            | Q(collected_at=None, getbased_provenance__entry_date__in=days)
        )
        .select_related("getbased_provenance")
        .order_by("pk")
    )
    found: dict[SampleKey, list[LabResult]] = {}
    for result in results:
        moment = result.collected_at
        day = (
            moment.astimezone(UTC).date()
            if moment
            else result.getbased_provenance.entry_date
        )
        found.setdefault((result.biomarker_id, day), []).append(result)
    return found


def _in_record(line: DraftLine, result: LabResult) -> Row:
    return {
        "line": line.pk,
        "lab_report": result.report_id,
        "lab_result": result.pk,
        "validation_state": result.validation_state,
    }


def _compare(owner_id: int, lines: list[DraftLine]) -> tuple[list[Row], list[Row]]:
    """The duplicates of these lines, and what differs on the same day."""
    recorded = _recorded(owner_id, lines)
    duplicates: list[Row] = []
    same_day: list[Row] = []
    seen: dict[tuple[SampleKey, Decimal, str], int] = {}
    for line in lines:
        key = (line.biomarker_id, _sample_day(line))
        value, unit = Decimal(_value(line)), _unit(line)
        for result in recorded.get(key, []):
            row = _in_record(line, result)
            if (result.reported_value, result.reported_unit) == (value, unit):
                duplicates.append({**row, "same_as_line": None})
            else:
                shown = {"value": str(result.reported_value)}
                same_day.append({**row, **shown, "unit": result.reported_unit})
        twin = seen.setdefault((key, value, unit), line.pk)
        if twin != line.pk:
            nowhere = {"lab_report": None, "lab_result": None, "validation_state": None}
            duplicates.append({"line": line.pk, **nowhere, "same_as_line": twin})
    return duplicates, same_day


def _new_report(owner_id: int, source: DraftLine) -> LabReport:
    return LabReport.objects.create(
        owner_id=owner_id,
        origin=LabReportOrigin.IMPORT,
        import_name=FORMAT,
        laboratory=source.values["laboratory"].strip() or None,
    )


def _new_result(report: LabReport, line: DraftLine) -> LabResult:
    """By the rules of typed and CSV results."""
    item = {
        "loinc_code": line.biomarker.loinc_code if line.biomarker else None,
        "reported_value": _value(line),
        "reported_unit": _unit(line),
        "collected_at": _sample_moment(line).isoformat(),
    }
    return _create_result(report, item, LabResultValidation.USER_CONFIRMED)


def _store(confirmation: Confirmation, lines: list[DraftLine]) -> list[Row]:
    """Store the lines, one new report for each drafted report. The answer names the
    lines that the rules of the record refuse."""
    reports: dict[int, LabReport] = {}
    refused: list[Row] = []
    for line in lines:
        source = _report_line(line)
        if source.pk not in reports:
            reports[source.pk] = _new_report(confirmation.owner_id, source)
        try:
            result = _new_result(reports[source.pk], line)
        except (DjangoValidationError, ValidationError) as exc:
            field = LINE_FIELD.get(next(iter(_field_errors(exc))))
            refused.append(_blocked(line, "refused_by_record", field))
            continue
        Receipt.objects.create(
            confirmation=confirmation,
            line=line,
            result=result,
            origin=line.origin,
            sample_date=source.values["sample_date"],
            values=line.values,
        )
    return refused


def _report_ids(confirmation: Confirmation) -> list[int]:
    ids = confirmation.receipts.values_list("result__report_id", flat=True)
    return sorted(set(ids))


def confirm(draft: Draft, body: Any) -> Confirmed:
    """Store the chosen results, all of them or nothing: every refusal is an exception
    that ends the transaction."""
    found = read_object(body, "", {"version", "lines", "accept_duplicates"})
    ids = parse_line_ids(found.get("lines"), "lines")
    accepted = parse_line_ids(found.get("accept_duplicates"), "accept_duplicates")
    if not ids:
        raise DraftError("empty", "lines")
    for index, pk in enumerate(accepted):
        if pk not in ids:
            raise DraftError("unknown_line", f"accept_duplicates[{index}]")
    with transaction.atomic():
        lock_person(draft.owner_id)
        take_version(draft, found.get("version"))
        lines = _chosen(draft, ids)
        if any(hasattr(line, "receipt") for line in lines):
            raise DraftConflictError("already_confirmed")
        blocked = [row for line in lines for row in _obstacles(line)]
        stopped = {row["line"] for row in blocked}
        storable = [line for line in lines if line.pk not in stopped]
        duplicates, same_day = _compare(draft.owner_id, storable)
        now = timezone.now()
        confirmation = Confirmation.objects.create(
            owner_id=draft.owner_id,
            draft=draft,
            confirmed_at=now,
            undo_until=now + UNDO_TIME,
        )
        blocked += _store(confirmation, storable)
        if blocked:
            raise LinesBlockedError(blocked)
        if any(row["line"] not in accepted for row in duplicates):
            raise AlreadyInRecordError(duplicates, same_day)
    draft.refresh_from_db()
    return Confirmed(confirmation, _report_ids(confirmation), same_day)


def _as_confirmed(receipt: Receipt) -> bool:
    result, values = receipt.result, receipt.values
    return (
        result.validation_state == LabResultValidation.USER_CONFIRMED
        and result.reported_value == Decimal(values["value"].strip())
        and result.reported_unit == values["unit"].strip()
    )


def undo(owner_id: int, confirmation_id: int) -> tuple[list[int], Draft | None]:
    """Remove the reports of this confirmation and open its lines again. The answer is
    the removed reports and the draft, if it is still there."""
    with transaction.atomic():
        lock_person(owner_id)
        confirmation = get_object_or_404(
            Confirmation, pk=confirmation_id, owner_id=owner_id
        )
        if timezone.now() >= confirmation.undo_until:
            raise DraftConflictError("undo_expired")
        reports = _report_ids(confirmation)
        results = LabResult.objects.select_for_update().filter(report__in=reports)
        kept = len(results)  # read first, so that the rows are locked
        receipts = list(confirmation.receipts.select_related("result"))
        if kept != len(receipts) or not all(map(_as_confirmed, receipts)):
            raise DraftConflictError("changed_since")
        LabReport.objects.filter(pk__in=reports).delete()  # the receipts go with them
        draft = confirmation.draft
        confirmation.delete()
        if draft is not None:
            Draft.objects.filter(pk=draft.pk).update(version=F("version") + 1)
            draft.refresh_from_db()
    return reports, draft
