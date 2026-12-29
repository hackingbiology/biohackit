# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests of tools/portability/check.py (the portability gate)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "portability" / "check.py"
PYPROJECT = '[project]\nname = "x"\nversion = "1"\ndependencies = ["Django>=5.0"]\n'
COMPOSE = "services:\n  db:\n    image: x\n  backend:\n    image: y\n  frontend:\n    image: z\nvolumes:\n  v:\n"
# Staging is one container since x04 e2: its baseline holds one service.
STAGING_COMPOSE = "services:\n  frontend:\n    image: z\nvolumes:\n  v:\n"
ADAPTER = "backend/terminology/search_backends/postgres.py"
MIG = "backend/terminology/migrations/"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("portability_check", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = _load()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "backend").mkdir()
    (tmp_path / "frontend").mkdir()
    (tmp_path / "backend/pyproject.toml").write_text(PYPROJECT)
    (tmp_path / "frontend/package.json").write_text('{"dependencies": {"next": "1"}}')
    (tmp_path / "docker-compose.yml").write_text(COMPOSE)
    (tmp_path / "docker-compose.staging.yml").write_text(STAGING_COMPOSE)
    return tmp_path


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _run(root: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = check.main([str(root)])
    return code, capsys.readouterr().out


def test_clean_tree_passes(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # scenario: self-contained-runtime::portability-gate
    assert _run(repo, capsys)[0] == 0


def test_real_repository_passes(capsys: pytest.CaptureFixture[str]) -> None:
    # scenario: self-contained-runtime::portability-gate
    assert check.main([]) == 0
    assert "ok" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("rel", "text", "needle"),
    [
        (
            "backend/core/views.py",
            "from django.contrib.postgres.search import SearchVector\n",
            "views.py:1",
        ),
        ("backend/core/a.py", "import django.contrib.postgres\n", "a.py:1"),
        (
            MIG + "0099_x.py",
            "from django.contrib.postgres.indexes import GinIndex\n",
            "0099_x.py:1",
        ),
        (
            MIG + "0098_x.py",
            "from django.db import migrations\nX = migrations.RunSQL('select 1')\n",
            "0098_x.py:2",
        ),
        (MIG + "0097_x.py", "from django.db.migrations import RunSQL\n", "0097_x.py:1"),
        ("backend/core/b.py", "x = RunSQL\n", "b.py:1"),
        ("backend/core/c.py", "from django.contrib import postgres\n", "c.py:1"),
        ("backend/core/d.py", "from django.contrib import postgres as pg\n", "d.py:1"),
    ],
)
def test_python_violations(
    repo: Path, capsys: pytest.CaptureFixture[str], rel: str, text: str, needle: str
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(repo, rel, text)
    code, out = _run(repo, capsys)
    assert code == 1
    assert rel in out
    assert needle in out


def test_adapter_and_allowlisted_migrations_pass(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    body = "from django.contrib.postgres.search import SearchVector\nm.RunSQL('x')\n"
    for rel in (
        ADAPTER,
        MIG + "0005_loinc_search.py",
        MIG + "0007_loinc_trgm_names.py",
    ):
        _write(repo, rel, body)
    assert _run(repo, capsys)[0] == 0


def test_word_in_string_docstring_comment_and_venv_pass(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(
        repo,
        "backend/tests/t.py",
        '"""RunSQL and django.contrib.postgres."""\n# RunSQL\nX = "RunSQL"\n',
    )
    _write(repo, "backend/.venv/lib/x.py", "import django.contrib.postgres\n")
    assert _run(repo, capsys)[0] == 0


def test_unparsable_file_is_exit_2(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(repo, "backend/core/bad.py", "def (:\n")
    assert _run(repo, capsys)[0] == 2


def test_unreadable_file_is_exit_2(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    (repo / "backend/core").mkdir()
    (repo / "backend/core/bin.py").write_bytes(b"\xff\xfe\x00")
    assert _run(repo, capsys)[0] == 2


def test_missing_root_is_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    assert check.main([str(tmp_path / "nope")]) == 2
    assert "cannot run" in capsys.readouterr().err


def test_missing_backend_or_manifest_is_exit_2(tmp_path: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    assert check.main([str(tmp_path)]) == 2
    (tmp_path / "backend").mkdir()
    assert check.main([str(tmp_path)]) == 2


def test_timescale_dependency_in_pyproject(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(
        repo,
        "backend/pyproject.toml",
        PYPROJECT.replace('"Django>=5.0"', '"django-timescaledb>=0.2"'),
    )
    code, out = _run(repo, capsys)
    assert code == 1
    assert "backend/pyproject.toml" in out


def test_timescale_dependency_in_other_files(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(
        repo,
        "backend/uv.lock",
        '[[package]]\nname = "Django-TimescaleDB"\nversion = "1"\n',
    )
    _write(
        repo,
        "backend/requirements-dev.txt",
        "# note\nfoo==1\ntimescale-thing==2  # c\n",
    )
    _write(repo, "frontend/package.json", '{"devDependencies": {"timescale-js": "1"}}')
    code, out = _run(repo, capsys)
    assert code == 1
    for name in (
        "backend/uv.lock",
        "backend/requirements-dev.txt",
        "frontend/package.json",
    ):
        assert name in out


def test_timescale_word_outside_dependencies_passes(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(
        repo,
        "backend/pyproject.toml",
        PYPROJECT.replace('version = "1"', 'description = "timescale"'),
    )
    assert _run(repo, capsys)[0] == 0


@pytest.mark.parametrize(
    "rel", ["backend/pyproject.toml", "frontend/package.json", "backend/uv.lock"]
)
def test_invalid_manifest_is_exit_2(repo: Path, rel: str) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(repo, rel, "{not valid")
    assert check.main([str(repo)]) == 2


def test_new_compose_service_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(
        repo,
        "docker-compose.yml",
        COMPOSE.replace("volumes:", "  redis:\n    image: r\nvolumes:"),
    )
    code, out = _run(repo, capsys)
    assert code == 1
    assert "docker-compose.yml" in out
    assert "redis" in out


def test_removed_compose_service_and_missing_file_pass(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: self-contained-runtime::portability-gate
    _write(repo, "docker-compose.yml", "services:\n  db:\n    image: x\n")
    (repo / "docker-compose.staging.yml").unlink()
    assert _run(repo, capsys)[0] == 0


def test_compose_services_ignores_nested_keys_and_other_sections() -> None:
    # scenario: self-contained-runtime::portability-gate
    text = "name: x\nservices:\n  a: # c\n    ports:\n      - 1\n  b:\nvolumes:\n  c:\n"
    assert check.compose_services(text) == {"a", "b"}


def test_compose_services_after_column_zero_comment() -> None:
    # scenario: self-contained-runtime::portability-gate
    text = "services:\n  a:\n    image: x\n# note\n\n  redis:\n    image: r\n"
    assert check.compose_services(text) == {"a", "redis"}


def test_invalid_baseline_is_exit_2(repo: Path, tmp_path: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    bad = tmp_path / "baseline.json"
    bad.write_text("{")
    with pytest.raises(check.GateError):
        check.check(repo, bad)
    bad.write_text(json.dumps({}))
    assert check.check(repo, bad)  # empty baseline: every service is new


def _commit(repo: Path) -> None:
    for cmd in (
        ["init", "-q", "-b", "main"],
        ["add", "-A"],
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base"],
    ):
        subprocess.run(["git", "-C", str(repo), *cmd], check=True)


def _git_repo(repo: Path) -> tuple[Path, Path]:
    _write(repo, "tools/portability/allowlist.json", json.dumps([MIG + "0005_x.py"]))
    _write(
        repo,
        "tools/portability/compose_services.json",
        json.dumps({"docker-compose.yml": ["db", "backend", "frontend"]}),
    )
    _commit(repo)
    return (
        repo / "tools/portability/compose_services.json",
        repo / "tools/portability/allowlist.json",
    )


def test_baseline_or_allowlist_growth_fails(repo: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    baseline, allow = _git_repo(repo)
    assert check.scan_growth(repo, "main", baseline, allow) == []
    _write(
        repo,
        "docker-compose.yml",
        COMPOSE.replace("volumes:", "  redis:\n    image: r\nvolumes:"),
    )
    baseline.write_text(
        json.dumps({"docker-compose.yml": ["db", "backend", "frontend", "redis"]})
    )
    allow.write_text(json.dumps([MIG + "0005_x.py", MIG + "0009_new.py"]))
    out = "\n".join(check.scan_growth(repo, "main", baseline, allow))
    assert "'redis' was added to the baseline" in out
    assert "0009_new.py" in out and "allowlist" in out


def test_shrinking_baseline_and_allowlist_pass(repo: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    baseline, allow = _git_repo(repo)
    baseline.write_text(json.dumps({"docker-compose.yml": ["db"]}))
    allow.write_text("[]")
    assert check.scan_growth(repo, "main", baseline, allow) == []


def test_base_errors_are_exit_2(repo: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    _git_repo(repo)
    assert check.main([str(repo), "--base", "no-such-ref"]) == 2
    assert check.main([str(repo), "--base"]) == 2
    with pytest.raises(check.GateError):
        check.check(repo, repo / "elsewhere.json", base="main")


def test_base_without_the_files_is_skipped(repo: Path) -> None:
    # scenario: self-contained-runtime::portability-gate
    _commit(repo)
    _write(repo, "tools/portability/allowlist.json", "[]")
    _write(repo, "tools/portability/compose_services.json", "{}")
    baseline = repo / "tools/portability/compose_services.json"
    allow = repo / "tools/portability/allowlist.json"
    assert check.scan_growth(repo, "main", baseline, allow) == []
