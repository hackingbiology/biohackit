# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The public register of activity (tools/register/register.py)."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools/register/register.py"
spec = importlib.util.spec_from_file_location("register", SCRIPT)
assert spec and spec.loader
register = importlib.util.module_from_spec(spec)
spec.loader.exec_module(register)


def test_entry_in_two_languages_with_its_proof():
    message = "[E01] Import (#703)\n\nNews: Catalog — It opens.\nNews-it: Catalogo — Apre.\nRefs #4"
    found = register.entry("biohackit", "abc1234", message)
    assert found["stream"] == "evidence"
    assert found["en"] == {"title": "Catalog", "text": "It opens."}
    assert found["it"] == {"title": "Catalogo", "text": "Apre."}
    assert found["commits"] == ["biohackit@abc1234"]
    assert found["issues"] == ["biohackit#703", "biohackit#4"]


def test_the_other_repository_is_its_own_work_stream():
    found = register.entry(
        "biomarkers-range",
        "abc1234",
        "Table (#2, hackingbiology/biohackit#7)\n\nNews: Table — It grows.",
    )
    assert found["stream"] == "biomarkers"
    assert found["issues"] == ["biomarkers-range#2", "biohackit#7"]


@pytest.mark.parametrize(
    "message",
    [
        "[M02] No news line",
        "[M02] x\n\nNews: Only a title",
        "[M02] x\n\nNews: Test site — Now at 10.0.0.1.",
        "[M02] x\n\nNews: Cost — The weekly cap is lower.",
    ],
)
def test_left_out(message):
    assert register.entry("biohackit", "abc1234", message) is None


def git(where, *args):
    command = [
        "git",
        "-C",
        str(where),
        "-c",
        "user.name=a",
        "-c",
        "user.email=a@example.org",
    ]
    done = subprocess.run([*command, *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


def test_new_commits_are_added_once_and_shown(tmp_path, monkeypatch):
    repos = [tmp_path / "one", tmp_path / "two"]
    state = {}
    for name, where in zip(("biohackit", "biomarkers-range"), repos, strict=True):
        where.mkdir()
        git(where, "init", "-q")
        git(where, "commit", "-q", "--allow-empty", "-m", "start")
        state[name] = git(where, "rev-parse", "--short", "HEAD")
        git(
            where,
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            f"x\n\nNews: {name} <b> — Done.",
        )
    log = tmp_path / "log"
    (log / "days").mkdir(parents=True)
    (log / "state.json").write_text(json.dumps(state))
    monkeypatch.setattr(register, "ROOT", repos[0])
    monkeypatch.setattr(register, "LOG", log)
    rule = register.re.compile("never published")
    monkeypatch.setattr(register, "forbidden", lambda: rule)
    assert register.add(repos[1]) == 2
    assert register.add(repos[1]) == 0
    shown = register.page()
    assert shown.count("<article ") == 2
    assert "biomarkers-range &lt;b&gt;" in shown


def test_an_entry_without_proof_or_english_is_a_problem():
    item = {
        "stream": "other",
        "commits": [],
        "issues": [],
        "it": {"title": "a", "text": ""},
    }
    found = register.problems({"date": "2027-01-01", "entries": [item]})
    assert len(found) == 4
