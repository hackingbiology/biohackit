# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The first set and its report (MVP1 task 0.1), on invented sets. One test reads the
real file."""

import json
from pathlib import Path
from typing import Any

import pytest

from terminology.first_set import (
    FIRST_SET_FILE,
    FirstSet,
    GapReport,
    LeftOut,
    StoredEntry,
    gap_report,
    read_first_set,
    report_lines,
)
from terminology.seed_loader import SeedError

LEFT_OUT = LeftOut({"Marker C": "Why C."}, otherwise="nobody looked")
LINKED = StoredEntry(live=True, kind="substance", linked=True)


def indicator(name: str = "Marker B", **changes: Any) -> dict[str, Any]:
    row = {"name": name, "area": "Area X", "analytes": [name], "reason": None}
    return {**row, **changes}


def substance(name: str = "Substance A", slug: str = "sub_a", **changes: Any) -> Any:
    row = {
        "name": name,
        "group": "Group X",
        "slug": slug,
        "address": f"https://example.org/{slug}",
        "checked_on": "2026-01-01",
        "reason": None,
        "first_slice": False,
    }
    return {**row, **changes}


NO_ENTRY = {"slug": None, "address": None, "checked_on": None, "reason": "Invented."}


def write(tmp_path: Path, **changes: Any) -> Path:
    data = {
        "source": "https://example.org/list",
        "indicators": [indicator()],
        "substances": [substance()],
    }
    path = tmp_path / "invented.json"
    path.write_text(json.dumps({**data, **changes}), encoding="utf-8")
    return path


@pytest.fixture
def two(tmp_path: Path) -> FirstSet:
    """Two of each, so that every gap has one that lacks it and one that does not."""
    return read_first_set(
        write(
            tmp_path,
            indicators=[indicator(), indicator("Marker C")],
            substances=[substance(), substance("Substance D", "sub_d")],
        )
    )


def report(
    wanted: FirstSet,
    entry_d: StoredEntry | None = LINKED,
    coded: tuple[str, ...] = ("Marker B", "Marker C"),
    rules: tuple[str, ...] = ("sub_a", "sub_d"),
) -> GapReport:
    entries = {"sub_a": LINKED}
    if entry_d is not None:
        entries["sub_d"] = entry_d
    return gap_report(wanted, entries, coded, LEFT_OUT, rules)


def names(rows: Any) -> list[str]:
    return [row.name for row in rows]


def test_a_complete_set_has_no_gap(two: FirstSet) -> None:
    lines = report_lines(report(two))
    assert lines[0] == "first set: 2 indicators, 2 substances"
    assert len(lines) == 9
    assert all(line.endswith(": 0") for line in lines[1:])


# scenario: terminology-reference-data::a-substance-without-a-rule-is-in-the-report
def test_a_substance_without_a_rule_is_in_the_report(two: FirstSet) -> None:
    result = report(two, rules=("sub_a",))
    assert names(result.without_rule) == ["Substance D"]
    assert report_lines(result)[-1] == "substances without a rule: 1 (Substance D)"


def test_an_analyte_without_a_code_is_in_the_report(two: FirstSet) -> None:
    result = report(two, coded=())
    assert result.without_code == (
        ("Marker B", "nobody looked"),
        ("Marker C", "Why C."),
    )
    line = "without a verified code: 2 (Marker B: nobody looked; Marker C: Why C.)"
    assert f"analytes {line}" in report_lines(result)


@pytest.mark.parametrize(
    ("entry", "group", "line"),
    [
        (None, "not_live", "is not live in this catalog: 1 (Substance D)"),
        (
            StoredEntry(live=False, kind="substance", linked=True),
            "not_live",
            "is not live in this catalog: 1 (Substance D)",
        ),
        (
            StoredEntry(live=True, kind="procedure", linked=False),
            "other_kind",
            "cannot be linked: 1 (Substance D: sub_d is procedure)",
        ),
        (
            StoredEntry(live=True, kind="substance", linked=False),
            "without_link",
            "is not linked: 1 (Substance D)",
        ),
    ],
)
def test_a_catalog_gap_is_in_one_group_only(
    two: FirstSet, entry: StoredEntry | None, group: str, line: str
) -> None:
    result = report(two, entry_d=entry)
    found = {
        key: len(getattr(result, key))
        for key in ("without_entry", "not_live", "other_kind", "without_link")
    }
    assert found == {**dict.fromkeys(found, 0), group: 1}
    assert [text for text in report_lines(result) if text.endswith(line)]


def test_a_name_without_an_entry_or_analytes_is_there_with_its_reason(
    tmp_path: Path,
) -> None:
    wanted = read_first_set(
        write(
            tmp_path,
            indicators=[
                indicator(),
                indicator("Marker C", analytes=[], reason="Why C."),
            ],
            substances=[
                substance(first_slice=True),
                substance("Substance D", **{**NO_ENTRY, "reason": "Why D."}),
            ],
        )
    )
    result = report(wanted)
    lines = report_lines(result)
    assert names(result.without_entry) == names(result.without_rule) == ["Substance D"]
    assert "substances without a catalog entry: 1 (Substance D: Why D.)" in lines
    assert "indicators without analytes: 1 (Marker C: Why C.)" in lines
    assert "first slice: 1 (Substance A)" in lines


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"extra": 1}, "unknown or missing keys: extra"),
        ({"source": " "}, "source must be a non-blank string"),
        ({"indicators": {}}, "indicators must be a list"),
        ({"indicators": ["x"]}, "indicators 0: not an object"),
        (
            {"indicators": [indicator(loinc="0000-A")]},
            "indicators 0: unknown or missing keys: loinc",
        ),
        ({"indicators": [indicator(name=" ")]}, "indicators 0: name must be"),
        ({"indicators": [indicator(analytes="x")]}, "indicators 0: analytes must be"),
        ({"indicators": [indicator(analytes=[""])]}, "indicators 0: analytes must be"),
        (
            {"indicators": [indicator(analytes=[])]},
            "indicators 0: reason must say why there is no analytes",
        ),
        (
            {"indicators": [indicator(reason="x")]},
            "indicators 0: reason must be null when there is analytes",
        ),
        (
            {"indicators": [indicator(), indicator("marker b", analytes=["x"])]},
            "indicator 'marker b' is there twice",
        ),
        (
            {"indicators": [indicator(), indicator("C", analytes=["Marker B"])]},
            "analyte 'Marker B' is there twice",
        ),
        (
            {"substances": [substance(dose="1")]},
            "substances 0: unknown or missing keys: dose",
        ),
        ({"substances": [substance(group=None)]}, "substances 0: group must be"),
        ({"substances": [substance(first_slice=1)]}, "first_slice must be true"),
        ({"substances": [substance(address=None)]}, "are strings set together"),
        ({"substances": [substance(checked_on=20260101)]}, "are strings set together"),
        ({"substances": [substance(checked_on="soon")]}, "checked_on must be an ISO"),
        ({"substances": [substance(address="x")]}, "address must start with"),
        (
            {"substances": [substance(**{**NO_ENTRY, "reason": None})]},
            "reason must say why there is no slug",
        ),
        ({"substances": [substance(reason="x")]}, "reason must be null when there is"),
        (
            {"substances": [substance(), substance(slug="b")]},
            "substance 'Substance A' is there twice",
        ),
        (
            {"substances": [substance(), substance("Substance D")]},
            "slug 'sub_a' is there twice",
        ),
    ],
)
def test_a_malformed_file_is_refused_by_name(
    tmp_path: Path, changes: dict[str, Any], message: str
) -> None:
    with pytest.raises(SeedError) as refused:
        read_first_set(write(tmp_path, **changes))
    assert str(refused.value).startswith("invented.json")
    assert message in str(refused.value)


@pytest.mark.parametrize("text", ["{", "[]"])
def test_a_file_that_is_not_an_object_is_refused(tmp_path: Path, text: str) -> None:
    path = tmp_path / "invented.json"
    path.write_text(text)
    with pytest.raises(SeedError, match=r"^invented\.json: "):
        read_first_set(path)


def test_the_committed_file_holds_the_two_lists() -> None:
    """The reader refuses repeated names and unknown keys, so no code, unit, range or
    interval can be there."""
    wanted = read_first_set(FIRST_SET_FILE)
    assert (len(wanted.indicators), len(wanted.substances)) == (40, 51)
    groups = [s.group for s in wanted.substances]
    assert {g: groups.count(g) for g in groups} == {
        "Medicines and hormones": 18,
        "Peptides": 10,
        "Supplements": 23,
    }
    assert {s.name for s in wanted.substances if s.first_slice} == {
        "metformin",
        "statins",
        "testosterone",
        "creatine",
        "vitamin D",
        "omega-3",
        "berberine",
        "rapamycin",
    }
