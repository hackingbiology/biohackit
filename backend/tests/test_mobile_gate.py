# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests of the mobile gate's decisions: no browser, no pnpm, no network.

The browser run is replaced by a fake that writes the result files the Playwright spec
(frontend/e2e/mobile.spec.ts) writes; git runs for real in a temporary repository.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from urllib.parse import quote

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "mobile" / "mobile_gate.py"
spec = importlib.util.spec_from_file_location("mobile_gate", SCRIPT)
assert spec and spec.loader
gate: ModuleType = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = gate  # dataclasses look the module up while it is executed
spec.loader.exec_module(gate)

ROUTES = ["/", "/wide"]
SCROLL = ("horizontal-scroll", "document scroll width 900 px is greater than 320 px")
CANARY_FINDINGS = [(check, f"canary {check}") for check in gate.CHECKS]


def git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(["git", "-C", str(repo), *identity, *args], check=True)


def write_allowlist(repo: Path, entries: list[dict]) -> None:
    (repo / gate.ALLOWLIST).write_text(json.dumps(entries), encoding="utf-8")


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    """A repository with a two-route frontend, an empty allowlist and a `main` branch."""
    root = tmp_path / "repo"
    (root / "frontend" / "e2e" / "fixtures" / "mobile-gate-canary").mkdir(parents=True)
    (root / "frontend" / "node_modules" / "left-out").mkdir(parents=True)
    (root / "frontend" / "src" / "app").mkdir(parents=True)
    (root / gate.CANARY_PAGE).write_text("canary", encoding="utf-8")
    (root / gate.ROUTES).write_text(
        json.dumps([{"route": r, "path": r} for r in ROUTES]), encoding="utf-8"
    )
    write_allowlist(root, [])
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "work")
    monkeypatch.setattr(gate, "ROOT", root)
    monkeypatch.setattr(gate.shutil, "which", lambda name: f"/bin/{name}")
    return root


def fake_browser(findings: dict, *, canary=CANARY_FINDINGS, skip=(), exit_code=0):
    """Stand-in for run_browser_checks: writes one result file per route and width."""

    def run(_pnpm: str, scratch: Path, env: dict[str, str]):
        results = Path(env["MOBILE_GATE_RESULTS"])
        results.mkdir()
        assert (scratch / "src" / "app" / "mobile-gate-canary" / "page.tsx").is_file()
        assert not (scratch / "node_modules").exists()
        for route in [*ROUTES, gate.CANARY_ROUTE]:
            for width in gate.WIDTHS:
                if (route, width) in skip:
                    continue
                found = (
                    canary
                    if route == gate.CANARY_ROUTE
                    else findings.get((route, width), [])
                )
                data = {
                    "route": route,
                    "width": width,
                    "heading": "Heading",
                    "targets": 2,
                    "findings": [{"check": c, "detail": d} for c, d in found],
                }
                name = f"{quote(route, safe='')}@{width}.json"
                (results / name).write_text(json.dumps(data), encoding="utf-8")
        return subprocess.CompletedProcess([], exit_code, "playwright output", "")

    return run


def run_gate(monkeypatch, capsys, browser) -> tuple[int, str]:
    monkeypatch.setattr(gate, "run_browser_checks", browser)
    code = gate.main(["mobile_gate.py", "main"])
    return code, capsys.readouterr().out


def test_clean_run_lists_every_route_at_every_width(repo, monkeypatch, capsys):
    code, out = run_gate(monkeypatch, capsys, fake_browser({}))
    assert code == 0
    for route in ROUTES:
        for width in gate.WIDTHS:
            assert f'  {route} @ {width} px: ok (h1 "Heading", 2 targets)' in out
    assert "no finding outside the allowlist (0 entries); canary caught" in out


def test_page_that_scrolls_at_320_fails_naming_route_width_and_check(
    repo, monkeypatch, capsys
):
    # scenario: mobile-experience::mobile-gate-blocks-a-page-that-fails
    browser = fake_browser({("/wide", 320): [SCROLL]}, exit_code=1)
    code, out = run_gate(monkeypatch, capsys, browser)
    assert code == 1
    assert "mobile gate FAILED:" in out
    assert f"  route /wide, width 320, check horizontal-scroll: {SCROLL[1]}" in out
    assert "  /wide @ 320 px: FAIL" in out
    assert "  /wide @ 375 px: ok" in out


def test_allowlisted_finding_passes_only_for_its_width_and_check(
    repo, monkeypatch, capsys
):
    entry = {"route": "/wide", "width": 320, "check": "horizontal-scroll"}
    write_allowlist(repo, [entry])
    git(repo, "commit", "-q", "-am", "allowlist on base")
    git(repo, "branch", "-f", "main")
    findings = {("/wide", 320): [SCROLL]}
    code, out = run_gate(monkeypatch, capsys, fake_browser(findings))
    assert code == 0
    assert "/wide @ 320 px: ok" in out
    assert "allowlisted: horizontal-scroll" in out

    findings[("/wide", 375)] = [SCROLL]
    code, out = run_gate(monkeypatch, capsys, fake_browser(findings, exit_code=1))
    assert code == 1
    assert "route /wide, width 375, check horizontal-scroll" in out
    assert "route /wide, width 320" not in out


def test_entry_added_to_the_allowlist_fails_before_any_browser_run(
    repo, monkeypatch, capsys
):
    # scenario: mobile-experience::mobile-gate-blocks-a-page-that-fails
    write_allowlist(repo, [{"route": "/wide", "width": 320, "check": "axe"}])
    git(repo, "commit", "-q", "-am", "hide a failure")

    def never(*_args):
        raise AssertionError("the browser run must not start")

    code, out = run_gate(monkeypatch, capsys, never)
    assert code == 1
    assert "allowlist entries added relative to main" in out
    assert "  route /wide, width 320, check axe" in out
    assert "may only shrink" in out


def test_entry_removed_from_the_allowlist_is_accepted(repo, monkeypatch, capsys):
    write_allowlist(repo, [{"route": "/wide", "width": 320, "check": "axe"}])
    git(repo, "commit", "-q", "-am", "allowlist on base")
    git(repo, "branch", "-f", "main")
    write_allowlist(repo, [])
    git(repo, "commit", "-q", "-am", "page fixed")
    code, _ = run_gate(monkeypatch, capsys, fake_browser({}))
    assert code == 0


def test_stale_entry_is_reported_but_does_not_fail(repo, monkeypatch, capsys):
    write_allowlist(repo, [{"route": "/wide", "width": 320, "check": "axe"}])
    git(repo, "commit", "-q", "-am", "allowlist on base")
    git(repo, "branch", "-f", "main")
    code, out = run_gate(monkeypatch, capsys, fake_browser({}))
    assert code == 0
    assert "passes now, remove from frontend/e2e/mobile-allowlist.json" in out
    assert "route /wide, width 320, check axe" in out


def test_first_allowlist_may_list_entries_when_the_base_has_none(repo):
    git(repo, "rm", "-q", gate.ALLOWLIST)
    git(repo, "commit", "-q", "-m", "base without allowlist")
    git(repo, "branch", "-f", "main")
    assert gate.base_allowlist("main", repo) is None
    assert gate.added_entries({gate.Entry("/wide", 320, "axe")}, None) == []


def test_unknown_base_ref_cannot_run(repo, monkeypatch, capsys):
    monkeypatch.setattr(gate, "run_browser_checks", fake_browser({}))
    assert gate.main(["mobile_gate.py", "no-such-ref"]) == 2
    assert "mobile gate cannot run: no merge base with no-such-ref" in (
        capsys.readouterr().out
    )


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "{}",
        '[{"route": "/wide", "width": 320}]',
        '[{"route": "/wide", "width": 320, "check": "axe", "reason": "later"}]',
        '[{"route": "/missing", "width": 320, "check": "axe"}]',
        '[{"route": "/wide", "width": 400, "check": "axe"}]',
        '[{"route": "/wide", "width": 320, "check": "contrast"}]',
        '[{"route": "/wide", "width": 320, "check": "axe"},'
        ' {"route": "/wide", "width": 320, "check": "axe"}]',
    ],
)
def test_malformed_allowlist_cannot_run(repo, monkeypatch, capsys, text):
    (repo / gate.ALLOWLIST).write_text(text, encoding="utf-8")
    code, out = run_gate(monkeypatch, capsys, fake_browser({}))
    assert code == 2
    assert out.startswith("mobile gate cannot run: ")


@pytest.mark.parametrize("text", ["nope", "[]", '[{"path": "/"}]', '[{"route": 1}]'])
def test_malformed_route_list_cannot_run(text):
    with pytest.raises(gate.GateError):
        gate.read_routes(text)


def test_canary_not_caught_cannot_run(repo, monkeypatch, capsys):
    browser = fake_browser({}, canary=CANARY_FINDINGS[:2])
    code, out = run_gate(monkeypatch, capsys, browser)
    assert code == 2
    assert "canary /mobile-gate-canary at width 320 not caught by: axe" in out
    assert "playwright output" in out


def test_missing_render_cannot_run(repo, monkeypatch, capsys):
    code, out = run_gate(monkeypatch, capsys, fake_browser({}, skip={("/wide", 768)}))
    assert code == 2
    assert "no result for route /wide at width 768" in out


def test_playwright_failure_without_finding_cannot_run(repo, monkeypatch, capsys):
    code, out = run_gate(monkeypatch, capsys, fake_browser({}, exit_code=1))
    assert code == 2
    assert "mobile gate cannot run: Playwright exited 1" in out


def test_unreadable_result_file_cannot_run(tmp_path):
    (tmp_path / "x.json").write_text('{"route": "/"}', encoding="utf-8")
    with pytest.raises(gate.GateError, match="unreadable result file x.json"):
        gate.read_results(tmp_path)


def test_missing_pnpm_cannot_run(repo, monkeypatch, capsys):
    monkeypatch.setattr(gate.shutil, "which", lambda _name: None)
    assert gate.main(["mobile_gate.py"]) == 2
    assert "pnpm not found on PATH" in capsys.readouterr().out


def test_setup_steps_run_in_order_with_the_pinned_node(monkeypatch, tmp_path):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        assert kwargs["cwd"] == tmp_path
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(gate.subprocess, "run", run)
    done = gate.run_browser_checks("pnpm", tmp_path, {})
    assert done.returncode == 0
    assert all(c[:2] == ["pnpm", "--config.use-node-version=20.20.2"] for c in calls)
    assert [c[2:4] for c in calls] == [
        ["install", "--frozen-lockfile"],
        ["exec", "playwright"],
        ["exec", "tsc"],
        ["exec", "next"],
        ["exec", "playwright"],
    ]
    assert calls[-1][2:] == ["exec", "playwright", "test"]


def test_failed_setup_step_stops_the_run(monkeypatch, tmp_path):
    calls = []

    def run(cmd, **_kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 1, "", "build boom")

    monkeypatch.setattr(gate.subprocess, "run", run)
    with pytest.raises(gate.GateError, match="install --frozen-lockfile exited 1"):
        gate.run_browser_checks("pnpm", tmp_path, {})
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (subprocess.TimeoutExpired("pnpm", 1), "timed out"),
        (OSError("no exec"), "could not start"),
    ],
)
def test_pnpm_that_cannot_run_is_a_gate_error(monkeypatch, tmp_path, error, message):
    def run(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(gate.subprocess, "run", run)
    with pytest.raises(gate.GateError, match=message):
        gate.run_pnpm("pnpm", tmp_path, {}, "install")


def test_gate_env_points_the_api_at_the_app_itself(tmp_path):
    env = gate.gate_env(gate.free_port(), tmp_path)
    port = env["MOBILE_GATE_PORT"]
    assert 0 < int(port) < 65536
    assert env["NEXT_PUBLIC_API_URL"] == f"http://127.0.0.1:{port}"
    assert env["MOBILE_GATE_RESULTS"] == str(tmp_path)
    assert env["MOBILE_GATE_CANARY"] == "1"
