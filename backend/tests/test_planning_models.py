# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The tables of the planner (M05 b1 part 1). Every row, interval and name is invented.

Each constraint is tried twice: through the ORM on the database of the test run, and with
plain SQL on a new SQLite file, the default database."""

import ast
import os
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from datetime import date, time
from pathlib import Path
from typing import Any

import pytest
from django.apps import apps
from django.db import IntegrityError, transaction
from django.db.models import CheckConstraint, ProtectedError
from django.test import Client
from django.urls import reverse

from accounts.models import User
from core.models import Biomarker, BiomarkerRole
from planning.models import (
    PlannerSetting,
    PreparationRequirement,
    RuleArea,
    SafetyRule,
)
from substances.models import Substance
from terminology.models import Source, Unit
from tests.reviewed import CONTESTED, RESOLVED, REVIEW

BACKEND = Path(__file__).resolve().parents[1]
DAY = date(2026, 1, 4)
USED = {"active_since": DAY, "first_active_on": DAY}
NO_REVIEW = {
    "review_verdict": "",
    "review_tool": "",
    "review_text": "",
    "reviewed_on": None,
}
MORNING = {"window_start": time(7), "window_end": time(9)}

# An id of 1 stands for the stored row; the ORM tests put the real id there.
CITED = {**REVIEW, "resolved_by": "", "source_id": 1, "biomarker_id": 1}
RULE = {**CITED, "reason": "INVENTED REASON", "substance_id": 1, "area": "us"}
CORE = {**RULE, "substance_id": None}
PREPARATION = {**CITED, "text": "INVENTED TEXT", "kind": "fasting"}

INCOMPLETE: list[dict[str, Any]] = [
    {"source_id": None},
    {"quote": ""},
    {"quote": "  "},
    {"quote": "\n\t"},
    {"quote": " \r\n\v\f 　"},
    {"text_sha256": ""},
    {"text_sha256": "  "},
    {"text_sha256": " " * 64},
    {"text_sha256": "0" * 63},
    {"quote_checked_on": None},
    {"origin": "", "origin_tool": ""},
    {"origin_tool": ""},
    {"origin_tool": "  "},
    {"origin_tool": "\n\t"},
    {"origin": "person"},
    {"review_tool": ""},
    {"review_tool": "  "},
    {"review_tool": "\n\t"},
    {"review_text": ""},
    {"review_text": "  "},
    {"review_text": "\n\t"},
    {"reviewed_on": None},
    {"review_verdict": "maybe"},
    NO_REVIEW,
    {**NO_REVIEW, "quote": "", "origin": "", "origin_tool": ""},
    {"resolved_by": "Test Person", "resolved_on": DAY},
    {**CONTESTED, **USED},
    {**RESOLVED, "resolved_by": ""},
    {**RESOLVED, "resolved_by": "  "},
    {**RESOLVED, "resolved_by": "\n\t"},
]
RULE_REFUSED: list[dict[str, Any]] = [
    *({**RULE, **broken} for broken in INCOMPLETE),
    {**RULE, "reason": ""},
    {**RULE, "reason": "  "},
    {**RULE, "reason": "\n\t"},
    {**RULE, **RESOLVED, **USED, "resolved_by": "  "},
    {**RULE, **RESOLVED, **USED, "resolved_by": "\n\t"},
    {**RULE, "interval_days_start": 11, "interval_days": 10},
    {**RULE, "interval_days_start": 0},
    {**RULE, "interval_days": 0},
    {**CORE, "interval_days_start": 5},
    {**CORE, "interval_days_start": 5, "interval_days": 10},
    {**RULE, "age_min_years": 9, "age_max_years": 9},
    {**RULE, "age_min_years": 10, "age_max_years": 9},
    {**RULE, "sex": "Q"},
    {**RULE, "sex": ""},
    {**RULE, "active_since": DAY},
    {**RULE, "area": None},
    {**RULE, "area": ""},
    {**RULE, "area": "zz"},
    {**RULE, "area": "US"},
]
RULE_ACCEPTED: list[dict[str, Any]] = [
    RULE,
    {**RULE, "quote": "\n INVENTED\tQUOTATION \n"},
    {**RULE, "origin": "person", "origin_tool": ""},
    {**RULE, **CONTESTED},
    {**RULE, **RESOLVED},
    {**RULE, **RESOLVED, **USED},
    {**RULE, "interval_days_start": 10, "interval_days": 10},
    {**RULE, "interval_days_start": 5},
    {**RULE, "interval_days": 1},
    {**CORE, "interval_days": 10},
    {**RULE, "age_min_years": 8, "age_max_years": 9},
    {**RULE, "age_min_years": 0},
    {**RULE, "age_max_years": 9},
    {**RULE, "sex": "F"},
    {**CORE, **USED},
    *({**RULE, "area": area} for area in RuleArea.values),
    {**RULE, "first_active_on": DAY},  # out of use, and it keeps its first day
]
PREPARATION_REFUSED: list[dict[str, Any]] = [
    *(
        {**PREPARATION, **broken}
        for broken in INCOMPLETE
        if "first_active_on" not in broken
    ),
    {**PREPARATION, **CONTESTED, "active_since": DAY},
    {**PREPARATION, "text": ""},
    {**PREPARATION, "text": "  "},
    {**PREPARATION, "text": "\n\t"},
    {**PREPARATION, **RESOLVED, "active_since": DAY, "resolved_by": "  "},
    {**PREPARATION, "kind": "other"},
    {**PREPARATION, **MORNING},
    {**PREPARATION, "window_end": time(9)},
    {**PREPARATION, "kind": "time_window"},
    {**PREPARATION, "kind": "time_window", "window_start": time(7)},
    {**PREPARATION, "kind": "time_window", "window_end": time(9)},
    {
        **PREPARATION,
        "kind": "time_window",
        "window_start": time(9),
        "window_end": time(9),
    },
    {**PREPARATION, "kind": "washout"},
    {**PREPARATION, "substance_id": 1},
    {**PREPARATION, "kind": "time_window", **MORNING, "substance_id": 1},
]
PREPARATION_ACCEPTED: list[dict[str, Any]] = [
    *({**PREPARATION, "kind": k} for k in ("fasting", "not_fasting", "instruction")),
    {**PREPARATION, "kind": "time_window", **MORNING},
    {**PREPARATION, "kind": "washout", "substance_id": 1},
    {**PREPARATION, "active_since": DAY},
]
TWO_IN_USE: list[tuple[str, dict[str, Any]]] = [
    ("safetyrule", {**CORE, **USED}),  # substance, age and sex empty
    ("safetyrule", {**RULE, **USED}),
    ("safetyrule", {**RULE, **USED, "age_min_years": 8, "sex": "F"}),
    ("preparationrequirement", {**PREPARATION, "active_since": DAY}),
    (
        "preparationrequirement",
        {**PREPARATION, "kind": "washout", "substance_id": 1, "active_since": DAY},
    ),
]
OTHER_IDENTITIES: list[dict[str, Any]] = [
    {"age_min_years": 0},
    {"age_min_years": 8},
    {"age_max_years": 9},
    {"sex": "F"},
    {"substance_id": None},
    *({"area": area} for area in RuleArea.values if area != "us"),
]


@pytest.fixture
def source(db: None) -> Source:
    return Source.objects.create(
        name="INVENTED SOURCE",
        licence="test only",
        url="https://example.org/invented",
        retrieved_at=date(2026, 1, 1),
    )


@pytest.fixture
def marker(source: Source) -> Biomarker:
    unit = Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source)
    return Biomarker.objects.create(
        name="Marker B",
        loinc_code="0000-A",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=source,
    )


@pytest.fixture
def substance(db: None) -> Substance:
    return Substance.objects.create(name="Substance A")


@pytest.fixture
def ids(source: Source, marker: Biomarker, substance: Substance) -> dict[str, int]:
    return {
        "source_id": source.pk,
        "biomarker_id": marker.pk,
        "substance_id": substance.pk,
    }


def _fields(row: dict[str, Any], ids: dict[str, int]) -> dict[str, Any]:
    return row | {name: pk for name, pk in ids.items() if row.get(name) is not None}


def _rule(ids: dict[str, int], **over: Any) -> SafetyRule:
    return SafetyRule.objects.create(**_fields({**RULE, **over}, ids))


# --- what the database refuses ----------------------------------------------- #


# scenario: measurement-planning::a-rule-without-a-source-or-a-review-is-refused
@pytest.mark.parametrize("row", RULE_REFUSED)
def test_the_database_refuses_a_rule(ids: dict[str, int], row: dict[str, Any]) -> None:
    """`bulk_create` skips `save()`: only the database can refuse here."""
    good = SafetyRule(**_fields(RULE, ids))
    with pytest.raises(IntegrityError), transaction.atomic():
        SafetyRule.objects.bulk_create([good, SafetyRule(**_fields(row, ids))])
    assert not SafetyRule.objects.exists()


@pytest.mark.parametrize("row", RULE_ACCEPTED)
def test_the_database_accepts_a_rule(ids: dict[str, int], row: dict[str, Any]) -> None:
    SafetyRule.objects.bulk_create([SafetyRule(**_fields(row, ids))])
    assert SafetyRule.objects.count() == 1


@pytest.mark.parametrize("row", PREPARATION_REFUSED)
def test_the_database_refuses_a_preparation(
    ids: dict[str, int], row: dict[str, Any]
) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        PreparationRequirement.objects.bulk_create(
            [PreparationRequirement(**_fields(row, ids))]
        )
    assert not PreparationRequirement.objects.exists()


@pytest.mark.parametrize("row", PREPARATION_ACCEPTED)
def test_the_database_accepts_a_preparation(
    ids: dict[str, int], row: dict[str, Any]
) -> None:
    PreparationRequirement.objects.bulk_create(
        [PreparationRequirement(**_fields(row, ids))]
    )
    assert PreparationRequirement.objects.count() == 1


@pytest.mark.django_db
def test_the_window_of_a_person_has_bounds_and_one_row() -> None:
    owner = User.objects.create_user(email="p@example.com", password="invented-pass-9")
    for days in (-1, 367):
        with pytest.raises(IntegrityError), transaction.atomic():
            PlannerSetting.objects.create(owner=owner, window_days=days)
    setting = PlannerSetting.objects.create(owner=owner, window_days=0)
    PlannerSetting.objects.filter(pk=setting.pk).update(window_days=366)
    with pytest.raises(IntegrityError), transaction.atomic():
        PlannerSetting.objects.create(owner=owner, window_days=1)


# --- one in use for an identity ---------------------------------------------- #


# scenario: measurement-planning::one-rule-per-substance-and-analyte
@pytest.mark.parametrize("table,row", TWO_IN_USE)
def test_a_second_active_row_is_refused(
    ids: dict[str, int], table: str, row: dict[str, Any]
) -> None:
    model = SafetyRule if table == "safetyrule" else PreparationRequirement
    fields = _fields(row, ids)
    model.objects.create(**fields)
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(**fields)
    model.objects.create(**{**fields, "active_since": None})  # a version not in use
    assert (model.objects.count(), model.objects.in_use().count()) == (2, 1)


@pytest.mark.parametrize("other", OTHER_IDENTITIES)
def test_another_identity_has_its_own_active_rule(
    ids: dict[str, int], other: dict[str, Any]
) -> None:
    _rule(ids, **USED)
    _rule(ids, **USED, **other)
    assert SafetyRule.objects.in_use().count() == 2


def test_a_contested_rule_waits_and_shows_only_its_identity_and_its_review(
    ids: dict[str, int],
) -> None:
    _rule(ids, **CONTESTED, age_min_years=8, interval_days=10)
    _rule(ids, **RESOLVED, sex="M")  # a person dropped it: it does not wait
    assert not SafetyRule.objects.in_use().exists()
    assert list(SafetyRule.objects.awaiting_resolution()) == [
        {
            "substance": ids["substance_id"],
            "biomarker": ids["biomarker_id"],
            "age_min_years": 8,
            "age_max_years": None,
            "sex": None,
            "area": "us",
            "review_text": "INVENTED DOUBT, test only",
        }
    ]


def test_what_a_rule_is_about_cannot_be_deleted(
    ids: dict[str, int], source: Source, marker: Biomarker, substance: Substance
) -> None:
    _rule(ids)
    for row in (source, marker, substance):
        with pytest.raises(ProtectedError):
            row.delete()


# --- a new SQLite file ------------------------------------------------------- #


@pytest.fixture(scope="module")
def sqlite_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    data_dir = tmp_path_factory.mktemp("planning")
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env["BIOHACKIT_DATA_DIR"] = str(data_dir)
    env.setdefault("SECRET_KEY", "test-only")
    done = subprocess.run(
        [sys.executable, "manage.py", "migrate", "--noinput"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert done.returncode == 0, done.stderr
    return data_dir / "biohackit.sqlite3"


@pytest.fixture
def sqlite(sqlite_file: Path) -> Iterator[sqlite3.Connection]:
    """Nothing is committed, so each test starts from the migrated file. Foreign keys are
    not enforced on this connection: only the constraints of the row are tried."""
    db = sqlite3.connect(sqlite_file)
    yield db
    db.close()


def _insert(db: sqlite3.Connection, table: str, row: dict[str, Any]) -> None:
    values = [str(v) if isinstance(v, date | time) else v for v in row.values()]
    marks = ", ".join("?" for _ in row)
    db.execute(
        f"INSERT INTO planning_{table} ({', '.join(row)}) VALUES ({marks})", values
    )


def test_a_new_database_holds_no_planning_row(sqlite: sqlite3.Connection) -> None:
    for table in ("safetyrule", "preparationrequirement", "plannersetting"):
        rows = sqlite.execute(f"SELECT count(*) FROM planning_{table}").fetchone()
        assert rows == (0,), table


# scenario: measurement-planning::a-rule-without-a-source-or-a-review-is-refused
@pytest.mark.parametrize(
    "table,refused,accepted",
    [
        ("safetyrule", RULE_REFUSED, RULE_ACCEPTED),
        ("preparationrequirement", PREPARATION_REFUSED, PREPARATION_ACCEPTED),
        (
            "plannersetting",
            [{"owner_id": 1, "window_days": days} for days in (-1, 367)],
            [{"owner_id": 1, "window_days": 0}, {"owner_id": 2, "window_days": 366}],
        ),
    ],
)
def test_sqlite_refuses_and_accepts_the_same_rows(
    sqlite: sqlite3.Connection,
    table: str,
    refused: list[dict[str, Any]],
    accepted: list[dict[str, Any]],
) -> None:
    said = set()
    for row in refused:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK|NOT NULL") as refusal:
            _insert(sqlite, table, row)
        said.add(str(refusal.value).removeprefix("CHECK constraint failed: "))
    constraints = apps.get_model("planning", table)._meta.constraints
    checks = {c.name for c in constraints if isinstance(c, CheckConstraint)}
    assert checks <= said  # each one refuses a row that those before it accept
    for row in accepted:
        _insert(sqlite, table, row)
        sqlite.execute(f"DELETE FROM planning_{table}")


# scenario: measurement-planning::one-rule-per-substance-and-analyte
@pytest.mark.parametrize("table,row", TWO_IN_USE)
def test_sqlite_refuses_a_second_active_row(
    sqlite: sqlite3.Connection, table: str, row: dict[str, Any]
) -> None:
    _insert(sqlite, table, row)
    with pytest.raises(sqlite3.IntegrityError, match="one_in_use"):
        _insert(sqlite, table, row)
    _insert(sqlite, table, {**row, "active_since": None})


@pytest.mark.parametrize("other", OTHER_IDENTITIES)
def test_sqlite_accepts_another_identity(
    sqlite: sqlite3.Connection, other: dict[str, Any]
) -> None:
    _insert(sqlite, "safetyrule", {**RULE, **USED})
    _insert(sqlite, "safetyrule", {**RULE, **USED, **other})


# --- the admin --------------------------------------------------------------- #


@pytest.fixture
def staff(db: None) -> Client:
    web = Client()
    web.force_login(
        User.objects.create_superuser(email="s@example.com", password="invented-pass-9")
    )
    return web


@pytest.mark.parametrize("model", [SafetyRule, PreparationRequirement])
def test_the_admin_shows_a_row_and_changes_none(
    staff: Client, ids: dict[str, int], model: Any
) -> None:
    fields = RULE if model is SafetyRule else PREPARATION
    row = model.objects.create(**_fields(fields, ids))
    stored = list(model.objects.values())
    name = f"admin:planning_{model._meta.model_name}"
    change = reverse(f"{name}_change", args=[row.pk])
    page = staff.get(change)
    assert page.status_code == 200
    assert "INVENTED QUOTATION" in page.content.decode()
    assert "Marker B" in staff.get(reverse(f"{name}_changelist")).content.decode()
    assert staff.post(change, {"quote": "changed"}).status_code == 403
    assert staff.post(reverse(f"{name}_add"), {}).status_code == 403
    delete = reverse(f"{name}_delete", args=[row.pk])
    assert staff.post(delete, {"post": "yes"}).status_code == 403
    action = {"action": "delete_selected", "_selected_action": [row.pk], "post": "yes"}
    staff.post(reverse(f"{name}_changelist"), action)
    assert list(model.objects.values()) == stored


@pytest.mark.parametrize("model", [SafetyRule, PreparationRequirement])
def test_the_admin_locks_a_source_that_a_planning_row_cites(
    staff: Client, ids: dict[str, int], model: Any
) -> None:
    change = reverse("admin:terminology_source_change", args=[ids["source_id"]])
    delete = reverse("admin:terminology_source_delete", args=[ids["source_id"]])
    form = {
        "name": "INVENTED SOURCE",
        "version": "",
        "licence": "test only",
        "url": "https://example.org/other",
        "retrieved_at": "2026-01-01",
    }
    assert staff.post(change, form).status_code == 302  # not cited yet
    model.objects.create(**_fields(RULE if model is SafetyRule else PREPARATION, ids))
    again = {**form, "url": "https://example.org/third"}
    assert staff.post(change, again).status_code == 403
    assert staff.post(delete, {"post": "yes"}).status_code == 403
    assert Source.objects.get().url == "https://example.org/other"


# --- the layers -------------------------------------------------------------- #


def _imported(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.add(node.module.split(".")[0])
    return found


def test_no_app_below_the_planner_imports_it() -> None:
    assert "terminology" in _imported(BACKEND / "planning" / "models.py")
    for app in ("protocols", "core", "substances", "terminology"):
        paths = list((BACKEND / app).rglob("*.py"))
        assert paths
        assert [p.name for p in paths if "planning" in _imported(p)] == []
