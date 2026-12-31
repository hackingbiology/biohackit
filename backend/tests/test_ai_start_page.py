# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The start page, the instructions file and the facts on each AI stay aligned (#717)."""

import copy
import datetime as dt
import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "docs" / "export_ai_start.py"


@pytest.fixture(scope="module")
def script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_ai_start", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_page_content_is_up_to_date(script: ModuleType) -> None:
    assert script.main(["--check"]) == 0


def test_a_fact_without_a_source_is_refused(script: ModuleType) -> None:
    clients = json.loads(script.CLIENTS.read_text())
    broken = copy.deepcopy(clients)
    del broken["clients"][0]["facts"]["mcp"]["source"]
    with pytest.raises(ValueError, match="a source is missing"):
        script.build(broken, "---\nx\n---\nbody")


def test_old_facts_are_reported(script: ModuleType) -> None:
    clients = {
        "max_age_days": 45,
        "clients": [
            {"id": "a", "checked": "2026-01-01"},
            {"id": "b", "checked": "2026-02-10"},
        ],
    }
    assert script.old(clients, dt.date(2026, 2, 20)) == ["a"]


def test_the_format_in_the_instructions_is_valid_and_empty(script: ModuleType) -> None:
    block = re.search(r"```json\n(.*?)```", script.SKILL.read_text(), re.S)
    assert block
    data = json.loads(block.group(1))
    assert data["format"] == "biohackit-draft/1"
    assert data["intakes"][0]["ingredients"][0]["amount"] == ""
    assert data["lab_reports"][0]["results"][0]["value"] == ""
