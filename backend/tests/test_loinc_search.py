# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""LOINC search API. All rows are SYNTHETIC (99999-x codes), never real LOINC content."""

from datetime import date

import pytest
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from biohackit.dboptions import with_trgm_threshold
from terminology.models import (
    LoincConsumerName,
    LoincLinguisticVariant,
    LoincTerm,
    Source,
)
from terminology.search import search_loinc
from terminology.search_backends import postgres

postgres_only = pytest.mark.skipif(
    connection.vendor != "postgresql", reason="pg_trgm and GIN indexes are PostgreSQL"
)

URL = "/api/terminology/loinc/"
SOURCE_KEYS = {"name", "version", "licence", "url", "retrieved_at"}
RESULT_KEYS = {
    "loinc_num",
    "long_common_name",
    "short_name",
    "component",
    "system",
    "property",
    "scale_type",
    "status",
    "source",
}


@pytest.fixture
def source(db):
    return Source.objects.create(
        name="LOINC",
        version="SYNTHETIC-1",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 11, 25),
    )


@pytest.fixture
def term(source):
    return LoincTerm.objects.create(
        loinc_num="99999-1",
        long_common_name="Synthetic glucose test analyte",
        short_name="Syn Glu",
        component="Glucose",
        system="Blood",
        property="MCnc",
        scale_type="Qn",
        status="ACTIVE",
        source=source,
    )


@pytest.fixture
def api(db):
    user = User.objects.create_user(email="s@example.org", password="x-test-pass-1")
    client = APIClient()
    client.force_authenticate(user)
    return client


def codes(response):
    return [r["loinc_num"] for r in response.json()["results"]]


# scenario: terminology-reference-data::loinc-search-by-name
def test_search_by_name(api, term):
    LoincTerm.objects.create(
        loinc_num="99999-2",
        long_common_name="Synthetic sodium test",
        source=term.source,
    )
    response = api.get(URL, {"q": "glucose"})
    assert response.status_code == 200
    assert codes(response) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-tolerates-a-typo
def test_search_tolerates_typo(api, term):
    assert codes(api.get(URL, {"q": "glucse"})) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-tolerates-a-typo
def test_typo_in_a_word_inside_a_long_name(api, source):
    LoincTerm.objects.create(
        loinc_num="99996-1",
        long_common_name="Synthetic fructosamine in serum analyte",
        short_name="Syn Other",
        component="Other",
        source=source,
    )
    assert codes(api.get(URL, {"q": "fructosmine"})) == ["99996-1"]


# scenario: terminology-reference-data::loinc-search-by-exact-code
def test_search_by_exact_code_first(api, term):
    LoincTerm.objects.create(
        loinc_num="99999-2",
        long_common_name="Synthetic 99999-1 mention",
        source=term.source,
    )
    assert codes(api.get(URL, {"q": " 99999-1 "}))[0] == "99999-1"


# scenario: terminology-reference-data::loinc-search-is-paginated
def test_search_is_paginated_and_bounded(api, source):
    LoincTerm.objects.bulk_create(
        LoincTerm(
            loinc_num=f"99998-{i}",
            long_common_name="Synthetic paged analyte",
            source=source,
        )
        for i in range(101)
    )
    data = api.get(URL, {"q": "paged"}).json()
    assert {"count", "next", "previous", "results"} <= set(data)
    assert data["count"] == 101
    assert len(data["results"]) == 20
    assert data["next"] is not None
    big = api.get(URL, {"q": "paged", "page_size": 1000}).json()
    assert len(big["results"]) == 100
    small = api.get(URL, {"q": "paged", "page_size": 5}).json()
    assert len(small["results"]) == 5


# scenario: self-contained-runtime::partial-name-match
def test_partial_name_search_respects_page_and_length_limits(api, source):
    LoincTerm.objects.bulk_create(
        LoincTerm(
            loinc_num=f"99998-{i}",
            long_common_name="Synthetic cholesterol paged",
            source=source,
        )
        for i in range(101)
    )
    data = api.get(URL, {"q": "chol"}).json()
    assert data["count"] == 101
    assert len(data["results"]) == 20
    assert len(api.get(URL, {"q": "chol", "page_size": 1000}).json()["results"]) == 100
    assert api.get(URL, {"q": "c" * 201}).status_code == 400


# scenario: terminology-reference-data::loinc-search-rejects-an-empty-query
@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "   "}])
def test_empty_query_rejected(api, params):
    response = api.get(URL, params)
    assert response.status_code == 400
    assert response.json() == {"q": "Enter a word or a LOINC code to search."}


# scenario: terminology-reference-data::loinc-search-requires-authentication
def test_anonymous_is_rejected(db):
    assert APIClient().get(URL, {"q": "glucose"}).status_code == 401


# scenario: terminology-reference-data::loinc-search-returns-provenance
def test_result_has_provenance(api, term):
    result = api.get(URL, {"q": "glucose"}).json()["results"][0]
    assert set(result) == RESULT_KEYS
    assert set(result["source"]) == SOURCE_KEYS
    assert result["source"]["version"] == "SYNTHETIC-1"


def test_ordering_is_deterministic(api, source):
    for num in ("99997-3", "99997-1", "99997-2"):
        LoincTerm.objects.create(
            loinc_num=num, long_common_name="Synthetic tie analyte", source=source
        )
    assert codes(api.get(URL, {"q": "tie"})) == ["99997-1", "99997-2", "99997-3"]


@postgres_only
def test_trigram_and_fulltext_branches_use_indexes(source):
    LoincTerm.objects.bulk_create(
        LoincTerm(
            loinc_num=f"99998-{i}",
            long_common_name=f"Synthetic analyte number {i}",
            short_name=f"Syn {i}",
            component=f"Comp{i}",
            source=source,
        )
        for i in range(3000)
    )
    with connection.cursor() as cur:
        cur.execute("ANALYZE terminology_loincterm")
        cur.execute("SET LOCAL enable_seqscan = off")
    plan = search_loinc("glucse").explain()
    for index in (
        "loinc_trgm_long_idx",
        "loinc_trgm_short_idx",
        "loinc_trgm_comp_idx",
        "loinc_fts_idx",
    ):
        assert index in plan
    with connection.cursor() as cur:
        cur.execute("SELECT indexname FROM pg_indexes WHERE indexname LIKE 'loinc_%'")
        present = {name for (name,) in cur.fetchall()}
    assert present >= {name for name, _, _ in postgres._INDEXES}


@postgres_only
@pytest.mark.django_db
def test_install_indexes_is_idempotent():
    postgres.install_indexes(connection)
    postgres.install_indexes(connection)


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


# scenario: terminology-reference-data::loinc-search-rejects-an-overlong-query
def test_overlong_query_rejected_and_200_accepted(api, term, monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(
        "terminology.views.search_loinc",
        lambda q: calls.append(q) or LoincTerm.objects.none(),
    )
    resp = api.get(URL, {"q": "a" * 201})
    assert resp.status_code == 400
    assert "too long" in str(resp.json()["q"]).lower()
    assert calls == []
    assert api.get(URL, {"q": "a" * 200}).status_code == 200
    assert api.get(URL, {"q": " " + "a" * 200 + " "}).status_code == 200


# scenario: terminology-reference-data::loinc-search-is-rate-limited
def test_search_is_rate_limited(api, term, monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"loinc_search": "2/min"})
    codes = [api.get(URL, {"q": "glucose"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_no_global_throttle_classes():
    assert "DEFAULT_THROTTLE_CLASSES" not in settings.REST_FRAMEWORK
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["loinc_search"]


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("", "-c pg_trgm.word_similarity_threshold=0.5"),
        (
            "-c search_path=foo",
            "-c search_path=foo -c pg_trgm.word_similarity_threshold=0.5",
        ),
        (
            "-c pg_trgm.word_similarity_threshold=0.3",
            "-c pg_trgm.word_similarity_threshold=0.3",
        ),
    ],
)
def test_with_trgm_threshold(given, expected):
    assert with_trgm_threshold(given) == expected


@postgres_only
def test_connection_threshold_is_applied(db):
    with connection.cursor() as cur:
        cur.execute("SHOW pg_trgm.word_similarity_threshold")
        assert cur.fetchone()[0] == "0.5"


def _variant(term, language, **fields):
    return LoincLinguisticVariant.objects.create(
        term=term, language=language, source=term.source, **fields
    )


def _consumer(term, name):
    return LoincConsumerName.objects.create(
        term=term, consumer_name=name, source=term.source
    )


# scenario: terminology-reference-data::loinc-search-by-consumer-name
def test_search_by_consumer_name_word(api, term):
    _consumer(term, "Zorblax sugar level")
    LoincTerm.objects.create(
        loinc_num="99999-2", long_common_name="Other thing", source=term.source
    )
    assert codes(api.get(URL, {"q": "zorblax"})) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-by-consumer-name
def test_search_by_consumer_name_typo(api, term):
    _consumer(term, "Zorblax sugar level")
    assert codes(api.get(URL, {"q": "zorblex"})) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-by-italian-or-chinese-name
def test_search_by_italian_variant_word(api, term):
    _variant(term, "it-IT", long_common_name="Quxalina sintetica nel sangue")
    assert codes(api.get(URL, {"q": "quxalina"})) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-by-italian-or-chinese-name
def test_search_by_chinese_variant_substring(api, term):
    _variant(term, "zh-CN", display_name="测试合成物质血清")
    assert codes(api.get(URL, {"q": "合成物"})) == ["99999-1"]


# scenario: terminology-reference-data::loinc-search-returns-each-term-once
def test_term_matching_many_names_returned_once(api, term):
    _consumer(term, "Glucose lay name")
    _consumer(term, "Glucose second lay name")
    _variant(term, "it-IT", long_common_name="Glucosio sintetico", component="Glucose")
    _variant(term, "zh-CN", component="Glucose 葡萄糖")
    response = api.get(URL, {"q": "glucose"})
    assert codes(response) == ["99999-1"]
    assert response.json()["count"] == 1


# scenario: terminology-reference-data::loinc-search-by-exact-code
def test_exact_code_ranks_before_variant_match(api, source):
    other = LoincTerm.objects.create(
        loinc_num="99999-0", long_common_name="Unrelated", source=source
    )
    _variant(other, "it-IT", long_common_name="99999-5 menzione nel testo")
    LoincTerm.objects.create(
        loinc_num="99999-5", long_common_name="Different", source=source
    )
    assert codes(api.get(URL, {"q": "99999-5"})) == ["99999-5", "99999-0"]


# scenario: terminology-reference-data::loinc-search-by-consumer-name
def test_tie_on_consumer_name_orders_by_loinc_num(api, source):
    for num in ("99999-9", "99999-3", "99999-6"):
        t = LoincTerm.objects.create(
            loinc_num=num, long_common_name="Unrelated", source=source
        )
        _consumer(t, "Blorptag lay name")
    assert codes(api.get(URL, {"q": "blorptag"})) == ["99999-3", "99999-6", "99999-9"]
