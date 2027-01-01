#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The public register of activity, https://biohack.it/log/, for biohackit and biomarkers-range (#733).

Usage: register.py                 build docs/log/index.html from docs/log/days/*.json
       register.py --check         fail when an entry is not valid or the page is not up to date
       register.py --add DIR       add the new commits of both repositories (DIR: clone of
                                   biomarkers-range), then build. No AI call.

A new entry is the line "News: Title — sentence" of a commit message, with the optional line
"News-it: Titolo — frase". A commit without "News:" is not in the register. The last commit read
in each repository is in docs/log/state.json, so a missed day is not lost.
"""

import datetime as dt
import html
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "docs/log"
GITHUB = "https://github.com/hackingbiology/"
STREAMS = {
    "platform": ("The platform", "La piattaforma"),
    "biomarkers": ("Biomarkers Range", "Biomarkers Range"),
    "evidence": ("Evidence catalog", "Catalogo delle prove"),
    "ai": ("Your own AI", "La tua AI"),
    "project": ("Project and design", "Progetto e disegno"),
    "build": ("How we build", "Come costruiamo"),
    "community": ("Community", "Comunità"),
}
# First match wins, on the subject of a commit of biohackit.
SORT = [
    ("ai", r"^\[MVP1\] AI chat|#71[678]\b"),
    ("biomarkers", r"^\[R1\]|#719\b"),
    ("evidence", r"^\[E01\]"),
    ("build", r"^\[(M00\w?|Tools|X01)\]"),
    ("project", r"^\[X02\]|OpenSpec change"),
]
MONTHS = (
    ("January February March April May June July August September October November December").split(),
    ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre").split(),
)
DAYS = (
    "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
    "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(),
)


def forbidden() -> re.Pattern[str]:
    """What is never published: the same rule as the Telegram update."""
    spec = importlib.util.spec_from_file_location("daily", ROOT / "tools/telegram/daily.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FORBIDDEN


def split(line: str) -> dict[str, str]:
    title, _, text = line.partition(" — ")
    return {"title": title.strip(), "text": text.strip()}


def entry(repo: str, sha: str, message: str) -> dict | None:
    """The entry of one commit, or None when it has no news or the news may not be published."""
    subject = message.split("\n", 1)[0]
    news = re.search(r"^News: (.+ — .+)$", message, re.MULTILINE)
    if not news:
        return None
    italian = re.search(r"^News-it: (.+ — .+)$", message, re.MULTILINE)
    lines = [news[1]] + ([italian[1]] if italian else [])
    if any(forbidden().search(line) for line in lines):
        return None
    stream = "biomarkers"
    if repo == "biohackit":
        stream = next((name for name, rule in SORT if re.search(rule, subject)), "platform")
    named = re.findall(r"(?:hackingbiology/([\w-]+))?#(\d+)", message)
    issues = list(dict.fromkeys(f"{other or repo}#{n}" for other, n in named))[:3]
    found = {
        "stream": stream,
        "highlight": False,
        "en": split(news[1]),
        "commits": [f"{repo}@{sha}"],
        "issues": issues,
    }
    if italian:
        found["it"] = split(italian[1])
    return found


def problems(day: dict) -> list[str]:
    bad = []
    for number, item in enumerate(day["entries"], 1):
        where = f"{day['date']} entry {number}"
        if item["stream"] not in STREAMS:
            bad.append(f"{where}: unknown work stream {item['stream']}")
        if not item["commits"]:
            bad.append(f"{where}: no commit as proof")
        for lang in ("en", "it"):
            words = item.get(lang)
            if lang == "en" and not words:
                bad.append(f"{where}: no English text")
            if words and not (words["title"] and words["text"]):
                bad.append(f"{where}: empty text")
            if words and forbidden().search(f"{words['title']} {words['text']}"):
                bad.append(f"{where}: words that are never published")
    return bad


def days() -> list[dict]:
    """Newest first."""
    files = sorted((LOG / "days").glob("*.json"), reverse=True)
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def both(english: str, italian: str | None, tag: str = "span") -> str:
    """The same words twice; the page shows one language. Without Italian, English stays."""
    first = html.escape(english, quote=False)
    if italian is None:
        return f'<{tag} lang="en">{first}</{tag}>'
    return f'<{tag} lang="en" class="en">{first}</{tag}><{tag} lang="it" class="it">{html.escape(italian, quote=False)}</{tag}>'


def links(item: dict) -> str:
    found = []
    for issue in item["issues"]:
        repo, number = issue.split("#")
        name = f"#{number}" if repo == "biohackit" else issue
        found.append(f'<a href="{GITHUB}{repo}/issues/{number}">{name}</a>')
    for commit in item["commits"]:
        repo, sha = commit.split("@")
        found.append(f'<a href="{GITHUB}{repo}/commit/{sha}"><code>{sha[:7]}</code></a>')
    return " ".join(found)


def article(item: dict, anchor: str) -> str:
    en, it = item["en"], item.get("it")
    mark = both("highlight", "in evidenza").replace("<span", '<span data-mark=""') if item["highlight"] else ""
    return (
        f'<article id="{anchor}" data-stream="{item["stream"]}" data-highlight="{str(item["highlight"]).lower()}">'
        f'<p class="kind">{both(*STREAMS[item["stream"]])}{mark}</p>'
        f'<h3>{both(en["title"], it and it["title"])}</h3>'
        f'<p>{both(en["text"], it and it["text"])}</p>'
        f'<p class="proof">{links(item)}</p></article>'
    )


def page() -> str:
    everything = days()
    count = {name: 0 for name in STREAMS}
    blocks = []
    for day in everything:
        date = dt.date.fromisoformat(day["date"])
        names = [f"{DAYS[i][date.weekday()]} {date.day} {MONTHS[i][date.month - 1]} {date.year}" for i in (0, 1)]
        items = []
        for number, item in enumerate(day["entries"], 1):
            count[item["stream"]] += 1
            items.append(article(item, f"{day['date']}-{number}"))
        blocks.append(f'<section class="day" id="{day["date"]}"><h2>{both(*names)}</h2>\n' + "\n".join(items) + "</section>")
    filters = "\n".join(
        f'<button type="button" data-filter="{name}" aria-pressed="false">{both(*STREAMS[name])} <span class="n">{count[name]}</span></button>'
        for name in STREAMS
        if count[name]
    )
    total = sum(count.values())
    sums = both(f"{total} entries over {len(everything)} days of work.", f"{total} voci in {len(everything)} giorni di lavoro.")
    template = (Path(__file__).parent / "page.template.html").read_text(encoding="utf-8")
    for key, value in {"filters": filters, "days": "\n".join(blocks), "sums": sums}.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def add(other: Path) -> int:
    """New entries from the commits after the last one read, in both repositories."""
    state = json.loads((LOG / "state.json").read_text())
    new = 0
    for repo, where in (("biohackit", ROOT), ("biomarkers-range", other)):
        command = ["git", "-C", str(where), "log", "--reverse", "--no-merges", "--date=short", "--format=%h%x1f%ad%x1f%B%x1e", f"{state[repo]}..HEAD"]
        log = subprocess.run(command, capture_output=True, text=True, check=True).stdout
        for record in (r.strip() for r in log.split("\x1e") if r.strip()):
            sha, date, message = record.split("\x1f", 2)
            state[repo] = sha
            found = entry(repo, sha, message)
            if found is None:
                continue
            path = LOG / f"days/{date}.json"
            day = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"date": date, "entries": []}
            day["entries"].append(found)
            save(path, day)
            new += 1
    if new:
        save(LOG / "state.json", state)
    return new


def save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    if "--add" in sys.argv:
        print(f"register: {add(Path(sys.argv[sys.argv.index('--add') + 1]))} new entries")
    bad = [line for day in days() for line in problems(day)]
    for line in bad:
        print(line)
    if bad:
        return 1
    path = LOG / "index.html"
    if "--check" in sys.argv:
        fine = path.exists() and path.read_text(encoding="utf-8") == page()
        print("register: up to date" if fine else "register: page not up to date")
        return 0 if fine else 1
    path.write_text(page(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
