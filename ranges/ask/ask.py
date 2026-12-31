#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Ask several AIs the same question on a marker, and compare the answers. It calls no AI by itself.

ask.py prompt hematocrit                      the text to give to each AI, always the same
ask.py save hematocrit "Gemini 4" web < file  keep an answer: AI, "web" or "memory"
ask.py compare hematocrit [--open]            agreement, and what our checked rows say;
                                              --open looks for each quotation in the page it names
"""

import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.request
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("reference_interval", "decision_limit", "optimal", "context_limit", "context_effect")
SITUATIONS = "pregnancy, menopause, diabetes, chronic kidney disease, cardiovascular disease, heavy exercise, testosterone and other hormones, statins, metformin, GLP-1 medicines, rapamycin, creatine, biotin, high-dose vitamin D"
SCALE = {("%", "l/l"): Decimal("0.01"), ("mg/dl", "umol/l", "creatinine"): Decimal("88.42")}  # only to compare


def load(name: str) -> dict:
    return json.loads((HERE.parent / name).read_text(encoding="utf-8"))


def marker(key: str) -> dict:
    known = load("imported/longevity-ranges.json")["markers"] | load("rows.json")["indicators"]
    if key not in known:
        sys.exit(f"unknown marker: {key}")
    return known[key]


def prompt(key: str) -> str:
    m = marker(key)
    text = (HERE / "PROMPT.md").read_text(encoding="utf-8")
    for name, value in {"marker": m["name"], "loinc": m["loinc"] or "none", "key": key, "situations": SITUATIONS}.items():
        text = text.replace("{{" + name + "}}", value)
    return text


def number(value: object) -> Decimal | None:
    try:
        return None if value in (None, "") else Decimal(str(value).replace(",", ".").strip("<>≤≥ "))
    except InvalidOperation:
        return None


def same_unit(value: Decimal | None, unit: str, key: str) -> Decimal | None:
    unit = unit.lower().replace("µ", "u").replace("μ", "u").replace(" ", "")
    factor = Decimal(1)
    for names, by in SCALE.items():
        if unit == names[0] and (len(names) == 2 or names[2] == key):
            factor = by
    return None if value is None else (value * factor).normalize()


def check(answer: dict) -> tuple[list[dict], list[str]]:
    good, bad = [], []
    for i, r in enumerate(answer.get("rows", []), 1):
        low, high = number(r.get("low")), number(r.get("high"))
        quote = {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", str(r.get("quote") or "").replace(",", "."))}
        why = []
        if r.get("kind") not in KINDS:
            why.append("kind")
        if not str(r.get("url") or "").startswith("http"):
            why.append("no address")
        if r.get("kind") != "context_effect" and low is None and high is None:
            why.append("no number")
        if any(b is not None and b not in quote for b in (low, high)):
            why.append("number not in the quotation")
        (bad.append(f"row {i}: {', '.join(why)}") if why else good.append({**r, "low": low, "high": high}))
    return good, bad


def page(url: str) -> str | None:
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (open-ranges check)"})
        with urllib.request.urlopen(request, timeout=20) as answer:  # noqa: S310 — addresses are checked to be http(s)
            raw = answer.read(4_000_000)
    except OSError:
        return None
    if raw[:4] == b"%PDF":
        return None
    return " ".join(html.unescape(re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw.decode("utf-8", "ignore"))).split()).lower()


def group(r: dict) -> tuple:
    s = r.get("situation") or {}
    name = "" if s.get("type") in (None, "", "none") else str(s.get("name", "")).lower()
    return (r["kind"], r.get("region"), r.get("sex") or "any", name)


def show(low: Decimal | None, high: Decimal | None) -> str:
    return f"{'' if low is None else format(low, 'f')}–{'' if high is None else format(high, 'f')}"


def compare(key: str, open_pages: bool) -> str:
    answers = sorted((HERE / "answers" / key).glob("*.json"))
    table: dict[tuple, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    out = [f"# {marker(key)['name']}: what the AIs answer", "", "Written by `ask.py`. **These are leads, not values.** A number enters the catalog only from its source.", ""]
    out += ["| AI | How | Day | Rows | Refused by the program | Quotation found in its page |", "|---|---|---|---|---|---|"]
    for f in answers:
        a = json.loads(f.read_text(encoding="utf-8"))
        good, bad = check(a["answer"])
        seen = tried = 0
        for r in good:
            table[group(r)][a["ai"]].append(show(same_unit(r["low"], r["unit"], key), same_unit(r["high"], r["unit"], key)))
            if open_pages:
                tried += 1
                body = page(r["url"])
                seen += bool(body and " ".join(str(r["quote"]).split()).lower() in body)
        found = f"{seen} of {tried}" if open_pages else "not tried"
        out.append(f"| {a['ai']} | {a['how']} | {a['day']} | {len(good) + len(bad)} | {len(bad)} | {found} |")
    for r in load("rows.json")["rows"]:
        if r["indicator"] == key:
            region = load("sources.json")[r["source"]]["region"]
            name = r["applies_when"][0]["code"] if r["applies_when"] else ""
            row = {"kind": r["kind"], "region": region, "sex": r["sex"], "situation": {"type": "x" if name else "none", "name": name}}
            table[group(row)]["our rows"].append(show(same_unit(number(r["low"]), r["unit"], key), same_unit(number(r["high"]), r["unit"], key)))
    names = ["our rows", *dict.fromkeys(json.loads(f.read_text(encoding="utf-8"))["ai"] for f in answers)]
    out += ["", "| Kind | Region | Sex | Situation | " + " | ".join(names) + " |", "|---" * (4 + len(names)) + "|"]
    for g in sorted(table, key=str):
        out.append("| " + " | ".join([*(str(x) for x in g), *("; ".join(sorted(set(table[g][n]))) or "–" for n in names)]) + " |")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("prompt", "save", "compare"):
        sys.exit(__doc__)
    key = argv[1]
    if argv[0] == "prompt":
        print(prompt(key))
    elif argv[0] == "save":
        marker(key)
        raw = sys.stdin.read()
        start, end = raw.find("{"), raw.rfind("}")
        answer = json.loads(raw[start : end + 1])
        day = dt.datetime.now(dt.UTC).date().isoformat()
        folder = HERE / "answers" / key
        folder.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9.]+", "-", argv[2].lower())
        body = {"ai": argv[2], "how": argv[3], "day": day, "prompt_sha256": hashlib.sha256(prompt(key).encode()).hexdigest(), "answer": answer}
        turn = len(list(folder.glob(f"{day}_{slug}_{argv[3]}_*.json"))) + 1
        (folder / f"{day}_{slug}_{argv[3]}_{turn}.json").write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        text = compare(key, "--open" in argv)
        (HERE / "answers" / key / "COMPARISON.md").write_text(text, encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
