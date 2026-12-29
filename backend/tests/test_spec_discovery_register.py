# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Consistency of docs/spec-discovery/*.md registers with the OpenSpec files."""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, replace
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
STATUSES = {"covered", "added", "out-of-scope"}
Titles = dict[str, set[str]]


@dataclass(frozen=True)
class Row:
    source: str
    feature: str
    status: str
    requirement: str
    notes: str


def parse_register(text: str) -> list[Row]:
    """Return the data rows of the first-column-'Source' markdown table."""
    rows: list[Row] = []
    in_table = False
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [
            c.replace("\\|", "|").strip()
            for c in re.split(r"(?<!\\)\|", line.strip()[1:-1])
        ]
        if cells[0] == "Source":
            in_table = True
            continue
        if not in_table or set(cells[0]) <= set("-: "):
            continue
        cells += [""] * (5 - len(cells))
        rows.append(Row(*cells[:5]))
    return rows


def collect_titles(base: Path, pattern: str) -> Titles:
    """Map capability -> requirement titles for spec files matching pattern."""
    out: Titles = {}
    for path in sorted(base.glob(pattern)):
        if "archive" in path.parts:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("### Requirement:"):
                out.setdefault(path.parent.name, set()).add(
                    line.split(":", 1)[1].strip()
                )
    return out


def _exists(requirement: str, titles: Titles) -> bool:
    cap, _, title = requirement.strip("`").partition("/")
    return title in titles.get(cap, set())


def check_rows(
    rows: list[Row], specs: Titles, changes: Titles, root: Path
) -> list[str]:
    errors: list[str] = []
    for r in rows:
        where = f"{r.source!r}"
        source_file = r.source.split(" § ")[0].strip("`")
        if not (root / source_file).is_file():
            errors.append(f"{where}: source file {source_file} does not exist")
        if r.status not in STATUSES:
            errors.append(f"{where}: unknown status {r.status!r}")
        elif r.status == "out-of-scope":
            if not r.notes:
                errors.append(f"{where}: out-of-scope row needs a reason in Notes")
        elif r.status == "covered":
            if not _exists(r.requirement, specs):
                hint = (
                    " (only in an open change: use 'added')"
                    if _exists(r.requirement, changes)
                    else ""
                )
                errors.append(
                    f"{where}: requirement {r.requirement!r} not found in openspec/specs{hint}"
                )
        else:
            if _exists(r.requirement, specs):
                errors.append(
                    f"{where}: added requirement {r.requirement!r} is already in openspec/specs"
                )
            elif not _exists(r.requirement, changes):
                errors.append(
                    f"{where}: added requirement {r.requirement!r} not in an open change"
                )
    return errors


def _titles(cap: str, *names: str) -> Titles:
    return {cap: set(names)}


def _row(
    status: str,
    requirement: str = "cap/Req",
    notes: str = "",
    source: str = "docs/foundation.md § 1",
) -> Row:
    return Row(source, "feature", status, requirement, notes)


def test_parse_register_reads_rows_and_skips_header() -> None:
    text = "intro\n| Source | Feature | Status | Requirement | Notes |\n|---|---|---|---|---|\n| a.md § 1 | f | covered | c/R | |\n"
    assert parse_register(text) == [Row("a.md § 1", "f", "covered", "c/R", "")]


# scenario: dev-process::register-rows-resolve
def test_real_registers_resolve() -> None:
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    registers = sorted((ROOT / "docs/spec-discovery").glob("*.md"))
    assert registers
    for reg in registers:
        rows = parse_register(reg.read_text(encoding="utf-8"))
        assert rows, reg
        assert check_rows(rows, specs, changes, ROOT) == []


# scenario: dev-process::register-rows-resolve
def test_covered_row_with_missing_requirement_fails() -> None:
    errors = check_rows([_row("covered")], _titles("cap", "Other"), {}, ROOT)
    assert any("not found" in e for e in errors)


# scenario: dev-process::register-rows-resolve
def test_covered_row_resolving_only_to_open_change_fails() -> None:
    errors = check_rows([_row("covered")], {}, _titles("cap", "Req"), ROOT)
    assert any("use 'added'" in e for e in errors)


# scenario: dev-process::register-rows-resolve
def test_missing_source_file_and_empty_out_of_scope_notes_fail() -> None:
    bad = [_row("out-of-scope", source="nope/missing.md § 1")]
    errors = check_rows(bad, {}, {}, ROOT)
    assert any("does not exist" in e for e in errors)
    assert any("reason" in e for e in errors)


# scenario: dev-process::register-rows-resolve
def test_unknown_status_fails() -> None:
    assert any("unknown status" in e for e in check_rows([_row("done")], {}, {}, ROOT))


# scenario: dev-process::unspecified-feature-captured
def test_added_row_must_point_to_open_change() -> None:
    changes = _titles("cap", "Req")
    assert check_rows([_row("added")], {}, changes, ROOT) == []
    assert any(
        "not in an open change" in e for e in check_rows([_row("added")], {}, {}, ROOT)
    )


# scenario: dev-process::unspecified-feature-captured
def test_added_row_already_in_specs_fails() -> None:
    specs = _titles("cap", "Req")
    errors = check_rows([_row("added")], specs, _titles("cap", "Req"), ROOT)
    assert any("already in openspec/specs" in e for e in errors)


# scenario: dev-process::register-rows-resolve
def test_part_c_registers_exist_and_resolve() -> None:
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    sources = {
        "getbased-reuse.md": "docs/getbased-reuse-analysis.md",
        "presentation.md": "docs/presentation/biohackit-deck.pdf",
        "slides.md": "docs/slides/hacking-biology-project-presentation.pdf",
        "competitive-landscape.md": "docs/analysis/competitive-landscape.html",
        "proposal-critique.md": "docs/proposal-critique.html",
    }
    for name, source in sources.items():
        path = ROOT / "docs/spec-discovery" / name
        assert path.is_file(), name
        rows = parse_register(path.read_text(encoding="utf-8"))
        assert rows, name
        assert all(r.source.startswith(source + " § ") for r in rows), name
        assert check_rows(rows, specs, changes, ROOT) == []


# scenario: dev-process::unspecified-feature-captured
def test_linked_data_scenario_excludes_account_data_and_drafts() -> None:
    path = (
        ROOT
        / "openspec/changes/s01-spec-discovery/specs/analytics-and-open-data/spec.md"
    )
    text = path.read_text(encoding="utf-8")
    assert "each public entity carries its standard codes" in text
    # No item can be withheld since 2026-12-29 (change s02-radical-openness).
    assert "- **AND** the dataset contains no account data" in text
    assert "withheld" not in text


# scenario: dev-process::register-rows-resolve
def test_project_spec_register_is_checked_and_a_bad_title_breaks_it() -> None:
    names = {p.name for p in (ROOT / "docs/spec-discovery").glob("*.md")}
    assert {"whitepaper.md", "project-spec.md"} <= names
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    text = (ROOT / "docs/spec-discovery/project-spec.md").read_text(encoding="utf-8")
    rows = parse_register(text)
    source = "docs/hackingbiology-project-spec.md"
    assert all(r.source.startswith(source) for r in rows)
    assert check_rows(rows, specs, changes, ROOT) == []
    covered = next(r for r in rows if r.status == "covered")
    bad = replace(covered, requirement="protocols/No such requirement")
    assert check_rows([bad], specs, changes, ROOT)


COMPETITIVE_LANDSCAPE_SECTIONS = (
    "What this maps",
    "Category map",
    "Feature matrix",
    "Where the cells are empty",
    "Where biohack.it sits",
    "Emerging “Biohacker OS”",
)

PROPOSAL_CRITIQUE_SECTIONS = (
    "My verdict, in one paragraph",
    "The ten criticisms",
    "The twelve pieces of advice",
    "What I would rewrite on the site",
    "What I would add to the specification",
    "MVP first",
    "What I need from you",
)


# scenario: dev-process::register-rows-resolve
def test_competitive_landscape_register_covers_all_sections() -> None:
    path = ROOT / "docs/spec-discovery/competitive-landscape.md"
    rows = parse_register(path.read_text(encoding="utf-8"))
    prefix = "docs/analysis/competitive-landscape.html § "
    cited = {r.source[len(prefix) :] for r in rows}
    assert cited == set(COMPETITIVE_LANDSCAPE_SECTIONS)
    html = (ROOT / "docs/analysis/competitive-landscape.html").read_text(
        encoding="utf-8"
    )
    h2 = re.findall(r"<h2>(.*?)</h2>", html, re.S)
    titles = [unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in h2]
    assert len(titles) == len(COMPETITIVE_LANDSCAPE_SECTIONS)
    for title, section in zip(titles, COMPETITIVE_LANDSCAPE_SECTIONS, strict=True):
        assert title.startswith(section)


# scenario: dev-process::register-rows-resolve
def test_proposal_critique_register_covers_all_sections() -> None:
    path = ROOT / "docs/spec-discovery/proposal-critique.md"
    rows = parse_register(path.read_text(encoding="utf-8"))
    prefix = "docs/proposal-critique.html § "
    cited = {r.source[len(prefix) :] for r in rows}
    assert cited == set(PROPOSAL_CRITIQUE_SECTIONS)
    html = (ROOT / "docs/proposal-critique.html").read_text(encoding="utf-8")
    h2 = re.findall(r"<h2[^>]*>(.*?)</h2>", html, re.S)
    titles = [unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in h2]
    assert len(titles) == len(PROPOSAL_CRITIQUE_SECTIONS)
    for title, section in zip(titles, PROPOSAL_CRITIQUE_SECTIONS, strict=True):
        assert title.startswith(section)


SPECS_HTML_PART1_SECTIONS = (
    "Principles & product posture",
    "Domain Model (cross-cutting)",
    "AI Uses, Provenance & Previous Work (cross-cutting)",
    "Data Standards & Typing (scientific validity)",
    "Scientific Method & Evidence (cross-cutting)",
    "Statistical Methodology (cross-cutting)",
    "Related Initiatives (ecosystem landscape)",
    "Accounts & Profiles",
    "Management & Delegation (Mentor / Longevity Doctor / Clinic)",
    "Protocols (M1 — Protocol Builder & Library)",
    "Interventions & Substance Catalog",
    "Biomarkers & Lab Data — the Blood Layer (M2)",
    "Measurement Planning (M3 — Scheduling & Measurement Planner)",
    "Safety Guardrails (M7)",
)

SPECS_HTML_PART2_SECTIONS = (
    "Daily Log & Adherence (M13)",
    "Dashboards & Doctor View (M5)",
    "Community & Social (M6)",
    "N-of-1 Studies",
    "Procurement & Inventory (M4)",
    "Pills Management (M4 — daily intake orchestration)",
    "Therapeutics Management (periodic treatments)",
    "Exercise Reporting",
    "Nutrition Management",
    "Evidence Layer (M11)",
    "Analytics & Open Data (M8)",
    "Genomics (M9 — minimal interpretation, public by default)",
    "Agent Access (MCP)",
)


# scenario: dev-process::register-rows-resolve
def test_specs_html_register_covers_all_sections() -> None:
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    path = ROOT / "docs/spec-discovery/specs-html.md"
    assert path.is_file()
    rows = parse_register(path.read_text(encoding="utf-8"))
    prefix = "docs/specs/biohackit-specification.html § "
    assert rows
    assert all(r.source.startswith(prefix) for r in rows)
    cited = {r.source[len(prefix) :] for r in rows}
    assert cited == set(SPECS_HTML_PART1_SECTIONS) | set(SPECS_HTML_PART2_SECTIONS)
    html = (ROOT / "docs/specs/biohackit-specification.html").read_text(
        encoding="utf-8"
    )
    h2 = re.findall(r'<h2 class="ct">(.*?)</h2>', html, re.S)
    assert cited == {unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in h2}
    assert check_rows(rows, specs, changes, ROOT) == []
    covered = next(r for r in rows if r.status == "covered")
    bad = replace(covered, requirement="protocols/No such requirement")
    assert check_rows([bad], specs, changes, ROOT)


HB_PROTOCOL_XLSX = "docs/reference/hb-protocol-structure.xlsx"
DOSE_WORDS = re.compile(
    r"\b(dose|doses|dosing|posology|mg/kg|weight)\b|per[- ]kg|per[- ]weight", re.I
)
PROVENANCE_MARKERS = ("Posology provenance (human vs animal)",)


def is_gated_on_posology_provenance(body: str) -> bool:
    return any(m in body for m in PROVENANCE_MARKERS)


def xlsx_sheet_titles(path: Path) -> list[str]:
    """Worksheet titles in order, read from the workbook XML with the stdlib."""
    with zipfile.ZipFile(path) as z:
        root = ElementTree.fromstring(z.read("xl/workbook.xml"))
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    return [s.get("name", "") for s in root.iter(f"{ns}sheet")]


def register_sections(text: str) -> list[str]:
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def requirement_blocks(text: str) -> dict[str, str]:
    blocks: dict[str, str] = {}
    for part in re.split(r"^### Requirement: ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        blocks[title.strip()] = body
    return blocks


# scenario: dev-process::register-rows-resolve
def test_hb_protocol_structure_register_has_one_section_per_worksheet() -> None:
    path = ROOT / "docs/spec-discovery/hb-protocol-structure.md"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    titles = xlsx_sheet_titles(ROOT / HB_PROTOCOL_XLSX)
    assert titles
    assert register_sections(text) == titles
    rows = parse_register(text)
    prefix = HB_PROTOCOL_XLSX + " § "
    assert all(r.source.startswith(prefix) for r in rows)
    assert {r.source[len(prefix) :] for r in rows} == set(titles)
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    assert check_rows(rows, specs, changes, ROOT) == []


# scenario: dev-process::unspecified-feature-captured
def test_dose_related_s01_requirements_reference_posology_provenance() -> None:
    base = ROOT / "openspec/changes/s01-spec-discovery/specs"
    checked = 0
    for path in sorted(base.glob("*/spec.md")):
        for title, body in requirement_blocks(path.read_text("utf-8")).items():
            if DOSE_WORDS.search(title + body):
                checked += 1
                assert is_gated_on_posology_provenance(body), (
                    f"{path.parent.name}/{title}"
                )
    assert checked >= 2


# scenario: dev-process::unspecified-feature-captured
def test_curator_provenance_alone_does_not_gate_a_dose_requirement() -> None:
    assert not is_gated_on_posology_provenance(
        "The dose comes with curator provenance and a citation."
    )
    assert is_gated_on_posology_provenance("See Posology provenance (human vs animal).")


# scenario: dev-process::unspecified-feature-captured
def test_heightened_acknowledgment_title_alone_does_not_gate_a_dose_requirement() -> (
    None
):
    body = (
        "Needs Heightened acknowledgment for research-level or animal-derived dosing."
    )
    assert not is_gated_on_posology_provenance(body)


# scenario: dev-process::unspecified-feature-captured
def test_weight_relative_posology_has_animal_and_missing_provenance_scenarios() -> None:
    path = (
        ROOT
        / "openspec/changes/s01-spec-discovery/specs/interventions-and-catalog/spec.md"
    )
    body = requirement_blocks(path.read_text("utf-8"))[
        "Weight-relative posology is gated on posology provenance"
    ]
    assert "#### Scenario: Animal-derived per-weight dose is not converted" in body
    assert "no absolute human dose is computed or shown" in body
    assert "#### Scenario: Weight-relative posology without provenance" in body
    assert "SHALL compute an absolute dose" not in body
    assert "#### Scenario: Human-derived per-weight dose yields" not in body
    assert "no absolute dose is computed or shown" in body
    assert (
        "Heightened acknowledgment for research-level or animal-derived dosing" in body
    )


FOUNDATION_HTML_SECTIONS = (
    "1. Why two names, one mission",
    "2. Incorporation & ownership",
    "3. What the Foundation guarantees (the mission lock)",
    "4. Governance",
    "5. Sustainability",
    "6. Public presence — two sites, two jobs",
    "7. Risks & mitigations",
    "Resolved (Fabio) & still open",
)


# scenario: dev-process::register-rows-resolve
# scenario: dev-process::unspecified-feature-captured
def test_foundation_html_register_covers_all_sections() -> None:
    path = ROOT / "docs/spec-discovery/foundation-html.md"
    assert path.is_file()
    rows = parse_register(path.read_text(encoding="utf-8"))
    prefix = "docs/foundation.html § "
    assert rows
    assert all(r.source.startswith(prefix) for r in rows)
    assert {r.source[len(prefix) :] for r in rows} == set(FOUNDATION_HTML_SECTIONS)
    html = (ROOT / "docs/foundation.html").read_text(encoding="utf-8")
    h2 = re.findall(r"<h2[^>]*>(.*?)</h2>", html, re.S)
    titles = [unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in h2]
    assert titles == list(FOUNDATION_HTML_SECTIONS)
    specs = collect_titles(ROOT / "openspec/specs", "*/spec.md")
    changes = collect_titles(ROOT / "openspec/changes", "*/specs/*/spec.md")
    assert check_rows(rows, specs, changes, ROOT) == []
