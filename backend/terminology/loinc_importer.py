# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Import of the LOINC core table (Loinc.csv) and the optional ConsumerName, LinguisticVariants,
Part, LoincPartLink_Primary, AnswerList and LoincAnswerListLink accessory
files from user-supplied files (M01 TG-LOINC A, C1, D1, D2).

Column names and file paths were verified from fetched sources, see
docs/ecosystem/m01-terminology.md. Nothing from LOINC is stored in the repository.
"""

import csv
import re
import stat
import tempfile
import zipfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any

from django.conf import settings
from django.core.exceptions import FieldDoesNotExist
from django.db import transaction
from django.db.models import CharField, Model

from terminology.models import (
    LoincAnswer,
    LoincAnswerList,
    LoincAnswerListLink,
    LoincConsumerName,
    LoincLinguisticVariant,
    LoincPart,
    LoincPartLink,
    LoincTerm,
    Source,
    SourcedModel,
)

BATCH_SIZE = 500  # rows per INSERT/UPDATE statement, below SQLite's variable limit
DEFAULT_DIR = Path(settings.BASE_DIR).parent / "data" / "vendor" / "loinc"
FILENAME = "Loinc.csv"
SOURCE_URL = "https://loinc.org/license/"
SOURCE_LICENCE = (
    "LOINC licence 5.8 (verified, Q10): free use and distribution with the notice (s9, s10); "
    "Group 1 fields unchanged (s2); no competing standard (s1)"
)

# CSV column -> LoincTerm field
COLUMNS = {
    "COMPONENT": "component",
    "PROPERTY": "property",
    "TIME_ASPCT": "time_aspect",
    "SYSTEM": "system",
    "SCALE_TYP": "scale_type",
    "METHOD_TYP": "method_type",
    "CLASS": "loinc_class",
    "LONG_COMMON_NAME": "long_common_name",
    "SHORTNAME": "short_name",
    "STATUS": "status",
}
KEY = "LOINC_NUM"

CONSUMER_FILE = Path("AccessoryFiles/ConsumerName/ConsumerName.csv")
CONSUMER_KEY = "LoincNumber"
CONSUMER_COLUMNS = {"ConsumerName": "consumer_name"}

VARIANT_DIR = Path("AccessoryFiles/LinguisticVariants")
VARIANT_FILE_PATTERN = re.compile(r"([a-z]{2})([A-Z]{2})[0-9]+LinguisticVariant\.csv")
VARIANT_LANGUAGES = frozenset({"it-IT", "zh-CN"})
VARIANT_COLUMNS = {
    "COMPONENT": "component",
    "SYSTEM": "system",
    "SHORTNAME": "short_name",
    "LONG_COMMON_NAME": "long_common_name",
    "RELATEDNAMES2": "related_names",
    "LinguisticVariantDisplayName": "display_name",
}

PART_FILE = Path("AccessoryFiles/PartFile/Part.csv")
PART_KEY = "PartNumber"
PART_COLUMNS = {
    "PartTypeName": "part_type_name",
    "PartName": "part_name",
    "PartDisplayName": "part_display_name",
    "Status": "status",
}

PART_LINK_FILE = Path("AccessoryFiles/PartFile/LoincPartLink_Primary.csv")
PART_LINK_KEY = "LoincNumber"
PART_LINK_COLUMNS = {
    "PartNumber": "part",
    "LinkTypeName": "link_type_name",
    "Property": "property",
}

ANSWER_LIST_FILE = Path("AccessoryFiles/AnswerFile/AnswerList.csv")
ANSWER_LIST_KEY = "AnswerListId"
ANSWER_LIST_COLUMNS = {
    "AnswerListName": "name",
    "AnswerListOID": "oid",
    "AnswerStringId": "answer_code",
    "LocalAnswerCode": "local_answer_code",
    "SequenceNumber": "sequence",
    "DisplayText": "display_text",
}
ANSWER_LIST_FIELDS = ("name", "oid")

ANSWER_LINK_FILE = Path("AccessoryFiles/AnswerFile/LoincAnswerListLink.csv")
ANSWER_LINK_KEY = "LoincNumber"
ANSWER_LINK_COLUMNS = {
    "AnswerListId": "answer_list",
    "AnswerListLinkType": "link_type",
}

ABSENT_HELP = (
    "LOINC release not found in {directory}. Obtain the LOINC release yourself "
    "(licence: https://loinc.org/license/) and place it, unpacked "
    "(LoincTable/Loinc.csv, AccessoryFiles/...) or as the Loinc_<version>.zip, in "
    "data/vendor/loinc/ (git-ignored), or pass the folder or the zip: "
    "manage.py import_loinc <dir-or-zip> --release-version <version>."
)


class LoincImportError(Exception):
    """The release is absent or malformed; nothing was written."""


@dataclass(frozen=True)
class Counts:
    created: int = 0
    updated: int = 0


@dataclass(frozen=True)
class ImportSummary:
    created: int
    updated: int
    consumer_names: Counts = Counts()
    linguistic_variants: Counts = Counts()
    parts: Counts = Counts()
    part_links: Counts = Counts()
    answer_lists: Counts = Counts()
    answers: Counts = Counts()
    answer_list_links: Counts = Counts()
    missing_optional: tuple[str, ...] = ()
    skipped_languages: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Row:
    line: str
    key: str
    values: dict[str, str]


def check_zip_members(archive: zipfile.ZipFile, name: str) -> None:
    """Refuse absolute, '..', backslash/drive and symlink members before extracting."""
    for info in archive.infolist():
        member = info.filename
        pure = PurePosixPath(member)
        unsafe = (
            pure.is_absolute()
            or ".." in pure.parts
            or "\\" in member
            or stat.S_ISLNK(info.external_attr >> 16)
        )
        if unsafe:
            raise LoincImportError(f"{name}: unsafe member {member!r}, import aborted")


def release_root(directory: Path) -> Path:
    """The folder holding the release: itself, or its single top-level folder
    (a zip may wrap everything in one)."""
    if (directory / "LoincTable" / FILENAME).is_file() or (
        directory / FILENAME
    ).is_file():
        return directory
    folders = [p for p in directory.iterdir() if p.is_dir()]
    if len(folders) == 1:
        return folders[0]
    return directory


def import_path(path: Path, release_version: str) -> ImportSummary:
    """Import a release given as a folder (official layout) or as the release .zip."""
    if path.suffix.lower() != ".zip":
        return import_release(path, release_version)
    if not path.is_file():
        raise LoincImportError(ABSENT_HELP.format(directory=path))
    try:
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory() as tmp:
            check_zip_members(archive, path.name)
            archive.extractall(tmp)
            return import_release(release_root(Path(tmp)), release_version)
    except zipfile.BadZipFile as exc:
        raise LoincImportError(f"{path.name}: not a readable zip file") from exc


def find_table(directory: Path) -> Path:
    for candidate in (directory / FILENAME, directory / "LoincTable" / FILENAME):
        if candidate.is_file():
            return candidate
    raise LoincImportError(ABSENT_HELP.format(directory=directory))


def parse_csv(
    path: Path,
    key_column: str,
    columns: dict[str, str],
    model: type[Model],
    key_field: str | None = None,
) -> list[Row]:
    """Return validated rows; raise LoincImportError naming file and line.
    key_field names the model field that stores the key (length-checked); leave it
    None for a lookup-only key, where an unknown key already aborts the import."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        by_lower = {h.lower(): h for h in header}
        missing = [c for c in (key_column, *columns) if c.lower() not in by_lower]
        if missing:
            raise LoincImportError(f"{path.name} line 1: missing column(s) {missing}")
        actual = {c: by_lower[c.lower()] for c in (key_column, *columns)}
        rows: list[Row] = []
        for record in reader:
            where = f"{path.name} line {reader.line_num}"
            if None in record or any(v is None for v in record.values()):
                raise LoincImportError(f"{where}: expected {len(header)} fields")
            key = record[actual[key_column]].strip()
            if not key:
                raise LoincImportError(f"{where}: empty {key_column}")
            values = {
                name: record[actual[col]].strip() for col, name in columns.items()
            }
            if key_field is not None:
                check_lengths(model, {key_field: key}, where)
            check_lengths(model, values, where)
            rows.append(Row(where, key, values))
    return rows


def char_limit(model: type[Model], field: str) -> int | None:
    try:
        column = model._meta.get_field(field)
    except FieldDoesNotExist:
        return None
    return column.max_length if isinstance(column, CharField) else None


def check_lengths(model: type[Model], values: dict[str, str], where: str) -> None:
    for name, value in values.items():
        limit = char_limit(model, name)
        if limit is not None and len(value) > limit:
            raise LoincImportError(
                f"{where}: {name} is {len(value)} characters, maximum {limit}"
            )


def parse_term_rows(path: Path) -> list[Row]:
    return parse_csv(path, KEY, COLUMNS, LoincTerm, key_field="loinc_num")


def variant_files(directory: Path) -> tuple[dict[str, Path], dict[str, int]]:
    """Per-language files to import (by language tag) and counts of skipped languages."""
    wanted: dict[str, Path] = {}
    skipped: dict[str, int] = {}
    for path in sorted((directory / VARIANT_DIR).glob("*LinguisticVariant.csv")):
        match = VARIANT_FILE_PATTERN.fullmatch(path.name)
        if match is None:
            continue
        tag = f"{match.group(1)}-{match.group(2)}"
        if tag in VARIANT_LANGUAGES:
            wanted[tag] = path
        else:
            skipped[tag] = skipped.get(tag, 0) + 1
    return wanted, skipped


def resolve_term(row: Row, terms: dict[str, LoincTerm]) -> LoincTerm:
    term = terms.get(row.key)
    if term is None:
        raise LoincImportError(f"{row.line}: unknown LOINC code {row.key!r}")
    return term


Key = tuple[object, ...]


def load_existing(
    model: type[SourcedModel], key_fields: tuple[str, ...]
) -> dict[Key, Any]:
    """One query: every stored row of the table, by its natural key."""
    return {
        tuple(getattr(o, f) for f in key_fields): o
        for o in model._default_manager.all()
    }


def key_of(values: dict[str, Any], key_fields: tuple[str, ...]) -> Key:
    """The natural key of a row given as model kwargs ('term_id' read from 'term')."""
    return tuple(
        values[f] if f in values else values[f.removesuffix("_id")].pk
        for f in key_fields
    )


def differs(obj: Any, field: str, value: Any) -> bool:
    """Whether the stored field differs; a related object is compared by its id, so
    no lazy query runs per stored row."""
    if isinstance(value, Model):
        return bool(getattr(obj, f"{field}_id") != value.pk)
    return bool(getattr(obj, field) != value)


def upsert(
    model: type[SourcedModel],
    key_fields: tuple[str, ...],
    update_fields: tuple[str, ...],
    entries: Iterable[dict[str, Any]],
    existing: dict[Key, Any],
) -> tuple[Counts, set[Key]]:
    """Insert new rows and update changed ones in BATCH_SIZE batches (the caller's
    transaction). Counts follow row order: the first sight of a new key is created,
    any later sight of a stored or repeated key is an update. Returns the counts and
    the keys the file holds."""
    to_create: list[Any] = []
    to_update: dict[Key, Any] = {}
    seen: dict[Key, Any] = {}
    created = updated = 0
    for values in entries:
        key = key_of(values, key_fields)
        obj = seen.get(key) or existing.get(key)
        if obj is None:
            obj = model(**values)
            to_create.append(obj)
            created += 1
        else:
            updated += 1
            if any(differs(obj, f, values[f]) for f in update_fields):
                for f in update_fields:
                    setattr(obj, f, values[f])
                if obj.pk is not None:
                    to_update[key] = obj
        seen[key] = obj
    model._default_manager.bulk_create(to_create, batch_size=BATCH_SIZE)
    if to_update:
        model._default_manager.bulk_update(
            list(to_update.values()), list(update_fields), batch_size=BATCH_SIZE
        )
    return Counts(created, updated), set(seen)


def delete_stale(stale: list[Any], model: type[Model]) -> None:
    """Delete the given stored rows, BATCH_SIZE primary keys per query."""
    ids = [o.pk for o in stale]
    for start in range(0, len(ids), BATCH_SIZE):
        model._default_manager.filter(pk__in=ids[start : start + BATCH_SIZE]).delete()


def import_consumer_names(
    rows: list[Row], terms: dict[str, LoincTerm], source: Source, replace: bool
) -> Counts:
    """Upsert consumer names. With replace (the file is present), names of the
    release's terms that are not in the file any more are deleted, so a renamed
    consumer name does not leave the old one behind."""
    keys = ("term_id", "consumer_name")
    term_ids = {t.pk for t in terms.values()}
    existing = load_existing(LoincConsumerName, keys)
    counts, kept = upsert(
        LoincConsumerName,
        keys,
        ("source",),
        (
            {
                "term": resolve_term(row, terms),
                "consumer_name": row.values["consumer_name"],
                "source": source,
            }
            for row in rows
        ),
        existing,
    )
    if replace:
        delete_stale(
            [o for k, o in existing.items() if k not in kept and k[0] in term_ids],
            LoincConsumerName,
        )
    return counts


def import_variants(
    by_language: dict[str, list[Row]], terms: dict[str, LoincTerm], source: Source
) -> Counts:
    """Upsert variants. For each language file present, variants of the release's
    terms that the file no longer has are deleted (withdrawn labels do not linger)."""
    keys = ("term_id", "language")
    term_ids = {t.pk for t in terms.values()}
    existing = load_existing(LoincLinguisticVariant, keys)
    created = updated = 0
    for language, rows in by_language.items():
        counts, kept = upsert(
            LoincLinguisticVariant,
            keys,
            (*VARIANT_COLUMNS.values(), "source"),
            (
                {
                    "term": resolve_term(row, terms),
                    "language": language,
                    **row.values,
                    "source": source,
                }
                for row in rows
            ),
            existing,
        )
        created += counts.created
        updated += counts.updated
        delete_stale(
            [
                o
                for k, o in existing.items()
                if k[1] == language and k not in kept and k[0] in term_ids
            ],
            LoincLinguisticVariant,
        )
    return Counts(created, updated)


def import_parts(rows: list[Row], source: Source) -> Counts:
    """Upsert parts by part_number. Parts are never deleted: they are shared
    vocabulary, not owned by one release's terms."""
    counts, _ = upsert(
        LoincPart,
        ("part_number",),
        (*PART_COLUMNS.values(), "source"),
        ({"part_number": row.key, **row.values, "source": source} for row in rows),
        load_existing(LoincPart, ("part_number",)),
    )
    return counts


def import_part_links(
    rows: list[Row], terms: dict[str, LoincTerm], source: Source, replace: bool
) -> Counts:
    """Upsert primary part links. With replace (the file is present), links of the
    release's terms that the file no longer has are deleted."""
    parts = {p.part_number: p for p in LoincPart.objects.all()}

    def entries() -> Iterator[dict[str, Any]]:
        for row in rows:
            number = row.values["part"]
            part = parts.get(number)
            if part is None:
                raise LoincImportError(f"{row.line}: unknown part number {number!r}")
            yield {
                "term": resolve_term(row, terms),
                "part": part,
                "link_type_name": row.values["link_type_name"],
                "property": row.values["property"],
                "source": source,
            }

    keys = ("term_id", "part_id", "link_type_name", "property")
    term_ids = {t.pk for t in terms.values()}
    existing = load_existing(LoincPartLink, keys)
    counts, kept = upsert(LoincPartLink, keys, ("source",), entries(), existing)
    if replace:
        delete_stale(
            [o for k, o in existing.items() if k not in kept and k[0] in term_ids],
            LoincPartLink,
        )
    return counts


def parse_sequence(row: Row) -> int:
    text = row.values["sequence"]
    if not text.isascii() or not text.isdigit():
        raise LoincImportError(f"{row.line}: sequence {text!r} is not a whole number")
    return int(text)


def parse_optional_sequence(row: Row) -> int | None:
    return parse_sequence(row) if row.values["sequence"] else None


def check_answer_rows(rows: list[Row]) -> None:
    """Validate what parse_csv cannot: answer-list field lengths and the sequence."""
    list_fields: dict[str, tuple[str, ...]] = {}
    pairs: set[tuple[str, str]] = set()
    for row in rows:
        own = {k: row.values[k] for k in ANSWER_LIST_FIELDS}
        check_lengths(LoincAnswerList, own, row.line)
        fields = tuple(own.values())
        if list_fields.setdefault(row.key, fields) != fields:
            raise LoincImportError(
                f"{row.line}: answer list {row.key!r} has a name/oid that differs "
                "from an earlier row of the same list"
            )
        code = row.values["answer_code"]
        if code:
            if (row.key, code) in pairs:
                raise LoincImportError(
                    f"{row.line}: answer {code!r} repeated in answer list {row.key!r}"
                )
            pairs.add((row.key, code))
        check_lengths(
            LoincAnswer,
            {k: v for k, v in row.values.items() if k not in ANSWER_LIST_FIELDS},
            row.line,
        )
        parse_optional_sequence(row)


def first_row_per_list(rows: list[Row]) -> list[Row]:
    """One row per answer list: later rows only add answers to it."""
    first: dict[str, Row] = {}
    for row in rows:
        first.setdefault(row.key, row)
    return list(first.values())


def import_answer_lists(rows: list[Row], source: Source) -> tuple[Counts, Counts]:
    """Upsert answer lists by id and their answers by (list, answer code); rows
    without an AnswerStringId only define the list. Answers of a listed answer list
    that the file no longer has are deleted; lists themselves are never deleted."""
    list_key = ("answer_list_id",)
    list_counts, _ = upsert(
        LoincAnswerList,
        list_key,
        (*ANSWER_LIST_FIELDS, "source"),
        (
            {
                "answer_list_id": row.key,
                **{k: row.values[k] for k in ANSWER_LIST_FIELDS},
                "source": source,
            }
            for row in first_row_per_list(rows)
        ),
        load_existing(LoincAnswerList, list_key),
    )
    lists = {a.answer_list_id: a for a in LoincAnswerList.objects.all()}
    keys = ("answer_list_id", "answer_code")
    existing = load_existing(LoincAnswer, keys)
    answer_counts, kept = upsert(
        LoincAnswer,
        keys,
        ("local_answer_code", "sequence", "display_text", "source"),
        (
            {
                "answer_list": lists[row.key],
                "answer_code": row.values["answer_code"],
                "local_answer_code": row.values["local_answer_code"],
                "sequence": parse_optional_sequence(row),
                "display_text": row.values["display_text"],
                "source": source,
            }
            for row in rows
            if row.values["answer_code"]
        ),
        existing,
    )
    listed = {lists[row.key].pk for row in rows}
    delete_stale(
        [o for k, o in existing.items() if k not in kept and k[0] in listed],
        LoincAnswer,
    )
    return list_counts, answer_counts


def import_answer_list_links(
    rows: list[Row], terms: dict[str, LoincTerm], source: Source, replace: bool
) -> Counts:
    """Upsert term -> answer list links; list ids must exist (imported now or earlier).
    With replace (the file is present), links of the release's terms that the file no
    longer has are deleted."""
    lists = {a.answer_list_id: a for a in LoincAnswerList.objects.all()}

    def entries() -> Iterator[dict[str, Any]]:
        for row in rows:
            list_id = row.values["answer_list"]
            answer_list = lists.get(list_id)
            if answer_list is None:
                raise LoincImportError(f"{row.line}: unknown answer list {list_id!r}")
            yield {
                "term": resolve_term(row, terms),
                "answer_list": answer_list,
                "link_type": row.values["link_type"],
                "source": source,
            }

    keys = ("term_id", "answer_list_id", "link_type")
    term_ids = {t.pk for t in terms.values()}
    existing = load_existing(LoincAnswerListLink, keys)
    counts, kept = upsert(LoincAnswerListLink, keys, ("source",), entries(), existing)
    if replace:
        delete_stale(
            [o for k, o in existing.items() if k not in kept and k[0] in term_ids],
            LoincAnswerListLink,
        )
    return counts


def read_optional(
    directory: Path,
    relative: Path,
    key: str,
    columns: dict[str, str],
    model: type[Model],
    missing: list[str],
    key_field: str | None = None,
) -> tuple[list[Row], bool]:
    """Rows of an optional file and whether it was present; absent is recorded."""
    path = directory / relative
    if not path.is_file():
        missing.append(str(relative))
        return [], False
    return parse_csv(path, key, columns, model, key_field), True


def import_release(directory: Path, release_version: str) -> ImportSummary:
    """Upsert Loinc.csv rows by loinc_num, then the optional accessory files, in one
    transaction. Absent accessory files are reported, not an error."""
    table = find_table(directory)
    if not release_version.strip():
        raise LoincImportError(
            "--release-version is required (e.g. the LOINC release number)"
        )
    version_limit = char_limit(Source, "version")
    if version_limit is not None and len(release_version) > version_limit:
        raise LoincImportError(f"--release-version is longer than {version_limit}")
    rows = parse_term_rows(table)
    missing: list[str] = []
    consumer_rows: list[Row] = []
    consumer_present = (directory / CONSUMER_FILE).is_file()
    if consumer_present:
        consumer_rows = parse_csv(
            directory / CONSUMER_FILE, CONSUMER_KEY, CONSUMER_COLUMNS, LoincConsumerName
        )
    else:
        missing.append(str(CONSUMER_FILE))
    files, skipped = variant_files(directory)
    variant_rows = {
        tag: parse_csv(path, KEY, VARIANT_COLUMNS, LoincLinguisticVariant)
        for tag, path in files.items()
    }
    missing.extend(
        f"{VARIANT_DIR}/{tag} LinguisticVariant file"
        for tag in sorted(VARIANT_LANGUAGES - files.keys())
    )
    part_rows, _ = read_optional(
        directory, PART_FILE, PART_KEY, PART_COLUMNS, LoincPart, missing, "part_number"
    )
    link_rows, links_present = read_optional(
        directory,
        PART_LINK_FILE,
        PART_LINK_KEY,
        PART_LINK_COLUMNS,
        LoincPartLink,
        missing,
    )
    answer_rows, _ = read_optional(
        directory,
        ANSWER_LIST_FILE,
        ANSWER_LIST_KEY,
        ANSWER_LIST_COLUMNS,
        LoincAnswerList,
        missing,
        "answer_list_id",
    )
    check_answer_rows(answer_rows)
    answer_link_rows, answer_links_present = read_optional(
        directory,
        ANSWER_LINK_FILE,
        ANSWER_LINK_KEY,
        ANSWER_LINK_COLUMNS,
        LoincAnswerListLink,
        missing,
    )
    with transaction.atomic():
        source, source_created = Source.objects.get_or_create(
            name="LOINC",
            version=release_version,
            defaults={
                "licence": SOURCE_LICENCE,
                "url": SOURCE_URL,
                "retrieved_at": date.today(),
            },
        )
        if not source_created and source.licence != SOURCE_LICENCE:
            source.licence = SOURCE_LICENCE
            source.save(update_fields=["licence"])
        term_counts, _ = upsert(
            LoincTerm,
            ("loinc_num",),
            (*COLUMNS.values(), "source"),
            ({"loinc_num": row.key, **row.values, "source": source} for row in rows),
            load_existing(LoincTerm, ("loinc_num",)),
        )
        codes = {row.key for row in rows}
        terms = {
            t.loinc_num: t for t in LoincTerm.objects.all() if t.loinc_num in codes
        }
        consumer = import_consumer_names(
            consumer_rows, terms, source, replace=consumer_present
        )
        variants = import_variants(variant_rows, terms, source)
        parts = import_parts(part_rows, source)
        links = import_part_links(link_rows, terms, source, replace=links_present)
        answer_lists, answers = import_answer_lists(answer_rows, source)
        answer_links = import_answer_list_links(
            answer_link_rows, terms, source, replace=answer_links_present
        )
    return ImportSummary(
        term_counts.created,
        term_counts.updated,
        consumer,
        variants,
        parts,
        links,
        answer_lists,
        answers,
        answer_links,
        tuple(missing),
        skipped,
    )
