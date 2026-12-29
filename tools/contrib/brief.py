# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Print the prompt of one M09 task for any AI model. Standard library only.

brief.py f3                                   the implementer's prompt
brief.py f3 --role reviewer --lens accessibility   with the diff of this branch
brief.py f3 --role verifier                   paste the findings at the end
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANGE = "openspec/changes/m09-dashboards-doctor-view"
CAPABILITY = "dashboards-and-doctor-view"
LENSES = ("correctness", "science-security", "accessibility")
READ = (
    f"{CHANGE}/design.md",
    f"{CHANGE}/specs/{CAPABILITY}/spec.md",
    "openspec/contracts/m09/api.json",
    "docs/contributing/m09.md",
)


def tasks() -> dict[str, str]:
    text = (ROOT / CHANGE / "tasks.md").read_text(encoding="utf-8")
    return dict(re.findall(r"^- \[[ x]\] (\w+) (.+)$", text, re.M))


def scenarios(task: str) -> list[str]:
    """The text of each scenario the task names."""
    spec = (ROOT / CHANGE / "specs" / CAPABILITY / "spec.md").read_text("utf-8")
    found = {}
    for block in re.split(r"^#### Scenario: ", spec, flags=re.M)[1:]:
        title, _, body = block.partition("\n")
        slug = "-".join(re.findall(r"[a-z0-9]+", title.lower()))
        found[slug] = f"{CAPABILITY}::{slug}\n" + re.split(r"^#", body, flags=re.M)[0]
    return [
        found[s].rstrip() for s in re.findall(r"`([a-z0-9-]+)`", task) if s in found
    ]


def diff() -> str:
    command = ["git", "diff", "origin/main...HEAD"]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"{' '.join(command)} failed: {done.stderr.strip()}")
    return done.stdout or "(this branch has no committed change yet)\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("task")
    parser.add_argument(
        "--role", default="implementer", choices=("implementer", "reviewer", "verifier")
    )
    parser.add_argument("--lens", default=LENSES[0], choices=LENSES)
    options = parser.parse_args()
    known = tasks()
    if options.task not in known:
        sys.exit(f"no task {options.task!r}; there are: {' '.join(known)}")
    task = known[options.task]
    if task.startswith("(core)"):
        sys.exit(f"{options.task} is done by the core team")
    role = ROOT / "docs" / "contributing" / "agents" / f"{options.role}.md"
    parts = [
        (ROOT / "AGENTS.md").read_text(encoding="utf-8"),
        role.read_text(encoding="utf-8"),
        f"# Task {options.task} of M09\n\n{task}",
        "# Scenarios\n\n" + ("\n\n".join(scenarios(task)) or "None named by the task."),
        "# Read first\n\n" + "\n".join(f"- {path}" for path in READ),
    ]
    if options.role == "reviewer":
        parts.append(f"# Lens\n\n{options.lens}")
    if options.role != "implementer":
        parts.append(f"# Diff\n\n```diff\n{diff()}```")
    if options.role == "verifier":
        parts.append("# Findings\n\n(paste them here)")
    print("\n\n".join(part.strip() for part in parts))


if __name__ == "__main__":
    main()
