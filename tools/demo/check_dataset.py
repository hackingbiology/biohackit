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
A record is defined by position:
each element of a top-level .json array and each .jsonl line. Standard library
only.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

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


def _one_persona_errors(persona: object) -> list[str]:
    if not isinstance(persona, dict):
        return ["a persona is not an object"]
    errors = _unknown(persona, PERSONA_KEYS, "a persona")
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
    """A personas file (x05 a4a, b3c): strict shape, provenance on every value."""
    top = json.loads(text)
    if not isinstance(top, dict) or not isinstance(top.get("personas"), list):
        return ["a personas file must be an object with a personas list"]
    if not top["personas"]:
        return ["a personas file holds no value with provenance"]
    errors = [e for p in top["personas"] for e in _one_persona_errors(p)]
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
