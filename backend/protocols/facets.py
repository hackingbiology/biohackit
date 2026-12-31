# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Validated shape of the protocol facets. Names and units are kept as entered (no catalog or
UCUM lookup until M03 TG-a/TG-b); amounts are exact decimal strings, never floats."""

import re
from datetime import date
from decimal import Decimal
from typing import Any

from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs

from core.cadence import MODE_INTERVAL, Cadence

FACETS = ("interventions", "cycles", "measures", "goals")
PURPOSES = ("efficacy", "safety", "baseline")
MAX_ITEMS = 100
MAX_TEXT = 500
MAX_AMOUNT = 30
BASES = ("absolute", "per_body_weight")
PROVENANCES = ("human-derived", "animal-derived")
PER_WEIGHT = "per_body_weight"
# Plain labels, not SNOMED/EDQM/FHIR codes (Q130, a default, not a cited list).
ROUTES = (
    "oral",
    "sublingual",
    "topical",
    "intranasal",
    "inhaled",
    "subcutaneous",
    "intramuscular",
    "other",
)
MAX_FORMULATION = 100
MAX_ID = 2**63 - 1  # the largest id a database column holds
PHASES = ("initiation", "titration", "maintenance")
MAX_INTERVAL_DAYS = 366
INTERVAL_HINT = f"must be a whole number of days, 1 to {MAX_INTERVAL_DAYS}."
# The planning keys of an intervention (M05 design 2): when it is taken and what it is
# linked to, never what is taken. They do not move the start of an exposure.
PLANNING_KEYS = ("cadence", "cadence_start", "as_needed", "substance_id", "phase")
AMOUNT_HINT = (
    'must be a plain decimal string such as "6" or "0.5" '
    f"(ASCII digits only, at most {MAX_AMOUNT} characters)."
)
PLAIN_AMOUNT = re.compile(r"[0-9]+(\.[0-9]+)?", re.ASCII)


def _text(raw: Any, where: str, required: bool = True) -> str:
    if raw is None and not required:
        return ""
    if not isinstance(raw, str):
        raise ValidationError({where: "must be text."})
    text = raw.strip()
    if "\x00" in text or len(text) > MAX_TEXT:
        raise ValidationError(
            {where: f"must be at most {MAX_TEXT} characters, without NUL."}
        )
    if required and not text:
        raise ValidationError({where: "must not be blank."})
    return text


def _amount(raw: Any, where: str) -> str:
    if raw is None or raw == "":
        return ""
    if not isinstance(raw, str):
        raise ValidationError({where: AMOUNT_HINT})
    text = raw.strip()
    if len(text) > MAX_AMOUNT or not PLAIN_AMOUNT.fullmatch(text):
        raise ValidationError({where: AMOUNT_HINT})
    return text


def _days(raw: Any, where: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
        raise ValidationError({where: "must be a whole number of days, zero or more."})
    return raw


def _items(raw: Any, facet: str) -> list[Any]:
    if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
        raise ValidationError({facet: f"must be a list of at most {MAX_ITEMS} items."})
    return raw


def _object(raw: Any, where: str, keys: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValidationError({where: "must be an object."})
    unknown = sorted(set(raw) - keys)
    if unknown:
        raise ValidationError({where: f"unknown field(s): {', '.join(unknown)}."})
    missing = sorted(required - set(raw))
    if missing:
        raise ValidationError({where: f"missing field(s): {', '.join(missing)}."})
    return raw


def _enum(raw: Any, choices: tuple[str, ...], where: str) -> str:
    if not isinstance(raw, str) or raw not in choices:
        raise ValidationError({where: f"must be one of {', '.join(choices)}."})
    return raw


def _posology(item: dict[str, Any], where: str) -> dict[str, str]:
    """The optional basis and provenance keys, written only when not at their default,
    so a stored item without them stays identical (absolute, no provenance)."""
    out: dict[str, str] = {}
    if item.get("basis") is not None:
        basis = _enum(item["basis"], BASES, f"{where}.basis")
        if basis != "absolute":
            out["basis"] = basis
    raw = item.get("provenance")
    source = _text(item.get("provenance_source"), f"{where}.provenance_source", False)
    if raw in (None, ""):
        if source:
            raise ValidationError(
                {f"{where}.provenance": "is required when a source is given."}
            )
        return out
    out["provenance"] = _enum(raw, PROVENANCES, f"{where}.provenance")
    if not source:
        raise ValidationError(
            {f"{where}.provenance_source": "is required with a provenance."}
        )
    out["provenance_source"] = source
    return out


def _formulation(raw: Any, where: str) -> str:
    text = _text(raw, where, False)
    if len(text) > MAX_FORMULATION:
        raise ValidationError(
            {where: f"must be at most {MAX_FORMULATION} characters; it is never cut."}
        )
    return text


def _row_id(raw: Any, where: str, what: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or not 1 <= raw <= MAX_ID:
        raise ValidationError({where: f"must be the id of {what}."})
    return raw


def _product_use(item: dict[str, Any], where: str) -> dict[str, Any]:
    """Optional `product_id` and `units_per_day`, written only when set. Neither sets or
    changes the amount: they only feed the label-contents total."""
    out: dict[str, Any] = {}
    raw = item.get("product_id")
    if raw is not None:
        out["product_id"] = _row_id(raw, f"{where}.product_id", "one of your products")
    units = _amount(item.get("units_per_day"), f"{where}.units_per_day")
    if units:
        if Decimal(units) <= 0:
            raise ValidationError(
                {f"{where}.units_per_day": "must be greater than zero."}
            )
        if "product_id" not in out:
            raise ValidationError(
                {f"{where}.product_id": "is required with units_per_day."}
            )
        out["units_per_day"] = units
    return out


def _flag(item: dict[str, Any], key: str, where: str) -> dict[str, bool]:
    """An optional flag, written only when true."""
    raw = item.get(key)
    if raw is None or raw is False:
        return {}
    if raw is not True:
        raise ValidationError({f"{where}.{key}": "must be true or false."})
    return {key: True}


def _genomic(item: dict[str, Any], where: str) -> dict[str, bool]:
    """A genomic item is never published (no genomics heightened consent exists yet)."""
    return _flag(item, "genomic", where)


def _cadence(raw: Any, where: str) -> dict[str, Any]:
    try:
        cadence = Cadence.from_dict(raw)
    except ValueError as exc:
        raise ValidationError({where: f"{exc}."}) from None
    if (cadence.interval_days or 0) > MAX_INTERVAL_DAYS:
        raise ValidationError({where: f"interval_days {INTERVAL_HINT}"})
    return cadence.to_dict()


def _day(raw: Any, where: str) -> str:
    try:
        day = date.fromisoformat(raw if isinstance(raw, str) else "").isoformat()
    except ValueError:
        day = ""
    if not day or day != raw:
        raise ValidationError({where: "must be a date as YYYY-MM-DD."})
    return day


def _when(item: dict[str, Any], where: str) -> dict[str, Any]:
    """Optional `cadence` with its first day, or `as_needed`; the free text is never read."""
    out: dict[str, Any] = {}
    if item.get("cadence") is not None:
        out["cadence"] = _cadence(item["cadence"], f"{where}.cadence")
    if item.get("cadence_start") is not None:
        if not out:
            raise ValidationError(
                {f"{where}.cadence_start": "is only accepted with a cadence."}
            )
        out["cadence_start"] = _day(item["cadence_start"], f"{where}.cadence_start")
    as_needed = _flag(item, "as_needed", where)
    if as_needed and out:
        raise ValidationError(
            {f"{where}.as_needed": "cannot be given together with a cadence."}
        )
    return {**out, **as_needed}


def _planning(item: dict[str, Any], where: str) -> dict[str, Any]:
    """The optional planning keys, written only when set, so a stored item without them
    stays identical."""
    out = _when(item, where)
    raw = item.get("substance_id")
    if raw is not None:
        out["substance_id"] = _row_id(
            raw, f"{where}.substance_id", "a catalog substance"
        )
    if item.get("phase") is not None:
        out["phase"] = _enum(item["phase"], PHASES, f"{where}.phase")
    return out


def without_planning_keys(item: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in item.items() if k not in PLANNING_KEYS}


def check_first_days(interventions: list[Any]) -> None:
    """Outside Draft an interval needs its first day, or a later change would shift it."""
    for index, item in enumerate(interventions):
        by_interval = item.get("cadence", {}).get("mode") == MODE_INTERVAL
        if by_interval and "cadence_start" not in item:
            raise ValidationError(
                {
                    f"interventions[{index}].cadence_start": "is required for a schedule "
                    "by interval before the protocol leaves Draft."
                }
            )


def _intervention(raw: Any, where: str) -> dict[str, Any]:
    keys = {"name", "amount", "unit", "schedule", "basis", "provenance"}
    extra = {"provenance_source", "route", "formulation", "product_id", "units_per_day"}
    item = _object(raw, where, {*keys, *extra, *PLANNING_KEYS, "genomic"}, {"name"})
    out = {
        "name": _text(item["name"], f"{where}.name"),
        "amount": _amount(item.get("amount"), f"{where}.amount"),
        "unit": _text(item.get("unit"), f"{where}.unit", required=False),
        "schedule": _text(item.get("schedule"), f"{where}.schedule", required=False),
    }
    if out["amount"] and not out["unit"]:
        raise ValidationError({f"{where}.unit": "is required when an amount is given."})
    if item.get("route") is not None:
        out["route"] = _enum(item["route"], ROUTES, f"{where}.route")
    formulation = _formulation(item.get("formulation"), f"{where}.formulation")
    if formulation:
        out["formulation"] = formulation
    return {
        **out,
        **_posology(item, where),
        **_product_use(item, where),
        **_planning(item, where),
        **_genomic(item, where),
    }


def is_per_weight(item: dict[str, Any]) -> bool:
    return item.get("basis") == PER_WEIGHT


def untagged_per_weight(interventions: list[Any]) -> list[str]:
    """Names of per-weight items with no provenance: not accepted as a dose."""
    return [
        i["name"] for i in interventions if is_per_weight(i) and not i.get("provenance")
    ]


def animal_derived(interventions: list[Any]) -> list[str]:
    return [i["name"] for i in interventions if i.get("provenance") == "animal-derived"]


def _cycle(raw: Any, where: str) -> dict[str, Any]:
    keys = {"label", "on_days", "off_days"}
    item = _object(raw, where, keys, keys)
    return {
        "label": _text(item["label"], f"{where}.label"),
        "on_days": _days(item["on_days"], f"{where}.on_days"),
        "off_days": _days(item["off_days"], f"{where}.off_days"),
    }


def _interval(item: dict[str, Any], where: str) -> dict[str, int]:
    """Optional `interval_days` of a measure, the owner's own choice, written when set."""
    raw = item.get("interval_days")
    if raw is None:
        return {}
    if (
        isinstance(raw, bool)
        or not isinstance(raw, int)
        or not 1 <= raw <= MAX_INTERVAL_DAYS
    ):
        raise ValidationError({f"{where}.interval_days": INTERVAL_HINT})
    return {"interval_days": raw}


def _measure(raw: Any, where: str) -> dict[str, Any]:
    keys = {"loinc_code", "purpose"}
    extra = {"interval_days", "optional", "genomic"}
    item = _object(raw, where, {*keys, *extra}, keys)
    if item["purpose"] not in PURPOSES:
        raise ValidationError(
            {f"{where}.purpose": f"must be one of {', '.join(PURPOSES)}."}
        )
    return {
        "loinc_code": _text(item["loinc_code"], f"{where}.loinc_code"),
        "purpose": item["purpose"],
        **_interval(item, where),
        **_flag(item, "optional", where),
        **_genomic(item, where),
    }


def clean_facet(facet: str, raw: Any) -> list[Any]:
    """Return the facet in canonical form, or raise a 400 naming the offending path."""
    items = _items(raw, facet)
    if facet == "goals":
        return [_text(g, f"goals[{i}]") for i, g in enumerate(items)]
    clean = {"interventions": _intervention, "cycles": _cycle, "measures": _measure}[
        facet
    ]
    return [clean(item, f"{facet}[{i}]") for i, item in enumerate(items)]


def missing_in_draft(
    interventions: list[Any], goals: list[Any], measures: list[Any], level: str
) -> list[str]:
    """What a draft still lacks, in plain words, from fixed rules. Never blocks a save."""
    purposes = {m["purpose"] for m in measures}
    rules = [
        (not interventions, "No interventions yet."),
        (not goals, "No goal yet."),
        ("efficacy" not in purposes, "No efficacy markers yet."),
        ("safety" not in purposes, "No safety markers yet."),
        (not level, "No level chosen yet (medical or research)."),
    ]
    lines = [text for lacking, text in rules if lacking]
    lines += [
        f"{name}: this dose is per body weight. Say whether it comes from human or "
        "animal data, and give the source."
        for name in untagged_per_weight(interventions)
    ]
    return lines
