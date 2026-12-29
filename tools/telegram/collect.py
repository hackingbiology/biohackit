#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""List what autodev merged in a time window, with links, for the Telegram summary.

Usage: collect.py [--hours 24]   (weekly: --hours 168)
Prints one JSON object per merged task: task id, OpenSpec change, issue number (from
docs/tickets/created/<N>-<task>.md), commit sha and subject (the last commit on main
before the RESULT line whose subject starts with the change tag). Standard library only.
"""

import argparse
import datetime as dt
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "tools/autodev2/state/orchestrator.log"
REPO = "https://github.com/hackingbiology/biohackit"
RESULT = re.compile(r"^(\S+ \S+) RESULT (\S+): (merged\S*)")


def commits(since: dt.datetime) -> list[tuple[dt.datetime, str, str]]:
    out = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "log",
            f"--since={since.isoformat()}",
            "--format=%ct %h %s",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    rows = []
    for line in out.splitlines():
        ts, sha, subj = line.split(" ", 2)
        if subj.startswith("[") and not subj.startswith("[review"):
            rows.append((dt.datetime.fromtimestamp(int(ts)), sha, subj))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=24)
    a = ap.parse_args()
    since = dt.datetime.now() - dt.timedelta(hours=a.hours)
    created = {
        p.name.split("-", 1)[1].removesuffix(".md"): int(p.name.split("-", 1)[0])
        for p in (ROOT / "docs/tickets/created").glob("*.md")
        if p.name[0].isdigit()
    }
    cs = commits(since - dt.timedelta(hours=6))
    for line in LOG.read_text(errors="replace").splitlines():
        m = RESULT.match(line)
        if not m:
            continue
        when = dt.datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S")
        if when < since or m[3] != "merged":
            continue
        task = m[2]
        tag = "[" + task.split("-", 1)[0].upper() + "]"
        prior = [
            c
            for c in cs
            if c[0] <= when + dt.timedelta(minutes=2) and c[2].startswith(tag)
        ]
        sha, subj = (prior[0][1], prior[0][2]) if prior else ("", "")
        issue = created.get(task)
        print(
            json.dumps(
                {
                    "task": task,
                    "issue": issue,
                    "sha": sha,
                    "subject": subj[:300],
                    "issue_url": f"{REPO}/issues/{issue}" if issue else None,
                    "commit_url": f"{REPO}/commit/{sha}" if sha else None,
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
