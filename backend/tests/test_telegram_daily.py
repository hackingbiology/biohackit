# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The daily Telegram update (tools/telegram/daily.py)."""

import datetime as dt
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools/telegram/daily.py"
spec = importlib.util.spec_from_file_location("telegram_daily", SCRIPT)
assert spec and spec.loader
daily = importlib.util.module_from_spec(spec)
spec.loader.exec_module(daily)
DAY = dt.date(2026, 12, 29)


def test_news_line_is_used_and_escaped():
    message = "[E01] Import (#703)\n\nNews: Catalog — Doses < 5 & sources\nRefs #4"
    text = daily.compose([("abc1234", message)], DAY)
    assert "Tuesday 29 December" in text
    assert "💊 <b>Interventions &amp; protocols</b>" in text
    assert "<b>Catalog</b> — Doses &lt; 5 &amp; sources" in text
    assert "/issues/703" in text and "/commit/abc1234" in text


def test_subject_is_the_fallback_without_plan_codes():
    message = "[M02] TG-o part 5: a user finds their own lab reports. A new GET route"
    text = daily.compose([("abc1234", message)], DAY)
    assert "<b>A user finds their own lab reports</b>" in text


@pytest.mark.parametrize(
    "message",
    [
        "digest 2026-12-29",
        "wip",
        "tickets: created issues from outbox [skip ci]",
        "[review] A defect",
        "[M02] Server at 192.0.2.1",
        "[M02] Mail to a@example.org",
        "[M02] Import\n\nNews: Import — the weekly cap is 3%",
    ],
)
def test_no_activity_or_forbidden_text_posts_nothing(message):
    assert daily.compose([("abc1234", message)], DAY) is None


def test_a_long_period_is_capped_and_says_so():
    commits = [(f"{n:07d}", f"[M04] Change {n}") for n in range(40)]
    text = daily.compose(commits, DAY)
    assert "28 more not listed here" in text and len(text) < 4000
