#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""List every DEMO-STUB(<change-id>#<task-id>) and check its task exists.

The id must resolve to a '- [ ] <task-id>' or '- [x] <task-id>' line in
openspec/changes/<change-id>/tasks.md (or the archived change). Three kinds of
occurrence are scanned: the comment marker, a demo_stub("<change>#<task>")
call with a literal id, and anything that looks like one but is malformed (a
broken marker, or a demo_stub call whose id is not a literal). Exit 1 and name
file:line for each unresolved or malformed occurrence. Standard library only.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPEN = "DEMO-STUB("
CHANGE_TASK = r"([a-z0-9][a-z0-9-]*)#([A-Za-z0-9][A-Za-z0-9._-]*)"
MARKER = re.compile(r"DEMO-STUB\(" + CHANGE_TASK + r"\)")
CALL = re.compile(r"(?<!\w)demo_stub\(")
LITERAL = re.compile(r"""(?<!\w)demo_stub\(\s*(["'])""" + CHANGE_TASK + r"\1")
SKIP_DIRS = {".venv", "node_modules", "__pycache__", ".next", "out"}
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx"}

# (file, line, change, task, problem); change and task are "" when malformed.
Found = tuple[Path, int, str, str, str]


def task_exists(root: Path, change: str, task: str) -> bool:
    line = re.compile(rf"^\s*- \[[ x]\] {re.escape(task)}(\s|$)")
    candidates = [
        root / "openspec/changes" / change / "tasks.md",
        *(root / "openspec/changes/archive").glob(f"*{change}/tasks.md"),
    ]
    for tasks in candidates:
        if tasks.is_file() and any(
            line.match(row) for row in tasks.read_text(encoding="utf-8").splitlines()
        ):
            return True
    return False


def text_findings(rel: Path, text: str) -> list[Found]:
    """Scan the whole file so a call split over several lines still resolves."""

    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    found: list[Found] = []
    good = {m.start() for m in MARKER.finditer(text)}
    for m in MARKER.finditer(text):
        found.append((rel, line_of(m.start()), m.group(1), m.group(2), ""))
    for m in re.finditer(re.escape(OPEN), text):
        if m.start() not in good:
            found.append(
                (rel, line_of(m.start()), "", "", "malformed DEMO-STUB marker")
            )
    literal = {m.start() for m in LITERAL.finditer(text)}
    for m in LITERAL.finditer(text):
        found.append((rel, line_of(m.start()), m.group(2), m.group(3), ""))
    for m in CALL.finditer(text):
        if m.start() not in literal:
            found.append(
                (
                    rel,
                    line_of(m.start()),
                    "",
                    "",
                    "demo_stub call without a literal change#task id",
                )
            )
    return sorted(found, key=lambda f: f[1])


def find_markers(root: Path) -> list[Found]:
    found: list[Found] = []
    for base in (root / "backend", root / "frontend/src"):
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(root)
            if (
                path.suffix not in SUFFIXES
                or not path.is_file()
                or SKIP_DIRS & set(rel.parts)
            ):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            found.extend(text_findings(rel, text))
    return found


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else ROOT
    markers = find_markers(root)
    bad = 0
    for rel, number, change, task, problem in markers:
        if problem:
            print(f"{rel}:{number}: {problem}")
            bad += 1
            continue
        ok = task_exists(root, change, task)
        print(
            f"{rel}:{number}: DEMO-STUB({change}#{task}) {'ok' if ok else 'MISSING in tasks.md'}"
        )
        bad += not ok
    print(f"{len(markers)} DEMO-STUB marker(s), {bad} unresolved")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
