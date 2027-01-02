# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`seed_reference` reads monitoring rules and preparations (M05 b2 part 2). Every name,
code, number, text and source is invented; the catalog entries are those of test_catalog.
What a single row may hold is tested in test_planning_seed_rules.py."""

import ast
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone
from rest_framework.test import APIClient

import terminology
from accounts.models import User
from catalog.linking import link_entries
from catalog.models import Entry
from core.models import Biomarker
from planning.models import PreparationRequirement, SafetyRule
from planning.seed_rules import PREPARATION, RULE, SEED_HANDLERS
from terminology import seed_registry
from terminology.first_set import FIRST_SET_FILE, LEFT_OUT_FILE
from terminology.models import Source
from tests.test_catalog import MARKERS, markdown, review
from tests.test_catalog import load as load_catalog
from tests.test_demo_catalog_links import one_entry
from tests.test_planning_inputs import DAY, NOON, marker
from tests.test_planning_seed_rules import (
    CONTESTED,
    DROPPED,
    KEPT,
    OWN_PREPARATION,
    OWN_RULE,
    QUOTE,
    WASHOUT,
    _whole,
)
from tests.test_seed_reference import invented_set, unit, write  # noqa: F401

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("invented_set")]

Row = dict[str, Any]
OUTSIDE = "https://example.org/invented"
ALPHA = "https://evipedia.ai/alpha"
WITHOUT_RULE = "substances without a rule: "


def row(model: str, url: str = OUTSIDE, **over: Any) -> Row:
    own = OWN_RULE if model == RULE else OWN_PREPARATION
    source = {
        "name": f"INVENTED SOURCE {url}",
        "version": "",
        "licence": "test only",
        "url": url,
        "retrieved_at": "2026-01-01",
    }
    fields = _whole(own, **over)
    if fields["substance"] == "substance-a":
        fields["substance"] = "alpha"
    return {"model": model, "source": source, "fields": fields}


@pytest.fixture
def catalog(monkeypatch: pytest.MonkeyPatch) -> None:
    """Marker 0000-A and three live linked entries: alpha, beta and gamma."""
    monkeypatch.setattr(timezone, "now", lambda: NOON)
    marker()
    load_catalog(review("alpha"), review("beta"), review("gamma"))
    link_entries()


def run(folder: Path) -> None:
    call_command("seed_reference", dir=str(folder))


def stored() -> tuple[list[Row], list[Row]]:
    return (
        list(SafetyRule.objects.order_by("pk").values()),
        list(PreparationRequirement.objects.order_by("pk").values()),
    )


def refusal(folder: Path) -> str:
    """The error of a run that leaves no rule, preparation or source of the file."""
    before = Source.objects.count()
    with pytest.raises(CommandError) as error:
        run(folder)
    assert stored() == ([], [])
    assert Source.objects.count() == before
    return str(error.value)


# --- the registry ----------------------------------------------------------------------- #


def test_a_seed_model_has_one_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    assert seed_registry.models() == [PREPARATION, RULE]
    monkeypatch.setattr(seed_registry, "_handlers", {})
    rule, other = SEED_HANDLERS[RULE], SEED_HANDLERS[PREPARATION]
    seed_registry.register(RULE, rule)
    seed_registry.register(RULE, rule)
    with pytest.raises(ValueError, match="'safety_rule' already has another handler"):
        seed_registry.register(RULE, other)
    assert seed_registry.handler_for(RULE) is rule


def names_planning(code: str) -> bool:
    """True if the code imports `planning`, also by a name in a string."""
    names: list[str] = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names.append(node.module or "")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            names.append(node.value)
    return any(name.split(".")[0] == "planning" for name in names)


def test_terminology_never_imports_planning() -> None:
    modules = sorted(Path(terminology.__file__).parent.rglob("*.py"))
    assert "seed_registry.py" in {path.name for path in modules}
    found = [p.name for p in modules if names_planning(p.read_text(encoding="utf-8"))]
    assert found == []


@pytest.mark.parametrize(
    "planted",
    [
        "import planning",
        "def f():\n    from planning.models import SafetyRule",
        "import planning.seed_rules as rules",
        "import_module('planning.seed_rules')",
        "apps.get_model('planning', 'SafetyRule')",
    ],
)
def test_the_scan_sees_a_planted_import(planted: str) -> None:
    assert names_planning(planted)


# --- loading ---------------------------------------------------------------------------- #


# scenario: terminology-reference-data::loading-twice-changes-nothing
def test_a_rule_and_a_preparation_load_once(
    catalog: None,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write(tmp_path, "rules.json", [row(RULE), row(PREPARATION)])
    run(tmp_path)
    lines = capsys.readouterr().out.splitlines()
    assert {
        "safety_rule: created 1, updated 0",
        "preparation_requirement: created 1, updated 0",
    } <= set(lines)
    first = stored()
    [rule], [preparation] = first
    assert rule["substance_id"] == Entry.objects.get(slug="alpha").substance_id
    assert (rule["interval_days"], rule["active_since"]) == (150, DAY)
    assert (rule["first_active_on"], preparation["active_since"]) == (DAY, DAY)

    monkeypatch.setattr(timezone, "now", lambda: NOON.replace(month=7))
    run(tmp_path)
    again = capsys.readouterr().out.splitlines()
    assert {
        "safety_rule: created 0, updated 1",
        "preparation_requirement: created 0, updated 1",
    } <= set(again)
    assert stored() == first


# scenario: terminology-reference-data::a-row-without-a-quotation-is-refused
@pytest.mark.parametrize("name", ["quote", "origin", "interval", "review_verdict"])
def test_a_missing_field_refuses_the_whole_file(
    catalog: None, tmp_path: Path, name: str
) -> None:
    broken = row(RULE)
    del broken["fields"][name]
    write(tmp_path, "rules.json", [row(PREPARATION), broken])
    assert refusal(tmp_path) == (f"rules.json row 1: unknown or missing fields: {name}")


# scenario: measurement-planning::a-rule-without-an-area-is-refused
def test_a_rule_without_an_area_refuses_the_whole_file(
    catalog: None, tmp_path: Path
) -> None:
    without = row(RULE)
    del without["fields"]["area"]
    write(tmp_path, "rules.json", [row(PREPARATION), without])
    assert refusal(tmp_path) == "rules.json row 1: unknown or missing fields: area"
    write(tmp_path, "rules.json", [row(RULE), row(RULE, area="zz")])
    assert refusal(tmp_path).startswith("rules.json row 1: fields.area must be one of")


# scenario: measurement-planning::one-rule-per-substance-and-analyte
def test_a_second_rule_of_the_same_area_refuses_the_whole_file(
    catalog: None, tmp_path: Path
) -> None:
    second = row(RULE, interval=None)
    write(tmp_path, "rules.json", [row(RULE), second])
    message = refusal(tmp_path)
    assert message.startswith("rules.json row 1: a different row with the same")
    assert "area" in message
    second["fields"]["area"] = "eu"
    write(tmp_path, "rules.json", [row(RULE), second])
    run(tmp_path)
    assert SafetyRule.objects.in_use().count() == 2


# scenario: terminology-reference-data::a-row-without-a-quotation-is-refused
@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"source": None}, "missing source"),
        ({"source": {**row(RULE)["source"], "url": " "}}, "missing source.url"),
        ({"source": {**row(RULE)["source"], "url": "TBD"}}, "invalid source.url"),
        ({"fields": None}, "missing fields"),
        (row(RULE, quote=""), "fields.quote must be a non-blank string"),
        (row(RULE, biomarker="0000-Z"), "fields.biomarker: '0000-Z' does not exist"),
        (row(RULE, substance="x"), "fields.substance: no live catalog entry 'x'"),
    ],
)
def test_a_row_is_refused_with_its_file_row_and_field(
    catalog: None, tmp_path: Path, change: Row, said: str
) -> None:
    write(tmp_path, "rules.json", [row(PREPARATION), {**row(RULE), **change}])
    assert refusal(tmp_path) == f"rules.json row 1: {said}"


def analyte() -> Row:
    fields = {
        "analyte": "Marker B",
        "loinc_code": "0000-B",
        "name": "Marker B",
        "long_name": "INVENTED long name",
        "unit": "tfx1",
    }
    return {**unit("tfx1"), "model": "biomarker", "fields": fields}


def test_files_with_rules_load_after_the_analytes(
    catalog: None, tmp_path: Path
) -> None:
    write(tmp_path, "safety_rules.json", [row(RULE, biomarker="0000-B")])
    write(tmp_path, "second_analytes.json", [unit("tfx1"), analyte()])
    run(tmp_path)
    assert SafetyRule.objects.get().biomarker.loinc_code == "0000-B"


def test_a_file_that_cannot_be_read_still_stops_the_run_in_its_turn(
    catalog: None, tmp_path: Path
) -> None:
    write(tmp_path, "a.json", [unit("tfx1"), analyte()])
    (tmp_path / "b.json").write_text("{")
    write(tmp_path, "a_rules.json", [row(RULE)])
    with pytest.raises(CommandError, match="b.json: cannot read JSON"):
        run(tmp_path)
    assert Biomarker.objects.filter(loinc_code="0000-B").exists()
    assert stored() == ([], [])


def test_the_committed_files_hold_no_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """True until task r1 adds reviewed rows."""
    monkeypatch.setattr("terminology.first_set.FIRST_SET_FILE", FIRST_SET_FILE)
    monkeypatch.setattr("terminology.first_set.LEFT_OUT_FILE", LEFT_OUT_FILE)
    call_command("seed_reference")
    assert Biomarker.objects.exists()
    assert stored() == ([], [])


# --- the quotation, again --------------------------------------------------------------- #


def in_a_section(slug: str = "alpha") -> Row:
    """A review whose monitoring section holds QUOTE, on two lines."""
    words = QUOTE.replace(" at first", "\nat first")
    return review(slug, markdown=markdown(markers=f"{MARKERS}\n{words}\n"))


# scenario: terminology-reference-data::a-quotation-that-is-not-in-the-source-is-refused
@pytest.mark.parametrize("model", [RULE, PREPARATION])
def test_a_quotation_that_the_stored_entry_lacks_is_refused(
    catalog: None, tmp_path: Path, model: str
) -> None:
    write(tmp_path, "rules.json", [row(PREPARATION), row(model, ALPHA)])
    message = refusal(tmp_path)
    assert message.startswith("rules.json row 1: fields.quote is not in the stored")
    assert ALPHA in message


@pytest.mark.parametrize(
    "holding", [in_a_section(), review("alpha", conclusion=f"Words. {QUOTE} Words.")]
)
def test_a_quotation_that_the_stored_entry_holds_is_accepted(
    catalog: None, tmp_path: Path, holding: Row
) -> None:
    load_catalog(holding, review("beta"), review("gamma"))
    write(tmp_path, "rules.json", [row(RULE, ALPHA)])
    run(tmp_path)
    assert SafetyRule.objects.in_use().get().source.url == ALPHA


@pytest.mark.parametrize(
    "url",
    [
        "http://evipedia.ai/alpha",
        "https://evipedia.ai/alpha/",
        "https://Evipedia.ai/alpha",
        "https://evipedia.ai/alpha#monitoring",
        "https://evipedia.ai/alpha?from=chat",
    ],
)
def test_another_way_to_write_the_address_does_not_avoid_the_check(
    catalog: None, tmp_path: Path, url: str
) -> None:
    write(tmp_path, "rules.json", [row(RULE, url)])
    assert "fields.quote is not in the stored text" in refusal(tmp_path)


def test_words_of_another_entry_or_of_two_sections_do_not_count(
    catalog: None, tmp_path: Path
) -> None:
    first, second = QUOTE.split(" at first")
    split = review(
        "alpha",
        conclusion=f"at first{second}",
        markdown=markdown(markers=f"{MARKERS}\n{first}"),
    )
    load_catalog(split, in_a_section("beta"), review("gamma"))
    write(tmp_path, "rules.json", [row(RULE, ALPHA)])
    assert "fields.quote is not in the stored text" in refusal(tmp_path)


def test_a_review_that_changed_later_still_answers_with_its_old_version(
    catalog: None, tmp_path: Path
) -> None:
    others = review("beta"), review("gamma")
    load_catalog(in_a_section(), *others)
    write(tmp_path, "rules.json", [row(RULE, ALPHA)])
    run(tmp_path)
    before = stored()
    load_catalog(review("alpha", conclusion="Other invented words."), *others)
    run(tmp_path)
    assert stored() == before


def test_a_source_outside_the_catalog_relies_on_the_file(
    catalog: None, tmp_path: Path
) -> None:
    write(tmp_path, "rules.json", [row(RULE, "https://evipedia.ai/alphabet")])
    run(tmp_path)
    [rule], _ = stored()
    assert rule["text_sha256"] == "0" * 64
    assert rule["quote_checked_on"].isoformat() == "2026-01-01"


# --- the report ------------------------------------------------------------------------- #


def without_rule(folder: Path, capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    run(folder)
    lines = capsys.readouterr().out.splitlines()
    [line] = [line for line in lines if line.startswith(WITHOUT_RULE)]
    return line.removeprefix(WITHOUT_RULE)


ALL_THREE = "3 (Substance A; Substance D; Substance E)"


# scenario: terminology-reference-data::a-substance-without-a-rule-is-in-the-report
@pytest.mark.parametrize(
    ("rows", "named"),
    [
        ([], ALL_THREE),
        ([row(RULE)], "2 (Substance D; Substance E)"),
        ([row(RULE, **KEPT)], "2 (Substance D; Substance E)"),
        ([row(RULE, **CONTESTED)], ALL_THREE),
        ([row(RULE, **DROPPED)], ALL_THREE),
        ([row(RULE, substance=None)], ALL_THREE),
        ([row(PREPARATION, **WASHOUT)], ALL_THREE),
        (
            [
                row(RULE, **CONTESTED),
                row(RULE, substance="beta"),
                row(RULE, substance="gamma", **DROPPED),
            ],
            "2 (Substance A; Substance E)",
        ),
    ],
)
def test_only_a_rule_in_use_takes_a_substance_out_of_the_report(
    catalog: None,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    rows: list[Row],
    named: str,
) -> None:
    write(tmp_path, "rules.json", rows)
    assert without_rule(tmp_path, capsys) == named
    assert sum(len(table) for table in stored()) == len(rows)


def test_the_rule_of_a_withdrawn_entry_does_not_count(
    catalog: None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, "rules.json", [row(RULE)])
    run(tmp_path)
    write(tmp_path, "rules.json", [])
    Entry.objects.filter(slug="alpha").update(state="withdrawn")
    assert without_rule(tmp_path, capsys) == ALL_THREE


# scenario: terminology-reference-data::loading-twice-changes-nothing
def test_an_unchanged_file_still_loads_after_its_entry_is_withdrawn(
    catalog: None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    others = review("beta"), review("gamma")
    load_catalog(in_a_section(), *others)
    rows = [row(RULE, ALPHA), row(PREPARATION, **WASHOUT)]
    write(tmp_path, "rules.json", rows)
    assert without_rule(tmp_path, capsys) == "2 (Substance D; Substance E)"
    before = stored()
    assert [len(table) for table in before] == [1, 1]

    load_catalog(*others, accept_withdrawals=True)
    assert Entry.objects.get(slug="alpha").state == "withdrawn"
    assert without_rule(tmp_path, capsys) == ALL_THREE
    assert stored() == before

    write(tmp_path, "rules.json", [*rows, row(RULE, ALPHA, sex="F")])
    with pytest.raises(CommandError, match="row 2: .* no live catalog entry 'alpha'"):
        run(tmp_path)
    assert stored() == before


# --- the demo --------------------------------------------------------------------------- #


def plan() -> Row:
    client = APIClient()
    client.force_authenticate(User.objects.get(username="self-tracker"))
    response = client.get("/api/planner/plan/")
    assert response.status_code == 200, response.content
    body: Row = response.json()
    return body


def test_a_loaded_rule_is_in_the_plan_of_a_demo_persona(
    tmp_path: Path, settings: Any
) -> None:
    """The invented persona takes Substance A, which is the entry alpha."""
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    load_catalog(in_a_section())
    link_entries()
    call_command("load_demo", personas=str(one_entry(tmp_path)))
    run(tmp_path)
    assert "no_safety_rules" in [gap["code"] for gap in plan()["gaps"]]

    weeks = {"number": "2", "to": None, "unit": "weeks"}
    european = row(RULE, biomarker="9999-1", area="eu", interval=weeks)
    american = row(RULE, ALPHA, biomarker="9999-1")
    write(tmp_path, "rules.json", [american, european])
    run(tmp_path)
    body = plan()
    assert "no_safety_rules" not in [gap["code"] for gap in body["gaps"]]
    [item] = body["items"]
    assert item["analyte"]["loinc_code"] == "9999-1"
    found = {reason["rule"]["area"]: reason for reason in item["reasons"]}
    assert {area: r["interval_days"] for area, r in found.items()} == {
        "us": 150,
        "eu": 14,
    }
    reason = found["us"]
    assert reason["rule"]["reason"] == "INVENTED REASON"
    assert reason["rule"]["quote"] == QUOTE
    assert reason["rule"]["source"]["url"] == ALPHA
