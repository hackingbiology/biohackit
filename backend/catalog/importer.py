# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Import the published files of Evipedia as one dated release (E01, design 3).

Everything is read and checked first, then written in one transaction. The same files
write nothing. No AI, no guess: a kind that data/kinds.json does not give is `unknown`.
"""

import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from django.db import transaction

from substances.models import normalise_name

from .linking import MarkerCounts, apply_marker_rule, apply_name_rule
from .models import (
    EVIPEDIA_KEY,
    CatalogSource,
    Category,
    Citation,
    Entry,
    EntryName,
    EntryState,
    EntryVersion,
    Finding,
    Kind,
    Level,
    MarkerRow,
    Release,
    Section,
    Side,
    Study,
)
from .parsing import ParsedReview, ParsedSection, ShapeError, parse_review

KINDS_FILE = Path(__file__).parent / "data" / "kinds.json"
# Above this share of missing entries a file is taken as broken, not as a withdrawal.
MAX_WITHDRAWN_SHARE = 0.05
BATCH = 500

EVIPEDIA = {
    "name": "Evipedia",
    "publisher": "Forever Healthy Foundation",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "home_url": "https://evipedia.ai/",
}


class ImportRefusedError(Exception):
    """The files are not usable; nothing was written."""


@dataclass(frozen=True)
class Review:
    slug: str
    name: str
    other_names: list[str]
    category: str
    title: str
    url: str
    doi: str
    published_on: date
    modified_on: date
    reviewed_on: date
    conclusion: str
    citations: list[tuple[str, str, str]]  # url, pmid, label
    markdown: str
    content_hash: str


@dataclass
class Files:
    reviews: list[Review]
    ambiguous: dict[str, set[str]]
    # fine category key -> (section key, section name, section sentence)
    categories: dict[str, tuple[str, str, str]]
    content_hash: str


@dataclass
class Report:
    release: Release | None
    counts: dict[str, int] = field(default_factory=dict)
    markers: MarkerCounts | None = None


def _text(row: dict[str, Any], key: str, limit: int | None = None) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} is missing")
    if limit is not None and len(value) > limit:
        raise ValueError(f"{key} is longer than {limit}")
    return value.strip()


def _https(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError(f"not an https address: {url[:80]!r}")
    return url


def _strings(value: Any, key: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{key} is not a list of texts")
    return [v.strip() for v in value if v.strip()]


def _review(row: Any) -> Review:
    if not isinstance(row, dict):
        raise ValueError("not an object")
    citations = []
    rows = row.get("citation")
    if not isinstance(rows, list):
        raise ValueError("citation is not a list")
    for item in rows:
        if not isinstance(item, dict):
            raise ValueError("a citation is not an object")
        pmid = item.get("pmid") or ""
        if pmid and not (isinstance(pmid, str) and pmid.isascii() and pmid.isdigit()):
            raise ValueError("a PubMed id is not a number")
        citations.append((_https(_text(item, "url", 1000)), pmid, _text(item, "name")))
    slug = _text(row, "slug", 100)
    if not all(c.isascii() and (c.isalnum() or c in "_-") for c in slug):
        raise ValueError(f"slug {slug!r} cannot be an address")
    canonical = json.dumps(row, sort_keys=True, ensure_ascii=False)
    doi = row.get("doi") or ""
    if not isinstance(doi, str) or len(doi) > 100:
        raise ValueError("doi is not a short text")
    return Review(
        slug=slug,
        name=_text(row, "canonical_name", 200),
        other_names=_strings(row.get("alternate_names"), "alternate_names"),
        category=_text(row, "category", 60),
        title=_text(row, "topic", 300),
        url=_https(_text(row, "url", 300)),
        doi=doi,
        published_on=date.fromisoformat(_text(row, "datePublished")),
        modified_on=date.fromisoformat(_text(row, "dateModified")),
        reviewed_on=date.fromisoformat(_text(row, "lastReviewed")),
        conclusion=_text(row, "conclusion"),
        citations=citations,
        markdown=_text(row, "markdown"),
        content_hash=hashlib.sha256(canonical.encode()).hexdigest(),
    )


def read_files(corpus: bytes, index: bytes, categories: bytes) -> Files:
    """Check every line before anything is written."""
    reviews: list[Review] = []
    seen: set[str] = set()
    for number, line in enumerate(corpus.split(b"\n"), 1):
        if not line.strip():
            continue
        try:
            review = _review(json.loads(line))
        except ValueError as exc:  # JSONDecodeError and UnicodeDecodeError included
            raise ImportRefusedError(f"corpus line {number}: {exc}") from exc
        if review.slug in seen:
            raise ImportRefusedError(
                f"corpus line {number}: {review.slug!r} is repeated"
            )
        seen.add(review.slug)
        reviews.append(review)
    if not reviews:
        raise ImportRefusedError("the corpus holds no review")
    try:
        ambiguous = {
            _text(row, "permalink").rsplit("/", 1)[-1]: {
                normalise_name(n)
                for n in _strings(row.get("ambiguous_names", []), "ambiguous_names")
            }
            for row in json.loads(index)
        }
        sections: dict[str, tuple[str, str, str]] = {}
        for row in json.loads(categories):
            section = (
                _text(row, "permalink").rsplit("/", 1)[-1],
                _text(row, "canonical_name", 200),
                _text(row, "description"),
            )
            for key in _strings(row.get("ep_categories"), "ep_categories"):
                sections[key] = section
    except (ValueError, TypeError, AttributeError) as exc:
        raise ImportRefusedError(f"index or categories: {exc}") from exc
    digests = b"".join(hashlib.sha256(f).digest() for f in (corpus, index, categories))
    return Files(reviews, ambiguous, sections, hashlib.sha256(digests).hexdigest())


def load_kinds(path: Path = KINDS_FILE) -> tuple[dict[str, str], dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    for table in (data["categories"], data["entries"]):
        for key, kind in table.items():
            if kind not in Kind.values:
                raise ValueError(f"{key}: {kind!r} is not a kind")
    return data["categories"], data["entries"]


def _categories(
    source: CatalogSource, files: Files, needed: Iterable[str]
) -> dict[str, Category]:
    found: dict[str, Category] = {}
    for key in sorted(set(needed)):
        parent = None
        if key in files.categories:
            section, name, sentence = files.categories[key]
            parent, _ = Category.objects.update_or_create(
                source=source,
                key=f"section:{section}",
                defaults={"name": name, "description": sentence},
            )
        found[key], _ = Category.objects.update_or_create(
            source=source, key=key, defaults={"name": key, "parent": parent}
        )
    return found


def _parsed(review: Review) -> tuple[ParsedReview, bool]:
    try:
        return parse_review(review.markdown), True
    except ShapeError:
        whole = ParsedSection("whole", review.title, review.markdown)
        return ParsedReview([whole], [], []), False


def _write_version(
    entry: Entry, review: Review, release: Release, number: int, studies: dict[str, int]
) -> EntryVersion:
    parsed, structure_ok = _parsed(review)
    tally = Counter((f.side, f.level) for f in parsed.findings)
    version = EntryVersion.objects.create(
        entry=entry,
        release=release,
        number=number,
        content_hash=review.content_hash,
        title=review.title,
        url=review.url,
        doi=review.doi,
        published_on=review.published_on,
        modified_on=review.modified_on,
        reviewed_on=review.reviewed_on,
        conclusion=review.conclusion,
        structure_ok=structure_ok,
        finding_counts={
            side: {level: tally[side, level] for level in Level.values}
            for side in Side.values
        },
    )
    Section.objects.bulk_create(
        Section(version=version, order=i, key=s.key, title=s.title, text=s.text)
        for i, s in enumerate(parsed.sections)
    )
    Finding.objects.bulk_create(
        Finding(
            version=version,
            side=f.side,
            level=f.level,
            order=i,
            title=f.title,
            normalised_title=normalise_name(f.title),
            text=f.text,
            conflicted=f.conflicted,
            not_central_to=f.not_central_to,
        )
        for i, f in enumerate(parsed.findings)
    )
    MarkerRow.objects.bulk_create(
        MarkerRow(
            version=version,
            order=i,
            marker=m.marker,
            normalised_marker=normalise_name(m.marker),
            range_text=m.range_text,
            why=m.why,
            notes=m.notes,
        )
        for i, m in enumerate(parsed.markers)
    )
    Citation.objects.bulk_create(
        Citation(version=version, study_id=studies[url], order=i, label=label)
        for i, (url, _, label) in enumerate(review.citations)
    )
    return version


def _studies(reviews: Iterable[Review]) -> dict[str, int]:
    wanted = {url: pmid for r in reviews for url, pmid, _ in r.citations}
    Study.objects.bulk_create(
        (Study(url=url, pmid=pmid) for url, pmid in wanted.items()),
        batch_size=BATCH,
        ignore_conflicts=True,
    )
    urls = list(wanted)
    ids: dict[str, int] = {}
    for start in range(0, len(urls), BATCH):
        ids.update(
            Study.objects.filter(url__in=urls[start : start + BATCH]).values_list(
                "url", "pk"
            )
        )
    return ids


def _write_names(entry: Entry, review: Review, ambiguous: set[str]) -> None:
    rows: dict[str, EntryName] = {}
    for position, name in enumerate([review.name, *review.other_names]):
        key = normalise_name(name)
        if key not in rows:
            rows[key] = EntryName(
                entry=entry,
                name=name,
                normalised_name=key,
                is_main=position == 0,
                ambiguous=key in ambiguous,
            )
    entry.names.all().delete()
    EntryName.objects.bulk_create(rows.values())


def import_release(
    files: Files, fetched_at: datetime, *, accept_withdrawals: bool = False
) -> Report:
    kind_of_category, kind_of_entry = load_kinds()
    with transaction.atomic():
        source, _ = CatalogSource.objects.update_or_create(
            key=EVIPEDIA_KEY, defaults=EVIPEDIA
        )
        last = source.releases.first()
        if last is not None and last.content_hash == files.content_hash:
            return Report(None)
        known = {
            e.slug: e for e in source.entries.select_related("current_version").all()
        }
        live = {s for s, e in known.items() if e.state == EntryState.LIVE}
        missing = live - {r.slug for r in files.reviews}
        if len(missing) > MAX_WITHDRAWN_SHARE * len(live) and not accept_withdrawals:
            raise ImportRefusedError(
                f"{len(missing)} of {len(live)} live entries are missing from the file"
            )
        release = Release.objects.create(
            source=source, fetched_at=fetched_at, content_hash=files.content_hash
        )
        categories = _categories(source, files, (r.category for r in files.reviews))
        changed = [
            r
            for r in files.reviews
            if r.slug not in known
            or (current := known[r.slug].current_version) is None
            or current.content_hash != r.content_hash
        ]
        changed_slugs = {r.slug for r in changed}
        studies = _studies(changed)
        counts: Counter[str] = Counter()
        for review in files.reviews:
            entry = known.get(review.slug)
            is_new = entry is None
            if entry is None:
                entry = Entry(source=source, slug=review.slug)
            elif entry.state == EntryState.WITHDRAWN:
                counts["returned"] += 1
            entry.name = review.name
            entry.category = categories[review.category]
            entry.kind = kind_of_entry.get(
                review.slug, kind_of_category.get(review.category, Kind.UNKNOWN)
            )
            if entry.kind != Kind.SUBSTANCE:
                entry.substance = None
            entry.state = EntryState.LIVE
            entry.save()
            if entry.kind == Kind.UNKNOWN:
                release.unknown_kind.append(review.slug)
            _write_names(entry, review, files.ambiguous.get(review.slug, set()))
            if review.slug in changed_slugs:
                # A text that came back is the old version again, not a new one.
                version = entry.versions.filter(
                    content_hash=review.content_hash
                ).first() or _write_version(
                    entry, review, release, entry.versions.count() + 1, studies
                )
                entry.current_version = version
                entry.save(update_fields=["current_version"])
            current = entry.current_version
            if current is not None and not current.structure_ok:
                release.unknown_shape.append(review.slug)
            state = (
                "new"
                if is_new
                else "changed"
                if review.slug in changed_slugs
                else "unchanged"
            )
            counts[state] += 1
        source.entries.filter(slug__in=missing).update(state=EntryState.WITHDRAWN)
        counts["withdrawn"] = len(missing)
        apply_name_rule()  # a name that is now shared or ambiguous stops resolving
        release.counts = dict(counts)
        release.save()
        return Report(release, dict(counts), apply_marker_rule())
