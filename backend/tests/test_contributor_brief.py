# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The prompt a contributor gives to an AI model (tools/contrib/brief.py)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def brief(*args: str) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, "tools/contrib/brief.py", *args]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True)


def test_the_brief_holds_rules_role_task_and_scenarios():
    out = brief("f3").stdout
    assert "Never invent" in out and "# Role: implementer" in out
    assert "# Task f3 of M09" in out and "Chart and table" in out
    assert "dashboards-and-doctor-view::the-table-says-what-the-chart-says" in out
    assert "- **THEN**" in out


def test_core_and_unknown_tasks_are_refused():
    assert "core team" in brief("r1").stderr
    unknown = brief("zz")
    assert unknown.returncode != 0 and "no task 'zz'" in unknown.stderr


def test_every_file_the_brief_names_exists():
    out = brief("a1").stdout.split("# Read first")[1]
    paths = [line[2:] for line in out.splitlines() if line.startswith("- ")]
    assert paths and all((ROOT / path).is_file() for path in paths)
