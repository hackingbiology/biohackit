# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests for the software landscape validator (tools/landscape/validate.py).

Every entry here is synthetic and lives in tmp_path only: "Fictional Tracker" is not a product,
and its example.org URLs and quotations are made up for the test. The schema and the taxonomy are
the real files of data/landscape, copied into tmp_path.
"""

import ast
import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "landscape" / "validate.py"
DATA = REPO / "data" / "landscape"
_spec = importlib.util.spec_from_file_location("landscape_validate", SCRIPT)
assert _spec is not None and _spec.loader is not None
validate = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = validate
_spec.loader.exec_module(validate)

SEGMENT = "consumer-tracker"
EVIDENCE = {
    "url": "https://example.org/fictional-tracker/docs",
    "fetched": "2026-11-29",
    "quote": "Synthetic quotation used only by the test suite.",
}
UNKNOWN = {"value": "unknown"}


def synthetic_entry(entry_id: str = "fictional-tracker") -> dict[str, Any]:
    """A valid entry of a product that does not exist; every facet is `unknown`."""
    return {
        "id": entry_id,
        "name": "Fictional Tracker",
        "kind": "product",
        "segment": SEGMENT,
        "taxonomy_version": "1.0.0",
        "facets": {
            "licence": dict(UNKNOWN),
            "code_openness": dict(UNKNOWN),
            "data_openness": dict(UNKNOWN),
            "hosting_model": [dict(UNKNOWN)],
            "data_types": [dict(UNKNOWN)],
            "standards_supported": [dict(UNKNOWN)],
            "export": dict(UNKNOWN),
            "api": dict(UNKNOWN),
            "pricing_model": dict(UNKNOWN),
            "target_user": dict(UNKNOWN),
            "maintenance": {
                "last_release": dict(UNKNOWN),
                "commit_activity": dict(UNKNOWN),
                "maintainers": dict(UNKNOWN),
            },
            "privacy_posture": dict(UNKNOWN),
            "ai_use": dict(UNKNOWN),
            "reuse_decision": dict(UNKNOWN),
        },
        "features": {},
    }


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    root = tmp_path / "landscape"
    (root / "schema").mkdir(parents=True)
    shutil.copy(DATA / "taxonomy.json", root / "taxonomy.json")
    shutil.copy(
        DATA / "schema" / "entry.schema.json", root / "schema" / "entry.schema.json"
    )
    return root


def write_entry(
    dataset: Path, entry: object, folder: str = SEGMENT, name: str = ""
) -> Path:
    target = dataset / "entries" / folder
    target.mkdir(parents=True, exist_ok=True)
    file_name = name or f"{entry['id']}.json"  # type: ignore[index]
    path = target / file_name
    path.write_text(json.dumps(entry), encoding="utf-8")
    return path


def run(dataset: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = validate.main(["--dataset", str(dataset)])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def edit_schema(dataset: Path, change: Any) -> None:
    path = dataset / "schema" / "entry.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    change(schema)
    path.write_text(json.dumps(schema), encoding="utf-8")


# --- the three scenarios ---------------------------------------------------------------------


@pytest.mark.parametrize("value", ["yes", "partial", "no"])
@pytest.mark.parametrize("missing", ["url", "fetched", "quote"])
def test_claim_without_evidence_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str], value: str, missing: str
) -> None:
    # scenario: software-landscape::a-claim-without-evidence-is-refused
    entry = synthetic_entry()
    cell = {"value": value, **EVIDENCE}
    del cell[missing]
    entry["features"]["open-source"] = cell
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    assert (
        f"entry 'fictional-tracker': feature 'open-source': missing '{missing}'" in out
    )


@pytest.mark.parametrize("value", ["yes", "partial", "no"])
def test_claim_with_no_evidence_at_all_names_entry_and_feature(
    dataset: Path, capsys: pytest.CaptureFixture[str], value: str
) -> None:
    # scenario: software-landscape::a-claim-without-evidence-is-refused
    entry = synthetic_entry()
    entry["features"]["self-hosting"] = {"value": value}
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    lines = [line for line in out.splitlines() if "feature 'self-hosting'" in line]
    assert len(lines) == 3
    assert all("entry 'fictional-tracker'" in line for line in lines)
    assert "1 entry file(s), 3 finding(s)" in out


@pytest.mark.parametrize("blank", [" ", "\t\n", " "])
def test_claim_with_a_blank_quotation_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str], blank: str
) -> None:
    # scenario: software-landscape::a-claim-without-evidence-is-refused
    entry = synthetic_entry()
    entry["features"]["open-source"] = {"value": "yes", **EVIDENCE, "quote": blank}
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    assert (
        "entry 'fictional-tracker': feature 'open-source': quote: must not be blank"
        in out
    )
    assert "1 entry file(s), 1 finding(s)" in out


def test_blank_quotation_or_value_of_a_facet_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: software-landscape::a-claim-without-evidence-is-refused
    entry = synthetic_entry()
    entry["facets"]["licence"] = {"value": "MIT", **EVIDENCE, "quote": " "}
    entry["facets"]["data_types"] = [{"value": "  ", **EVIDENCE}]
    entry["facets"]["maintenance"]["maintainers"] = {
        "value": "3",
        **EVIDENCE,
        "quote": "\n",
    }
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    assert "facets.licence.quote: must not be blank" in out
    assert "facets.data_types.0.value: must not be blank" in out
    assert "facets.maintenance.maintainers.quote: must not be blank" in out
    assert "1 entry file(s), 3 finding(s)" in out


def test_unknown_is_allowed_without_evidence(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: software-landscape::unknown-is-allowed-without-evidence
    entry = synthetic_entry()
    entry["features"]["open-source"] = {"value": "unknown"}
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 0
    assert "1 entry file(s), 0 finding(s)" in out


def test_unknown_taxonomy_id_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: software-landscape::unknown-taxonomy-id-is-refused
    entry = synthetic_entry()
    entry["features"]["made-up-feature"] = {"value": "unknown"}
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    assert "feature 'made-up-feature': id is not in taxonomy.json" in out
    assert "entry 'fictional-tracker'" in out


def test_id_of_a_capability_is_not_a_feature_id(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # scenario: software-landscape::unknown-taxonomy-id-is-refused
    entry = synthetic_entry()
    entry["features"]["openness"] = {"value": "unknown"}
    write_entry(dataset, entry)
    code, out = run(dataset, capsys)
    assert code == 1
    assert (
        "feature 'openness': id is a capability in taxonomy.json, not a feature" in out
    )


# --- accepted datasets -----------------------------------------------------------------------


def test_current_dataset_is_valid(capsys: pytest.CaptureFixture[str]) -> None:
    assert validate.main([]) == 0
    assert "0 finding(s)" in capsys.readouterr().out


def test_no_entries_is_valid(dataset: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(dataset, capsys) == (0, "landscape: 0 entry file(s), 0 finding(s)\n")


def test_entry_with_full_evidence_is_accepted(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = synthetic_entry()
    entry["aka"] = ["Fictional Tracker Pro"]
    entry["homepage"] = "https://example.org/fictional-tracker"
    entry["features"] = {
        "open-source": {"value": "yes", **EVIDENCE},
        "self-hosting": {"value": "partial", **EVIDENCE},
        "open-data": {"value": "no", **EVIDENCE},
        "n-of-1-study": {
            "value": "unverified-legacy",
            "legacy_value": "yes",
            **EVIDENCE,
        },
    }
    entry["facets"]["licence"] = {"value": "AGPL-3.0-only", **EVIDENCE}
    entry["facets"]["code_openness"] = {"value": "yes", **EVIDENCE}
    entry["facets"]["hosting_model"] = [
        {"value": "saas", **EVIDENCE},
        {"value": "self-hosted", **EVIDENCE},
    ]
    entry["facets"]["reuse_decision"] = {
        "value": "watch",
        "scan": "docs/ecosystem/m00-synthetic.md",
        "decided": "2026-11-29",
    }
    write_entry(dataset, entry)
    assert run(dataset, capsys) == (0, "landscape: 1 entry file(s), 0 finding(s)\n")


# --- placement, ids and files ----------------------------------------------------------------


def test_duplicate_entry_id_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_entry(dataset, synthetic_entry())
    other = synthetic_entry()
    other["segment"] = "sleep"
    write_entry(dataset, other, folder="sleep")
    code, out = run(dataset, capsys)
    assert code == 1
    assert (
        "sleep/fictional-tracker.json: entry 'fictional-tracker': duplicate entry id, "
        "already used by consumer-tracker/fictional-tracker.json"
    ) in out
    assert "2 entry file(s), 1 finding(s)" in out


def test_entry_in_the_wrong_segment_folder_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_entry(dataset, synthetic_entry(), folder="sleep")
    code, out = run(dataset, capsys)
    assert code == 1
    assert "segment 'consumer-tracker' does not match its folder 'sleep'" in out
    assert "1 finding(s)" in out


def test_folder_outside_the_fixed_list_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = synthetic_entry()
    entry["segment"] = "made-up-segment"
    write_entry(dataset, entry, folder="made-up-segment")
    code, out = run(dataset, capsys)
    assert code == 1
    assert "folder 'made-up-segment' is not one of the fixed segment folders" in out
    assert 'segment: value "made-up-segment" is not one of' in out


def test_file_name_must_be_the_entry_id(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_entry(dataset, synthetic_entry(), name="other-name.json")
    code, out = run(dataset, capsys)
    assert code == 1
    assert "the file must be named 'fictional-tracker.json'" in out


def test_malformed_json_file_is_refused_and_named(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = dataset / "entries" / SEGMENT
    folder.mkdir(parents=True)
    (folder / "broken.json").write_text('{"id": "broken",', encoding="utf-8")
    write_entry(dataset, synthetic_entry())
    code, out = run(dataset, capsys)
    assert code == 1
    assert "consumer-tracker/broken.json: not readable as JSON" in out
    assert "2 entry file(s), 1 finding(s)" in out


def test_repeated_key_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = json.dumps(synthetic_entry()).replace(
        '"features": {}',
        '"features": {"open-source": {"value": "unknown"}, "open-source": {"value": "unknown"}}',
    )
    folder = dataset / "entries" / SEGMENT
    folder.mkdir(parents=True)
    (folder / "fictional-tracker.json").write_text(text, encoding="utf-8")
    code, out = run(dataset, capsys)
    assert code == 1
    assert "not readable as JSON: repeated key(s): open-source" in out


def test_entry_that_is_not_an_object_is_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_entry(dataset, ["not", "an", "entry"], name="list.json")
    code, out = run(dataset, capsys)
    assert code == 1
    assert "consumer-tracker/list.json: entry: must be of type object" in out


def test_stray_files_under_entries_are_refused(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_entry(dataset, synthetic_entry())
    (dataset / "entries" / "loose.json").write_text("{}", encoding="utf-8")
    (dataset / "entries" / SEGMENT / "notes.txt").write_text("x", encoding="utf-8")
    (dataset / "entries" / SEGMENT / "nested").mkdir()
    code, out = run(dataset, capsys)
    assert code == 1
    assert "loose.json: an entry file must be inside a segment folder" in out
    assert (
        "consumer-tracker/notes.txt: a segment folder holds only <id>.json files" in out
    )
    assert "consumer-tracker/nested: a segment folder holds only <id>.json files" in out
    assert "1 entry file(s), 3 finding(s)" in out


# --- schema rules ----------------------------------------------------------------------------


def refused(
    dataset: Path, capsys: pytest.CaptureFixture[str], entry: dict[str, Any]
) -> str:
    write_entry(dataset, entry, name="fictional-tracker.json")
    code, out = run(dataset, capsys)
    assert code == 1, out
    return out


def test_missing_and_extra_properties(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = synthetic_entry()
    del entry["kind"]
    del entry["facets"]["api"]
    entry["rating"] = 5
    out = refused(dataset, capsys, entry)
    assert "entry 'fictional-tracker': entry: missing 'kind'" in out
    assert "facets: missing 'api'" in out
    assert "entry: property 'rating' is not allowed" in out
    assert "3 finding(s)" in out


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("id", "Fictional_Tracker", "does not match the pattern"),
        ("id", "fictional-tracker\n", "does not match the pattern"),
        ("name", "", "name: must have at least 1 character(s)"),
        ("name", 7, "name: must be of type string"),
        ("kind", "gadget", 'kind: value "gadget" is not one of'),
        (
            "taxonomy_version",
            "1.0",
            'taxonomy_version: "1.0" does not match the pattern',
        ),
        ("aka", ["Same", "Same"], "aka: items must be unique"),
        ("aka", "Same", "aka: must be of type array"),
        ("homepage", "ftp://example.org/x", "does not match the pattern ^https?://"),
        ("homepage", "https://", 'homepage: "https://" is not a valid uri'),
        ("homepage", "https://example.org/a b", "is not a valid uri"),
        ("homepage", "https://[example.org", "is not a valid uri"),
    ],
)
def test_top_level_values(
    dataset: Path,
    capsys: pytest.CaptureFixture[str],
    field: str,
    value: object,
    message: str,
) -> None:
    entry = synthetic_entry()
    entry[field] = value
    assert message in refused(dataset, capsys, entry)


@pytest.mark.parametrize(
    ("cell", "message"),
    [
        (
            {"value": "maybe"},
            "feature 'open-source': value: value \"maybe\" is not one of",
        ),
        (
            {"value": "yes", **EVIDENCE, "fetched": "2026-02-30"},
            'fetched: "2026-02-30" is not',
        ),
        (
            {"value": "yes", **EVIDENCE, "fetched": "29/11/2026"},
            "does not match the pattern",
        ),
        (
            {"value": "yes", **EVIDENCE, "quote": ""},
            "quote: must have at least 1 character(s)",
        ),
        (
            {"value": "yes", **EVIDENCE, "url": "example.org"},
            'url: "example.org" does not match',
        ),
        (
            {"value": "yes", **EVIDENCE, "legacy_value": "yes"},
            "'legacy_value' is not allowed here",
        ),
        ({"value": "unverified-legacy", **EVIDENCE}, "missing 'legacy_value'"),
        ({"value": "unverified-legacy", "legacy_value": "yes"}, "missing 'quote'"),
        ({"value": "unknown", "note": "x"}, "property 'note' is not allowed"),
        ({}, "feature 'open-source': missing 'value'"),
        ("yes", "feature 'open-source': must be of type object"),
    ],
)
def test_feature_cells(
    dataset: Path, capsys: pytest.CaptureFixture[str], cell: object, message: str
) -> None:
    entry = synthetic_entry()
    entry["features"]["open-source"] = cell
    out = refused(dataset, capsys, entry)
    assert message in out
    assert "entry 'fictional-tracker': feature 'open-source'" in out


def test_feature_key_must_be_a_slug(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = synthetic_entry()
    entry["features"]["Open Source"] = dict(UNKNOWN)
    out = refused(dataset, capsys, entry)
    assert "feature 'Open Source': property name: \"Open Source\" does not match" in out


@pytest.mark.parametrize(
    ("facet", "value", "message"),
    [
        ("licence", {"value": "MIT"}, "facets.licence: missing 'url'"),
        ("code_openness", {"value": "open", **EVIDENCE}, 'value "open" is not one of'),
        ("hosting_model", [], "facets.hosting_model: must have at least 1 item(s)"),
        (
            "hosting_model",
            [{"value": "cloud", **EVIDENCE}],
            "facets.hosting_model.0.value",
        ),
        (
            "data_types",
            [{"value": "sleep stages"}],
            "facets.data_types.0: missing 'quote'",
        ),
        (
            "data_types",
            [{"value": "sleep stages", **EVIDENCE}, dict(UNKNOWN)],
            "facets.data_types: `unknown` must be the only item of the list",
        ),
        ("maintenance", {"last_release": dict(UNKNOWN)}, "facets.maintenance: missing"),
        ("reuse_decision", {"value": "watch"}, "facets.reuse_decision: missing 'scan'"),
        (
            "reuse_decision",
            {"value": "watch", "scan": "docs/other/x.md", "decided": "2026-11-29"},
            "facets.reuse_decision.scan",
        ),
    ],
)
def test_facets(
    dataset: Path,
    capsys: pytest.CaptureFixture[str],
    facet: str,
    value: object,
    message: str,
) -> None:
    entry = synthetic_entry()
    entry["facets"][facet] = value
    assert message in refused(dataset, capsys, entry)


# --- cannot run (exit 2) ---------------------------------------------------------------------


def test_missing_taxonomy_cannot_run(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (dataset / "taxonomy.json").unlink()
    code, out = run(dataset, capsys)
    assert code == 2
    assert "cannot run: taxonomy" in out


def test_malformed_schema_cannot_run(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (dataset / "schema" / "entry.schema.json").write_text("[]", encoding="utf-8")
    code, out = run(dataset, capsys)
    assert code == 2
    assert "not a JSON object" in out


@pytest.mark.parametrize(
    "taxonomy",
    [
        {"nodes": []},
        {"nodes": [{"level": "feature"}]},
        {"nodes": [{"id": "open-source"}]},
    ],
)
def test_taxonomy_without_usable_nodes_cannot_run(
    dataset: Path, capsys: pytest.CaptureFixture[str], taxonomy: dict[str, Any]
) -> None:
    (dataset / "taxonomy.json").write_text(json.dumps(taxonomy), encoding="utf-8")
    code, out = run(dataset, capsys)
    assert code == 2
    assert "cannot run: taxonomy" in out


def _set(path: list[str], value: object) -> Any:
    def change(schema: dict[str, Any]) -> None:
        target = schema
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return change


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (
            ["properties", "name", "maxLength"],
            80,
            "keyword 'maxLength' is not supported",
        ),
        (["$defs", "cell", "oneOf"], [], "keyword 'oneOf' is not supported"),
        (["properties", "name", "type"], "integer", "type 'integer' is not supported"),
        (["$defs", "url", "format"], "email", "format 'email' is not supported"),
        (
            ["properties", "name", "type"],
            ["string", "null"],
            "type ['string', 'null'] is not supported",
        ),
        (["properties", "name", "type"], {"a": 1}, "type {'a': 1} is not supported"),
        (["$defs", "url", "format"], ["uri"], "format ['uri'] is not supported"),
        (["$defs", "slug", "pattern"], "([a-z", "pattern does not compile"),
        (["$defs", "slug", "pattern"], 3, "pattern is not a string"),
        (["properties", "id", "$ref"], "other.json#/x", "is not supported"),
        (["properties", "id", "$ref"], "#/$defs/missing", "does not resolve"),
        (["properties", "aka", "items"], [], "unexpected value"),
        (["properties", "facets", "required"], "licence", "unexpected value"),
        (["$defs"], [], "$defs is not an object"),
        (["$defs", "quote"], "text", "a schema must be an object"),
        (["properties", "segment", "enum"], [], "properties.segment.enum"),
        (["properties"], {}, "properties.segment.enum"),
    ],
)
def test_schema_beyond_the_validator_cannot_run(
    dataset: Path,
    capsys: pytest.CaptureFixture[str],
    path: list[str],
    value: object,
    message: str,
) -> None:
    edit_schema(dataset, _set(path, value))
    write_entry(dataset, synthetic_entry())
    code, out = run(dataset, capsys)
    assert code == 2
    assert message in out


def test_schema_keywords_with_other_arguments(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`additionalProperties: true`, `uniqueItems: false`, `const` and a general `not`."""

    def change(schema: dict[str, Any]) -> None:
        schema["additionalProperties"] = True
        schema["properties"]["aka"]["uniqueItems"] = False
        schema["properties"]["kind"] = {"const": "product"}
        schema["properties"]["name"]["not"] = {"enum": ["Forbidden Name"]}

    edit_schema(dataset, change)
    entry = synthetic_entry()
    entry["rating"] = 5
    entry["aka"] = ["Same", "Same"]
    write_entry(dataset, entry)
    assert run(dataset, capsys)[0] == 0
    entry["kind"] = "library"
    entry["name"] = "Forbidden Name"
    out = refused(dataset, capsys, entry)
    assert 'kind: must be "product"' in out
    assert 'name: must not match {"enum": ["Forbidden Name"]}' in out


def test_same_tells_true_from_one() -> None:
    assert validate.same({"a": 1, "b": 2}, {"b": 2, "a": 1})
    assert not validate.same(True, 1)


# --- the validator itself --------------------------------------------------------------------


def test_validator_imports_only_the_standard_library() -> None:
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0
            roots.add(str(node.module).split(".")[0])
    assert roots <= set(sys.stdlib_module_names)


def test_every_keyword_of_the_real_schema_is_supported() -> None:
    schema = json.loads(
        (DATA / "schema" / "entry.schema.json").read_text(encoding="utf-8")
    )
    checker = validate.SchemaChecker(copy.deepcopy(schema))
    assert validate.fixed_segments(schema) == schema["properties"]["segment"]["enum"]
    assert len(validate.fixed_segments(schema)) == 24
    assert checker.check(synthetic_entry()) == []
