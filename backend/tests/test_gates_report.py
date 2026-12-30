# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests of the report at the end of tools/autodev2/gates.sh.

The real script runs in a temporary repository where every tool it calls is a stub, so no
gate does any work: only the way the script reports the results is under test.
"""

import os
import subprocess
from pathlib import Path

import pytest

GATES = Path(__file__).resolve().parents[2] / "tools" / "autodev2" / "gates.sh"
# Exits 1 when its first argument is one of the words of STUB_FAIL, otherwise 0.
STUB = '#!/bin/sh\ncase " $STUB_FAIL " in *" $1 "*) exit 1 ;; esac\nexit 0\n'


def git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(["git", "-C", str(repo), *identity, *args], check=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository without a frontend, with stubs for python3 and the backend tools."""
    root = tmp_path / "repo"
    tools = root / "backend" / ".venv" / "bin"
    tools.mkdir(parents=True)
    (root / "bin").mkdir()
    for stub in (
        root / "bin" / "python3",
        *(tools / n for n in ("ruff", "python", "pytest")),
    ):
        stub.write_text(STUB, encoding="utf-8")
        stub.chmod(0o755)
    git(root, "init", "-q", "-b", "main")
    git(root, "commit", "-q", "--allow-empty", "-m", "base")
    return root


def run_gates(repo: Path, failing: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "BASE_COVERED"}
    env |= {
        "PATH": f"{repo / 'bin'}{os.pathsep}{env['PATH']}",
        "GATES_SLOT_HELD": "1",  # no machine-wide slot: the stubs use no CPU
        "STUB_FAIL": failing,
    }
    return subprocess.run(
        ["bash", str(GATES), "main"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def test_failed_gates_are_named_in_the_last_lines(repo: Path) -> None:
    # scenario: dev-process::failed-gates-named-at-the-end
    done = run_gates(repo, "check tools/audit/pip_audit_gate.py")

    lines = done.stdout.splitlines()
    assert lines[-2:] == ["FAILED GATES: ruff check, pip-audit", "GATES FAILED"]
    assert "!!! GATE FAILED: ruff check" in lines
    assert "!!! GATE FAILED: pip-audit" in lines
    assert done.returncode == 1


def test_no_failed_gate_prints_no_names(repo: Path) -> None:
    # scenario: dev-process::failed-gates-named-at-the-end
    done = run_gates(repo, "")

    assert done.stdout.splitlines()[-1] == "ALL GATES PASSED"
    assert "FAILED GATES" not in done.stdout
    assert done.returncode == 0
