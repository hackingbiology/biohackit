# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Rows with a quotation and a review (MVP1 0.0 part 1). Every value is invented."""

import json
import os
import sqlite3
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.forms.models import model_to_dict
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole
from terminology.models import (
    OptimalRange,
    ReferenceRange,
    ReviewedModel,
    SafetyThreshold,
    Source,
    Unit,
    UnitConversion,
)
from terminology.seed_review import number_in_quotation
from terminology.services import normalize_value
from tests.reviewed import (
    CONTESTED,
    RESOLVED,
    REVIEW,
    in_use,
    reviewed_conversion_fields,
)

RANGES = "/api/terminology/biomarkers/0000-A/ranges/"
REPORTS = "/api/labs/reports/"
LOW, HIGH = Decimal("31.25"), Decimal("47.75")
NOT_USED = pytest.mark.parametrize("review", [CONTESTED, {}], ids=["contested", "none"])
RANGE_MODELS = [ReferenceRange, OptimalRange, SafetyThreshold]


@pytest.fixture
def source(db: None) -> Source:
    return Source.objects.create(
        name="INVENTED SOURCE",
        licence="test only",
        url="https://example.org/invented",
        retrieved_at=date(2026, 1, 1),
    )


@pytest.fixture
def unit(source: Source) -> Unit:
    return Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source)


@pytest.fixture
def other_unit(source: Source) -> Unit:
    return Unit.objects.create(ucum_code="xb/L", display="xb/L", source=source)


@pytest.fixture
def marker(unit: Unit, source: Source) -> Biomarker:
    return Biomarker.objects.create(
        name="Marker B",
        loinc_code="0000-A",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=source,
    )


@pytest.fixture
def client(db: None) -> APIClient:
    api = APIClient()
    api.force_authenticate(
        User.objects.create_user(email="r@example.com", password="invented-pass-9")
    )
    return api


@pytest.fixture
def staff(db: None, client: APIClient) -> Any:
    from django.test import Client

    web = Client()
    web.force_login(
        User.objects.create_superuser(email="s@example.com", password="invented-pass-9")
    )
    return web


def bounds(marker: Biomarker, **fields: Any) -> dict[str, Any]:
    base = {
        "biomarker": marker,
        "unit": marker.unit,
        "source": marker.source,
        "low": LOW,
        "high": HIGH,
    }
    return {**base, **fields}


# --- the table -------------------------------------------------------------- #


@pytest.mark.parametrize(
    "broken",
    [
        {"active_since": date(2026, 1, 4)},  # no review at all
        {**CONTESTED, "active_since": date(2026, 1, 4)},
        {**REVIEW, "quote": ""},
        {**REVIEW, "text_sha256": ""},
        {**REVIEW, "quote_checked_on": None},
        {**REVIEW, "origin": "", "origin_tool": ""},
        {**REVIEW, "origin_tool": ""},
        {**REVIEW, "origin": "person"},
        {**REVIEW, "origin": "someone", "origin_tool": ""},
        {**REVIEW, "review_tool": ""},
        {**REVIEW, "review_text": ""},
        {**REVIEW, "reviewed_on": None},
        {**REVIEW, "review_verdict": "maybe"},
        {**REVIEW, "review_verdict": ""},
        {**REVIEW, "resolved_by": "Test Person", "resolved_on": date(2026, 1, 3)},
        {**CONTESTED, "resolved_by": "Test Person"},
        {**CONTESTED, "resolved_on": date(2026, 1, 3)},
    ],
)
def test_the_database_refuses_an_incomplete_review(
    marker: Biomarker, broken: dict[str, Any]
) -> None:
    for model in RANGE_MODELS:
        with pytest.raises(IntegrityError), transaction.atomic():
            model.objects.create(**bounds(marker), **broken)


@pytest.mark.parametrize("review", [{}, REVIEW, CONTESTED, RESOLVED])
def test_a_row_that_is_not_active_can_be_stored(
    marker: Biomarker, review: dict[str, Any]
) -> None:
    for model in RANGE_MODELS:
        model.objects.create(**bounds(marker), **review)
        assert not model.objects.in_use().exists()


@pytest.mark.parametrize("model", RANGE_MODELS)
def test_one_active_row_for_an_identity_with_empty_fields(
    marker: Biomarker, model: type[ReviewedModel]
) -> None:
    in_use(model, **bounds(marker))
    with pytest.raises(IntegrityError), transaction.atomic():
        in_use(model, **bounds(marker, high=Decimal("50")))
    model.objects.create(**bounds(marker), **CONTESTED)  # stored beside the active one
    assert (model.objects.count(), model.objects.in_use().count()) == (2, 1)


@pytest.mark.parametrize(
    "stratum",
    [{"age_min_years": 0}, {"age_max_years": 9}, {"sex": "F"}, {"ancestry": "A"}],
)
def test_another_stratum_is_another_identity(
    marker: Biomarker, stratum: dict[str, Any]
) -> None:
    for model in (ReferenceRange, OptimalRange):
        in_use(model, **bounds(marker))
        in_use(model, **bounds(marker, **stratum))
        with pytest.raises(IntegrityError), transaction.atomic():
            in_use(model, **bounds(marker, **stratum))
    in_use(ReferenceRange, **bounds(marker, lab="Lab A"))
    in_use(ReferenceRange, **bounds(marker, method="Method A"))


def test_one_active_conversion_for_an_identity(
    marker: Biomarker, unit: Unit, other_unit: Unit, source: Source
) -> None:
    pair = {"from_unit": other_unit, "to_unit": unit, "source": source}
    for analyte in (None, marker):
        in_use(UnitConversion, **pair, biomarker=analyte, factor=Decimal("2"))
        with pytest.raises(IntegrityError), transaction.atomic():
            in_use(UnitConversion, **pair, biomarker=analyte, factor=Decimal("3"))


def test_awaiting_resolution_gives_only_the_identity(marker: Biomarker) -> None:
    waiting = ReferenceRange.objects.create(**bounds(marker, sex="F"), **CONTESTED)
    ReferenceRange.objects.create(**bounds(marker, sex="M"), **RESOLVED)  # dropped
    ReferenceRange.objects.create(**bounds(marker, sex="X"), **REVIEW)
    ReferenceRange.objects.create(**bounds(marker, sex="I"))
    identity = {
        "biomarker": marker.pk,
        "age_min_years": None,
        "age_max_years": None,
        "sex": "F",
        "ancestry": None,
        "lab": "",
        "method": "",
    }
    assert list(ReferenceRange.objects.awaiting_resolution()) == [identity]
    ReferenceRange.objects.create(**bounds(marker, sex="F"), **RESOLVED)
    assert waiting.active_since is None
    assert list(ReferenceRange.objects.awaiting_resolution()) == []


@pytest.mark.django_db(transaction=True)
def test_the_migration_keeps_old_rows_and_uses_none() -> None:
    before = [("terminology", "0012_biomarker_synonym")]
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    executor.migrate(before)
    try:
        old = MigrationExecutor(connection).loader.project_state(before).apps
        old_source = old.get_model("terminology", "Source").objects.create(
            name="INVENTED SOURCE",
            licence="test only",
            url="https://example.org/invented",
            retrieved_at=date(2026, 1, 1),
        )
        units = [
            old.get_model("terminology", "Unit").objects.create(
                ucum_code=code, display=code, source=old_source
            )
            for code in ("xa/L", "xb/L")
        ]
        old_marker = Biomarker.objects.create(
            name="Marker B",
            loinc_code="0000-A",
            role=BiomarkerRole.SAFETY,
            unit_id=units[0].pk,
            source_id=old_source.pk,
        )
        old.get_model("terminology", "ReferenceRange").objects.create(
            biomarker_id=old_marker.pk,
            unit=units[0],
            source=old_source,
            low=LOW,
            high=HIGH,
        )
        old.get_model("terminology", "UnitConversion").objects.create(
            from_unit=units[1], to_unit=units[0], factor=Decimal("2"), source=old_source
        )
        MigrationExecutor(connection).migrate(latest)
        row, factor = ReferenceRange.objects.get(), UnitConversion.objects.get()
        assert (row.low, row.high, factor.factor) == (LOW, HIGH, Decimal("2"))
        for kept in (row, factor):
            assert kept.active_since is None
            assert (kept.quote, kept.origin, kept.review_verdict) == ("", "", "")
    finally:
        MigrationExecutor(connection).migrate(latest)


def _migrate_sqlite(data_dir: Path, *target: str) -> None:
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env["BIOHACKIT_DATA_DIR"] = str(data_dir)
    env.setdefault("SECRET_KEY", "test-only")
    done = subprocess.run(
        [sys.executable, "manage.py", "migrate", *target, "--noinput"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert done.returncode == 0, done.stderr


OLD_ROWS = """
INSERT INTO terminology_source (id, name, version, licence, url, retrieved_at)
  VALUES (1, 'INVENTED SOURCE', '', 'test only', 'https://example.org/i', '2026-01-01');
INSERT INTO terminology_unit (id, ucum_code, display, source_id)
  VALUES (1, 'xa/L', 'xa/L', 1), (2, 'xb/L', 'xb/L', 1);
INSERT INTO core_biomarker
  (id, loinc_code, name, long_name, system, role, unit_id, source_id, created_at)
  VALUES (1, '0000-A', 'Marker B', '', '', 'safety', 1, 1, '2026-01-01');
INSERT INTO terminology_referencerange
  (id, biomarker_id, unit_id, source_id, low, high, lab, method, population)
  VALUES (1, 1, 1, 1, 31.25, 47.75, '', '', ''), (2, 1, 1, 1, 30, 40, '', '', '');
INSERT INTO terminology_unitconversion (id, from_unit_id, to_unit_id, source_id, factor)
  VALUES (1, 2, 1, 1, 2), (2, 2, 1, 1, 3);
"""


def test_a_sqlite_file_keeps_its_old_rows_and_allows_one_in_use(tmp_path: Path) -> None:
    """The default database, whatever engine the other tests run on. Before, it could
    hold two conversions for any analyte: both stay, and only one can be used."""
    _migrate_sqlite(tmp_path, "terminology", "0012")
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    db.executescript(OLD_ROWS)
    db.close()
    _migrate_sqlite(tmp_path)
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    kept = "SELECT {}, active_since, quote, review_verdict FROM terminology_{}"
    assert db.execute(kept.format("low, high", "referencerange")).fetchall() == [
        (31.25, 47.75, None, "", ""),
        (30, 40, None, "", ""),
    ]
    assert db.execute(kept.format("factor", "unitconversion")).fetchall() == [
        (2, None, "", ""),
        (3, None, "", ""),
    ]
    columns = {**REVIEW, "active_since": date(2026, 1, 4)}
    values = [str(value) for value in columns.values()]
    for table in ("referencerange", "unitconversion"):
        review = ", ".join(f"{column} = ?" for column in columns)
        use = f"UPDATE terminology_{table} SET {review} WHERE id = ?"
        db.execute(use, [*values, 1])
        with pytest.raises(sqlite3.IntegrityError, match="one_in_use"):
            db.execute(use, [*values, 2])
    db.close()


# --- the reads -------------------------------------------------------------- #


@NOT_USED
def test_the_ranges_route_leaves_out_a_row_not_in_use(
    client: APIClient, marker: Biomarker, review: dict[str, Any]
) -> None:
    provenance = {
        "population": "invented",
        "endpoint": "invented",
        "evidence_grade": "invented",
        "last_reviewed": date(2026, 1, 1),
    }
    for model in RANGE_MODELS:
        extra = provenance if model is OptimalRange else {}
        model.objects.create(**bounds(marker), **extra, **review)
    response = client.get(RANGES, {"value": "99"})
    body = response.json()
    assert (body["reference"], body["optimal"], body["safety"]) == ([], None, [])
    assert "31.25" not in response.content.decode()
    assert "47.75" not in response.content.decode()
    for model in RANGE_MODELS:  # the same rows, in use, are answered
        row = model.objects.get()
        model.objects.filter(pk=row.pk).update(**REVIEW, active_since=date(2026, 1, 4))
    assert "31.25" in client.get(RANGES).content.decode()


def _post_result(client: APIClient, unit: str) -> Any:
    item = {"loinc_code": "0000-A", "reported_value": "99", "reported_unit": unit}
    response = client.post(REPORTS, {"results": [item]}, format="json")
    assert response.status_code == 201, response.content
    return response


@NOT_USED
def test_plausibility_and_result_ranges_leave_out_a_row_not_in_use(
    client: APIClient, marker: Biomarker, review: dict[str, Any]
) -> None:
    for model in (ReferenceRange, SafetyThreshold):
        model.objects.create(**bounds(marker), **review)
    posted = _post_result(client, "xa/L")
    result = posted.json()["results"][0]
    assert result["plausibility"] == {"status": "not_checked", "range_source": None}
    ranges = client.get(f"/api/labs/results/{result['id']}/ranges/")
    assert ranges.status_code == 200
    contested = review == CONTESTED
    reasons = {
        "reference_range": "range_contested" if contested else "no_reference_range",
        "safety_threshold": (
            "threshold_contested" if contested else "no_safety_threshold"
        ),
    }
    for key, reason in reasons.items():
        assert ranges.json()[key] == {"status": "no_range", "reason": reason}
    assert ranges.json()["optimal_range"] == {"status": "no_range"}
    for response in (posted, ranges):
        assert "31.25" not in response.content.decode()
        assert "47.75" not in response.content.decode()


@NOT_USED
def test_a_factor_not_in_use_converts_nothing(
    client: APIClient,
    marker: Biomarker,
    other_unit: Unit,
    source: Source,
    review: dict[str, Any],
) -> None:
    UnitConversion.objects.create(
        from_unit=other_unit,
        to_unit=marker.unit,
        factor=Decimal("2"),
        source=source,
        **review,
    )
    with pytest.raises(ValidationError, match="No conversion"):
        normalize_value("1", "xb/L", "xa/L", marker)
    assert _post_result(client, "xb/L").json()["results"][0]["normalised_value"] is None


# scenario: terminology-reference-data::a-resolved-row-names-who-resolved-it
def test_a_resolved_row_is_used_and_names_who_resolved_it(
    client: APIClient, staff: Any, marker: Biomarker
) -> None:
    row = in_use(ReferenceRange, **bounds(marker), **RESOLVED)
    assert len(client.get(RANGES).json()["reference"]) == 1
    page = staff.get(reverse("admin:terminology_referencerange_change", args=[row.pk]))
    assert page.status_code == 200
    text = page.content.decode()
    for said in ("Contested", "INVENTED DOUBT", "Test Person", "Jan. 3, 2026"):
        assert said in text


# --- the admin -------------------------------------------------------------- #


# scenario: terminology-reference-data::a-row-in-use-cannot-be-edited-by-hand
@pytest.mark.parametrize("model", RANGE_MODELS)
def test_the_admin_changes_no_reviewed_row(
    staff: Any, marker: Biomarker, model: type[ReviewedModel]
) -> None:
    row = in_use(model, **bounds(marker))
    stored = model.objects.filter(pk=row.pk).values().get()
    name = f"admin:terminology_{model._meta.model_name}"
    form = {**model_to_dict(row), "low": "1", "high": "2"}
    form = {key: "" if value is None else value for key, value in form.items()}
    assert staff.post(reverse(f"{name}_change", args=[row.pk]), form).status_code == 403
    assert staff.post(reverse(f"{name}_add"), form).status_code == 403
    gone = staff.post(reverse(f"{name}_delete", args=[row.pk]), {"post": "yes"})
    assert gone.status_code == 403
    action = {"action": "delete_selected", "_selected_action": [row.pk], "post": "yes"}
    staff.post(reverse(f"{name}_changelist"), action)
    assert list(model.objects.values()) == [stored]


def _source_form(**fields: str) -> dict[str, str]:
    return {
        "name": "INVENTED SOURCE",
        "version": "",
        "licence": "test only",
        "url": "https://example.org/other",
        "retrieved_at": "2026-01-01",
        **fields,
    }


# scenario: terminology-reference-data::a-row-in-use-cannot-be-edited-by-hand
def test_the_admin_changes_no_source_that_a_reviewed_row_cites(
    staff: Any, marker: Biomarker, source: Source
) -> None:
    change = reverse("admin:terminology_source_change", args=[source.pk])
    delete = reverse("admin:terminology_source_delete", args=[source.pk])
    assert staff.post(change, _source_form()).status_code == 302  # not cited yet
    in_use(ReferenceRange, **bounds(marker))
    stored = Source.objects.filter(pk=source.pk).values().get()
    assert stored["url"] == "https://example.org/other"
    form = _source_form(url="https://example.org/third")
    assert staff.post(change, form).status_code == 403
    assert staff.post(delete, {"post": "yes"}).status_code == 403
    action = {
        "action": "delete_selected",
        "_selected_action": [source.pk],
        "post": "yes",
    }
    staff.post(reverse("admin:terminology_source_changelist"), action)
    assert list(Source.objects.values()) == [stored]
    added = staff.post(
        reverse("admin:terminology_source_add"), _source_form(name="INVENTED SOURCE 2")
    )
    assert added.status_code == 302
    assert Source.objects.count() == 2


# --- the loader ------------------------------------------------------------- #

SRC = {
    "name": "INVENTED SOURCE",
    "version": "",
    "licence": "test only",
    "url": "https://example.org/invented",
    "retrieved_at": "2026-01-01",
}


def _unit_row(code: str) -> dict[str, Any]:
    fields = {"ucum_code": code, "display": code}
    return {"model": "unit", "source": SRC, "fields": fields}


def _load(tmp_path: Any, factor: str = "1.5", **review: Any) -> None:
    review.setdefault("quote", f"INVENTED: multiply xb/L by {factor} to obtain xa/L.")
    fields = {
        "from_unit": "xb/L",
        "to_unit": "xa/L",
        "biomarker": None,
        "factor": factor,
        **reviewed_conversion_fields(**review),
    }
    fields = {key: value for key, value in fields.items() if value != "LEFT OUT"}
    conversion = {"model": "unit_conversion", "source": SRC, "fields": fields}
    rows = [_unit_row("xa/L"), _unit_row("xb/L"), conversion]
    (tmp_path / "c.json").write_text(json.dumps({"rows": rows}))
    call_command("seed_reference", dir=str(tmp_path))


def _nothing_stored() -> bool:
    return not (Source.objects.exists() or Unit.objects.exists())


# scenario: terminology-reference-data::a-row-without-a-quotation-is-refused
@pytest.mark.parametrize("value", ["LEFT OUT", None, "", "  ", 5])
@pytest.mark.parametrize(
    "key",
    [
        "quote",
        "origin",
        "text_sha256",
        "quote_checked_on",
        "review_tool",
        "reviewed_on",
        "review_verdict",
        "review_text",
    ],
)
def test_a_row_without_its_quotation_or_review_is_refused(
    db: None, tmp_path: Any, key: str, value: Any
) -> None:
    with pytest.raises(CommandError, match=rf"c\.json row 2: .*{key}"):
        _load(tmp_path, **{key: value})
    assert _nothing_stored()


@pytest.mark.parametrize(
    "review,message",
    [
        ({"origin": "someone"}, "origin must be"),
        ({"origin": "person"}, "origin_tool"),
        ({"origin_tool": None}, "origin_tool"),
        ({"text_sha256": "abc"}, "text_sha256"),
        ({"quote_checked_on": "yesterday"}, "quote_checked_on"),
        ({"review_verdict": "maybe"}, "review_verdict"),
        ({"review_tool": "x" * 201}, "review_tool is longer"),
        ({"resolved_by": "Test Person"}, "set together"),
        (
            {
                "resolved_by": "Test Person",
                "resolved_on": "2026-01-03",
                "resolution": "kept",
            },
            "only a contested row",
        ),
        (
            {
                "review_verdict": "contested",
                "resolved_by": "Test Person",
                "resolved_on": "soon",
                "resolution": "kept",
            },
            "resolved_on",
        ),
        (
            {
                "review_verdict": "contested",
                "resolved_by": "Test Person",
                "resolved_on": "2026-01-03",
                "resolution": "perhaps",
            },
            "resolution must be",
        ),
    ],
)
def test_a_wrong_review_is_refused(
    db: None, tmp_path: Any, review: dict[str, Any], message: str
) -> None:
    with pytest.raises(CommandError, match=rf"c\.json row 2: .*{message}"):
        _load(tmp_path, **review)
    assert _nothing_stored()


# scenario: terminology-reference-data::a-factor-that-is-not-in-the-quotation-is-refused
@pytest.mark.parametrize(
    "factor,quote",
    [
        ("0.5", "INVENTED: no number at all."),
        ("0.5", "INVENTED: multiply xb/L by 10.5 to obtain xa/L."),
        ("0.5", "INVENTED: multiply xb/L by 0.55 to obtain xa/L."),
        ("0.5", "INVENTED: multiply xb/L by 2 to obtain xa/L."),  # the inverse
        ("2", "INVENTED: multiply xb/L by 1/2 to obtain xa/L."),
    ],
)
def test_a_factor_that_is_not_in_the_quotation_is_refused(
    db: None, tmp_path: Any, factor: str, quote: str
) -> None:
    with pytest.raises(CommandError, match=r"c\.json row 2: factor .* quotation"):
        _load(tmp_path, factor, quote=quote)
    assert _nothing_stored()


@pytest.mark.parametrize(
    "number,quote",
    [
        ("18.5", "multiply by 18.5."),
        ("18.5", "(18.5)"),
        ("18.5", "factor: 18.5, see note 2"),
        ("18.5", "× 18.5"),
        ("18.5", "×18.5"),
        ("18.5", "乘以18.5。"),  # Chinese writes no space beside a number
        ("18.5", "18.5"),
        ("18", "table 2: 18"),
        ("2", "1 180 and 2"),
        ("0.5", "0.55 or 0.5"),
        ("18", "A，18"),  # the full-width comma is punctuation
        ("9.806", "9.806 and 65"),
        ("1.5", "1.5 E"),
        ("18", "表2：18"),  # a label with the full-width colon
        ("18", "18 · xb"),
        ("18", "18 and 1/2"),
    ],
)
def test_a_whole_number_is_found(number: str, quote: str) -> None:
    assert number_in_quotation(number, quote)


@pytest.mark.parametrize(
    "number,quote",
    [
        ("18", "118"),
        ("18", "180"),
        ("18", "18.5"),
        ("18", "18,5"),
        ("18", "0.18"),
        ("18", "0,18"),
        ("18", ".18"),
        ("18", "18 000"),
        ("18", "18 000"),
        ("18", "18'000"),
        ("180", "1 180"),
        ("18", "1/18"),
        ("18", "1 / 18"),
        ("18", "÷ 18"),
        ("18", "18/5"),
        ("18", "18%"),
        ("18", "18 %"),
        ("18", "18e3"),
        ("18", "18 × 10"),
        ("18", "18²"),
        ("18", "-18"),
        ("18", "10^18"),
        ("18", "B18"),
        ("1.80", "1.8"),
        ("1.8", "1.80"),
        ("1.8", "1x8"),
        ("1e3", "1e3"),
        ("+18", "+18"),
        ("9.806", "9.806 65"),
        ("9.806", "9.806 6"),
        ("9.806", "9.806'650"),
        ("65", "9.806 65"),
        ("1.5", "1.5 E+03"),
        ("1.5", "1.5 e3"),
        ("1.5", "1.5E −3"),
        ("1.5", "1.5 E + 03"),
        ("18", "1⁄18"),
        ("18", "1∕18"),
        ("18", "1／18"),
        ("18", "1 ／ 18"),
        ("18", "⅟18"),
        ("18", "18％"),
        ("18", "18．5"),
        ("18", "＋18"),
        ("18", "－18"),
        ("18", "10＾18"),
        ("18", "18·5"),
        ("18", "0·18"),
        ("5", "0·5"),
        ("18", "18⋅5"),
        ("18", "0∙18"),
        ("1.5", "1.5⋅10³"),
        ("1.5", "1.5∙10³"),
        ("1.5", "1.5 ⋅ 10³"),
        ("1.5", "1.5 X 10-3"),
        ("1.5", "1.5  ×  10-3"),
        ("18", "18½"),
        ("18", "18 ½"),
        ("1", "1½"),
        ("18", "18 1/2"),
        ("18", "18 1⁄2"),
        ("18", "½18"),
        ("18", "1:18"),
        ("18", "1 :18"),
        ("18", "1 : 18"),
        ("18", "1: 18"),
        ("18", "1∶18"),
        ("18", "1：18"),
        ("18", "18:1"),
        ("18", "18 : 1"),
        ("18", "1  /  18"),
    ],
)
def test_a_part_of_a_number_is_not_found(number: str, quote: str) -> None:
    assert not number_in_quotation(number, quote)


def test_a_valid_file_loaded_twice_leaves_identical_rows(
    db: None, tmp_path: Any
) -> None:
    _load(tmp_path)
    models = (Source, Unit, UnitConversion)
    first = [list(model.objects.order_by("pk").values()) for model in models]
    row = UnitConversion.objects.in_use().get()
    assert (row.factor, row.origin_tool) == (Decimal("1.5"), "TEST TOOL A")
    # another day: the day on which the row came into use does not move
    UnitConversion.objects.update(active_since=date(2026, 1, 9))
    first[2][0]["active_since"] = date(2026, 1, 9)
    _load(tmp_path)
    assert [list(model.objects.order_by("pk").values()) for model in models] == first


def test_a_contested_row_is_stored_and_not_used(db: None, tmp_path: Any) -> None:
    _load(tmp_path, review_verdict="contested")
    _load(tmp_path, review_verdict="contested")
    assert UnitConversion.objects.get().review_verdict == "contested"
    assert not UnitConversion.objects.in_use().exists()
    assert len(UnitConversion.objects.awaiting_resolution()) == 1


@pytest.mark.parametrize("resolution,used", [("kept", True), ("dropped", False)])
def test_a_person_keeps_or_drops_a_contested_row(
    db: None, tmp_path: Any, resolution: str, used: bool
) -> None:
    review = {
        "review_verdict": "contested",
        "resolved_by": "Test Person",
        "resolved_on": "2026-01-03",
        "resolution": resolution,
    }
    _load(tmp_path, **review)
    _load(tmp_path, **review)
    row = UnitConversion.objects.get()
    assert (row.resolved_by, row.resolved_on) == ("Test Person", date(2026, 1, 3))
    assert UnitConversion.objects.in_use().exists() is used
    assert not UnitConversion.objects.awaiting_resolution().exists()


@pytest.mark.parametrize(
    "change",
    [
        {"factor": "2.5"},
        {"quote": "INVENTED: another sentence with 1.5 in it."},
        {"review_verdict": "contested"},
        {"origin": "person", "origin_tool": None},
    ],
)
def test_a_different_row_for_a_stored_identity_is_refused(
    db: None, tmp_path: Any, change: dict[str, Any]
) -> None:
    _load(tmp_path)
    stored = list(UnitConversion.objects.values())
    with pytest.raises(CommandError, match=r"c\.json row 2: a different conversion"):
        _load(tmp_path, **change)
    assert list(UnitConversion.objects.values()) == stored
