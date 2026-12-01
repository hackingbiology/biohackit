# SPDX-License-Identifier: AGPL-3.0-or-later
"""LOINC search on SQLite with FTS5.

Each searched table has two external-content FTS5 tables kept in sync by triggers: a
`unicode61` one for whole words and a `trigram` one for partial names and typos.

Typo tolerance mirrors pg_trgm: the query is split into words, each word into trigrams;
a name matches when the share of query trigrams found in it reaches the same 0.5 cut-off
(biohackit/dboptions.py), and that share is its relevance. Whole-word matches score a
bm25-derived value in (0, 1). Relevance is the best of both over core names, consumer
names and it-IT/zh-CN variant names. Variant names also match by substring (CJK text
has no word breaks). Scoring lower-cases with SQLite `lower()`, which folds ASCII only.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from django.db import DEFAULT_DB_ALIAS
from django.db.backends.base.base import BaseDatabaseWrapper
from django.db.models import BooleanField, Case, FloatField, Q, QuerySet, Value, When
from django.db.models.expressions import RawSQL

from terminology.models import LoincConsumerName, LoincLinguisticVariant, LoincTerm

SIMILARITY_CUTOFF = 0.5  # same value as pg_trgm.word_similarity_threshold


@dataclass(frozen=True)
class _Indexed:
    """A table whose text columns are indexed, and the names of its FTS5 objects."""

    table: str
    columns: tuple[str, ...]
    key: str  # column holding the LoincTerm id
    prefix: str

    @property
    def words(self) -> str:
        return f"{self.prefix}_fts"

    @property
    def grams(self) -> str:
        return f"{self.prefix}_tri"

    def fts_tables(self) -> list[tuple[str, str]]:
        return [(self.words, "unicode61"), (self.grams, "trigram")]


TERM = _Indexed(
    LoincTerm._meta.db_table,
    ("long_common_name", "short_name", "component"),
    "id",
    "loinc_term",
)
CONSUMER = _Indexed(
    LoincConsumerName._meta.db_table, ("consumer_name",), "term_id", "loinc_cn"
)
VARIANT = _Indexed(
    LoincLinguisticVariant._meta.db_table,
    ("long_common_name", "short_name", "component", "display_name"),
    "term_id",
    "loinc_lv",
)
_ALL = (TERM, CONSUMER, VARIANT)
_TRIGGER_SUFFIXES = ("ai", "ad", "au")


def _row(spec: _Indexed, row: str) -> str:
    return ", ".join(f"{row}.{c}" for c in spec.columns)


def _trigger_statements(spec: _Indexed) -> list[str]:
    cols = ", ".join(spec.columns)

    def insert(row: str) -> list[str]:
        return [
            f"INSERT INTO {fts}(rowid, {cols}) VALUES ({row}.id, {_row(spec, row)});"
            for fts, _ in spec.fts_tables()
        ]

    def delete(row: str) -> list[str]:
        return [
            f"INSERT INTO {fts}({fts}, rowid, {cols}) "
            f"VALUES ('delete', {row}.id, {_row(spec, row)});"
            for fts, _ in spec.fts_tables()
        ]

    bodies = {
        "ai": ("INSERT", insert("new")),
        "ad": ("DELETE", delete("old")),
        "au": ("UPDATE", delete("old") + insert("new")),
    }
    return [
        f"CREATE TRIGGER IF NOT EXISTS {spec.prefix}_{suffix} AFTER {event} ON {spec.table} "
        f"BEGIN {' '.join(body)} END"
        for suffix, (event, body) in bodies.items()
    ]


def create_index(connection: BaseDatabaseWrapper) -> None:
    """Create the FTS5 tables and sync triggers, then index the rows already stored."""
    with connection.cursor() as cur:
        for spec in _ALL:
            for fts, tokenizer in spec.fts_tables():
                cur.execute(
                    f"CREATE VIRTUAL TABLE {fts} USING fts5("
                    f"{', '.join(spec.columns)}, content='{spec.table}', "
                    f"content_rowid='id', tokenize='{tokenizer}')"
                )
            for statement in _trigger_statements(spec):
                cur.execute(statement)
    rebuild(connection)


def _existing(connection: BaseDatabaseWrapper, kind: str) -> set[str]:
    with connection.cursor() as cur:
        cur.execute("SELECT name FROM sqlite_master WHERE type = %s", [kind])
        return {name for (name,) in cur.fetchall()}


def ensure_index(connection: BaseDatabaseWrapper) -> None:
    """Re-create sync triggers that a table rebuild dropped, then re-index.

    Django's SQLite schema editor remakes a table for most AddField/AlterField
    operations, and SQLite deletes a dropped table's triggers. Does nothing when the
    FTS5 tables are absent (index not created yet, or dropped) or no trigger is missing.
    """
    fts_names = {fts for spec in _ALL for fts, _ in spec.fts_tables()}
    if not fts_names <= _existing(connection, "table"):
        return
    wanted = {f"{spec.prefix}_{sfx}" for spec in _ALL for sfx in _TRIGGER_SUFFIXES}
    if wanted <= _existing(connection, "trigger"):
        return
    with connection.cursor() as cur:
        for spec in _ALL:
            for statement in _trigger_statements(spec):
                cur.execute(statement)
    rebuild(connection)


def drop_index(connection: BaseDatabaseWrapper) -> None:
    """Remove the triggers and FTS5 tables."""
    with connection.cursor() as cur:
        for spec in _ALL:
            for suffix in _TRIGGER_SUFFIXES:
                cur.execute(f"DROP TRIGGER IF EXISTS {spec.prefix}_{suffix}")
            for fts, _ in spec.fts_tables():
                cur.execute(f"DROP TABLE IF EXISTS {fts}")


def rebuild(connection: BaseDatabaseWrapper) -> None:
    """Re-read every indexed table into its FTS5 tables (FTS5 'rebuild')."""
    with connection.cursor() as cur:
        for spec in _ALL:
            for fts, _ in spec.fts_tables():
                cur.execute(f"INSERT INTO {fts}({fts}) VALUES ('rebuild')")


def _quote(token: str) -> str:
    return '"' + token.replace('"', '""') + '"'


def _word_query(text: str) -> str:
    """FTS5 query requiring every word of `text`; '' when it has none."""
    return " ".join(_quote(w) for w in re.findall(r"\w+", text.lower()))


def _trigrams(text: str) -> list[str]:
    """Distinct 3-character groups inside each word of `text`, sorted."""
    found = {
        word[i : i + 3] for word in text.lower().split() for i in range(len(word) - 2)
    }
    return sorted(found)


def _share(column: str, grams: Sequence[str]) -> str:
    """SQL for the share of `grams` found in `column` (one %s per gram)."""
    hits = " + ".join(f"(instr(lower({column}), %s) > 0)" for _ in grams)
    return f"(({hits}) * 1.0 / {len(grams)})"


def _best_share(columns: Sequence[str], grams: Sequence[str]) -> tuple[str, list[str]]:
    shares = [_share(c, grams) for c in columns]
    sql = shares[0] if len(shares) == 1 else f"max({', '.join(shares)})"
    return sql, list(grams) * len(columns)


def _ids_by_words(spec: _Indexed, words: str) -> tuple[str, list[str]]:
    return (
        f"SELECT {spec.key} FROM {spec.table} WHERE id IN "
        f"(SELECT rowid FROM {spec.words} WHERE {spec.words} MATCH %s)",
        [words],
    )


def _ids_by_grams(spec: _Indexed, grams: Sequence[str]) -> tuple[str, list[str]]:
    share, params = _best_share(spec.columns, grams)
    query = " OR ".join(_quote(g) for g in grams)
    return (
        f"SELECT {spec.key} FROM {spec.table} WHERE id IN "
        f"(SELECT rowid FROM {spec.grams} WHERE {spec.grams} MATCH %s) "
        f"AND {share} >= {SIMILARITY_CUTOFF}",
        [query, *params],
    )


def _ids_by_substring(text: str) -> tuple[str, list[str]]:
    if len(text) >= 3:  # the trigram table finds any substring of 3+ characters
        return (
            f"SELECT term_id FROM {VARIANT.table} WHERE id IN "
            f"(SELECT rowid FROM {VARIANT.grams} WHERE {VARIANT.grams} MATCH %s)",
            [_quote(text)],
        )
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    like = " OR ".join(f"{c} LIKE %s ESCAPE '\\'" for c in VARIANT.columns)
    return (
        f"SELECT term_id FROM {VARIANT.table} WHERE {like}",
        [f"%{escaped}%"] * len(VARIANT.columns),
    )


def _candidates(text: str, words: str, grams: Sequence[str]) -> RawSQL:
    arms = [_ids_by_substring(text)]
    if words:
        arms += [_ids_by_words(s, words) for s in _ALL]
    if grams:
        arms += [_ids_by_grams(s, grams) for s in _ALL]
    sql = " UNION ".join(s for s, _ in arms)
    params = [p for _, ps in arms for p in ps]
    return RawSQL(f"{TERM.table}.id IN ({sql})", params, output_field=BooleanField())


def _bm25_score(words: str) -> tuple[str, list[str]]:
    """Whole-word relevance on core names: bm25 (negative, lower is better) as 0..1."""
    if not words:
        return "0.0", []
    sql = (
        f"COALESCE((SELECT x / (1 + x) FROM (SELECT -bm25({TERM.words}) AS x "
        f"FROM {TERM.words} WHERE {TERM.words} MATCH %s "
        f"AND rowid = {TERM.table}.id)), 0.0)"
    )
    return sql, [words]


def _best_over_rows(spec: _Indexed, grams: Sequence[str]) -> tuple[str, list[str]]:
    share, params = _best_share(spec.columns, grams)
    sql = (
        f"COALESCE((SELECT max({share}) FROM {spec.table} "
        f"WHERE term_id = {TERM.table}.id), 0.0)"
    )
    return sql, params


def _relevance(words: str, grams: Sequence[str]) -> RawSQL:
    parts = [_bm25_score(words)]
    if grams:
        parts += [
            _best_share(TERM.columns, grams),
            _best_over_rows(CONSUMER, grams),
            _best_over_rows(VARIANT, grams),
        ]
    sql = f"max({', '.join(s for s, _ in parts)})" if len(parts) > 1 else parts[0][0]
    return RawSQL(sql, [p for _, ps in parts for p in ps], output_field=FloatField())


def search_loinc(q: str, using: str = DEFAULT_DB_ALIAS) -> QuerySet[LoincTerm]:
    """Terms matching `q`, ordered: exact code first, relevance desc, loinc_num asc."""
    text = q.strip()
    words = _word_query(text)
    grams = _trigrams(text)
    return (
        LoincTerm.objects.using(using)
        .select_related("source")
        .annotate(
            _exact=Case(
                When(loinc_num__iexact=text, then=Value(True)),
                default=Value(False),
                output_field=BooleanField(),
            ),
            _relevance=_relevance(words, grams),
        )
        .filter(Q(loinc_num__iexact=text) | Q(_candidates(text, words, grams)))
        .order_by("-_exact", "-_relevance", "loinc_num")
    )
