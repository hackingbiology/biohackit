# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Three demo personas built from extracted records (x05 a4a).

Pure and deterministic: no database, no network, no AI, no floats. Values are
exact ``Decimal`` strings. Where a pseudonymous poster published a series for
an analyte and unit, that series is used with its attribution; every other gap
is filled by seeded sampling that stays inside the observed min..max of the
analyte's distribution. An analyte or therapy without a usable distribution is
left out, never invented. Personas carry no real names, e-mails or avatars.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Context, Decimal, Inexact

from demo.distributions import (
    lab_distributions,
    refuse_synthetic,
    therapy_distributions,
)

# Exact arithmetic: an inexact result raises instead of rounding.
_EXACT = Context(prec=1000, traps=[Inexact])
_STEPS = 1000

Record = Mapping[str, object]

# Q841: role id -> (plain-language title, number of sampled points per series).
PERSONAS: tuple[tuple[str, str, int], ...] = (
    ("self-tracker", "Self-tracker", 4),
    ("clinician-guided-protocol", "Person on a clinician-guided protocol", 6),
    ("n-of-1-researcher", "Researcher running an n-of-1 study", 8),
)


def _kept(rows: Sequence[Record], removals: frozenset[str]) -> list[Record]:
    folded = {name.casefold() for name in removals}  # load_removals only lowercases
    return [r for r in rows if str(r["pseudonym"]).casefold() not in folded]


def _usable(entries: object) -> list[Mapping[str, object]]:
    """Distribution entries with an int n >= 1 and a min and max; others dropped."""
    if not isinstance(entries, Sequence) or isinstance(entries, str):
        return []
    return [
        e
        for e in entries
        if isinstance(e, Mapping)
        and isinstance(e.get("n"), int)
        and not isinstance(e.get("n"), bool)
        and e["n"] >= 1
        and "min" in e
        and "max" in e
    ]


def _sample(rng: random.Random, low: str, high: str) -> str:
    """An exact decimal in [low, high]: low + (high - low) / 1000 * k."""
    lo, hi = Decimal(low), Decimal(high)
    step = _EXACT.divide(_EXACT.subtract(hi, lo), Decimal(_STEPS))
    value = _EXACT.add(lo, _EXACT.multiply(step, Decimal(rng.randint(0, _STEPS))))
    return format(value, "f")


def _dates(corpus: Mapping[str, object], count: int) -> list[str]:
    """``count`` ISO dates evenly spread over the corpus date window, or none."""
    first, last = corpus.get("first_post_date"), corpus.get("last_post_date")
    if not isinstance(first, str) or not isinstance(last, str):
        return []
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    span = (end - start).days
    return [
        (start + timedelta(days=span * i // (count - 1))).isoformat()
        for i in range(count)
    ]


def _post(record: Record) -> dict[str, object]:
    return {
        "kind": "post",
        "pseudonym": record["pseudonym"],
        "site": record["site"],
        "post_url": record["post_url"],
        "post_date": record["post_date"],
        "snapshot_hash": record["snapshot_hash"],
    }


def _sampled(label: str) -> dict[str, object]:
    return {"kind": "sampled", "note": f"sampled from distribution {label}"}


def _real_series(rows: Sequence[Record], index: int) -> list[Record]:
    """The series of one poster with at least two values, chosen by persona."""
    by_poster: dict[tuple[str, str], list[Record]] = {}
    for row in rows:
        key = (str(row["site"]), str(row["pseudonym"]))
        by_poster.setdefault(key, []).append(row)
    pool = sorted(p for p, series in by_poster.items() if len(series) >= 2)
    if not pool:
        return []
    chosen = by_poster[pool[index % len(pool)]]
    return sorted(chosen, key=lambda r: (str(r["post_date"]), str(r["post_url"])))


def _lab(
    dist: Mapping[str, object],
    records: Sequence[Record],
    index: int,
    steps: int,
    corpus: Mapping[str, object],
    rng: random.Random,
) -> dict[str, object] | None:
    code, unit = str(dist["loinc_code"]), str(dist["ucum"])
    rows = [
        r for r in records if (str(r["loinc_code"]), str(r["ucum"])) == (code, unit)
    ]
    real = _real_series(rows, index)
    if real:
        points = [
            {"date": r["post_date"], "value": r["value"], "provenance": _post(r)}
            for r in real
        ]
    else:
        points = [
            {
                "date": day,
                "value": _sample(rng, str(dist["min"]), str(dist["max"])),
                "provenance": _sampled(f"{code}/{unit}"),
            }
            for day in _dates(corpus, steps)
        ]
    if not points:
        return None
    return {"loinc_code": code, "ucum": unit, "points": points}


def _therapy(
    dist: Mapping[str, object],
    records: Sequence[Record],
    index: int,
    corpus: Mapping[str, object],
    rng: random.Random,
) -> dict[str, object] | None:
    name, unit, timing = dist["substance_name"], dist["ucum"], dist["timing"]
    rows = sorted(
        (
            r
            for r in records
            if (r["substance_name"], r["ucum"], r["timing"]) == (name, unit, timing)
        ),
        key=lambda r: (str(r["pseudonym"]), str(r["post_date"]), str(r["post_url"])),
    )
    base = {
        "substance_name": name,
        "substance_codes": dist["substance_codes"],
        "ucum": unit,
        "timing": timing,
    }
    if rows:
        row = rows[index % len(rows)]
        return {
            **base,
            "dose": row["dose"],
            "date": row["post_date"],
            "provenance": _post(row),
        }
    days = _dates(corpus, 2)
    if not days:
        return None
    return {
        **base,
        "dose": _sample(rng, str(dist["min"]), str(dist["max"])),
        "date": days[0],
        "provenance": _sampled(f"{name}/{unit}"),
    }


def build_personas(
    records: Sequence[Record],
    therapies: Sequence[Record],
    distributions: Mapping[str, object],
    removals: frozenset[str],
    seed: int,
) -> dict[str, object]:
    """The persona dataset: three personas, byte-reproducible for one seed."""
    refuse_synthetic([*records, *therapies])
    labs, doses = _kept(records, removals), _kept(therapies, removals)
    raw_corpus = distributions.get("corpus")
    corpus: Mapping[str, object] = raw_corpus if isinstance(raw_corpus, Mapping) else {}
    if len(labs) != len(records) or len(doses) != len(therapies):
        # A removed poster must not shape the observed ranges either.
        analytes: object = lab_distributions(labs)
        regimens: object = therapy_distributions(doses)
    else:
        analytes = distributions.get("analytes")
        regimens = distributions.get("therapies")
    personas: list[dict[str, object]] = []
    for index, (role, title, steps) in enumerate(PERSONAS):
        rng = random.Random(f"{seed}:{role}")
        lab_series = [
            _lab(d, labs, index, steps, corpus, rng) for d in _usable(analytes)
        ]
        regimen = [_therapy(d, doses, index, corpus, rng) for d in _usable(regimens)]
        personas.append(
            {
                "id": role,
                "title": title,
                "labs": [s for s in lab_series if s],
                "therapies": [t for t in regimen if t],
            }
        )
    return {"seed": seed, "corpus": dict(corpus), "personas": personas}
