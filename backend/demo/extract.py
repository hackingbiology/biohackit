# SPDX-License-Identifier: AGPL-3.0-or-later
"""Demo lab records from crawl snapshots (x05 a3b). No AI, no network.

Reads the snapshots and ``index.jsonl`` manifests written by ``tools/crawl``,
runs the whole-line recognizer of ``demo.patterns`` on each public Discourse
post, and resolves analyte -> one LOINC code and unit -> UCUM through the
terminology tables. A name that maps to no code or to several is dropped with a
reason, never guessed. Pseudonym and post date come only from the stored post
JSON; the post URL and snapshot hash from the stored snapshot.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from demo.patterns import (
    REASON_AMBIGUOUS_ANALYTE,
    REASON_AMBIGUOUS_SUBSTANCE,
    Accepted,
    Recognizer,
    TherapyAccepted,
    TherapyRecognizer,
)
from substances.models import (
    Substance,
    SubstanceCode,
    SubstanceSynonym,
    normalise_name,
)
from substances.synonyms import REVIEWED
from terminology.models import (
    LoincConsumerName,
    LoincLinguisticVariant,
    LoincTerm,
    Unit,
)

REASON_REMOVED = "removed-pseudonym"
REASON_BAD_SNAPSHOT = "unreadable-snapshot"
REASON_HASH_MISMATCH = "snapshot-hash-mismatch"
REASON_NOT_A_POST_LIST = "not-a-topic"
REASON_BAD_POST = "unusable-post"
REASON_UNIT_PROPERTY = "unit-property-mismatch"

REMOVALS_FILE = Path(__file__).with_name("removals.txt")
_TOPIC_URL = re.compile(r"(?P<topic>https?://[^\s?#]+/t/\d+)\.json")
_TOPIC_PATH = re.compile(r"(?:/[^/?#]+)*/t/\d+\.json")
_BLOCK_TAGS = {
    "p", "br", "li", "ul", "ol", "div", "tr", "table", "pre",
    "h1", "h2", "h3", "h4", "h5", "h6",
}  # fmt: skip
_CELL_TAGS = {"td", "th"}
# Elements that carry meaning the text cannot (emoji, struck-out or raised
# text): they leave an unmatchable non-ASCII mark so the whole line is dropped.
_MARK_TAGS = {"img", "s", "del", "strike", "sup", "sub"}
UNMATCHABLE = "\ufffc"
ACTIVE = "ACTIVE"
# LOINC property -> (UCUM numerator base unit, UCUM denominator is a volume).
_PROPERTY_BASE = {"MCnc": "g", "SCnc": "mol"}
_UCUM_PER_VOLUME = re.compile(r"(?P<prefix>[kmunpf]?)(?P<base>g|mol)/(?:[dmu]?)L")
# Quoted text belongs to another poster: never read it as this post's.
_SKIPPED_TAGS = {"aside", "blockquote", "script", "style"}
_UCUM_MASS = re.compile(r"[kmunpf]?g")
# The only values written in code: a closed list of spoken frequencies and the
# FHIR Timing (frequency, period, periodUnit) each stands for; periodUnit is a
# UCUM time unit. Any other wording is not read.
FREQUENCIES: dict[str, tuple[int, int, str]] = {
    "daily": (1, 1, "d"),
    "weekly": (1, 1, "wk"),
    "twice daily": (2, 1, "d"),
    "every other day": (1, 2, "d"),
}


@dataclass(frozen=True)
class Terminology:
    """Analyte names (lowercase) -> LOINC codes, and the UCUM unit tokens."""

    codes_by_name: dict[str, frozenset[str]]
    units: frozenset[str]
    properties: dict[str, str] = field(default_factory=dict)  # loinc_num -> property
    # Substance names (normalised) -> substance ids, and the UCUM mass units (a3c1).
    substance_ids_by_name: dict[str, frozenset[int]] = field(default_factory=dict)
    mass_units: frozenset[str] = frozenset()
    # substance id -> portable identity: registry name and (system, code, source) rows.
    substance_identity: dict[int, dict[str, object]] = field(default_factory=dict)


def load_removals(path: Path | None = None) -> frozenset[str]:
    path = path or REMOVALS_FILE
    if not path.is_file():
        return frozenset()
    rows = (r.strip() for r in path.read_text(encoding="utf-8").splitlines())
    return frozenset(r.lower() for r in rows if r and not r.startswith("#"))


def _name_rows() -> Iterator[tuple[str, str]]:
    """(loinc_num, name) for LOINC names and consumer/English variant names."""
    for term in LoincTerm.objects.filter(status=ACTIVE):
        for name in (term.component, term.short_name, term.long_common_name):
            yield term.loinc_num, name
    for consumer in LoincConsumerName.objects.filter(
        term__status=ACTIVE
    ).select_related("term"):
        yield consumer.term.loinc_num, consumer.consumer_name
    english = LoincLinguisticVariant.objects.filter(
        language__istartswith="en", term__status=ACTIVE
    ).select_related("term")
    for variant in english:
        for name in (
            variant.component,
            variant.short_name,
            variant.long_common_name,
            variant.display_name,
        ):
            yield variant.term.loinc_num, name


def _substance_names() -> dict[str, set[int]]:
    """Substance names and reviewed synonyms, ASCII only, by normalised name."""
    names: dict[str, set[int]] = {}
    rows = list(Substance.objects.values_list("name", "id"))
    rows += SubstanceSynonym.objects.filter(**REVIEWED).values_list(
        "name", "substance_id"
    )
    for name, substance_id in rows:
        key = normalise_name(name)
        if key and key.isascii():
            names.setdefault(key, set()).add(substance_id)
    return names


def _substance_identity() -> dict[int, dict[str, object]]:
    codes: dict[int, list[dict[str, object]]] = {}
    rows = SubstanceCode.objects.values_list(
        "substance_id", "system", "code", "source", "fetched_on", "provisional"
    )
    for substance_id, system, code, source, fetched_on, provisional in sorted(rows):
        codes.setdefault(substance_id, []).append(
            {
                "system": system,
                "code": code,
                "source": source,
                "fetched_on": fetched_on.isoformat(),
                "provisional": provisional,
            }
        )
    return {
        sid: {"name": name, "codes": codes.get(sid, [])}
        for sid, name in Substance.objects.values_list("id", "name")
    }


def load_terminology() -> Terminology:
    names: dict[str, set[str]] = {}
    for code, name in _name_rows():
        key = name.strip().lower()
        if key and key.isascii():
            names.setdefault(key, set()).add(code)
    units = {u.ucum_code for u in Unit.objects.all() if u.ucum_code.isascii()}
    return Terminology(
        codes_by_name={k: frozenset(v) for k, v in names.items()},
        units=frozenset(units),
        properties=dict(
            LoincTerm.objects.filter(status=ACTIVE).values_list("loinc_num", "property")
        ),
        substance_ids_by_name={k: frozenset(v) for k, v in _substance_names().items()},
        mass_units=frozenset(u for u in units if _UCUM_MASS.fullmatch(u)),
        substance_identity=_substance_identity(),
    )


class _PostText(HTMLParser):
    """Post HTML -> text lines; table cells are joined with ``|``."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0
        self._table = 0

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag in _SKIPPED_TAGS:
            self._skip += 1
        elif not self._skip:
            self._separator(tag)
            self._table += tag == "table"

    def handle_startendtag(self, tag: str, attrs: object) -> None:
        if not self._skip:
            self._separator(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED_TAGS:
            self._skip = max(0, self._skip - 1)
        elif not self._skip:
            self._table -= tag == "table" and self._table > 0
            self._separator(tag, closing=True)

    def handle_data(self, data: str) -> None:
        if not self._skip:
            # Inside a table, source newlines (Discourse puts them between
            # tags) must not split a row and hide a neighbouring cell.
            self.parts.append(re.sub(r"[\r\n]+", " ", data) if self._table else data)

    def _separator(self, tag: str, closing: bool = False) -> None:
        if tag in _BLOCK_TAGS:
            # Only the end of a row or table breaks the line inside a table.
            row_end = closing and tag == "tr" and self._table == 1
            if not self._table or row_end:
                self.parts.append("\n")
            elif closing or tag not in {"tr", "table"}:
                self.parts.append(" ")
        elif tag in _CELL_TAGS:
            self.parts.append("|")
        elif tag in _MARK_TAGS:
            self.parts.append(UNMATCHABLE)


def post_text(html: str) -> str:
    parser = _PostText()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)


@dataclass(frozen=True)
class Snapshot:
    url: str
    fetched_at: str
    sha256: str
    body: bytes


def _body_bytes(record: dict[str, object]) -> bytes | None:
    body = record.get("body")
    if isinstance(body, str):
        return body.encode("utf-8")
    encoded = record.get("body_b64")
    if isinstance(encoded, str):
        try:
            return base64.b64decode(encoded, validate=True)
        except binascii.Error:
            return None
    return None


def _manifest(source_dir: Path) -> Iterator[dict[str, object]]:
    index = source_dir / "index.jsonl"
    if not index.is_file():
        return
    for row in index.read_text(encoding="utf-8").splitlines():
        if row.strip():
            entry = json.loads(row)
            if isinstance(entry, dict):
                yield entry


def read_snapshot(source_dir: Path, entry: dict[str, object]) -> Snapshot | str:
    """The verified snapshot of a manifest entry, or the reason it is skipped."""
    name = entry.get("file")
    if not isinstance(name, str) or Path(name).name != name:
        return REASON_BAD_SNAPSHOT
    try:
        record = json.loads((source_dir / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return REASON_BAD_SNAPSHOT
    body = _body_bytes(record) if isinstance(record, dict) else None
    url, fetched = entry.get("url"), entry.get("fetched_at")
    sha = entry.get("sha256")
    if body is None or not all(isinstance(v, str) for v in (url, fetched, sha)):
        return REASON_BAD_SNAPSHOT
    if hashlib.sha256(body).hexdigest() != sha or record.get("sha256") != sha:
        return REASON_HASH_MISMATCH
    return Snapshot(url=str(url), fetched_at=str(fetched), sha256=str(sha), body=body)


def latest_snapshots(source_dir: Path, skipped: Counter[str]) -> dict[str, Snapshot]:
    """One snapshot per URL: the most recently fetched (then highest hash)."""
    latest: dict[str, Snapshot] = {}
    for entry in _manifest(source_dir):
        snap = read_snapshot(source_dir, entry)
        if isinstance(snap, str):
            skipped[snap] += 1
            continue
        current = latest.get(snap.url)
        if current is None or (snap.fetched_at, snap.sha256) > (
            current.fetched_at,
            current.sha256,
        ):
            latest[snap.url] = snap
    return latest


@dataclass(frozen=True)
class Post:
    url: str
    pseudonym: str
    day: str
    html: str


def _posts(snap: Snapshot) -> Iterator[Post | None]:
    """Posts of a stored Discourse topic; None for each unusable post."""
    topic = _TOPIC_URL.fullmatch(snap.url)
    try:
        data = json.loads(snap.body)
        posts = data["post_stream"]["posts"]
    except (ValueError, KeyError, TypeError):
        return
    if topic is None or not isinstance(posts, list):
        return
    for post in posts:
        yield _post(topic["topic"], post)


def _post(topic_url: str, post: object) -> Post | None:
    if not isinstance(post, dict):
        return None
    number, user = post.get("post_number"), post.get("username")
    created, cooked = post.get("created_at"), post.get("cooked")
    if not (isinstance(number, int) and isinstance(user, str) and user.strip()):
        return None
    if not (isinstance(created, str) and isinstance(cooked, str)):
        return None
    try:
        day = date.fromisoformat(created[:10]).isoformat()
    except ValueError:
        return None
    return Post(f"{topic_url}/{number}", user.strip(), day, cooked)


def unit_fits_property(unit: str, loinc_property: str) -> bool:
    """True only when the UCUM unit is the per-volume kind the property names.

    MCnc (mass concentration) takes g/L-like units, SCnc (substance
    concentration) mol/L-like units; any other property, or a unit this cannot
    classify, is "cannot be checked" and fails.
    """
    base = _PROPERTY_BASE.get(loinc_property)
    found = _UCUM_PER_VOLUME.fullmatch(unit)
    return base is not None and found is not None and found["base"] == base


def _record(
    accepted: Accepted, post: Post, snap: Snapshot, source: str, tm: Terminology
) -> dict[str, str] | str:
    codes = tm.codes_by_name[accepted.analyte.lower()]
    if len(codes) != 1:
        return REASON_AMBIGUOUS_ANALYTE
    code = next(iter(codes))
    if not unit_fits_property(accepted.unit, tm.properties.get(code, "")):
        return REASON_UNIT_PROPERTY
    return {
        "loinc_code": code,
        "value": str(accepted.value),
        "ucum": accepted.unit,
        "pseudonym": post.pseudonym,
        "site": source,
        "post_url": post.url,
        "post_date": post.day,
        # b2 dataset check reads snapshot_hash; the roadmap names snapshot_sha256.
        "snapshot_hash": snap.sha256,
        "snapshot_sha256": snap.sha256,
    }


def _therapy_record(
    accepted: TherapyAccepted, post: Post, snap: Snapshot, source: str, tm: Terminology
) -> dict[str, object] | str:
    ids = tm.substance_ids_by_name[normalise_name(accepted.substance)]
    if len(ids) != 1:
        return REASON_AMBIGUOUS_SUBSTANCE
    frequency, period, period_unit = FREQUENCIES[accepted.frequency]
    substance_id = next(iter(ids))
    identity = tm.substance_identity[substance_id]
    return {
        "substance_id": substance_id,  # local hint only; not portable
        "substance_name": identity["name"],
        "substance_codes": identity["codes"],
        "dose": str(accepted.dose),
        "ucum": accepted.unit,
        "timing": {
            "frequency": frequency,
            "period": period,
            "periodUnit": period_unit,
        },
        "pseudonym": post.pseudonym,
        "site": source,
        "post_url": post.url,
        "post_date": post.day,
        # Same two hash names as the lab records (Q1246).
        "snapshot_hash": snap.sha256,
        "snapshot_sha256": snap.sha256,
    }


def _extract_therapies(
    post: Post,
    snap: Snapshot,
    source: str,
    tm: Terminology,
    recognizer: TherapyRecognizer,
    removals: frozenset[str],
    skipped: Counter[str],
) -> Iterator[dict[str, object]]:
    if post.pseudonym.lower() in removals:
        skipped[REASON_REMOVED] += 1
        return
    result = recognizer.text(post_text(post.html))
    skipped.update(result.dropped)
    for accepted in result.accepted:
        record = _therapy_record(accepted, post, snap, source, tm)
        if isinstance(record, str):
            skipped[record] += 1
        else:
            yield record


def _extract_post(
    post: Post,
    snap: Snapshot,
    source: str,
    tm: Terminology,
    recognizer: Recognizer,
    removals: frozenset[str],
    skipped: Counter[str],
) -> Iterator[dict[str, str]]:
    if post.pseudonym.lower() in removals:
        skipped[REASON_REMOVED] += 1
        return
    result = recognizer.text(post_text(post.html))
    skipped.update(result.dropped)
    for accepted in result.accepted:
        record = _record(accepted, post, snap, source, tm)
        if isinstance(record, str):
            skipped[record] += 1
        else:
            yield record


def listing_queries(snapshots: Path) -> list[str]:
    """Sorted listing paths (tag, category, search) of verified snapshots.

    An entry whose file is missing or fails its hash check is not listed.
    Topic fetches (``/t/<id>.json``) are not queries; ``page`` and
    ``per_page`` are dropped so each listing counts once.
    """
    found: set[str] = set()
    for source_dir in _source_dirs(snapshots):
        for entry in _manifest(source_dir):
            snap = read_snapshot(source_dir, entry)
            if isinstance(snap, str):
                continue
            parts = urlsplit(snap.url)
            if _TOPIC_PATH.fullmatch(parts.path):
                continue
            kept = [
                (k, v)
                for k, v in parse_qsl(parts.query)
                if k not in {"page", "per_page"}
            ]
            found.add(parts.path + ("?" + urlencode(kept) if kept else ""))
    return sorted(found)


def _source_dirs(snapshots: Path) -> list[Path]:
    return sorted(p for p in snapshots.iterdir() if p.is_dir())


def extract(
    snapshots: Path, tm: Terminology, removals: frozenset[str]
) -> tuple[list[dict[str, str]], list[dict[str, object]], dict[str, object]]:
    """Sorted lab records, sorted therapy records, and a summary.

    The summary holds skipped counts by reason (lab and therapy lines are read
    by separate recognizers, so they are counted separately) and the corpus.
    """
    recognizer = Recognizer(tm.codes_by_name.keys(), tm.units)
    therapy_recognizer = TherapyRecognizer(
        tm.substance_ids_by_name.keys(), tm.mass_units, FREQUENCIES.keys()
    )
    records: list[dict[str, str]] = []
    therapies: list[dict[str, object]] = []
    skipped: Counter[str] = Counter()
    therapy_skipped: Counter[str] = Counter()
    sources: list[str] = []
    days: list[str] = []
    snapshot_count = post_count = 0
    for source_dir in _source_dirs(snapshots):
        source = source_dir.name
        sources.append(source)
        for snap in latest_snapshots(source_dir, skipped).values():
            snapshot_count += 1
            posts = list(_posts(snap))
            if not posts:
                skipped[REASON_NOT_A_POST_LIST] += 1
            for post in posts:
                if post is None:
                    skipped[REASON_BAD_POST] += 1
                    continue
                post_count += 1
                days.append(post.day)
                records.extend(
                    _extract_post(post, snap, source, tm, recognizer, removals, skipped)
                )
                therapies.extend(
                    _extract_therapies(
                        post, snap, source, tm, therapy_recognizer, removals,
                        therapy_skipped,
                    )
                )  # fmt: skip
    records.sort(key=lambda r: tuple(sorted(r.items())))
    therapies.sort(key=lambda r: json.dumps(r, sort_keys=True))
    summary: dict[str, object] = {
        "skipped": dict(sorted(skipped.items())),
        "therapy_skipped": dict(sorted(therapy_skipped.items())),
        "corpus": {
            "sources": sources,
            "queries": listing_queries(snapshots),
            "snapshots": snapshot_count,
            "posts": post_count,
            "first_post_date": min(days, default=None),
            "last_post_date": max(days, default=None),
        },
    }
    return records, therapies, summary


def dumps(data: object) -> str:
    """Byte-reproducible JSON text."""
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def write_records(records: Sequence[Mapping[str, object]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dumps(records), encoding="utf-8")
