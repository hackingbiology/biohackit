# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Fail when a frontend route is not usable on a phone (x03, spec `mobile-experience`).

Every route of frontend/e2e/routes.json is rendered in Chromium at 320, 375 and 768 CSS px
and checked for horizontal scroll, touch target size (WCAG 2.2 SC 2.5.8) and axe-core
violations by frontend/e2e/mobile.spec.ts.

Nothing is installed in the worktree or in the shared frontend/node_modules: frontend/ is
copied to a temp directory, installed there from the frozen lockfile and built there. pnpm
runs every step with its own copy of Node NODE_VERSION (`use-node-version`), because the
production build needs Node >= 20 (Tailwind's native binding) and the host may be older.

frontend/e2e/mobile-allowlist.json lists `{route, width, check}` triples that fail today.
It may only shrink: an entry that is not in the allowlist of the merge base with the base
ref fails the gate. A canary page with three known faults is added to the scratch copy;
when the run does not report them, the gate cannot be trusted and stops.

Usage: mobile_gate.py [base-ref]   (default origin/main)
Exit codes: 0 no finding outside the allowlist, 1 a finding outside the allowlist or an
allowlist entry added, 2 the gate could not run (fail closed).
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = "frontend"
ALLOWLIST = f"{FRONTEND}/e2e/mobile-allowlist.json"
ROUTES = f"{FRONTEND}/e2e/routes.json"
CANARY_PAGE = f"{FRONTEND}/e2e/fixtures/mobile-gate-canary/page.tsx"
CANARY_ROUTE = "/mobile-gate-canary"
# Newest 20.x on https://nodejs.org/dist/index.json (read 2026-11-29); the Dockerfile
# and CI use Node 20.
NODE_VERSION = "20.20.2"
WIDTHS = (320, 375, 768)
CHECKS = ("horizontal-scroll", "target-size", "axe")
DEFAULT_BASE = "origin/main"
TIMEOUT_SECONDS = 900
TAIL_CHARS = 3000
COPY_IGNORE = shutil.ignore_patterns(
    "node_modules", ".next", "coverage", "test-results", "playwright-report"
)


class GateError(Exception):
    """The gate could not run or its result could not be trusted."""


@dataclass(frozen=True, order=True)
class Entry:
    route: str
    width: int
    check: str

    def __str__(self) -> str:
        return f"route {self.route}, width {self.width}, check {self.check}"


@dataclass(frozen=True)
class Render:
    """One route at one width: proof that it rendered, and its (check, detail) findings."""

    heading: str
    targets: int
    findings: tuple[tuple[str, str], ...]


Results = dict[tuple[str, int], Render]


def read_routes(text: str) -> list[str]:
    """Route names of routes.json, in file order."""
    try:
        routes = [item["route"] for item in json.loads(text)]
    except (json.JSONDecodeError, TypeError, KeyError) as exc:
        raise GateError(f"{ROUTES} is not a list of routes: {exc}") from exc
    if not routes or not all(isinstance(route, str) for route in routes):
        raise GateError(f"{ROUTES} lists no route")
    return routes


def _entry(item: object, routes: list[str]) -> Entry:
    if not isinstance(item, dict) or set(item) != {"route", "width", "check"}:
        raise GateError(f"allowlist entry needs exactly route, width, check: {item!r}")
    entry = Entry(item["route"], item["width"], item["check"])
    if (
        entry.route not in routes
        or entry.width not in WIDTHS
        or entry.check not in CHECKS
    ):
        raise GateError(
            f"allowlist entry names an unknown route, width or check: {entry}"
        )
    return entry


def parse_allowlist(text: str, routes: list[str] | None = None) -> set[Entry]:
    """Entries of an allowlist file; with `routes`, every entry must name a known triple."""
    try:
        items = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GateError(f"{ALLOWLIST} is not JSON: {exc}") from exc
    if not isinstance(items, list):
        raise GateError(f"{ALLOWLIST} is not a list")
    if routes is None:
        return {
            Entry(i.get("route"), i.get("width"), i.get("check"))
            for i in items
            if isinstance(i, dict)
        }
    entries = [_entry(item, routes) for item in items]
    if len(set(entries)) != len(entries):
        raise GateError(f"{ALLOWLIST} lists an entry twice")
    return set(entries)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GateError(f"git {args[0]} could not run: {exc}") from exc


def base_allowlist(base: str, root: Path) -> set[Entry] | None:
    """Allowlist at the merge base with `base`; None when that commit has no allowlist yet."""
    merge_base = _git(root, "merge-base", base, "HEAD")
    if merge_base.returncode != 0:
        raise GateError(
            f"no merge base with {base}: {merge_base.stderr.strip() or 'none found'}"
        )
    commit = merge_base.stdout.strip()
    listed = _git(root, "ls-tree", "--name-only", commit, "--", ALLOWLIST)
    if listed.returncode != 0:
        raise GateError(f"git ls-tree failed: {listed.stderr.strip()}")
    if not listed.stdout.strip():
        return None
    shown = _git(root, "show", f"{commit}:{ALLOWLIST}")
    if shown.returncode != 0:
        raise GateError(f"git show failed: {shown.stderr.strip()}")
    return parse_allowlist(shown.stdout)


def added_entries(current: set[Entry], base: set[Entry] | None) -> list[Entry]:
    """Entries the branch adds. The commit that introduces the file may list any entry."""
    return [] if base is None else sorted(current - base)


def prepare_scratch(scratch: Path, root: Path) -> None:
    """Copy frontend/ without installed or built files and add the canary page."""
    try:
        shutil.copytree(root / FRONTEND, scratch, ignore=COPY_IGNORE)
        canary_dir = scratch / "src" / "app" / CANARY_ROUTE.strip("/")
        canary_dir.mkdir()
        shutil.copyfile(root / CANARY_PAGE, canary_dir / "page.tsx")
    except OSError as exc:
        raise GateError(f"cannot prepare scratch copy: {exc}") from exc


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
    return port


def gate_env(port: int, results: Path) -> dict[str, str]:
    """The API base is the app's own origin, so the spec can answer every API request."""
    return {
        **os.environ,
        "CI": "1",
        "NEXT_TELEMETRY_DISABLED": "1",
        "NEXT_PUBLIC_API_URL": f"http://127.0.0.1:{port}",
        "MOBILE_GATE_PORT": str(port),
        "MOBILE_GATE_RESULTS": str(results),
        "MOBILE_GATE_CANARY": "1",
    }


def run_pnpm(
    pnpm: str, scratch: Path, env: dict[str, str], *args: str
) -> subprocess.CompletedProcess[str]:
    command = [pnpm, f"--config.use-node-version={NODE_VERSION}", *args]
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            cwd=scratch,
            env=env,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise GateError(
            f"pnpm {' '.join(args)} timed out after {TIMEOUT_SECONDS}s"
        ) from exc
    except OSError as exc:
        raise GateError(f"pnpm could not start: {exc}") from exc


def _tail(done: subprocess.CompletedProcess[str]) -> str:
    return (done.stdout + done.stderr).strip()[-TAIL_CHARS:]


SETUP_STEPS: tuple[tuple[str, ...], ...] = (
    ("install", "--frozen-lockfile"),
    ("exec", "playwright", "install", "--only-shell", "chromium"),
    ("exec", "tsc", "--noEmit", "-p", "e2e/tsconfig.json"),
    ("exec", "next", "build"),
)


def run_browser_checks(
    pnpm: str, scratch: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    """Install, type-check the specs, build the app, then run the Playwright tests."""
    for step in SETUP_STEPS:
        done = run_pnpm(pnpm, scratch, env, *step)
        if done.returncode != 0:
            raise GateError(
                f"pnpm {' '.join(step)} exited {done.returncode}:\n{_tail(done)}"
            )
    return run_pnpm(pnpm, scratch, env, "exec", "playwright", "test")


def read_results(results_dir: Path) -> Results:
    """Findings by (route, width) from the files the spec writes, one per page render."""
    results: Results = {}
    for path in sorted(results_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            findings = tuple((f["check"], f["detail"]) for f in data["findings"])
            results[(data["route"], data["width"])] = Render(
                data["heading"], data["targets"], findings
            )
        except (OSError, json.JSONDecodeError, TypeError, KeyError) as exc:
            raise GateError(f"unreadable result file {path.name}: {exc}") from exc
    return results


def require_complete(results: Results, routes: list[str]) -> None:
    """Every route was rendered at every width and the canary failed every check."""
    for route in routes:
        for width in WIDTHS:
            if (route, width) not in results:
                raise GateError(f"no result for route {route} at width {width}")
    for width in WIDTHS:
        canary = results.get((CANARY_ROUTE, width))
        caught = {check for check, _ in canary.findings} if canary else set()
        missed = [check for check in CHECKS if check not in caught]
        if missed:
            raise GateError(
                f"canary {CANARY_ROUTE} at width {width} not caught by: {', '.join(missed)}"
            )


def evaluate(
    results: Results, routes: list[str], allowlist: set[Entry]
) -> tuple[list[str], list[str], list[Entry]]:
    """Return (one report line per route and width, failures, allowlist entries that now pass)."""
    report, failures = [], []
    failing: set[Entry] = set()
    for route in routes:
        for width in WIDTHS:
            render = results[(route, width)]
            findings = render.findings
            failing.update(Entry(route, width, check) for check, _ in findings)
            new = [f for f in findings if Entry(route, width, f[0]) not in allowlist]
            failures += [f"{Entry(route, width, c)}: {detail}" for c, detail in new]
            listed = sorted({c for c, _ in findings} - {c for c, _ in new})
            state = "FAIL" if new else "ok"
            note = f", allowlisted: {', '.join(listed)}" if listed else ""
            seen = f'h1 "{render.heading}", {render.targets} targets'
            report.append(f"  {route} @ {width} px: {state} ({seen}{note})")
    return report, failures, sorted(allowlist - failing)


def collect(pnpm: str, routes: list[str]) -> tuple[Results, int, str]:
    """Run the browser checks in a scratch copy.

    Returns (complete results, Playwright exit code, tail of its output).
    """
    with tempfile.TemporaryDirectory(prefix="mobile-gate-") as tmp:
        scratch, results_dir = Path(tmp) / FRONTEND, Path(tmp) / "results"
        prepare_scratch(scratch, ROOT)
        done = run_browser_checks(pnpm, scratch, gate_env(free_port(), results_dir))
        results = read_results(results_dir)
    try:
        require_complete(results, routes)
    except GateError as exc:
        raise GateError(f"{exc}\n{_tail(done)}") from exc
    return results, done.returncode, _tail(done)


def check_allowlist(base: str, routes: list[str]) -> tuple[set[Entry], list[Entry]]:
    """Return (current allowlist, entries added relative to the base)."""
    try:
        text = (ROOT / ALLOWLIST).read_text(encoding="utf-8")
    except OSError as exc:
        raise GateError(f"cannot read {ALLOWLIST}: {exc}") from exc
    allowlist = parse_allowlist(text, routes)
    return allowlist, added_entries(allowlist, base_allowlist(base, ROOT))


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else DEFAULT_BASE
    pnpm = shutil.which("pnpm")
    try:
        if pnpm is None:
            raise GateError("pnpm not found on PATH")
        try:
            routes = read_routes((ROOT / ROUTES).read_text(encoding="utf-8"))
        except OSError as exc:
            raise GateError(f"cannot read {ROUTES}: {exc}") from exc
        allowlist, added = check_allowlist(base, routes)
        if added:
            print(f"mobile gate FAILED: allowlist entries added relative to {base}:")
            print("\n".join(f"  {entry}" for entry in added))
            print(f"{ALLOWLIST} may only shrink: fix the page instead.")
            return 1
        results, playwright_exit, output = collect(pnpm, routes)
    except GateError as exc:
        print(f"mobile gate cannot run: {exc}")
        return 2
    report, failures, stale = evaluate(results, routes, allowlist)
    print("\n".join(report))
    if playwright_exit != 0 and not failures:
        print(f"mobile gate cannot run: Playwright exited {playwright_exit}:\n{output}")
        return 2
    for entry in stale:
        print(f"passes now, remove from {ALLOWLIST}: {entry}")
    if failures:
        print("mobile gate FAILED:")
        print("\n".join(f"  {line}" for line in failures))
        return 1
    print(
        f"mobile gate: {len(routes)} routes at widths {', '.join(map(str, WIDTHS))} px, "
        f"no finding outside the allowlist ({len(allowlist)} entries); canary caught"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
