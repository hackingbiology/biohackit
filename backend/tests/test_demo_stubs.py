# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""x05 b2: DEMO-STUB helper, stub inventory gate, demo dataset check."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from demo import stubs as stub_module
from demo.stubs import demo_stub

ROOT = Path(__file__).resolve().parents[2]
CHANGE = "x05-product-walkthrough"
# Built by concatenation so this file holds no literal marker for the scanner.
MARK = "DEMO-STUB" + "("


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "tools/demo" / f"{name}.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stubs = load("stubs")
check_dataset = load("check_dataset")


@demo_stub("x05-product-walkthrough#a4b2", {"personas": 3})
def persona_summary() -> object:
    raise AssertionError("the body never runs")


def test_stub_outside_demo_mode(settings: object) -> None:
    # scenario: product-walkthrough::stub-outside-demo-mode
    settings.BIOHACKIT_DEMO_MODE = False  # type: ignore[attr-defined]
    with pytest.raises(NotImplementedError, match=CHANGE + "#a4b2"):
        persona_summary()


def test_stub_returns_recorded_result_in_demo_mode(settings: object) -> None:
    # scenario: product-walkthrough::stub-outside-demo-mode
    settings.BIOHACKIT_DEMO_MODE = True  # type: ignore[attr-defined]
    assert persona_summary() == {"personas": 3}


def make_repo(tmp_path: Path, marker_id: str) -> Path:
    tasks = tmp_path / "openspec/changes" / CHANGE / "tasks.md"
    tasks.parent.mkdir(parents=True)
    tasks.write_text("- [ ] a4 (code) x\n- [x] b2 (code) y\n", encoding="utf-8")
    src = tmp_path / "backend/app/views.py"
    src.parent.mkdir(parents=True)
    src.write_text(f"x = 1\n# {MARK}{CHANGE}#{marker_id})\n", encoding="utf-8")
    return tmp_path


def run_tool(name: str, *args: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "tools/demo" / name), *map(str, args)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_inventory_lists_known_task(tmp_path: Path) -> None:
    # scenario: product-walkthrough::stub-inventory
    result = run_tool("stubs.py", make_repo(tmp_path, "a4"))
    assert result.returncode == 0, result.stdout
    assert "backend/app/views.py:2" in result.stdout
    assert "1 DEMO-STUB marker(s), 0 unresolved" in result.stdout


def test_inventory_fails_on_unknown_task(tmp_path: Path) -> None:
    # scenario: product-walkthrough::stub-inventory
    result = run_tool("stubs.py", make_repo(tmp_path, "zz9"))
    assert result.returncode == 1
    assert f"backend/app/views.py:2: {MARK}{CHANGE}#zz9) MISSING" in result.stdout


def test_stub_rejects_malformed_id() -> None:
    # scenario: product-walkthrough::stub-inventory
    with pytest.raises(ValueError, match="change-id"):
        getattr(stub_module, "demo" + "_stub")("a4", None)


@pytest.mark.parametrize("bad", ["a4", "X05#a4", "x05#"])
def test_inventory_fails_on_malformed_marker(tmp_path: Path, bad: str) -> None:
    # scenario: product-walkthrough::stub-inventory
    repo = make_repo(tmp_path, "a4")
    src = repo / "backend/app/views.py"
    src.write_text(f"# {MARK}{bad})\n", encoding="utf-8")
    result = run_tool("stubs.py", repo)
    assert result.returncode == 1
    assert "backend/app/views.py:1: malformed" in result.stdout


def test_inventory_resolves_decorator_ids(tmp_path: Path) -> None:
    # scenario: product-walkthrough::stub-inventory
    repo = make_repo(tmp_path, "a4")
    src = repo / "backend/app/views.py"
    call = "demo_stub" + "("
    src.write_text(f'@{call}"{CHANGE}#zz9", 1)\ndef f(): ...\n', encoding="utf-8")
    result = run_tool("stubs.py", repo)
    assert result.returncode == 1
    assert f"backend/app/views.py:1: {MARK}{CHANGE}#zz9) MISSING" in result.stdout
    src.write_text(f'@{call}"{CHANGE}#a4", 1)\ndef f(): ...\n', encoding="utf-8")
    assert run_tool("stubs.py", repo).returncode == 0
    src.write_text(f"@{call}ID, 1)\ndef f(): ...\n", encoding="utf-8")
    result = run_tool("stubs.py", repo)
    assert result.returncode == 1
    assert "backend/app/views.py:1: demo_stub call without a literal" in result.stdout


def test_inventory_scans_qualified_and_multiline_calls(tmp_path: Path) -> None:
    # scenario: product-walkthrough::stub-inventory
    repo = make_repo(tmp_path, "a4")
    src = repo / "backend/app/views.py"
    call = "demo_stub" + "("
    src.write_text(f'@stubs.{call}"{CHANGE}#zz9", 1)\ndef f(): ...\n', encoding="utf-8")
    result = run_tool("stubs.py", repo)
    assert result.returncode == 1
    assert f"backend/app/views.py:1: {MARK}{CHANGE}#zz9) MISSING" in result.stdout
    src.write_text(
        f'@{call}\n    "{CHANGE}#a4",\n    1,\n)\ndef f(): ...\n', encoding="utf-8"
    )
    assert run_tool("stubs.py", repo).returncode == 0
    src.write_text(
        f'@{call}\n    "{CHANGE}#zz9",\n    1,\n)\ndef f(): ...\n', encoding="utf-8"
    )
    result = run_tool("stubs.py", repo)
    assert result.returncode == 1
    assert f"backend/app/views.py:1: {MARK}{CHANGE}#zz9) MISSING" in result.stdout


def test_inventory_passes_on_current_repo() -> None:
    # scenario: product-walkthrough::stub-inventory
    assert run_tool("stubs.py").returncode == 0


def write(path: Path, content: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        content if isinstance(content, str) else json.dumps(content), encoding="utf-8"
    )
    return path


GOOD = {
    "pseudonym": "vitd_fan",
    "post_url": "https://example.org/t/1/2",
    "snapshot_hash": "ab" * 32,
}


def dataset_run(tmp_path: Path, removals: str = "") -> subprocess.CompletedProcess[str]:
    rem = write(tmp_path / "removals.txt", "# header\n" + removals)
    return run_tool("check_dataset.py", tmp_path / "data", rem)


def test_dataset_clean_passes(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/records.json", [GOOD])
    write(tmp_path / "data/lines.jsonl", json.dumps(GOOD) + "\n")
    assert dataset_run(tmp_path, "someone_else\n").returncode == 0


def test_dataset_missing_dir_passes(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    result = run_tool("check_dataset.py", tmp_path / "absent")
    assert result.returncode == 0
    assert "nothing to check" in result.stdout


@pytest.mark.parametrize(
    ("name", "content", "removals"),
    [
        ("mail.json", [{**GOOD, "note": "write to jo@example.org"}], ""),
        ("avatar.json", [{**GOOD, "avatar": "https://x.org/user_avatar/a.png"}], ""),
        ("gravatar.json", [{**GOOD, "img": "https://gravatar.com/z"}], ""),
        ("nohash.json", [{"pseudonym": "p", "post_url": "https://x.org/1"}], ""),
        (
            "nourl.jsonl",
            json.dumps({"pseudonym": "p", "snapshot_hash": "ab"}) + "\n",
            "",
        ),
        ("removed.json", [GOOD], "VitD_Fan\n"),
        (
            "otherkey.json",
            [{**GOOD, "pseudonym": "x", "quote": "by Gone_User"}],
            "gone_user\n",
        ),
        ("notes.txt", "thanks gone_user for the series", "gone_user\n"),
        ("nokeys.json", [{"loinc": "1989-3", "value": 30}], ""),
        ("nokeys.jsonl", json.dumps({"loinc": "1989-3"}) + "\n", ""),
        ("object.json", {"records": [GOOD]}, ""),
        ("scalar.json", [GOOD, 5], ""),
        ("other.csv", "a,b\n1,2\n", ""),
    ],
)
def test_dataset_violations_name_the_file(
    tmp_path: Path, name: str, content: object, removals: str
) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data" / name, content)
    write(tmp_path / "data/clean.json", [GOOD])
    result = dataset_run(tmp_path, removals)
    assert result.returncode == 1
    assert str(tmp_path / "data" / name) in result.stdout
    assert removals or "clean.json" not in result.stdout


def test_dataset_escaped_json_cannot_hide_data(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/uni.json", [{**GOOD, "pseudonym": "jos\u00e9_k"}])
    write(tmp_path / "data/mail.json", [{**GOOD, "note": "jo\u0040example.org"}])
    write(tmp_path / "data/clean.json", [GOOD])
    result = dataset_run(tmp_path, "jose\u0301_k\n")
    assert result.returncode == 1
    assert str(tmp_path / "data/uni.json") in result.stdout
    assert str(tmp_path / "data/mail.json") in result.stdout
    assert "clean.json" not in result.stdout


DIST = {
    "corpus": {"posts": 1},
    "analytes": [{"loinc_code": "1-1", "n": 2, "min": "1", "max": "2"}],
    "therapies": [],
}
SAMPLED = {"kind": "sampled", "note": "sampled from distribution 1-1/ng/mL"}
POST = {"kind": "post", "post_url": "https://x.org/t/1", "snapshot_hash": "ab"}


def test_distributions_file_valid_passes(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/a.distributions.json", DIST)
    assert dataset_run(tmp_path).returncode == 0


@pytest.mark.parametrize(
    "content",
    [
        {"analytes": DIST["analytes"]},
        {**DIST, "analytes": [{"n": 0}]},
        {**DIST, "analytes": [{"n": "3"}]},
        {**DIST, "analytes": [{"n": True}]},
        {**DIST, "analytes": 5},
        {**DIST, "therapies": {"n": 1}},
        {**DIST, "analytes": ["x"]},
    ],
)
def test_malformed_distributions_report_the_file(
    tmp_path: Path, content: object
) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/a.distributions.json", content)
    result = dataset_run(tmp_path)
    assert result.returncode == 1
    assert str(tmp_path / "data/a.distributions.json") in result.stdout
    assert "Traceback" not in result.stderr


def persona_file(block: object) -> dict[str, object]:
    return {"personas": [{"labs": [{"points": [{"provenance": block}]}]}]}


def test_personas_file_valid_passes(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/personas.json", persona_file(SAMPLED))
    write(tmp_path / "data/x.personas.json", persona_file(POST))
    assert dataset_run(tmp_path).returncode == 0


@pytest.mark.parametrize(
    "content",
    [
        persona_file({"kind": "post", "post_url": "https://x.org/t/1"}),
        persona_file({"kind": "sampled"}),
        persona_file("x"),
        {"personas": [{"labs": [{"points": [{"value": "1"}]}]}]},
        {"personas": [{"labs": [{"points": [{"provenance": SAMPLED}, {"v": "1"}]}]}]},
        {"personas": [{"therapies": [{"dose": "5"}]}]},
        {"personas": [{"labs": [{"value": "5"}], "therapies": [{"provenance": POST}]}]},
        {"personas": [{"labs": [{"points": []}], "therapies": [{"provenance": POST}]}]},
        {
            "personas": [
                {"vitals": [{"value": "5"}], "therapies": [{"provenance": POST}]}
            ]
        },
        {"personas": [{"labs": [{"points": [{"provenance": SAMPLED}], "value": "5"}]}]},
        {"personas": [{"labs": ["x"]}]},
        {"personas": [{"labs": {"a": 1}, "therapies": [{"provenance": POST}]}]},
        {"personas": ["x"]},
        {"personas": []},
        [GOOD],
    ],
)
def test_personas_file_violations_name_the_file(
    tmp_path: Path, content: object
) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(tmp_path / "data/personas.json", content)
    result = dataset_run(tmp_path)
    assert result.returncode == 1
    assert str(tmp_path / "data/personas.json") in result.stdout


def test_personas_file_therapy_with_provenance_passes(tmp_path: Path) -> None:
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    write(
        tmp_path / "data/personas.json",
        {"personas": [{"therapies": [{"provenance": POST}]}]},
    )
    assert dataset_run(tmp_path).returncode == 0
