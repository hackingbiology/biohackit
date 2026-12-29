#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Daily Telegram update of biohack.it, built from the commits on main without any AI call.

Usage: daily.py [--dry-run | --mark]   (cron job of the project user, every day)
Covers every commit since the last successful post, so a missed day is not lost. The text
comes from the line "News: Title — sentence" of the commit message, or else from its subject.
No activity: nothing is posted. --mark only records the current commit as already posted.
"""

import datetime as dt
import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARKER = Path("/home/gl-auditor/telegram-outbox/.biohack.it-last-commit")
REPO = "https://github.com/hackingbiology/biohackit"
AREAS = [
    ("🧱 Self-contained runtime", r"X04"),
    ("🧭 Product walkthrough", r"X05"),
    ("📱 Mobile app", r"X03"),
    ("🧪 Lab tests & terminology", r"M0[12]|X01"),
    ("💊 Interventions & protocols", r"M0[34]|E01"),
    ("📊 Studies, dashboards & later modules", r"M0[5-9]|M1\d"),
    ("🔬 Research & landscape", r"X02|R\d+"),
    ("🛠️ Platform", r"M00\w?|S\d+|I18N|TOOLS"),
]
TAGS = re.compile(r"^((?:\[[^\]]+\])+)\s*(.+)$")
PLAN_CODE = re.compile(r"^(?:(?:TG-|[a-z])\w*[^:]{0,60}|\w+ \w+): ")
# Never posted (FORMAT.md): addresses, e-mails, tokens, usage figures, internal decisions.
FORBIDDEN = re.compile(
    r"\d+\.\d+\.\d+\.\d+|\S+@\S+\.\w+|\d{8,}:\S{20,}|gh[opsu]_\w+|sk-\w+"
    r"|\b(?:budget|weekly cap|usd|token|password|secret|vulnerab\w*|fabio|hosted service)\b",
    re.IGNORECASE,
)
MAX_TITLE = 180
MAX_ITEMS = 12


def shorten(text: str, limit: int = MAX_TITLE) -> str:
    return (
        text
        if len(text) <= limit
        else text[:limit].rsplit(" ", 1)[0].rstrip(",;:(") + "…"
    )


def item(sha: str, message: str) -> tuple[str, str] | None:
    """The area and the HTML bullet of one commit, or None when it is not for the group."""
    subject = message.split("\n", 1)[0]
    match = TAGS.match(subject)
    if not match or subject.startswith("[review"):
        return None
    tag = match[1][1:].split("]", 1)[0].upper()
    area = next((name for name, codes in AREAS if re.fullmatch(codes, tag)), None)
    if area is None:
        return None
    news = re.search(r"^News: (.+)$", message, re.MULTILINE)
    if news:
        title, _, detail = news[1].partition(" — ")
    else:
        title = PLAN_CODE.sub(
            "", re.sub(r"\s*\([^)]*#\d+[^)]*\)|\[skip ci\]", "", match[2])
        )
        title, detail = (
            shorten(re.split(r"(?<=[a-z)])\. |, on the existing ", title)[0]),
            "",
        )
    if FORBIDDEN.search(f"{title} {detail}"):
        return None
    issues = list(dict.fromkeys(re.findall(r"#(\d+)", subject + "\n" + message)))[:2]
    links = [f'<a href="{REPO}/issues/{n}">#{n}</a>' for n in issues]
    links.append(f'<a href="{REPO}/commit/{sha}">commit</a>')
    text = f"<b>{html.escape(title.strip(), quote=False)}</b>"
    if detail:
        text += f" — {html.escape(shorten(detail.strip(), 300), quote=False)}"
    return area, f"• {text}\n  {' · '.join(links)}"


def compose(commits: list[tuple[str, str]], day: dt.date) -> str | None:
    """The message for (sha, commit message) pairs, oldest first; None without activity."""
    items = [found for sha, message in commits if (found := item(sha, message))]
    if not items:
        return None
    shown = items[-MAX_ITEMS:]
    parts = [f"📋 <b>biohack.it — daily update, {day:%A} {day.day} {day:%B}</b>"]
    for area, _ in AREAS:
        lines = [bullet for name, bullet in shown if name == area]
        if lines:
            emoji, name = area.split(" ", 1)
            parts.append(f"{emoji} <b>{html.escape(name)}</b>\n" + "\n".join(lines))
    more = len(items) - len(shown)
    every = f'📚 <a href="{REPO}/commits/main">All changes</a>'
    parts.append(every + (f" · {more} more not listed here" if more else ""))
    return "\n\n".join(parts)


def git(*args: str) -> str:
    command = ["git", "-C", str(ROOT), *args]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def main() -> None:
    git("fetch", "-q", "origin", "main")
    head = git("rev-parse", "origin/main").strip()
    if "--mark" in sys.argv:
        MARKER.write_text(head + "\n")
        return
    last = MARKER.read_text().strip()
    log = git(
        "log", "--reverse", "--no-merges", "--format=%h%x1f%B%x1e", f"{last}..{head}"
    )
    records = [r.strip().split("\x1f", 1) for r in log.split("\x1e") if r.strip()]
    text = compose([(sha, message) for sha, message in records], dt.date.today())
    if "--dry-run" in sys.argv:
        print(text or "no activity: nothing to post")
        return
    if text:
        post = [sys.executable, str(ROOT / "tools/telegram/post.py")]
        post += ["--project", "biohack.it", "--kind", "daily", "--html"]
        subprocess.run(post, input=text, text=True, check=True)
    else:
        print("no activity: nothing posted")
    MARKER.write_text(head + "\n")


if __name__ == "__main__":
    main()
