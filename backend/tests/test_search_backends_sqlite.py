"""SQLite FTS5 search adapter. All rows are SYNTHETIC (99999-x codes).

The adapter runs against its own in-memory SQLite connection, so these tests exercise it
whichever database the suite's default connection uses.
"""

from collections.abc import Iterator
from datetime import date

import pytest
from django.apps import apps
from django.db import connections

from terminology import search_backends
from terminology.models import (
    LoincConsumerName,
    LoincLinguisticVariant,
    LoincTerm,
    Source,
)
from terminology.search_backends import postgres, rebuild_index, sqlite

ALIAS = "fts_test"


@pytest.fixture(scope="module")
def fts_alias(django_db_blocker) -> Iterator[str]:
    with django_db_blocker.unblock():
        settings = connections.configure_settings(
            {
                "default": {"ENGINE": "django.db.backends.dummy"},
                ALIAS: {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
            }
        )
        connections.databases[ALIAS] = settings[ALIAS]
        conn = connections[ALIAS]
        models = list(apps.get_models())
        kept = {m: m._meta.indexes for m in models}
        for m in models:  # Postgres-only GIN indexes (removed in b2 part 2)
            m._meta.indexes = []
        try:
            with conn.schema_editor() as editor:
                for m in models:
                    editor.create_model(m)
        finally:
            for m, indexes in kept.items():
                m._meta.indexes = indexes
        sqlite.create_index(conn)
        yield ALIAS
        connections[ALIAS].close()
        del connections.databases[ALIAS]


@pytest.fixture
def source(fts_alias, django_db_blocker):
    with django_db_blocker.unblock():
        try:
            yield Source.objects.using(fts_alias).create(
                name="LOINC",
                version="SYNTHETIC-1",
                licence="test only",
                url="https://example.org/synthetic",
                retrieved_at=date(2026, 11, 25),
            )
        finally:
            LoincTerm.objects.using(fts_alias).all().delete()
            Source.objects.using(fts_alias).all().delete()


def _term(source, num, name, **fields):
    return LoincTerm.objects.using(ALIAS).create(
        loinc_num=num, long_common_name=name, source=source, **fields
    )


def _codes(q):
    return [t.loinc_num for t in sqlite.search_loinc(q, using=ALIAS)]


# scenario: self-contained-runtime::partial-name-match
def test_partial_name_is_ranked_by_relevance(source):
    # weakest codes sort first, so only relevance can put them last
    _term(source, "99999-1", "Synthetic chocolate analyte")  # one of two query trigrams
    _term(source, "99999-2", "Synthetic sodium analyte")  # no match
    _term(
        source, "99999-8", "Synthetic cholesterol analyte"
    )  # partial of a longer word
    _term(source, "99999-9", "Synthetic chol analyte")  # whole word
    ranked = _codes("chol")
    assert ranked[-1] == "99999-1"
    assert sorted(ranked[:2]) == ["99999-8", "99999-9"]
    assert "99999-2" not in ranked
    assert len(ranked) == len(set(ranked)) == 3


def test_index_follows_orm_create_update_delete(source):
    term = _term(source, "99999-1", "Synthetic zorblax analyte")
    assert _codes("zorblax") == ["99999-1"]
    assert _codes("zorbla") == ["99999-1"]
    term.long_common_name = "Synthetic quillgrub analyte"
    term.save(using=ALIAS)
    assert _codes("zorblax") == []
    assert _codes("quillgrub") == ["99999-1"]
    LoincConsumerName.objects.using(ALIAS).create(
        term=term, consumer_name="Flimflam", source=source
    )
    assert _codes("flimflam") == ["99999-1"]
    term.delete(using=ALIAS)
    assert _codes("quillgrub") == []
    assert _codes("flimflam") == []


def test_rebuild_indexes_rows_written_behind_the_triggers(source):
    conn = connections[ALIAS]
    with conn.cursor() as cur:
        cur.execute("DROP TRIGGER loinc_term_ai")
    _term(source, "99999-1", "Synthetic zorblax analyte")
    assert _codes("zorblax") == []
    sqlite.rebuild(conn)
    assert _codes("zorblax") == ["99999-1"]
    sqlite.drop_index(conn)
    sqlite.create_index(conn)
    assert _codes("zorblax") == ["99999-1"]


def test_typo_and_exact_code_and_short_queries(source):
    _term(source, "99999-1", "Synthetic glucose analyte")
    _term(source, "99999-2", "Synthetic glucose analyte")
    assert _codes("glucse") == ["99999-1", "99999-2"]
    assert _codes("99999-2")[0] == "99999-2"
    for q in ('"', "a", "ab", "100%", "a_b", "x OR y", "'; DROP TABLE x;--"):
        list(sqlite.search_loinc(q, using=ALIAS))
    assert _codes("glucose")[0] == "99999-1"


def test_variant_names_match_by_substring(source):
    term = _term(source, "99999-1", "Synthetic analyte")
    LoincLinguisticVariant.objects.using(ALIAS).create(
        term=term, language="zh-CN", long_common_name="合成葡萄糖", source=source
    )
    assert _codes("葡萄") == ["99999-1"]
    assert _codes("糖") == ["99999-1"]
    assert _codes("果糖酶酶") == []


def test_ensure_index_restores_triggers_after_a_table_rebuild(source, monkeypatch):
    monkeypatch.setattr(LoincTerm._meta, "indexes", [])  # Postgres-only GIN (b2 part 2)
    conn = connections[ALIAS]
    _term(source, "99999-1", "Synthetic zorblax analyte")
    field = LoincTerm._meta.get_field("short_name")
    new_field = field.clone()
    new_field.max_length = field.max_length + 1
    new_field.set_attributes_from_name("short_name")
    with conn.schema_editor() as editor:  # remakes the table, dropping its triggers
        editor.alter_field(LoincTerm, field, new_field)
    assert "loinc_term_ai" not in sqlite._existing(conn, "trigger")
    sqlite.ensure_index(conn)
    assert "loinc_term_ai" in sqlite._existing(conn, "trigger")
    _term(source, "99999-2", "Synthetic quillgrub analyte")
    assert _codes("quillgrub") == ["99999-2"]
    assert _codes("zorblax") == ["99999-1"]
    sqlite.ensure_index(conn)  # idempotent


def test_post_migrate_handler_runs_only_on_sqlite(fts_alias, monkeypatch):
    from terminology.apps import ensure_search_index

    seen: list[str] = []
    monkeypatch.setattr(sqlite, "ensure_index", lambda c: seen.append(c.vendor))
    ensure_search_index(using=ALIAS)
    assert seen == ["sqlite"]
    monkeypatch.setattr(
        "terminology.apps.connections",
        {"pg": type("C", (), {"vendor": "postgresql"})()},
    )
    ensure_search_index(using="pg")
    assert seen == ["sqlite"]


def test_dispatch_follows_the_connection_vendor(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(sqlite, "search_loinc", lambda q: calls.append("s"))
    monkeypatch.setattr(postgres, "search_loinc", lambda q: calls.append("p"))
    monkeypatch.setattr(sqlite, "rebuild", lambda c: calls.append("r"))
    for vendor in ("sqlite", "postgresql"):
        monkeypatch.setattr(
            search_backends, "connection", type("C", (), {"vendor": vendor})()
        )
        search_backends.search_loinc("x")
        rebuild_index()
    assert calls == ["s", "r", "p"]
