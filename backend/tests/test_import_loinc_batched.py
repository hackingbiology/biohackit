# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The LOINC import writes in batches (X04 b4).

Releases are generated here from invented SYN-nnnn / LL99999-n codes; nothing from LOINC.
"""

import csv
from io import StringIO
from pathlib import Path
from unittest import mock

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext

from terminology import loinc_importer
from terminology.models import (
    LoincAnswer,
    LoincAnswerList,
    LoincAnswerListLink,
    LoincConsumerName,
    LoincPart,
    LoincPartLink,
    LoincTerm,
)
from terminology.search_backends import search_loinc

BATCH = 10
MODELS = (
    LoincTerm,
    LoincConsumerName,
    LoincPart,
    LoincPartLink,
    LoincAnswerList,
    LoincAnswer,
    LoincAnswerListLink,
)
TERM_COLUMNS = [
    "LOINC_NUM",
    "COMPONENT",
    "PROPERTY",
    "TIME_ASPCT",
    "SYSTEM",
    "SCALE_TYP",
    "METHOD_TYP",
    "CLASS",
    "LONG_COMMON_NAME",
    "SHORTNAME",
    "STATUS",
]


def write(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle)
        out.writerow(header)
        out.writerows(rows)


def make_release(root: Path, size: int) -> Path:
    """A release with `size` terms and, per term, one consumer name, one part, one
    part link, one answer list with one answer and one answer-list link."""
    codes = [f"SYN-{n:04d}" for n in range(size)]
    write(
        root / "Loinc.csv",
        TERM_COLUMNS,
        [
            [c, f"component {c}", "prop", "Pt", "sys", "Qn", "", "CLS"]
            + [f"long name {c}", f"short {c}", "ACTIVE"]
            for c in codes
        ],
    )
    access = root / "AccessoryFiles"
    write(
        access / "ConsumerName/ConsumerName.csv",
        ["LoincNumber", "ConsumerName"],
        [[c, f"consumer {c}"] for c in codes],
    )
    write(
        access / "PartFile/Part.csv",
        ["PartNumber", "PartTypeName", "PartName", "PartDisplayName", "Status"],
        [
            [f"LP99999-{n}", "COMPONENT", f"part {n}", f"Part {n}", "ACTIVE"]
            for n in range(size)
        ],
    )
    write(
        access / "PartFile/LoincPartLink_Primary.csv",
        ["LoincNumber", "PartNumber", "LinkTypeName", "Property"],
        [[c, f"LP99999-{n}", "Primary", "http://x/y"] for n, c in enumerate(codes)],
    )
    write(
        access / "AnswerFile/AnswerList.csv",
        [
            "AnswerListId",
            "AnswerListName",
            "AnswerListOID",
            "AnswerStringId",
            "LocalAnswerCode",
            "SequenceNumber",
            "DisplayText",
        ],
        [
            [
                f"LL99999-{n}",
                f"list {n}",
                f"9.9.{n}",
                f"LA99999-{n}",
                "1",
                "1",
                f"yes {n}",
            ]
            for n in range(size)
        ],
    )
    write(
        access / "AnswerFile/LoincAnswerListLink.csv",
        ["LoincNumber", "AnswerListId", "AnswerListLinkType"],
        [[c, f"LL99999-{n}", "NORMATIVE"] for n, c in enumerate(codes)],
    )
    return root


def snapshot() -> list[list[dict]]:
    return [list(m.objects.order_by("id").values()) for m in MODELS]


def clear() -> None:
    for model in reversed(MODELS):
        model.objects.all().delete()


@pytest.fixture(autouse=True)
def small_batches(monkeypatch):
    monkeypatch.setattr(loinc_importer, "BATCH_SIZE", BATCH)


def count_queries(root: Path) -> int:
    with CaptureQueriesContext(connection) as queries:
        loinc_importer.import_release(root, "TEST-1")
    return len(queries)


# scenario: self-contained-runtime::import-queries-do-not-grow-per-row
def test_import_queries_grow_with_batches_not_rows(db, tmp_path):
    small, large = 20, 40
    first = count_queries(make_release(tmp_path / "small", small))
    clear()
    second = count_queries(make_release(tmp_path / "large", large))
    extra_batches = -(-large // BATCH) - -(-small // BATCH)
    assert LoincTerm.objects.count() == large
    assert second - first <= len(MODELS) * extra_batches
    assert second - first < large - small


# scenario: self-contained-runtime::batched-re-import-keeps-the-same-result
def test_batched_re_import_keeps_the_same_result(db, tmp_path):
    root = make_release(tmp_path, 25)
    first = loinc_importer.import_release(root, "TEST-1")
    assert (first.created, first.updated) == (25, 0)
    assert first.part_links.created == 25
    assert first.answers.created == 25
    before = snapshot()
    found = [t.loinc_num for t in search_loinc("component")]
    out = StringIO()
    with mock.patch(
        "terminology.management.commands.import_loinc.rebuild_index"
    ) as rebuild:
        call_command("import_loinc", str(root), release_version="TEST-1", stdout=out)
    rebuild.assert_called_once_with()
    assert "LoincTerm: created 0, updated 25" in out.getvalue()
    assert "LoincAnswer: created 0, updated 25" in out.getvalue()
    assert "LoincPartLink: created 0, updated 25" in out.getvalue()
    assert snapshot() == before
    assert [t.loinc_num for t in search_loinc("component")] == found
    assert len(found) == 25


# scenario: self-contained-runtime::import-queries-do-not-grow-per-row
def test_re_import_queries_grow_with_batches_not_rows(db, tmp_path):
    small, large = 20, 40
    small_root = make_release(tmp_path / "small", small)
    loinc_importer.import_release(small_root, "TEST-1")
    first = count_queries(small_root)
    clear()
    large_root = make_release(tmp_path / "large", large)
    loinc_importer.import_release(large_root, "TEST-1")
    second = count_queries(large_root)
    extra_batches = -(-large // BATCH) - -(-small // BATCH)
    assert second - first <= len(MODELS) * extra_batches
    assert second - first < large - small
