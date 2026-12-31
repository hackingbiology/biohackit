#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Import whole open databases, at a fixed version, without changing a number.

Each project in imports.json is downloaded at its commit, its fingerprint is compared, and its rows
are written to imported/ in our shape, with the audit of what the project itself lets us verify.
``--pin`` stores the fingerprint after a commit was changed on purpose. ``--news`` says which projects
have a newer commit. No AI, no dependency.
"""

import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIND = {"longevity": "optimal", "functional": "optimal", "lab-reference": "reference_interval"}
SAME = {"creatinine-serum": "creatinine", "apolipoprotein-b": "apob", "vitamin-d-25-oh": "vitamin-d", "testosterone-total": "total-testosterone"}


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "open-ranges-import"})
    with urllib.request.urlopen(request, timeout=60) as answer:  # noqa: S310 — https addresses of imports.json
        return answer.read()


def text(value: object) -> str | None:
    return None if value is None else str(value)


def quoted(low: str | None, high: str | None, quote: str) -> bool:
    found = {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", quote.replace(",", ""))}
    return all(Decimal(b) in found for b in (low, high) if b is not None)


def longevity(raw: bytes) -> tuple[dict, list[dict]]:
    markers, rows = {}, []
    for m in json.loads(raw)["biomarkers"]:
        markers[m["id"]] = {"name": m["name"]["en"], "loinc": m.get("loinc"), "unit": m["unit"]}
        for r in m["ranges"]:
            age = r.get("age") or {}
            base = {"indicator": m["id"], "sex": {"all": "any"}.get(r["sex"], r["sex"]), "age_from": age.get("min"), "age_to": age.get("max"),
                    "ancestry": r.get("ancestry") or "all", "unit": m["unit"]}

            def row(kind: str, basis: str, low: object, high: object, src: dict, note: str | None, name: str | None = None) -> None:
                quote = src.get("quote") or ""
                rows.append({**base, "kind": kind, "basis": basis, "label": name, "low": text(low), "high": text(high),  # noqa: B023
                             "said_by": src["citation"], "urls": src.get("urls", []), "quote": quote, "read_on": src.get("accessed"), "note": note,
                             "bounds_in_quote": quoted(text(low), text(high), quote)})

            row(KIND[r["basis"]], r["basis"], r["optimal"].get("min"), r["optimal"].get("max"), r["source"], r.get("note"))
            if e := r.get("elite"):
                row("optimal", e.get("basis", r["basis"]), e.get("min"), e.get("max"), e["source"], e.get("note"), "stricter")
            if a := r.get("abnormal"):
                for side, below in (("low", True), ("high", False)):
                    if limit := a.get(side):
                        op, value = next(iter(limit.items()))
                        row("decision_limit", "guideline", None if below else value, value if below else None, a["source"], a.get("note"), op)
    return markers, rows


def nhanes(raw: bytes, wanted: set[str]) -> list[dict]:
    best: dict[tuple, dict] = {}
    for r in csv.DictReader(io.StringIO(raw.decode())):
        key = SAME.get(r["analyte_id"], r["analyte_id"])
        if key not in wanted or r["population"] != "reference" or r["sex"] not in ("male", "female") or not r["p2_5"] or not r["p97_5"]:
            continue
        band = r["age_band"]
        if band != "18+" and int(re.match(r"\d+", band)[0]) < 18:
            continue
        ident = (key, r["sex"], band)
        if ident not in best or r["cycle_set"] > best[ident]["cycles"]:
            low, _, high = band.partition("-")
            best[ident] = {"indicator": key, "kind": "population_percentiles", "sex": r["sex"], "age_from": int(low.rstrip("+")), "age_to": int(high) if high else None,
                           "low": r["p2_5"], "middle": r["p50"], "high": r["p97_5"], "unit": r["unit"], "people": int(r["n"]), "cycles": r["cycle_set"], "flags": r["flags"]}
    return [best[k] for k in sorted(best)]


def main() -> int:
    path = HERE / "imports.json"
    projects = json.loads(path.read_text(encoding="utf-8"))
    if "--news" in sys.argv:
        for p in projects.values():
            repo = p["home"].removeprefix("https://github.com/")
            last = json.loads(get(f"https://api.github.com/repos/{repo}/commits?per_page=1"))[0]["sha"]
            print(f"{p['title']}: {'no change' if last == p['commit'] else 'new version ' + last[:10] + ', to be read before changing the commit'}")
        return 0
    raw = {}
    for name, p in projects.items():
        repo = p["home"].removeprefix("https://github.com/")
        raw[name] = get(f"https://raw.githubusercontent.com/{repo}/{p['commit']}/{p['path']}")
        digest = hashlib.sha256(raw[name]).hexdigest()
        if "--pin" in sys.argv:
            p["sha256"] = digest
        elif digest != p["sha256"]:
            print(f"{name}: the file is not the one we read")
            return 1
    path.write_text(json.dumps(projects, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    markers, rows = longevity(raw["longevity-ranges"])
    folder = HERE / "imported"
    folder.mkdir(exist_ok=True)
    for name, body in (("longevity-ranges", {"markers": markers, "rows": rows}), ("nhanes-lab-percentiles", {"rows": nhanes(raw["nhanes-lab-percentiles"], set(markers))})):
        (folder / f"{name}.json").write_text(json.dumps({"from": projects[name], **body}, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
        ok = sum(r.get("bounds_in_quote", False) for r in body["rows"])
        print(f"{name}: {len(body['rows'])} rows" + (f", {ok} with every bound in their own quotation" if name == "longevity-ranges" else f", {len({r['indicator'] for r in body['rows']})} markers"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
