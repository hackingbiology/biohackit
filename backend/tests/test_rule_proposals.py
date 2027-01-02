# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""tools/reference: the reading of labels and the check of proposed rules (M05 r1).

No test uses the network. Every label text here is invented; the last tests read the
committed proposals, without their sources, which are not in the repository."""

import copy
import importlib.util
import json
import re
import sys
from datetime import date
from io import BytesIO
from pathlib import Path
from types import ModuleType
from typing import Any
from urllib.error import HTTPError

import pytest

from planning.seed_rules import RULE, proposal_problem
from terminology.seed_review import REVIEW_FIELDS

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures" / "labels"


def _tool(name: str) -> ModuleType:
    path = ROOT / "tools" / "reference" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


fetch_label = _tool("fetch_label")
check_proposals = _tool("check_proposals")

URL = "https://dailymed.nlm.nih.gov/invented/substance-a.xml"
LABEL = (FIXTURES / "substance-a.xml").read_bytes()
DAY = date(2026, 1, 3)
QUOTE = "Measure Marker B every 5 to 7 months in all persons."


# --- reading a label -------------------------------------------------------------------- #


def test_the_text_of_a_label_is_read_block_by_block() -> None:
    label = fetch_label.read_label(LABEL)
    assert label.version == "7, effective 2026-01-02"
    assert label.text.split("\n") == [
        "INVENTED LABEL of Substance A",
        "for tests only",
        "1 INVENTED WARNINGS",
        f"Substance A may lower Marker B. {QUOTE}",
        "First invented item",
        "Dose per 1.73 m^2 and H2O",
        "11",
        "22",
    ]


@pytest.mark.parametrize(
    "url",
    [
        "http://dailymed.nlm.nih.gov/a.xml",
        "https://example.org/a.xml",
        "https://dailymed.nlm.nih.gov.example.org/a.xml",
        "https://dailymed.nlm.nih.gov@example.org/a.xml",
        "https://someone@dailymed.nlm.nih.gov/a.xml",
        "https://dailymed.nlm.nih.gov:8443/a.xml",
        "https://dailymed.nlm.nih.gov:port/a.xml",
        "file:///etc/hostname",
    ],
)
def test_an_address_outside_the_list_is_never_asked(url: str, tmp_path: Path) -> None:
    asked: list[str] = []

    def opener(address: str) -> bytes:
        asked.append(address)
        return LABEL

    with pytest.raises(fetch_label.NotReadError):
        fetch_label.fetch(url, tmp_path, opener, DAY)
    with pytest.raises(fetch_label.NotReadError):
        fetch_label.download(url)
    assert asked == []
    assert list(tmp_path.iterdir()) == []


def test_a_redirect_is_refused() -> None:
    assert fetch_label._NoRedirect().redirect_request() is None


def test_an_oversized_answer_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fetch_label, "MAX_BYTES", 10)
    assert fetch_label.read_limited(BytesIO(b"x" * 10)) == b"x" * 10
    with pytest.raises(fetch_label.NotReadError, match="larger than 10"):
        fetch_label.read_limited(BytesIO(b"x" * 11))


def test_an_answer_that_takes_too_long_is_refused() -> None:
    times = iter([0.0, fetch_label.MAX_SECONDS + 1.0])
    with pytest.raises(fetch_label.NotReadError, match="seconds"):
        fetch_label.read_limited(BytesIO(b"x"), lambda: next(times))


class _Network:
    """Stands for `build_opener(...)`: gives an answer or raises."""

    def __init__(self, answer: BytesIO | Exception) -> None:
        self.answer = answer
        self.requests: list[Any] = []

    def open(self, request: Any, timeout: int) -> BytesIO:
        self.requests.append((request, timeout))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def test_a_download_names_no_person_and_no_project(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    network = _Network(BytesIO(LABEL))
    monkeypatch.setattr(fetch_label, "build_opener", lambda *_: network)
    assert fetch_label.download(URL) == LABEL
    request, timeout = network.requests[0]
    assert request.headers == {"User-agent": "label-reader/1"}
    assert timeout == fetch_label.SOCKET_TIMEOUT


@pytest.mark.parametrize(
    ("error", "said"),
    [
        (HTTPError(URL, 412, "INVENTED", {}, None), "answered 412"),  # type: ignore[arg-type]
        (TimeoutError("too slow"), "no answer"),
    ],
)
def test_a_failed_download_is_not_read(
    error: Exception, said: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(fetch_label, "build_opener", lambda *_: _Network(error))
    with pytest.raises(fetch_label.NotReadError, match=said):
        fetch_label.download(URL)


@pytest.mark.parametrize(
    ("body", "said"),
    [
        ((FIXTURES / "hostile-entities.xml").read_bytes(), "document type"),
        (b"%PDF-1.7 INVENTED", "PDF"),
        (b"<html><title>Just a moment</title></html>", "not a drug label"),
        (LABEL[:-20], "not well-formed"),
        (LABEL.replace(b'encoding="UTF-8"', b'encoding="invented"'), "not well-formed"),
        (LABEL.replace(b'<versionNumber value="7"/>', b""), "version"),
        (LABEL.replace(b'value="20260102"', b'value="2026"'), "version"),
        (b'<document xmlns="urn:hl7-org:v3"><id root="a"/></document>', "no text"),
    ],
)
def test_an_answer_that_is_not_a_label_is_not_read(body: bytes, said: str) -> None:
    with pytest.raises(fetch_label.NotReadError, match=said):
        fetch_label.read_label(body)


def test_a_text_is_kept_with_its_address_version_day_and_hash(tmp_path: Path) -> None:
    stored = fetch_label.fetch(URL, tmp_path, lambda _: LABEL, DAY)
    assert (stored.url, stored.version) == (URL, "7, effective 2026-01-02")
    assert stored.retrieved_at == "2026-01-03"
    assert stored.licence == fetch_label.HOSTS["dailymed.nlm.nih.gov"]
    text, again = fetch_label.load(URL, tmp_path)
    assert again == stored
    assert fetch_label.sha256(text.encode()).hexdigest() == stored.sha256
    assert fetch_label.load(f"{URL}?other", tmp_path) is None


def test_the_command_reports_what_was_not_read(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(fetch_label, "PAUSE", 0)
    folder = ["--folder", str(tmp_path)]
    assert fetch_label.main([URL, *folder], lambda _: LABEL) == 0
    wrong = "https://example.org/a.xml"
    assert fetch_label.main([wrong, URL, *folder], lambda _: LABEL) == 1
    shown = capsys.readouterr()
    assert f"not read: {wrong}" in shown.err
    assert shown.out.count(f"read: {URL}") == 2


# --- checking the proposals ------------------------------------------------------------- #


@pytest.fixture
def labels(tmp_path: Path) -> Path:
    folder = tmp_path / "labels"
    fetch_label.fetch(URL, folder, lambda _: LABEL, DAY)
    return folder


@pytest.fixture
def proposals(labels: Path) -> dict[str, Any]:
    source = {
        "name": "INVENTED LABEL",
        "version": "7, effective 2026-01-02",
        "licence": "test only",
        "url": URL,
        "retrieved_at": "2026-01-03",
    }
    digest = fetch_label.load(URL, labels)[1].sha256
    row = {
        "model": RULE,
        "source": source,
        "fields": {
            "substance": "substance-a",
            "biomarker": "0000-A",
            "reason": "INVENTED REASON",
            "interval_start": None,
            "interval": {"number": "5", "to": "7", "unit": "months"},
            "age_from": None,
            "age_from_included": None,
            "age_to": None,
            "age_to_included": None,
            "sex": None,
            "area": "us",
            "quote": QUOTE,
        },
        "text_sha256": digest,
        "origin": "ai",
        "origin_tool": "TEST TOOL A",
    }
    sentence = {
        "substance": "substance-a",
        "waits_for": "analyte: Marker C",
        "source": dict(source),
        "quote": "First invented item",
        "text_sha256": digest,
    }
    return {"about": "INVENTED", "rows": [row], "waiting": [sentence]}


def _only_problem(proposals: dict[str, Any], folder: Path) -> str:
    _, failed = check_proposals.check(proposals, folder)
    assert len(failed) == 1, failed
    return str(failed[0])


def test_rows_that_are_in_their_source_pass(
    proposals: dict[str, Any], labels: Path
) -> None:
    passed, failed = check_proposals.check(proposals, labels)
    assert failed == []
    assert passed == [
        "rows 1 (substance-a, 0000-A, us): found in its source",
        "waiting 1 (substance-a, analyte: Marker C): found in its source",
    ]


# scenario: terminology-reference-data::a-quotation-that-is-not-in-the-source-is-refused
def test_a_quotation_with_one_word_changed_is_refused(
    proposals: dict[str, Any], labels: Path
) -> None:
    changed = copy.deepcopy(proposals)
    changed["rows"][0]["fields"]["quote"] = QUOTE.replace("all", "most")
    problem = _only_problem(changed, labels)
    assert problem.startswith(
        "rows 1 (substance-a, 0000-A, us): fields.quote is not in"
    )
    proposals["waiting"][0]["quote"] = "Second invented item"
    problem = _only_problem(proposals, labels)
    assert problem.startswith(
        "waiting 1 (substance-a, analyte: Marker C): quote is not"
    )


# scenario: measurement-planning::an-interval-that-is-not-in-the-quotation-is-refused
@pytest.mark.parametrize("wrong", [{"number": "4"}, {"to": "8"}, {"unit": "weeks"}])
def test_an_interval_that_is_not_in_the_quotation_is_refused(
    wrong: dict[str, str], proposals: dict[str, Any], labels: Path
) -> None:
    proposals["rows"][0]["fields"]["interval"].update(wrong)
    problem = _only_problem(proposals, labels)
    assert problem.startswith("rows 1 (substance-a, 0000-A, us): fields.interval: ")


@pytest.mark.parametrize("kind", ["rows", "waiting"])
def test_a_wrong_hash_is_refused(
    kind: str, proposals: dict[str, Any], labels: Path
) -> None:
    proposals[kind][0]["text_sha256"] = "0" * 64
    assert ": text_sha256 is not the hash" in _only_problem(proposals, labels)


def test_a_missing_text_is_a_problem(proposals: dict[str, Any], tmp_path: Path) -> None:
    passed, failed = check_proposals.check(proposals, tmp_path / "empty")
    assert passed == []
    assert len(failed) == 2
    assert all("source.url: its text is missing" in line for line in failed)


def test_a_verdict_is_refused(proposals: dict[str, Any], labels: Path) -> None:
    beside = copy.deepcopy(proposals)
    beside["rows"][0]["review_verdict"] = "confirmed"
    assert "review_verdict" in _only_problem(beside, labels)
    proposals["rows"][0]["fields"]["review_verdict"] = "confirmed"
    assert "review_verdict" in _only_problem(proposals, labels)


# scenario: measurement-planning::a-rule-without-an-area-is-refused
def test_a_proposal_names_its_area(proposals: dict[str, Any], labels: Path) -> None:
    wrong = copy.deepcopy(proposals)
    wrong["rows"][0]["fields"]["area"] = "zz"
    assert "fields.area must be one of us, eu, cn" in _only_problem(wrong, labels)
    del proposals["rows"][0]["fields"]["area"]
    problem = _only_problem(proposals, labels)
    assert problem == "rows 1 (substance-a, 0000-A): unknown or missing fields: area"


ROW_CHANGES: list[tuple[str, Any, str]] = [
    ("source", "INVENTED", "source must be an object"),
    ("origin", "person", "origin must be ai"),
    ("origin_tool", " ", "origin_tool must name the model"),
    ("model", "invented", "unknown model"),
    ("fields", None, "missing fields"),
]


@pytest.mark.parametrize(("key", "value", "said"), ROW_CHANGES)
def test_a_malformed_row_is_named(
    key: str, value: Any, said: str, proposals: dict[str, Any], labels: Path
) -> None:
    proposals["rows"][0][key] = value
    problem = _only_problem(proposals, labels)
    assert problem.startswith("rows 1 (")
    assert said in problem


@pytest.mark.parametrize(
    ("key", "value", "said"),
    [
        ("name", "", "source.name must be"),
        ("url", "https://example.org/a.xml", "source.url: host"),
        ("version", "8, effective 2026-01-02", "source.version: the stored text is"),
    ],
)
def test_a_wrong_source_is_named(
    key: str, value: str, said: str, proposals: dict[str, Any], labels: Path
) -> None:
    proposals["waiting"] = []
    proposals["rows"][0]["source"][key] = value
    assert said in _only_problem(proposals, labels)


def test_a_malformed_file_or_sentence_is_named(
    proposals: dict[str, Any], labels: Path
) -> None:
    assert "file: unknown or missing keys" in _only_problem({"rows": []}, labels)
    proposals["rows"] = ["INVENTED"]
    assert "row must be an object" in _only_problem(proposals, labels)
    proposals["rows"] = []
    proposals["waiting"][0]["waits_for"] = ""
    assert "waits_for must be" in _only_problem(proposals, labels)


def test_the_check_command_fails_on_a_problem_and_writes_nothing(
    proposals: dict[str, Any],
    labels: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "proposals.json"
    path.write_text(json.dumps(proposals), encoding="utf-8")
    before = path.read_bytes()
    command = [str(path), "--folder", str(labels)]
    assert check_proposals.main(command) == 0
    assert path.read_bytes() == before
    proposals["rows"][0]["text_sha256"] = "0" * 64
    path.write_text(json.dumps(proposals), encoding="utf-8")
    assert check_proposals.main(command) == 1
    shown = capsys.readouterr()
    assert "2 passed, 0 with a problem" in shown.out
    assert "1 passed, 1 with a problem" in shown.out
    assert shown.err.startswith(
        "problem: rows 1 (substance-a, 0000-A, us): text_sha256"
    )


# --- the committed file ----------------------------------------------------------------- #


def _committed() -> Any:
    return json.loads(check_proposals.PROPOSALS.read_text(encoding="utf-8"))


def _seeded_codes() -> set[str]:
    seeds = (ROOT / "backend" / "terminology" / "seed").glob("*.json")
    rows = [row for path in seeds for row in json.loads(path.read_text())["rows"]]
    return {r["fields"]["loinc_code"] for r in rows if r["model"] == "biomarker"}


def _first_slice() -> set[str]:
    path = ROOT / "backend" / "terminology" / "data" / "mvp1_set.json"
    names = json.loads(path.read_text(encoding="utf-8"))["substances"]
    return {row["slug"] for row in names if row.get("first_slice")}


def test_each_committed_proposal_has_a_source_and_its_numbers_in_the_quotation() -> (
    None
):
    proposals = _committed()
    assert set(proposals) == {"about", "rows", "waiting"}
    for kind in ("rows", "waiting"):
        for row in proposals[kind]:
            assert check_proposals._form_problem(kind, row) is None
            fetch_label.check_address(row["source"]["url"])
            date.fromisoformat(row["source"]["retrieved_at"])
            assert len(row["text_sha256"]) == 64
            assert len(row["source"]["licence"]) <= 200
    for row in proposals["rows"]:
        # The quotation stands in for the text: this leaves the checks of the numbers.
        fields = row["fields"]
        assert proposal_problem(row["model"], fields, fields["quote"]) is None
        assert fields["biomarker"] in _seeded_codes()


def test_the_committed_proposals_are_of_the_first_slice_and_not_repeated() -> None:
    proposals = _committed()
    identities = [
        tuple(row["fields"][name] for name in ("substance", "biomarker", "area"))
        for row in proposals["rows"]
    ]
    assert len(identities) == len(set(identities))
    slugs = {slug for slug, *_ in identities}
    slugs |= {row["substance"] for row in proposals["waiting"]}
    assert slugs <= _first_slice()


def test_the_research_page_agrees_with_the_committed_file() -> None:
    page = (ROOT / "docs/research/m05-reference-data.md").read_text(encoding="utf-8")
    proposals = _committed()
    for slug in ("metformin", "rapamycin", "statins"):
        rows = [r for r in proposals["rows"] if r["fields"]["substance"] == slug]
        waiting = [r for r in proposals["waiting"] if r["substance"] == slug]
        found = re.search(rf"^\| {slug} \| (\d+)\D.*?\| (\d+):", page, re.MULTILINE)
        assert found and found.groups() == (str(len(rows)), str(len(waiting))), slug
    quoted = tuple(text for text in re.findall(r'"([^"\n]+)"', page) if len(text) > 45)
    for row in proposals["waiting"]:
        # The page may cut the end of a long sentence, never leave the sentence out.
        assert row["quote"].startswith(quoted), row["quote"]
        assert f"`{row['text_sha256'][:12]}`" in page


def test_the_metformin_sentence_on_diabetes_tests_waits_for_both_analytes() -> None:
    waits = {
        row["waits_for"]
        for row in _committed()["waiting"]
        if row["substance"] == "metformin" and "hemoglobin A1C" in row["quote"]
    }
    assert waits == {"analyte: HbA1c", "analyte: blood glucose"}


def test_each_statin_label_has_its_liver_and_blood_fats_sentence() -> None:
    found: dict[str, set[str]] = {}
    for row in _committed()["waiting"]:
        if row["substance"] == "statins":
            analyte = row["waits_for"].split(";")[0]
            found.setdefault(analyte, set()).add(row["source"]["url"])
    liver, fats = found["analyte: ALT and AST"], found["analyte: blood fats"]
    assert len(liver) == 4
    assert liver == fats


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value).union(*(_keys(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(_keys(item) for item in value))
    return set()


def test_no_committed_proposal_has_a_review() -> None:
    review = REVIEW_FIELDS - {"quote", "text_sha256", "origin", "origin_tool"}
    assert _keys(_committed()) & review == set()
