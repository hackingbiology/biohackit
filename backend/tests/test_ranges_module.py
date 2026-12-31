# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The catalog of values refuses a number without a source and a quotation (#719)."""

import copy
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

FOLDER = Path(__file__).resolve().parents[2] / "ranges"


@pytest.fixture(scope="module")
def build() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ranges_build", FOLDER / "build.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rows_and_generated_files_are_valid(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.argv", ["build.py", "--check"])
    assert build.main() == 0


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"high": "0.51"}, "is not in the quotation"),
        ({"source": "nobody"}, "source missing"),
        ({"kind": "context_limit"}, "names the situation"),
        ({"low": None, "high": None}, "no bound"),
    ],
)
def test_a_wrong_row_is_refused(
    build: ModuleType, change: dict[str, str | None], words: str
) -> None:
    data = json.loads((FOLDER / "rows.json").read_text())
    sources = json.loads((FOLDER / "sources.json").read_text())
    row = {**copy.deepcopy(data["rows"][0]), **change}
    assert any(words in p for p in build.problems([row], sources, data["indicators"]))
