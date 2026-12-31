# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""When each test of the panel is due, and its status (M05 design 3.5, MVP 1 design 3).
Pure functions: no query, no AI, no sentence. Projected dates (3.7) are not here.

Each reason gets its own start, due date and status; the status of an analyte is the first
of `STATUSES` among those of its reasons.
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta

from core.models import LabResultValidation
from protocols import timeline
from protocols.models import ProtocolVersion

from .inputs import Analyte, DueInputs, ProtocolHistory, Result
from .panel import BASELINE, COUNTED_STATES, Panel, PanelItem, Reason

OVERDUE = "overdue"
LATE = "late"
TO_DO_NOW = "to_do_now"
DUE = "due"
COMING_UP = "coming_up"
PLANNED = "planned"
PAUSED = "paused"
NO_DATE = "no_date"
DONE = "done"
STATUSES = (
    OVERDUE,
    LATE,
    TO_DO_NOW,
    DUE,
    COMING_UP,
    PLANNED,
    PAUSED,
    NO_DATE,
    DONE,
)

UNDATED_RESULT = "undated_result"
UNCONFIRMED_RESULT = "unconfirmed_result"

# The states that count; of two results of one day, the later in this list is used.
VALID_STATES = (
    LabResultValidation.ENTERED,
    LabResultValidation.SOURCE_VERIFIED,
    LabResultValidation.USER_CONFIRMED,
)


@dataclass(frozen=True)
class DatedReason:
    """A reason with its dates. `days_overdue` holds only active days, and keeps its
    number during a pause. `days_active` is only for the rule of a substance."""

    reason: Reason
    start: date
    status: str
    due_on: date | None = None
    days_overdue: int = 0
    days_active: int | None = None


@dataclass(frozen=True)
class DueItem:
    """An analyte with its status. The first reason is the one that gives the status."""

    analyte: Analyte
    reasons: tuple[DatedReason, ...]
    last_result: Result | None = None

    @property
    def status(self) -> str:
        return self.reasons[0].status

    @property
    def due_on(self) -> date | None:
        return self.reasons[0].due_on

    @property
    def days_overdue(self) -> int:
        return self.reasons[0].days_overdue


@dataclass(frozen=True)
class ResultGap:
    """What the results leave in doubt. An `unconfirmed_result` carries the result."""

    code: str
    analyte: Analyte
    result: Result | None = None


@dataclass(frozen=True)
class DuePlan:
    day: date
    items: tuple[DueItem, ...]
    gaps: tuple[ResultGap, ...]


def _found(day: date | None) -> date:
    if day is None:
        raise ValueError("the panel and the histories are not of the same day")
    return day


def _first_day(history: ProtocolHistory) -> date:
    return _found(
        timeline.first_day(
            history.versions, history.in_effect_since, history.tracked_since
        )
    )


class _Timelines:
    """The protocols of the owner as seen on the stated day."""

    def __init__(self, inputs: DueInputs) -> None:
        self.day = inputs.day
        self._by_id = {history.id: history for history in inputs.histories}

    def _responsible(self, reason: Reason) -> list[ProtocolHistory]:
        """The protocol of the reason; for the Safety Core, all of them."""
        if reason.protocol_id is None:
            return list(self._by_id.values())
        return [self._by_id[reason.protocol_id]]

    def _in_effect(self, history: ProtocolHistory) -> ProtocolVersion | None:
        return timeline.version_on(history.versions, history.in_effect_since, self.day)

    def _counts(self, history: ProtocolHistory) -> bool:
        version = self._in_effect(history)
        return version is not None and version.snapshot["state"] in COUNTED_STATES

    def _item(self, reason: Reason, history: ProtocolHistory) -> dict[str, object]:
        """The intervention of the reason, as the version in effect holds it."""
        version = self._in_effect(history)
        if version is None or reason.intervention is None:
            raise ValueError("the reason names no intervention in effect")
        item: dict[str, object] = version.snapshot["interventions"][
            reason.intervention.position
        ]
        return item

    def _entry_day(self, reason: Reason, analyte: Analyte) -> date:
        """The day the substance or the measure entered the protocol; for the Safety
        Core, the earliest first day of a protocol that counts."""
        responsible = self._responsible(reason)
        if reason.protocol_id is None:
            days = [_first_day(h) for h in responsible if self._counts(h)]
            return _found(min(days, default=None))
        [history] = responsible
        versions, since = history.versions, history.in_effect_since
        if reason.intervention is None:
            entry = timeline.measure_entry_day(
                versions, since, analyte.loinc_code, self.day
            )
        else:
            item = self._item(reason, history)
            entry = timeline.entry_day(versions, since, item, self.day)
        return max(_found(entry), _first_day(history))

    def start(self, reason: Reason, analyte: Analyte) -> date:
        """The day from which the reason applies."""
        entry = self._entry_day(reason, analyte)
        return max(entry, reason.rule.first_active_on) if reason.rule else entry

    def is_active(self, reason: Reason) -> bool:
        return any(
            timeline.is_active_day(h.versions, h.in_effect_since, self.day)
            for h in self._responsible(reason)
        )

    def active_days_after(self, reason: Reason, day: date) -> int:
        return timeline.days_with_any_active(
            ((h.versions, h.in_effect_since) for h in self._responsible(reason)),
            day + timedelta(days=1),
            self.day,
        )

    def days_active(self, reason: Reason) -> int | None:
        if reason.intervention is None:
            return None
        [history] = self._responsible(reason)
        return timeline.days_active(
            history.versions,
            history.in_effect_since,
            self._item(reason, history),
            self.day,
        )


def _due_on(reason: Reason, start: date, measured_on: date | None) -> date | None:
    """None when the reason gives no date: a baseline with a result, or no interval."""
    if reason.code == BASELINE:
        return start if measured_on is None else None
    if reason.interval_days is None or not reason.gives_interval:
        return None  # Also without a result (Q3599)
    if measured_on is None:
        return start
    return max(start, measured_on + timedelta(days=reason.interval_days))


def _undated_status(reason: Reason) -> str:
    return DONE if reason.code == BASELINE else NO_DATE


def _active_status(
    reason: Reason, due_on: date, days_overdue: int, measured: bool, inputs: DueInputs
) -> str:
    """The status of a dated reason whose protocol is active on the stated day."""
    if days_overdue:
        return OVERDUE if reason.safety else LATE
    if not measured and due_on <= inputs.day:
        return TO_DO_NOW
    if due_on == inputs.day:
        return DUE
    within = due_on <= inputs.day + timedelta(days=inputs.window_days)
    return COMING_UP if within else PLANNED


def _dated(
    reason: Reason,
    analyte: Analyte,
    measured_on: date | None,
    timelines: _Timelines,
    inputs: DueInputs,
) -> DatedReason:
    start = timelines.start(reason, analyte)
    days_active = timelines.days_active(reason)
    due_on = _due_on(reason, start, measured_on)
    if due_on is None:
        status = _undated_status(reason)
        return DatedReason(reason, start, status, days_active=days_active)
    measured = measured_on is not None
    # Without a result nothing is ever late or overdue (Q2607).
    days = timelines.active_days_after(reason, due_on) if measured else 0
    status = (
        _active_status(reason, due_on, days, measured, inputs)
        if timelines.is_active(reason)
        else PAUSED
    )
    return DatedReason(reason, start, status, due_on, days, days_active)


def _reason_order(row: DatedReason) -> tuple[int, int, date]:
    """By status, then most days overdue, then earliest date; equal ones keep the order of
    the panel (Q3600)."""
    return (STATUSES.index(row.status), -row.days_overdue, row.due_on or date.max)


def _last_result(results: Iterable[Result], day: date) -> Result | None:
    """The newest result not after `day`. Of one day: a confirmed one first, then one
    with a get-based flag, so that a doubt is named (Q3601)."""
    dated = [
        (
            result.day,
            VALID_STATES.index(LabResultValidation(result.validation_state)),
            result.getbased_flag or "",
            result.report_id,
            result,
        )
        for result in results
        if result.day is not None and result.day <= day
    ]
    return max(dated, key=lambda row: row[:4])[4] if dated else None


def _result_gaps(
    analyte: Analyte, results: Iterable[Result], last: Result | None
) -> Iterator[ResultGap]:
    if any(result.day is None for result in results):
        yield ResultGap(UNDATED_RESULT, analyte)
    if (
        last is not None
        and last.validation_state == LabResultValidation.ENTERED
        and last.getbased_flag is not None
    ):
        yield ResultGap(UNCONFIRMED_RESULT, analyte, last)


def _due_item(
    item: PanelItem, last: Result | None, timelines: _Timelines, inputs: DueInputs
) -> DueItem:
    measured_on = last.day if last else None
    rows = [
        _dated(reason, item.analyte, measured_on, timelines, inputs)
        for reason in item.reasons
    ]
    return DueItem(item.analyte, tuple(sorted(rows, key=_reason_order)), last)


def compute_due(panel: Panel, inputs: DueInputs) -> DuePlan:
    """The dates and statuses of a panel that was computed for the same stated day."""
    timelines = _Timelines(inputs)
    valid: defaultdict[str, list[Result]] = defaultdict(list)
    for result in inputs.results:
        if result.validation_state in VALID_STATES:
            valid[result.loinc_code].append(result)

    items: list[DueItem] = []
    gaps: list[ResultGap] = []
    for item in panel.items:
        results = valid[item.analyte.loinc_code]
        last = _last_result(results, inputs.day)
        items.append(_due_item(item, last, timelines, inputs))
        gaps += _result_gaps(item.analyte, results, last)
    gaps.sort(key=lambda gap: (gap.code != UNDATED_RESULT, gap.analyte))
    return DuePlan(inputs.day, tuple(items), tuple(gaps))
