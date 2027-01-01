# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Projected dates and the type of a reason (M05 b4 part 2, design 3.7). No database: a
query fails the test. Every name, code and interval is invented. Days are counted from
DAY."""

from datetime import date, timedelta

import pytest

from planning import due, panel
from planning.due import DatedReason, DueItem
from planning.inputs import Analyte
from planning.panel import Reason
from planning.projection import TYPES, projected_dates, type_of

DAY = date(2026, 3, 2)
MARK_A = Analyte("0000-A", "Marker A")


def _dated(
    interval: int | None,
    due_in: int | None,
    status: str = due.PLANNED,
    code: str = panel.SAFETY_RULE,
    optional: bool = False,
) -> DatedReason:
    reason = Reason(
        code,
        optional=optional,
        interval_days=interval,
        gives_interval=interval is not None,
    )
    due_on = None if due_in is None else DAY + timedelta(days=due_in)
    return DatedReason(reason, DAY - timedelta(days=500), status, due_on)


def _offsets(*reasons: DatedReason) -> list[int]:
    return [
        (later.date - DAY).days
        for later in projected_dates(DueItem(MARK_A, reasons), DAY)
    ]


# scenario: measurement-planning::an-overdue-test-projects-no-past-date
@pytest.mark.parametrize("late_by", [1, 99, 100, 101, 450])
def test_an_overdue_test_is_projected_from_the_stated_day(late_by: int):
    found = _offsets(_dated(100, -late_by, due.OVERDUE))
    assert found == [100, 200, 300]


def test_a_test_to_come_is_projected_from_its_due_date():
    assert _offsets(_dated(100, 30)) == [130, 230, 330]
    assert _offsets(_dated(100, 0, due.DUE)) == [100, 200, 300]


def test_the_last_day_is_366_days_after_the_stated_day():
    assert _offsets(_dated(366, 0)) == [366]
    assert _offsets(_dated(366, 1)) == []
    assert _offsets(_dated(367, 0)) == []
    assert _offsets(_dated(1, 364)) == [365, 366]
    assert _offsets(_dated(10, 400)) == []


def test_a_paused_test_has_no_projected_date():
    assert _offsets(_dated(100, -5, due.PAUSED)) == []


def test_without_a_date_or_an_interval_there_is_none():
    assert _offsets(_dated(None, None, due.NO_DATE)) == []
    assert _offsets(_dated(None, -5, due.TO_DO_NOW, panel.BASELINE)) == []


def test_only_the_reason_that_gives_the_due_date_is_repeated():
    first = _dated(200, -5, due.OVERDUE)
    other = _dated(10, 3, due.PLANNED, panel.DECLARED_EFFICACY)
    assert _offsets(first, other) == [200]
    [later] = projected_dates(DueItem(MARK_A, (first, other)), DAY)
    assert (later.type, later.reason) == ("safety", "safety_rule")


# The order of `panel.REASONS`.
@pytest.mark.parametrize(
    ("code", "expected"),
    list(
        zip(
            panel.REASONS,
            ("safety", "safety", "safety", "efficacy", "baseline"),
            strict=True,
        )
    ),
)
def test_each_reason_has_one_type_and_an_optional_one_is_only_optional(
    code: str, expected: str
):
    assert type_of(Reason(code)) == expected
    assert type_of(Reason(code, optional=True)) == "optional"
    assert {expected, "optional"} <= set(TYPES)
