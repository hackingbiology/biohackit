#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check ranges/rows.json and write CATALOG.md and catalog.csv. No dependency, so the folder can live alone.

``--check`` exits 1 when a rule is broken or a generated file is old.
"""

import csv
import io
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = {
    "reference_interval": "Reference interval",
    "population_percentiles": "Distribution in a population",
    "decision_limit": "Decision limit",
    "optimal": "Optimal, by whom",
    "context_limit": "Limit in a situation",
}
REGIONS = {"US", "EU", "CN", "INT"}
AUTHORITIES = {"standard", "guideline", "study", "dataset", "person"}
CONTEXTS = {"medicine", "supplement", "condition", "state", "method"}
STATES = {"draft", "reviewed", "contested", "withdrawn"}


def numbers(text: str) -> set[Decimal]:
    return {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}


def problems(rows: list[dict], sources: dict, indicators: dict) -> list[str]:
    out, seen = [], set()
    for r in rows:
        name, src = r["id"], sources.get(r["source"])
        if name in seen:
            out.append(f"{name}: id used twice")
        seen.add(name)
        if src is None or not src["url"].startswith("https://") and not src["url"].startswith("http://"):
            out.append(f"{name}: source missing")
            continue
        if src["region"] not in REGIONS or src["authority"] not in AUTHORITIES:
            out.append(f"{name}: region or authority of the source")
        if r["indicator"] not in indicators or r["kind"] not in KINDS or r["status"] not in STATES:
            out.append(f"{name}: indicator, kind or status")
        if r["low"] is None and r["high"] is None:
            out.append(f"{name}: no bound")
        for side in ("low", "high"):
            if r[side] is None:
                continue
            try:
                value = Decimal(r[side])
            except InvalidOperation:
                out.append(f"{name}: {side} is not a number")
                continue
            if value not in numbers(r["quote"]):
                out.append(f"{name}: {side} {r[side]} is not in the quotation")
        if r["low"] and r["high"] and Decimal(r["low"]) >= Decimal(r["high"]):
            out.append(f"{name}: low is not below high")
        if r["sex"] not in ("any", "male", "female"):
            out.append(f"{name}: sex")
        if any(c["type"] not in CONTEXTS for c in r["applies_when"]):
            out.append(f"{name}: situation")
        if r["kind"] == "context_limit" and not r["applies_when"]:
            out.append(f"{name}: a limit in a situation names the situation")
        if src["authority"] == "person" and r["kind"] != "optimal":
            out.append(f"{name}: a person can only give an optimal value")
        if src["authority"] == "dataset" and r["kind"] != "population_percentiles":
            out.append(f"{name}: a dataset gives a distribution, not a limit")
    return out


def bound(r: dict) -> str:
    low, high = r["low"], r["high"]
    if low and high:
        return f"{low} – {high}"
    return f"{'≥' if r.get('low_included', True) else '>'} {low}" if low else f"{'≤' if r.get('high_included', True) else '<'} {high}"


def who(r: dict) -> str:
    start, end = r["age_from"], r["age_to"]
    age = f"{start}–{end}" if start and end else f"{start}+" if start else f"up to {end}" if end else "adults"
    words = [{"any": "all"}.get(r["sex"], {"male": "men", "female": "women"}.get(r["sex"])), age]
    if r.get("ancestry", "all") != "all":
        words.append(r["ancestry"])
    return ", ".join(words + [c["words"] for c in r.get("applies_when", [])])


def imported() -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((HERE / "imported").glob("*.json"))}


def cell(words: str) -> str:
    return " ".join(words.replace("|", "/").split())


def render(data: dict, sources: dict, others: dict) -> str:
    lines: dict[str, list[str]] = {}
    names = {k: (m["name"], m["loinc"]) for k, m in others["longevity-ranges"]["markers"].items()}
    names |= {k: (m["name"], m["loinc"]) for k, m in data["indicators"].items() if k not in names}

    def put(r: dict, said: str, via: str, state: str) -> None:
        lines.setdefault(r["indicator"], []).append(f"| {KINDS[r['kind']]} | **{bound(r)}** {r['unit']} | {who(r)} | {said} | {via} | {state} |")

    for r in data["rows"]:
        s = sources[r["source"]]
        put(r, f"{s['region']}: [{cell(s['body'])}]({s['url']}), {s['year']}", "ours", r["status"])
    for r in others["longevity-ranges"]["rows"]:
        link = f"[{cell(r['said_by'])[:110]}]({r['urls'][0]})" if r["urls"] else cell(r["said_by"])[:110]
        weak = " (functional medicine: weak evidence)" if r["basis"] == "functional" else ""
        put(r, link + weak, "Longevity Ranges", "quotation holds the numbers" if r["bounds_in_quote"] else "to check: numbers not in the quotation")
    for r in others["nhanes-lab-percentiles"]["rows"]:
        if r["age_from"] == 18 and r["age_to"] is None:
            put(r, f"US: survey NHANES, {r['cycles']}, {r['people']} people", "NHANES Lab Percentiles", "measured, not a recommendation")
    out = ["# Catalog of values", "", "Written by `ranges/build.py`: do not edit by hand. How to read it: [README](README.md).", "",
           "**Nothing here has been reviewed by us yet.** Not for decisions on one's health. Percentiles by age band are in `imported/`.", "",
           "Taken whole from others, with thanks: " + "; ".join(f"[{o['from']['title']}]({o['from']['home']}) by {o['from']['by']}, {o['from']['licence']}, version `{o['from']['commit'][:7]}`" for o in others.values()) + ".", ""]
    for key in sorted(lines, key=lambda k: names[k][0].lower()):
        out += [f"## {names[key][0]}", "", f"LOINC {names[key][1] or 'none'}", "", "| Kind | Value | For whom | Said by | Through | State |", "|---|---|---|---|---|---|", *lines[key], ""]
    return "\n".join(out)


def table(data: dict, sources: dict) -> str:
    keys = ["id", "indicator", "kind", "sex", "age_from", "age_to", "low", "low_included", "high", "high_included", "unit", "status", "source"]
    handle = io.StringIO()
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow([*keys, "applies_when", "region", "authority", "url", "quote"])
    for r in data["rows"]:
        s = sources[r["source"]]
        when = ";".join(f"{c['type']}:{c['code']}" for c in r["applies_when"])
        writer.writerow([*(r[k] for k in keys), when, s["region"], s["authority"], s["url"], r["quote"]])
    return handle.getvalue()


def main() -> int:
    data, sources = (json.loads((HERE / f).read_text(encoding="utf-8")) for f in ("rows.json", "sources.json"))
    found = problems(data["rows"], sources, data["indicators"])
    files = {HERE / "CATALOG.md": render(data, sources, imported()), HERE / "catalog.csv": table(data, sources)}
    if "--check" in sys.argv:
        found += [f"{f.name}: run python3 ranges/build.py" for f, t in files.items() if not f.exists() or f.read_text(encoding="utf-8") != t]
    elif not found:
        for f, t in files.items():
            f.write_text(t, encoding="utf-8")
    print("\n".join(found) or f"{len(data['rows'])} rows, no problem")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
