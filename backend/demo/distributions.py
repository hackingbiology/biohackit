# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Per-analyte and per-therapy distributions of accepted demo records (x05 a3c2).

Pure and deterministic: no database, no network, no AI, no floats. Values are
``Decimal`` and leave as exact decimal strings. A lab group is one
(LOINC code, UCUM unit); a therapy group is one (substance, UCUM unit, FHIR
Timing). Units are never mixed or converted. Every file embeds the corpus
provenance (sources, listing queries, counts, date window).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Context, Decimal, Inexact

# Exact arithmetic for any plain number a recognizer can accept: an inexact
# result raises instead of rounding.
_EXACT = Context(prec=1000, traps=[Inexact])

Record = Mapping[str, object]
TimingKey = tuple[int, int, str]


def refuse_synthetic(records: Sequence[Record]) -> None:
    """Invented demo values (x05 b3c) are never a source for a distribution."""
    for record in records:
        block = record.get("provenance")
        marks = [record.get("kind"), record.get("synthetic") and "synthetic"]
        if isinstance(block, Mapping):
            marks.append(block.get("kind"))
        if "synthetic" in marks:
            raise ValueError("a synthetic record cannot enter a distribution")


def _text(value: Decimal) -> str:
    """Decimal string, never exponent notation."""
    return format(value, "f")


def _median(values: Sequence[Decimal]) -> Decimal:
    middle = len(values) // 2
    if len(values) % 2:
        return values[middle]
    return _EXACT.divide(_EXACT.add(values[middle - 1], values[middle]), Decimal(2))


def _summary(rows: Sequence[Record], field: str) -> dict[str, object]:
    values = sorted(Decimal(str(r[field])) for r in rows)
    return {
        "n": len(rows),
        "posters": len({(str(r["site"]), str(r["pseudonym"])) for r in rows}),
        "min": _text(values[0]),
        "max": _text(values[-1]),
        "median": _text(_median(values)),
        "post_urls": sorted({str(r["post_url"]) for r in rows}),
    }


def _timing_key(record: Record) -> TimingKey:
    timing = record["timing"]
    if not isinstance(timing, Mapping):
        raise ValueError("therapy record without timing")
    return (int(timing["frequency"]), int(timing["period"]), str(timing["periodUnit"]))


def _substance_key(record: Record) -> tuple[str, ...]:
    """Registry codes when there are any, else the registry name."""
    codes = record.get("substance_codes")
    pairs: list[str] = []
    if isinstance(codes, Sequence):
        pairs = sorted(
            f"{c['system']}:{c['code']}" for c in codes if isinstance(c, Mapping)
        )
    return tuple(pairs) if pairs else (f"name:{record['substance_name']}",)


def lab_distributions(records: Sequence[Record]) -> list[dict[str, object]]:
    refuse_synthetic(records)
    groups: dict[tuple[str, str], list[Record]] = {}
    for record in records:
        key = (str(record["loinc_code"]), str(record["ucum"]))
        groups.setdefault(key, []).append(record)
    return [
        {"loinc_code": code, "ucum": unit, **_summary(rows, "value")}
        for (code, unit), rows in sorted(groups.items())
    ]


def therapy_distributions(records: Sequence[Record]) -> list[dict[str, object]]:
    refuse_synthetic(records)
    groups: dict[tuple[tuple[str, ...], str, TimingKey], list[Record]] = {}
    for record in records:
        key = (_substance_key(record), str(record["ucum"]), _timing_key(record))
        groups.setdefault(key, []).append(record)
    out: list[dict[str, object]] = []
    for (_, unit, timing), rows in sorted(groups.items()):
        out.append(
            {
                "substance_name": rows[0]["substance_name"],
                "substance_codes": rows[0]["substance_codes"],
                "ucum": unit,
                "timing": {
                    "frequency": timing[0],
                    "period": timing[1],
                    "periodUnit": timing[2],
                },
                **_summary(rows, "dose"),
            }
        )
    return out


def build_distributions(
    records: Sequence[Record],
    therapies: Sequence[Record],
    corpus: Mapping[str, object],
) -> dict[str, object]:
    """The distribution file content: both kinds plus the corpus block."""
    return {
        "corpus": dict(corpus),
        "analytes": lab_distributions(records),
        "therapies": therapy_distributions(therapies),
    }
