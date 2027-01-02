#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check the demo dataset holds nothing beyond the pseudonym and post link.

Usage: check_dataset.py [dataset-dir [removals-file]]
(defaults data/demo/ and backend/demo/removals.txt; a missing dir passes).
Fails and names the file on: an e-mail address, an avatar/gravatar URL, a
record without both post_url and snapshot_hash, a pseudonym listed in the
removals file (searched in the raw text of every file, case-insensitive, whole
word), or a file that is not .json/.jsonl. A ``*.distributions.json`` file is an
object with a corpus block and entries with an integer n >= 1 (the e-mail, avatar and
removal checks still apply). A ``personas.json`` file is an object whose values each carry a post
provenance (post_url and snapshot_hash) or a sampled-from-distribution note.
The invented dataset (x05 b3c, Fabio 2026-12-28) is a ``personas.json`` file with
``"synthetic": true``: every value carries only kind ``synthetic`` and the fixed note
(no pseudonym, site, post, hash or citation), never next to a post or sampled value.
Only in that file a persona may hold products, a protocol and intakes (x05 b3c2a): closed
keys, dates inside its lab dates, references that exist, and for each dose the label it was
read from (address on a label site, day of reading, quoted sentence). An intervention may
name its entry of the evidence catalog by slug (e01 t8a), or hold only a name and a schedule
in plain words (m05 a4): then it has no dose, product, link or intake. A protocol may declare
the tests the persona repeats (m05 b10): a code of its own labs, a purpose and its own
rhythm in days, never a guideline. The file may also hold nutrition days, exercise sessions and therapy sessions (x05 b3c2b), by the same rules; a
therapy is a plain name and a rhythm, never a setting. A persona may also hold an invented
birth date, sex and height (mvp1 1.2).
A ``drafts.json`` file (mvp1 4.2c2a) holds the invented drafts to try: marked synthetic with
the fixed note, and one block for a persona; ``load_demo`` checks the format of the block.
A record is defined by position:
each element of a top-level .json array and each .jsonl line. Standard library
only.
"""

import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
AVATAR = re.compile(r"avatar", re.IGNORECASE)
GRAVATAR = re.compile(r"gravatar", re.IGNORECASE)


def load_removals(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    rows = (r.strip() for r in path.read_text(encoding="utf-8").splitlines())
    return {r.lower() for r in rows if r and not r.startswith("#")}


DISTRIBUTIONS = ".distributions.json"


def _is_count(n: object) -> bool:
    return isinstance(n, int) and not isinstance(n, bool) and n >= 1


def distribution_errors(text: str) -> list[str]:
    """A distributions file (x05 a3c2) is an object: a corpus block and entries."""
    top = json.loads(text)
    if not isinstance(top, dict) or not isinstance(top.get("corpus"), dict):
        return ["a distributions file must be an object with a corpus block"]
    errors: list[str] = []
    for key in ("analytes", "therapies"):
        entries = top.get(key, [])
        if not isinstance(entries, list):
            errors.append(f"{key} must be a list")
        elif not all(isinstance(e, dict) and _is_count(e.get("n")) for e in entries):
            errors.append("a distribution entry lacks an integer n >= 1")
    return errors


PERSONAS = "personas.json"
SYNTHETIC = "synthetic"
# Fixed text: a free note could smuggle in a citation or a name.
SYNTHETIC_NOTE = "synthetic demo data, invented: not a measurement of any person"
SYNTHETIC_KEYS = {"kind", "note"}
SYNTHETIC_TOP_KEYS = {"synthetic", "analytes", "personas"}


def _synthetic_error(block: dict[str, object]) -> str | None:
    extra = sorted(set(block) - SYNTHETIC_KEYS)
    if extra:
        return "a synthetic persona value carries " + ", ".join(extra)
    if block.get("note") != SYNTHETIC_NOTE:
        return f"a synthetic persona value lacks the note '{SYNTHETIC_NOTE}'"
    return None


def _provenance_error(block: object) -> str | None:
    if not isinstance(block, dict):
        return "a persona value has no provenance block"
    if block.get("kind") == SYNTHETIC:
        return _synthetic_error(block)
    if block.get("kind") == "sampled":
        note = block.get("note")
        if not isinstance(note, str) or not note.startswith(
            "sampled from distribution"
        ):
            return "a sampled persona value lacks its distribution note"
        return None
    if not block.get("post_url") or not block.get("snapshot_hash"):
        return "a persona value lacks post_url and snapshot_hash"
    return None


PERSONA_KEYS = {"id", "title", "labs", "therapies"}
LAB_KEYS = {"loinc_code", "ucum", "points"}
POINT_KEYS = {"date", "value", "provenance"}
THERAPY_KEYS = {
    "substance_name",
    "substance_codes",
    "ucum",
    "timing",
    "dose",
    "date",
    "provenance",
}


def _unknown(node: dict[str, object], allowed: set[str], what: str) -> list[str]:
    return [f"{what} has an unknown key: {k}" for k in sorted(set(node) - allowed)]


DRAFTS = "drafts.json"


def _is_draft(item: object) -> bool:
    return (
        isinstance(item, dict)
        and set(item) == {"persona", "block"}
        and isinstance(item["persona"], str)
        and isinstance(item["block"], dict)
    )


def draft_errors(text: str) -> list[str]:
    """A file of drafts to try: closed keys, the synthetic mark, one block a persona."""
    top = json.loads(text)
    if not isinstance(top, dict) or not isinstance(top.get("drafts"), list):
        return ["a drafts file must be an object with a drafts list"]
    errors = _unknown(top, {"synthetic", "note", "drafts"}, "a drafts file")
    if top.get("synthetic") is not True or top.get("note") != SYNTHETIC_NOTE:
        errors.append(f"a drafts file lacks the synthetic mark and '{SYNTHETIC_NOTE}'")
    if not all(_is_draft(item) for item in top["drafts"]):
        return [*errors, "a draft must hold only a persona and a block"]
    personas = [item["persona"] for item in top["drafts"]]
    if len(set(personas)) < len(personas):
        errors.append("a persona has more than one draft")
    return errors


def _valued_errors(node: object, allowed: set[str], what: str) -> list[str]:
    """A point or therapy: only known keys, and a provenance block."""
    if not isinstance(node, dict):
        return [f"{what} is not an object"]
    problem = _provenance_error(node.get("provenance"))
    return [*_unknown(node, allowed, what), *([problem] if problem else [])]


def _lab_errors(lab: object) -> list[str]:
    if not isinstance(lab, dict):
        return ["a persona lab is not an object"]
    points = lab.get("points")
    if not isinstance(points, list) or not points:
        return ["a persona lab has no points list"]
    errors = _unknown(lab, LAB_KEYS, "a persona lab")
    for point in points:
        errors.extend(_valued_errors(point, POINT_KEYS, "a persona lab point"))
    return errors


ABOUT_KEY = "about"
ABOUT_KEYS = {"date_of_birth", "sex", "height_cm", "provenance"}
# The values of backend/accounts/models.py and the height of backend/accounts/about.py (a
# test compares them).
SEXES = ("M", "F", "I", "X", "N")
HEIGHT = re.compile(r"[0-9]{1,4}(?:\.[0-9])?")
BIRTH_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

ROUTINE_KEYS = {"products", "protocol", "intakes"}
PRODUCT_KEYS = {
    "id",
    "name",
    "label_source",
    "label_fetched_on",
    "dose_quote",
    "ingredients",
    "provenance",
}
INGREDIENT_KEYS = {"substance_name", "amount_per_unit", "ucum"}
PROTOCOL_KEYS = {"level", "in_effect_since", "interventions", "measures"}
PROTOCOL_OPTIONAL = {"measures"}
MEASURE_KEYS = {"loinc_code", "purpose", "interval_days", "optional", "provenance"}
MEASURE_OPTIONAL = {"interval_days", "optional"}
# The same purposes and limit as backend/protocols/facets.py (a test compares them).
MEASURE_PURPOSES = ("efficacy", "safety", "baseline")
MEASURE_MAX_DAYS = 366
INTERVENTION_KEYS = {
    "product",
    "substance_name",
    "dose",
    "ucum",
    "timing",
    "units_per_day",
    "catalog_entry",
    "provenance",
}
INTERVENTION_OPTIONAL = {"catalog_entry"}
# An intervention without a typed schedule: nothing of it is due, so it has no intakes.
WORDS_ONLY_KEYS = {"name", "schedule", "provenance"}
# Letters only: a digit or a sign could carry a dose, a source or a link.
PLAIN_WORDS = re.compile(r"[A-Za-z]+(?:,? [A-Za-z]+)*")
# The address of an entry of the evidence catalog, without the site.
ENTRY_SLUG = re.compile(r"[a-z0-9]+(?:[_-][a-z0-9]+)*")
ENTRY_SLUG_MAX = 100
INTAKE_KEYS = {
    "intervention",
    "first_date",
    "last_date",
    "state",
    "amount",
    "provenance",
}
INTAKE_OPTIONAL = {"amount"}
# Null is an intake nobody marked.
INTAKE_STATES = {"done", "partial", "skipped", "missed", None}
# DailyMed (NLM) and the Dietary Supplement Label Database (NIH): labels, never a post.
LABEL_HOSTS = {"dailymed.nlm.nih.gov", "api.ods.od.nih.gov"}


def _day(value: object) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _closed(
    node: dict[str, object], keys: set[str], what: str, optional: set[str] | None = None
) -> list[str]:
    """Every key is known, and every key that is not optional is there."""
    missing = sorted(keys - (optional or set()) - set(node))
    return [
        *_unknown(node, keys, what),
        *(f"{what} lacks the key {key}" for key in missing),
    ]


def _timeline(persona: dict[str, object]) -> tuple[date, date] | None:
    """The first and the last lab date of the persona."""
    points = [p for lab in _objects(persona, "labs") for p in _objects(lab, "points")]
    days = [day for point in points if (day := _day(point.get("date")))]
    return (min(days), max(days)) if days else None


def _label_errors(product: dict[str, object]) -> list[str]:
    """A dose needs a label that was read: address, day and quoted sentence."""
    what = f"product {product.get('id')}"
    errors: list[str] = []
    address = urlsplit(str(product.get("label_source")))
    if address.scheme != "https" or address.netloc not in LABEL_HOSTS:
        errors.append(f"{what}: the dose has no label address on a known label site")
    if _day(product.get("label_fetched_on")) is None:
        errors.append(f"{what}: the dose has no day on which its label was read")
    if not _text(product.get("dose_quote")):
        errors.append(f"{what}: the dose has no sentence quoted from its label")
    return errors


def _product_errors(product: dict[str, object]) -> list[str]:
    errors = [
        *_closed(product, PRODUCT_KEYS, "a persona product"),
        *_valued_errors(product, PRODUCT_KEYS, "a persona product"),
        *_label_errors(product),
    ]
    ingredients = _objects(product, "ingredients")
    if not ingredients:
        errors.append(f"product {product.get('id')} lists no ingredient")
    for ingredient in ingredients:
        errors.extend(_closed(ingredient, INGREDIENT_KEYS, "a product ingredient"))
        if not all(_text(ingredient.get(key)) for key in INGREDIENT_KEYS):
            errors.append("a product ingredient has a value that is not text")
    return errors


def _entry_slug(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) <= ENTRY_SLUG_MAX
        and ENTRY_SLUG.fullmatch(value) is not None
    )


def _words_only(item: dict[str, object]) -> bool:
    return "name" in item


def _words_only_errors(item: dict[str, object]) -> list[str]:
    kind = "an intervention without a typed schedule"
    words = {key: item.get(key) for key in ("name", "schedule")}
    return [
        *_object_errors(item, WORDS_ONLY_KEYS, kind),
        *(
            f"{kind}: the {key} must be plain words, without a digit"
            for key, value in words.items()
            if not isinstance(value, str) or not PLAIN_WORDS.fullmatch(value)
        ),
    ]


def _intervention_errors(
    item: dict[str, object], products: dict[str, dict[str, object]]
) -> list[str]:
    if _words_only(item):
        return _words_only_errors(item)
    what = f"intervention {item.get('substance_name')}"
    errors = [
        *_closed(
            item, INTERVENTION_KEYS, "a protocol intervention", INTERVENTION_OPTIONAL
        ),
        *_valued_errors(item, INTERVENTION_KEYS, "a protocol intervention"),
    ]
    if not all(_text(item.get(key)) for key in ("dose", "ucum", "units_per_day")):
        errors.append(f"{what} has a dose, unit or count that is not text")
    if not isinstance(item.get("timing"), dict):
        errors.append(f"{what} has no timing")
    if "catalog_entry" in item and not _entry_slug(item["catalog_entry"]):
        errors.append(f"{what}: catalog_entry is not the slug of an entry")
    product = products.get(str(item.get("product")))
    if product is None:
        return [*errors, f"{what}: the dose names no product of the persona"]
    names = {i.get("substance_name") for i in _objects(product, "ingredients")}
    if item.get("substance_name") not in names:
        errors.append(f"{what} is not an ingredient of its product")
    return errors


def _measure_errors(item: dict[str, object], codes: set[str]) -> list[str]:
    """A test the persona declares: a code of its own labs, a purpose and a rhythm."""
    code = item.get("loinc_code")
    what = f"measure {code}"
    errors = _object_errors(item, MEASURE_KEYS, "a protocol measure", MEASURE_OPTIONAL)
    if not isinstance(code, str) or code not in codes:
        errors.append(f"{what} is not among the labs of the persona")
    if item.get("purpose") not in MEASURE_PURPOSES:
        errors.append(f"{what} has an unknown purpose: {item.get('purpose')}")
    days = item.get("interval_days", 1)
    if type(days) is not int or not 1 <= days <= MEASURE_MAX_DAYS:
        errors.append(
            f"{what}: interval_days is not a whole number from 1 to {MEASURE_MAX_DAYS}"
        )
    if item.get("optional", True) is not True:
        errors.append(f"{what}: optional can only be true, or left out")
    return errors


def _declared_errors(
    persona: dict[str, object], protocol: dict[str, object]
) -> list[str]:
    """The declared tests of a synthetic protocol (m05 b10), when it has any."""
    if "measures" not in protocol:
        return []
    codes = {str(lab.get("loinc_code")) for lab in _objects(persona, "labs")}
    items = _objects(protocol, "measures")
    errors = _list_errors(protocol, "measures")
    errors += [e for item in items for e in _measure_errors(item, codes)]
    pairs = [(str(i.get("loinc_code")), str(i.get("purpose"))) for i in items]
    return errors + [
        f"measure {code} is declared twice with the purpose {purpose}"
        for code, purpose in dict.fromkeys(pairs)
        if pairs.count((code, purpose)) > 1
    ]


def _state_error(state: object, states: set[str | None], what: str) -> list[str]:
    if (state is None or isinstance(state, str)) and state in states:
        return []
    return [f"{what} has an unknown state: {state}"]


def _run_errors(run: dict[str, object], items: list[dict[str, object]]) -> list[str]:
    errors = [
        *_closed(run, INTAKE_KEYS, "a persona intake", INTAKE_OPTIONAL),
        *_valued_errors(run, INTAKE_KEYS, "a persona intake"),
    ]
    index = run.get("intervention")
    if type(index) is not int or not 0 <= index < len(items):
        errors.append(f"an intake names no intervention of the protocol: {index}")
    elif _words_only(items[index]):
        errors.append(f"an intake names an intervention without a schedule: {index}")
    state = run.get("state")
    errors += _state_error(state, INTAKE_STATES, "an intake")
    if "amount" in run and (state != "partial" or not _text(run["amount"])):
        errors.append("an intake amount is text, and only for the state partial")
    return errors


def _order_errors(
    runs: list[dict[str, object]], what: str, start: date | None
) -> list[str]:
    """The runs of one record begin on its first day and leave no day out."""
    expected = start
    for run in runs:
        first, last = _day(run.get("first_date")), _day(run.get("last_date"))
        if first is None or last is None or last < first:
            return [f"{what}: a bad first or last date"]
        if first != expected:
            return [f"{what}: a gap or an overlap at {first}"]
        expected = last + timedelta(days=1)
    return [] if runs else [f"{what}: none"]


def _outside_errors(
    persona: dict[str, object], start: date | None, runs: list[dict[str, object]]
) -> list[str]:
    timeline = _timeline(persona)
    if timeline is None:
        return ["a persona with dated records has no lab date"]
    ends = [_day(run.get(key)) for run in runs for key in ("first_date", "last_date")]
    return [
        f"persona {persona.get('id')}: {day} is outside its lab dates"
        for day in dict.fromkeys([start, *ends])
        if day is not None and not timeline[0] <= day <= timeline[1]
    ]


def _list_errors(node: dict[str, object], key: str) -> list[str]:
    value = node.get(key)
    if not isinstance(value, list) or not value:
        return [f"persona {key} must be a list that is not empty"]
    if len(_objects(node, key)) != len(value):
        return [f"persona {key} holds something that is not an object"]
    return []


def _routine_errors(persona: dict[str, object]) -> list[str]:
    """Products, protocol and intakes of a synthetic persona (x05 b3c2a)."""
    if not ROUTINE_KEYS & set(persona):
        return []
    protocol = persona.get("protocol")
    if not isinstance(protocol, dict) or ROUTINE_KEYS - set(persona):
        return ["a persona has only a part of products, protocol and intakes"]
    errors = _closed(protocol, PROTOCOL_KEYS, "a persona protocol", PROTOCOL_OPTIONAL)
    errors += _declared_errors(persona, protocol)
    if persona.get("therapies"):
        errors.append("a persona has both therapies and a protocol")
    for node, key in (
        (persona, "products"),
        (persona, "intakes"),
        (protocol, "interventions"),
    ):
        errors += _list_errors(node, key)
    products = _objects(persona, "products")
    by_id = {str(p.get("id")): p for p in products}
    if len(by_id) != len(products):
        errors.append("two products of a persona have the same id")
    if protocol.get("level") not in ("medical", "research"):
        errors.append("a persona protocol has no level (medical or research)")
    start = _day(protocol.get("in_effect_since"))
    if start is None:
        errors.append("a persona protocol has a bad in_effect_since")
    items = _objects(protocol, "interventions")
    runs = _objects(persona, "intakes")
    errors += [e for p in products for e in _product_errors(p)]
    errors += [e for i in items for e in _intervention_errors(i, by_id)]
    errors += [e for run in runs for e in _run_errors(run, items)]
    for index, item in enumerate(items):
        if _words_only(item):
            continue
        own = [run for run in runs if run.get("intervention") == index]
        errors += _order_errors(own, f"intakes of intervention {index}", start)
    return [*errors, *_outside_errors(persona, start, runs)]


HABIT_KEYS = {"nutrition", "exercise", "therapy_sessions"}
SPAN_KEYS = {"first_date", "last_date", "state", "provenance"}
NUTRITION_KEYS = {"plan", "days"}
PLAN_OPTIONAL = {
    "window_start",
    "window_end",
    "carbohydrate_percent",
    "protein_percent",
    "fat_percent",
}
PLAN_KEYS = {"pattern", "provenance"} | PLAN_OPTIONAL
EATING_PATTERNS = {
    "omad",
    "calorie_restriction",
    "intermittent_fasting",
    "conventional",
}
# Null is a day nobody marked.
NUTRITION_STATES = {"followed", "deviated", None}
EXERCISE_KEYS = {"profile", "sessions"}
EXERCISE_KINDS = ("strength", "cardio", "mobility")
KIND_CADENCES = {f"{kind}_cadence" for kind in EXERCISE_KINDS}
PROFILE_KEYS = {*EXERCISE_KINDS, "hiit", "start_date", "provenance"} | KIND_CADENCES
CADENCE_KEYS = {"mode", "times_per_day", "days_of_week", "interval_days"}
THERAPY_PLAN_KEYS = {"name", "cadence", "start_date", "runs", "provenance"}
# Letters only: a digit or a sign could carry a temperature, a duration or a link.
THERAPY_NAME = re.compile(r"[A-Za-z]+(?: [A-Za-z]+)*")


def _object_errors(
    node: dict[str, object], keys: set[str], what: str, optional: set[str] | None = None
) -> list[str]:
    """Closed keys, and the provenance of the object."""
    problem = _provenance_error(node.get("provenance"))
    return [*_closed(node, keys, what, optional), *([problem] if problem else [])]


def _cadence_errors(cadence: object, what: str) -> list[str]:
    """Its keys only; `core.cadence` checks the values when the file is loaded."""
    if not isinstance(cadence, dict):
        return [f"{what} has no cadence"]
    return _closed(
        cadence, CADENCE_KEYS, f"the cadence of {what}", CADENCE_KEYS - {"mode"}
    )


def _nutrition_errors(persona: dict[str, object]) -> list[str]:
    nutrition = persona["nutrition"]
    if not isinstance(nutrition, dict) or not isinstance(nutrition.get("plan"), dict):
        return ["persona nutrition has no plan"]
    plan = nutrition["plan"]
    days = _objects(nutrition, "days")
    errors = [
        *_closed(nutrition, NUTRITION_KEYS, "persona nutrition"),
        *_object_errors(plan, PLAN_KEYS, "a nutrition plan", PLAN_OPTIONAL),
        *_list_errors(nutrition, "days"),
    ]
    pattern = plan.get("pattern")
    if not isinstance(pattern, str) or pattern not in EATING_PATTERNS:
        errors.append(f"a nutrition plan has an unknown pattern: {pattern}")
    for run in days:
        errors += _object_errors(run, SPAN_KEYS, "a nutrition day")
        errors += _state_error(run.get("state"), NUTRITION_STATES, "a nutrition day")
    start = _day(days[0].get("first_date")) if days else None
    errors += _order_errors(days, "nutrition days", start)
    return [*errors, *_outside_errors(persona, start, days)]


def _exercise_errors(persona: dict[str, object]) -> list[str]:
    exercise = persona["exercise"]
    if not isinstance(exercise, dict) or not isinstance(exercise.get("profile"), dict):
        return ["persona exercise has no profile"]
    profile = exercise["profile"]
    sessions = _objects(exercise, "sessions")
    errors = [
        *_closed(exercise, EXERCISE_KEYS, "persona exercise"),
        *_object_errors(profile, PROFILE_KEYS, "an exercise profile", KIND_CADENCES),
        *_list_errors(exercise, "sessions"),
    ]
    start = _day(profile.get("start_date"))
    if start is None:
        errors.append("an exercise profile has a bad start_date")
    planned = [
        kind
        for kind in EXERCISE_KINDS
        if profile.get(kind) is True and f"{kind}_cadence" in profile
    ]
    for kind in planned:
        errors += _cadence_errors(profile[f"{kind}_cadence"], kind)
        own = [run for run in sessions if run.get("kind") == kind]
        errors += _order_errors(own, f"{kind} sessions", start)
    for run in sessions:
        errors += _object_errors(run, SPAN_KEYS | {"kind"}, "an exercise session")
        errors += _state_error(run.get("state"), INTAKE_STATES, "an exercise session")
        if run.get("kind") not in planned:
            errors.append(
                "an exercise session names an activity the profile does not plan: "
                f"{run.get('kind')}"
            )
    return [*errors, *_outside_errors(persona, start, sessions)]


def _therapy_plan_errors(
    persona: dict[str, object], therapy: dict[str, object]
) -> list[str]:
    name = therapy.get("name")
    what = f"therapy {name}"
    runs = _objects(therapy, "runs")
    errors = [
        *_object_errors(therapy, THERAPY_PLAN_KEYS, "a persona therapy plan"),
        *_cadence_errors(therapy.get("cadence"), what),
        *_list_errors(therapy, "runs"),
    ]
    if not isinstance(name, str) or not THERAPY_NAME.fullmatch(name):
        errors.append(f"{what}: the name must be plain words, without a setting")
    start = _day(therapy.get("start_date"))
    if start is None:
        errors.append(f"{what} has a bad start_date")
    for run in runs:
        errors += _object_errors(run, SPAN_KEYS, "a therapy session")
        errors += _state_error(run.get("state"), INTAKE_STATES, "a therapy session")
    errors += _order_errors(runs, f"sessions of {what}", start)
    return [*errors, *_outside_errors(persona, start, runs)]


def _habit_errors(persona: dict[str, object]) -> list[str]:
    """Nutrition, exercise and therapy sessions of a synthetic persona (x05 b3c2b)."""
    errors: list[str] = []
    if "nutrition" in persona:
        errors += _nutrition_errors(persona)
    if "exercise" in persona:
        errors += _exercise_errors(persona)
    if "therapy_sessions" in persona:
        errors += _list_errors(persona, "therapy_sessions")
        for therapy in _objects(persona, "therapy_sessions"):
            errors += _therapy_plan_errors(persona, therapy)
    return errors


def _birth_errors(persona: dict[str, object], text: object) -> list[str]:
    plain = isinstance(text, str) and BIRTH_DATE.fullmatch(text)
    born = _day(text) if plain else None
    if born is None:
        return ["persona about has a bad date_of_birth"]
    timeline = _timeline(persona)
    if timeline is not None and born >= timeline[0]:
        return ["persona about: the birth is not before the first lab date"]
    return []


def _about_errors(persona: dict[str, object]) -> list[str]:
    """Birth date, sex and height of a synthetic persona (mvp1 1.2 part 1)."""
    if ABOUT_KEY not in persona:
        return []
    about = persona[ABOUT_KEY]
    if not isinstance(about, dict):
        return ["persona about is not an object"]
    errors = _object_errors(about, ABOUT_KEYS, "persona about")
    errors += _birth_errors(persona, about.get("date_of_birth"))
    if about.get("sex") not in SEXES:
        errors.append(f"persona about has an unknown sex: {about.get('sex')}")
    height = about.get("height_cm")
    plain = isinstance(height, str) and HEIGHT.fullmatch(height)
    if not plain or not str(height).strip("0."):
        errors.append("persona about: height_cm is not a positive decimal as text")
    return errors


def _one_persona_errors(persona: object, synthetic: bool) -> list[str]:
    if not isinstance(persona, dict):
        return ["a persona is not an object"]
    own = PERSONA_KEYS | ROUTINE_KEYS | HABIT_KEYS | {ABOUT_KEY}
    errors = _unknown(persona, own if synthetic else PERSONA_KEYS, "a persona")
    if synthetic:
        errors.extend(_about_errors(persona))
        errors.extend(_routine_errors(persona))
        errors.extend(_habit_errors(persona))
    labs, therapies = persona.get("labs", []), persona.get("therapies", [])
    if not isinstance(labs, list) or not isinstance(therapies, list):
        return [*errors, "persona labs and therapies must be lists"]
    if not labs and not therapies:
        errors.append("a persona holds no value with provenance")
    for lab in labs:
        errors.extend(_lab_errors(lab))
    for therapy in therapies:
        errors.extend(_valued_errors(therapy, THERAPY_KEYS, "a persona therapy"))
    return errors


def _kinds(node: object) -> set[str]:
    """The kind of every provenance block under a node."""
    if isinstance(node, list):
        return {kind for item in node for kind in _kinds(item)}
    if not isinstance(node, dict):
        return set()
    block = node.get("provenance")
    own = {str(block.get("kind"))} if isinstance(block, dict) else set()
    return own | _kinds(list(node.values()))


def _objects(node: object, key: str) -> list[dict[str, object]]:
    """The objects in the list ``node[key]``; malformed parts are reported elsewhere."""
    items = node.get(key) if isinstance(node, dict) else None
    return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []


def _analyte_errors(top: dict[str, object]) -> list[str]:
    """A synthetic file names each LOINC code it uses, in one unit."""
    names = top.get("analytes")
    if not isinstance(names, dict):
        return ["a synthetic personas file lacks an analytes object (code: name)"]
    units: dict[str, set[str]] = {}
    for persona in _objects(top, "personas"):
        for lab in _objects(persona, "labs"):
            code = str(lab.get("loinc_code"))
            units.setdefault(code, set()).add(str(lab.get("ucum")))
    errors: list[str] = []
    for code, used in sorted(units.items()):
        name = names.get(code)
        if not isinstance(name, str) or not name.strip():
            errors.append(f"analytes has no name for {code}")
        if len(used) > 1:
            errors.append(f"{code} is used with several units")
    return errors


def _origin_errors(top: dict[str, object]) -> list[str]:
    """Synthetic and extracted values never share a file, and the file says which."""
    kinds = _kinds(top["personas"])
    if "synthetic" not in top:
        if SYNTHETIC in kinds:
            return ["a synthetic value is in a file not marked synthetic"]
        return []
    if top["synthetic"] is not True:
        return ["the synthetic marker must be true"]
    errors = _unknown(top, SYNTHETIC_TOP_KEYS, "a synthetic personas file")
    if kinds - {SYNTHETIC}:
        errors.append("a file marked synthetic holds a value of another origin")
    return [*errors, *_analyte_errors(top)]


def persona_errors(text: str) -> list[str]:
    """A personas file (x05 a4a, b3c, b3c2): strict shape, provenance on every value."""
    top = json.loads(text)
    if not isinstance(top, dict) or not isinstance(top.get("personas"), list):
        return ["a personas file must be an object with a personas list"]
    if not top["personas"]:
        return ["a personas file holds no value with provenance"]
    synthetic = top.get("synthetic") is True
    errors = [e for p in top["personas"] for e in _one_persona_errors(p, synthetic)]
    return [*errors, *_origin_errors(top)]


def parse(path: Path, text: str) -> list[object]:
    if path.suffix == ".jsonl":
        return [json.loads(row) for row in text.splitlines() if row.strip()]
    top = json.loads(text)
    if not isinstance(top, list):
        raise ValueError("a .json data file must be a top-level array of records")
    return list(top)


def record_errors(records: list[object]) -> list[str]:
    errors: list[str] = []
    for index, record in enumerate(records, 1):
        if not isinstance(record, dict):
            errors.append(f"record {index} is not a JSON object")
        elif not record.get("post_url") or not record.get("snapshot_hash"):
            errors.append(f"record {index} lacks post_url and snapshot_hash")
    return errors


def fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def decoded(path: Path, text: str) -> str:
    """Text with JSON escapes (\\u00e9, \\u0040) decoded, so they cannot hide data."""
    try:
        if path.suffix == ".jsonl":
            rows = (json.loads(r) for r in text.splitlines() if r.strip())
            return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        if path.suffix == ".json":
            return json.dumps(json.loads(text), ensure_ascii=False)
    except ValueError:
        pass
    return text


def removed_names(text: str, removals: set[str]) -> list[str]:
    folded = fold(text)
    return [
        "holds a pseudonym listed in removals.txt: " + name
        for name in sorted(removals)
        if re.search(r"(?<!\w)" + re.escape(fold(name)) + r"(?!\w)", folded)
    ]


def check_file(path: Path, removals: set[str]) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    text = decoded(path, raw)
    errors: list[str] = []
    if EMAIL.search(text):
        errors.append("contains an e-mail address")
    if AVATAR.search(text) or GRAVATAR.search(text):
        errors.append("contains an avatar URL or key")
    errors.extend(removed_names(text, removals))
    if path.suffix not in {".json", ".jsonl"}:
        return [*errors, "is not a .json or .jsonl data file"]
    try:
        if path.name.endswith(DISTRIBUTIONS):
            return [*errors, *distribution_errors(raw)]
        if path.name == DRAFTS:
            return [*errors, *draft_errors(raw)]
        if path.name.endswith(PERSONAS):
            return [*errors, *persona_errors(raw)]
        errors.extend(record_errors(parse(path, raw)))
    except ValueError as exc:  # json.JSONDecodeError is a ValueError
        errors.append("is not valid record data: " + str(exc))
    return errors


def main(argv: list[str]) -> int:
    dataset = Path(argv[1]) if len(argv) > 1 else ROOT / "data/demo"
    removals_path = (
        Path(argv[2]) if len(argv) > 2 else ROOT / "backend/demo/removals.txt"
    )
    if not dataset.is_dir():
        print(f"demo dataset check: {dataset} not found, nothing to check")
        return 0
    removals = load_removals(removals_path)
    failed = 0
    for path in sorted(p for p in dataset.rglob("*") if p.is_file()):
        for error in dict.fromkeys(check_file(path, removals)):
            print(f"{path}: {error}")
            failed += 1
    print(f"demo dataset check: {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
