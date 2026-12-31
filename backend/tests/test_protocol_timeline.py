# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The timeline of protocol versions (M05 a1, design 3.1). Pure functions on unsaved
versions, without a database. Every name, id and date is invented."""

from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

import pytest

from protocols import timeline
from protocols.models import ProtocolVersion

DAY = date(2026, 3, 2)
A: dict[str, Any] = {"name": "Substance A"}
B: dict[str, Any] = {"name": "Substance B"}


def _at(offset: int, hour: int = 12) -> datetime:
    return datetime(DAY.year, DAY.month, DAY.day, hour, tzinfo=UTC) + timedelta(offset)


def _day(offset: int) -> date:
    return DAY + timedelta(days=offset)


def _versions(*rows: tuple[int, str, list[dict[str, Any]]]) -> list[ProtocolVersion]:
    """One version for each (days after DAY, state, interventions)."""
    return [
        ProtocolVersion(
            number=number,
            created_at=_at(offset),
            snapshot={"state": state, "interventions": items},
        )
        for number, (offset, state, items) in enumerate(rows, start=1)
    ]


def _number(versions: list[ProtocolVersion], since: date | None, day: date) -> int:
    version = timeline.version_on(versions, since, day)
    return 0 if version is None else version.number


# scenario: measurement-planning::version-in-effect-on-a-date
def test_a_date_gives_the_version_that_was_in_effect():
    versions = _versions((0, "active", [A]), (7, "active", [A]))
    numbers = [_number(versions, None, _day(i)) for i in (-1, 0, 1, 6, 7, 8, 400)]
    assert numbers == [0, 1, 1, 1, 2, 2, 2]


# scenario: measurement-planning::two-versions-on-one-day
def test_two_versions_of_one_day_give_the_later_one():
    versions = _versions((0, "active", [A]), (3, "paused", [A]), (3, "active", [B]))
    assert _number(versions, None, _day(3)) == 3
    assert _number(versions, None, _day(2)) == 1
    assert timeline.is_active_day(versions, None, _day(3))


def test_a_draft_has_no_version_in_effect():
    assert timeline.version_on([], DAY, DAY) is None
    assert not timeline.is_active_day([], DAY, DAY)
    assert timeline.first_day([], DAY, DAY) is None
    assert timeline.entry_day([], DAY, A, DAY) is None
    assert timeline.days_active([], DAY, A, DAY) == 0


@pytest.mark.parametrize(("since", "expected"), [(-5, -5), (0, 0), (1, 0), (None, 0)])
def test_version_1_counts_from_in_effect_since_unless_it_is_later(since, expected):
    [first, second] = _versions((0, "active", [A]), (4, "active", [A]))
    stated = None if since is None else _day(since)
    assert timeline.effective_day(first, stated) == _day(expected)
    assert timeline.effective_day(second, stated) == _day(4)


def test_a_day_is_the_utc_date_of_the_creation():
    [version] = _versions((0, "active", [A]))
    ahead = timezone(timedelta(hours=8))
    version.created_at = datetime(2026, 3, 3, 2, 0, tzinfo=ahead)
    assert timeline.effective_day(version, None) == DAY


def test_the_first_day_is_the_later_of_tracking_and_version_1():
    versions = _versions((0, "active", [A]), (9, "active", [A]))
    assert timeline.first_day(versions, _day(-30), _day(-2)) == _day(-2)
    assert timeline.first_day(versions, None, _day(-2)) == DAY


def test_a_pause_and_a_completion_are_not_active_days():
    versions = _versions(
        (0, "active", [A]),
        (5, "paused", [A]),
        (8, "active", [A]),
        (8, "active", [A]),
        (10, "completed", [A]),
    )
    active = [
        i for i in range(-2, 14) if timeline.is_active_day(versions, None, _day(i))
    ]
    assert active == [0, 1, 2, 3, 4, 8, 9]
    # The count of any period is the number of its active days.
    for first in range(-2, 14):
        for last in range(-2, 14):
            counted = timeline.active_days(versions, None, _day(first), _day(last))
            assert counted == sum(first <= i <= last for i in active), (first, last)


@pytest.mark.parametrize(
    ("other", "same"),
    [
        ({"name": "  substance   a "}, True),
        ({"name": "Other", "substance_id": 7}, True),
        ({"name": "Other", "product_id": 3}, True),
        ({"name": "Other", "substance_id": 3, "product_id": 7}, False),
        ({"name": "Other"}, False),
    ],
)
def test_same_substance_by_link_by_product_or_by_name(other, same):
    item = {**A, "substance_id": 7, "product_id": 3}
    assert timeline.same_substance(item, other) is same
    assert timeline.same_substance(other, item) is same


def test_two_items_without_a_link_are_not_the_same():
    assert not timeline.same_substance(A, B)
    assert not timeline.same_substance(
        {**A, "product_id": None}, {**B, "product_id": None}
    )


def test_the_entry_day_is_the_start_of_the_unbroken_stretch():
    versions = _versions(
        (0, "active", [A]),
        (3, "active", [B]),
        (6, "active", [B, A]),
        (9, "paused", [{**A, "amount": "2"}]),
        (12, "active", [A]),
    )
    assert timeline.entry_day(versions, _day(-4), A, _day(2)) == _day(-4)
    assert timeline.entry_day(versions, _day(-4), A, _day(4)) is None
    assert timeline.entry_day(versions, _day(-4), A, _day(7)) == _day(6)
    assert timeline.entry_day(versions, _day(-4), A, _day(20)) == _day(6)
    # Days 6 to 8 and 12 to 13: the pause is not counted.
    assert timeline.days_active(versions, None, A, _day(13)) == 5
    assert timeline.days_active(versions, None, A, _day(4)) == 0


def test_a_link_added_before_a_rename_keeps_the_entry_day():
    versions = _versions(
        (0, "active", [A, B]),
        (3, "active", [{**A, "substance_id": 7}, B]),
        (6, "active", [{"name": "Brand C", "substance_id": 7}, B]),
    )
    renamed = versions[2].snapshot["interventions"][0]
    assert timeline.entry_day(versions, None, renamed, _day(6)) == DAY
    unlinked = _versions((0, "active", [A]), (6, "active", [renamed]))
    assert timeline.entry_day(unlinked, None, renamed, _day(6)) == _day(6)


def test_days_with_any_active_counts_each_day_once():
    first = _versions((0, "active", [A]), (5, "paused", [A]), (9, "active", [A]))
    second = _versions((3, "active", [B]), (7, "completed", [B]))
    third = _versions((4, "active", [B]), (5, "completed", [B]))
    protocols = [(first, None), (second, _day(2)), (third, None), ([], None)]
    active = {
        i
        for i in range(-2, 13)
        for versions, since in protocols
        if timeline.is_active_day(versions, since, _day(i))
    }
    assert active == {0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12}
    for start in range(-2, 13):
        for end in range(-2, 13):
            expected = sum(start <= i <= end for i in active)
            for rows in (protocols, protocols[::-1]):
                counted = timeline.days_with_any_active(rows, _day(start), _day(end))
                assert counted == expected, (start, end)


def test_the_entry_day_of_a_measure_moves_only_when_it_was_removed():
    def measure(code: str, **over: Any) -> dict[str, Any]:
        return {"loinc_code": code, "purpose": "safety", **over}

    versions = _versions(*((offset, "active", [A]) for offset in (0, 3, 6, 9)))
    declared = [
        [measure("0000-A"), measure("0000-B")],
        [measure("0000-B", interval_days=9)],
        [measure("0000-B", purpose="efficacy", optional=True), measure("0000-A")],
        [measure("0000-A", interval_days=5), measure("0000-B")],
    ]
    for version, measures in zip(versions, declared, strict=True):
        version.snapshot["measures"] = measures

    def entry(code: str, offset: int) -> date | None:
        return timeline.measure_entry_day(versions, _day(-4), code, _day(offset))

    assert [entry("0000-B", i) for i in (0, 4, 7, 20)] == [_day(-4)] * 4
    assert entry("0000-A", 2) == _day(-4)
    assert entry("0000-A", 4) is None
    assert (entry("0000-A", 7), entry("0000-A", 20)) == (_day(6), _day(6))
    assert (entry("0000-C", 20), entry("0000-B", -9)) == (None, None)
