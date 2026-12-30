# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Evidence catalog (E01 t1, t2, t3, t5). All reviews here are invented."""

import copy
import json
from datetime import UTC, date, datetime
from io import BytesIO

import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction

from catalog import importer
from catalog.importer import ImportRefusedError, import_release, read_files
from catalog.management.commands import import_evipedia
from catalog.models import CatalogSource, Entry, Finding, Release, Study
from catalog.parsing import SECTION_TITLES, ShapeError, parse_review
from substances.models import Substance, SubstanceCode

pytestmark = pytest.mark.django_db
NOW = datetime(2026, 12, 29, tzinfo=UTC)
STUDY = "https://pubmed.ncbi.nlm.nih.gov/1/"

BENEFITS = """
### High 🟩 🟩 🟩

No benefit reaches High.

### Medium 🟩 🟩

#### Invented Effect ⚠️ Conflicted ⭕️ Not Central to Hair Regrowth

Invented text.

### Low 🟩

#### Another Effect

### Speculative 🟨
"""
RISKS = "### High 🟥 🟥 🟥\n\n### Medium 🟥 🟥\n\n### Low 🟥\n\n#### Invented Harm  \n\nText.\n\n### Speculative 🟨\n"
MARKERS = """Text.

| Biomarker | Optimal Functional Range | Why Measure It? | Context/Notes |
|---|---|---|---|
| Marker A | none \\| stated | Safety check | invented |
| Marker B | none | Benefit check | invented |
"""


def markdown(benefits=BENEFITS, markers=MARKERS):
    special = {
        "Expected Benefits": benefits,
        "Potential Risks & Side Effects": RISKS,
        "Monitoring Protocol & Defining Success": markers,
    }
    return "# Title\n<!-- c -->\n" + "\n".join(
        f"## {t}\n\n{special.get(t, 'Invented.')}\n" for t in SECTION_TITLES
    )


def review(slug, name=None, **changes):
    row = {
        "slug": slug,
        "canonical_name": name or slug.title(),
        "alternate_names": [f"{slug} other"],
        "category": "compound",
        "topic": f"{slug} for Health",
        "url": f"https://evipedia.ai/{slug}",
        "doi": f"10.0/{slug}",
        "datePublished": "2026-01-01",
        "dateModified": "2026-01-02",
        "lastReviewed": "2026-01-03",
        "conclusion": "An invented conclusion.",
        "citation": [{"name": f"Study in {slug}", "url": STUDY, "pmid": "1"}],
        "markdown": markdown(),
    }
    return {**row, **changes}


def files(*rows, ambiguous=None):
    index = [
        {"permalink": r["url"], "ambiguous_names": (ambiguous or {}).get(r["slug"], [])}
        for r in rows
    ]
    categories = [
        {
            "canonical_name": "Isolates",
            "permalink": "https://evipedia.ai/isolates",
            "description": "Invented sentence.",
            "ep_categories": ["compound"],
        }
    ]
    corpus = "\n".join(json.dumps(r) for r in rows)
    return corpus.encode(), json.dumps(index).encode(), json.dumps(categories).encode()


def load(*rows, **kwargs):
    ambiguous = kwargs.pop("ambiguous", None)
    return import_release(read_files(*files(*rows, ambiguous=ambiguous)), NOW, **kwargs)


# scenario: evidence-catalog::one-permanent-address-per-entry
def test_an_entry_keeps_its_address_when_its_name_changes():
    load(review("alpha"))
    pk = Entry.objects.get().pk
    load(review("alpha", "New Name"))
    entry = Entry.objects.get()
    assert (entry.pk, entry.slug, entry.name) == (pk, "alpha", "New Name")
    with pytest.raises(IntegrityError), transaction.atomic():
        Entry.objects.create(source=entry.source, slug="alpha", category=entry.category)


# scenario: evidence-catalog::the-same-file-changes-nothing
def test_the_same_file_writes_nothing(django_assert_num_queries):
    load(review("alpha"))
    assert load(review("alpha")).release is None
    assert Release.objects.count() == 1


# scenario: evidence-catalog::a-changed-review-keeps-its-old-version
def test_a_changed_review_gets_a_version_and_the_old_one_stays(client):
    load(review("alpha"))
    load(review("alpha", markdown=markdown("### Low 🟩\n\n#### Only One\n")))
    old = client.get("/api/catalog/entries/alpha/versions/1/").json()
    new = client.get("/api/catalog/entries/alpha/").json()
    assert (old["version"], old["is_current"], len(old["findings"])) == (1, False, 3)
    assert (new["version"], new["is_current"], len(new["findings"])) == (2, True, 2)
    assert old["markers"] and old["citations"]
    listed = client.get("/api/catalog/entries/alpha/versions/").json()["versions"]
    assert [(v["version"], v["is_current"]) for v in listed] == [(2, True), (1, False)]
    # a text that comes back is the first version again
    load(review("alpha"))
    entry = Entry.objects.get()
    assert (entry.current_version.number, entry.versions.count()) == (1, 2)


# scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
def test_an_old_version_keeps_its_own_conclusion_and_findings(client):
    load(review("alpha", conclusion="Old words."))
    text = markdown("### Low 🟩\n\n#### Only One\n")
    load(review("alpha", conclusion="New words.", markdown=text))
    old = client.get("/api/catalog/entries/alpha/versions/1/").json()
    assert old["conclusion"] == "Old words."
    assert "Invented Effect" in [f["title"] for f in old["findings"]]
    new = client.get("/api/catalog/entries/alpha/versions/2/").json()
    assert new["conclusion"] == "New words."
    assert "Invented Effect" not in [f["title"] for f in new["findings"]]
    for number in ("3", "9" * 30):
        path = f"/api/catalog/entries/alpha/versions/{number}/"
        assert client.get(path).status_code == 404


# scenario: evidence-catalog::codes-carry-their-source-and-date
def test_an_entry_gives_the_codes_its_substance_holds_today(client):
    load(review("alpha"), review("beta"))
    load(review("alpha", conclusion="Changed."), review("beta"))
    substance = Substance.objects.create(name="Substance A")
    Entry.objects.filter(slug="alpha").update(substance=substance)
    for system, code, source, provisional in (
        ("pubchem_cid", "0000-A", "https://example.org/a", True),
        ("unii", "0000-B", "Invented label", False),
    ):
        SubstanceCode.objects.create(
            substance=substance,
            system=system,
            code=code,
            source=source,
            fetched_on=date(2026, 1, 5),
            provisional=provisional,
        )
    codes = client.get("/api/catalog/entries/alpha/").json()["codes"]
    assert codes == [
        {
            "system": "pubchem_cid",
            "code": "0000-A",
            "source": "https://example.org/a",
            "fetched_on": "2026-01-05",
            "provisional": True,
        },
        {
            "system": "unii",
            "code": "0000-B",
            "source": "Invented label",
            "fetched_on": "2026-01-05",
            "provisional": False,
        },
    ]
    old = client.get("/api/catalog/entries/alpha/versions/1/").json()
    assert (old["is_current"], old["codes"]) == (False, codes)
    unlinked = client.get("/api/catalog/entries/beta/").json()
    assert (unlinked["substance"], unlinked["codes"]) == (None, [])


# scenario: evidence-catalog::a-withdrawn-review-stays-readable
def test_a_withdrawn_review_stays_readable_and_can_return(client):
    load(review("alpha"), review("beta"))
    report = load(review("alpha"), accept_withdrawals=True)
    assert report.counts["withdrawn"] == 1
    shown = client.get("/api/catalog/entries/beta/").json()
    assert shown["state"] == "withdrawn" and shown["sections"]
    assert load(review("alpha"), review("beta")).counts["returned"] == 1
    assert Entry.objects.get(slug="beta").state == "live"


# scenario: evidence-catalog::a-broken-file-writes-nothing
@pytest.mark.parametrize(
    "bad",
    [
        {"slug": "a/b"},
        {"conclusion": ""},
        {"dateModified": "soon"},
        {"url": "http://evipedia.ai/x"},
        {"citation": [{"name": "x", "url": "javascript:alert(1)"}]},
        {"alternate_names": "text"},
    ],
)
def test_a_line_that_is_not_valid_refuses_the_whole_file(bad):
    with pytest.raises(ImportRefusedError, match="corpus line 2"):
        load(review("alpha"), {**review("beta"), **bad})
    assert not CatalogSource.objects.exists()


# scenario: evidence-catalog::a-broken-file-writes-nothing
def test_many_missing_entries_refuse_the_file():
    load(review("alpha"), review("beta"))
    with pytest.raises(ImportRefusedError, match="1 of 2"):
        load(review("alpha"))
    assert Release.objects.count() == 1
    assert Entry.objects.filter(state="live").count() == 2


def test_a_repeated_slug_and_an_empty_file_are_refused():
    with pytest.raises(ImportRefusedError, match="repeated"):
        load(review("alpha"), review("alpha"))
    with pytest.raises(ImportRefusedError, match="no review"):
        load()


# scenario: evidence-catalog::an-unknown-shape-is-kept-whole-and-reported
@pytest.mark.parametrize(
    "text",
    [
        "# Only a title",
        markdown().replace("## Examine", "## Something New"),
        markdown("### Certain\n\n#### X\n"),
        markdown("#### No level\n"),
        markdown("### Low 🟩\n\n#### X ⚠️ New Mark\n"),
        markdown(markers="no table"),
        markdown(markers=MARKERS + "| too | few |\n"),
    ],
)
def test_an_unknown_shape_is_kept_whole(text):
    with pytest.raises(ShapeError):
        parse_review(text)
    report = load(review("alpha", markdown=text))
    assert report.release.unknown_shape == ["alpha"]
    version = Entry.objects.get().current_version
    assert [(s.key, s.text) for s in version.sections.all()] == [
        ("whole", text.strip())
    ]
    assert not version.findings.exists() and not version.structure_ok


# scenario: evidence-catalog::levels-are-those-of-the-source
def test_levels_and_marks_are_those_of_the_source():
    load(review("alpha"))
    rows = Finding.objects.values_list(
        "side", "level", "title", "conflicted", "not_central_to"
    )
    assert list(rows) == [
        ("benefit", "medium", "Invented Effect", True, "Hair Regrowth"),
        ("benefit", "low", "Another Effect", False, ""),
        ("risk", "low", "Invented Harm", False, ""),
    ]
    version = Entry.objects.get().current_version
    assert version.finding_counts["benefit"] == {
        "high": 0,
        "medium": 1,
        "low": 1,
        "speculative": 0,
    }
    assert version.marker_rows.first().range_text == "none | stated"


# scenario: evidence-catalog::a-kind-is-never-guessed
def test_a_kind_that_the_table_does_not_give_is_unknown():
    report = load(review("alpha"), review("some_yoga", category="cancer"))
    assert report.release.unknown_kind == ["some_yoga"]
    assert Entry.objects.get(slug="alpha").kind == "substance"
    assert Entry.objects.get(slug="some_yoga").kind == "unknown"


def test_the_kind_table_refuses_a_word_that_is_not_a_kind(tmp_path):
    bad = tmp_path / "kinds.json"
    bad.write_text('{"categories": {"x": "food"}, "entries": {}}')
    with pytest.raises(ValueError, match="food"):
        importer.load_kinds(bad)


# scenario: evidence-catalog::one-study-leads-to-every-entry-that-cites-it
def test_a_study_exists_once_and_leads_to_both_entries(client):
    load(review("alpha"), review("beta"))
    study = client.get(f"/api/catalog/studies/{Study.objects.get().pk}/").json()
    assert study["pmid"] == "1"
    assert [(e["entry"]["slug"], e["label"]) for e in study["entries"]] == [
        ("alpha", "Study in alpha"),
        ("beta", "Study in beta"),
    ]


# scenario: evidence-catalog::every-text-carries-its-source
def test_every_answer_names_the_source_and_its_licence(client):
    load(review("alpha"))
    pk = Study.objects.get().pk
    for path in (
        "",
        "entries/",
        "entries/alpha/",
        "entries/alpha/versions/",
        "entries/alpha/versions/1/",
        "findings/",
        "markers/",
        f"studies/{pk}/",
    ):
        body = client.get(f"/api/catalog/{path}").json()
        source = body.get("source") or body["sources"][0]
        assert (source["name"], source["publisher"], source["licence"]) == (
            "Evipedia",
            "Forever Healthy Foundation",
            "CC BY 4.0",
        )
    entry = client.get("/api/catalog/entries/alpha/").json()
    assert entry["url"] == "https://evipedia.ai/alpha"
    assert entry["reviewed_on"] == "2026-01-03"


def test_search_and_filters(client):
    load(
        review("alpha", "Vitamin D3", alternate_names=["Sun Thing"]),
        review("beta", category="exercise"),
        ambiguous={"alpha": ["Sun Thing"]},
    )

    def slugs(query):
        body = client.get(f"/api/catalog/entries/?{query}").json()
        return [r["slug"] for r in body["results"]]

    assert slugs("q=vit d") == ["alpha"]
    assert slugs("q=THING") == ["alpha"]
    assert slugs("q=hing") == []
    assert slugs("category=section:isolates") == ["alpha"]
    assert slugs("kind=practice") == ["beta"]
    assert client.get("/api/catalog/entries/?kind=food").status_code == 400
    assert client.get("/api/catalog/entries/?page=0").status_code == 400
    names = client.get("/api/catalog/entries/alpha/").json()["other_names"]
    assert names == [{"name": "Sun Thing", "ambiguous": True}]
    found = client.get("/api/catalog/findings/?q=effect&side=benefit&level=low").json()
    assert [(r["entry"]["slug"], r["title"]) for r in found["results"]] == [
        ("alpha", "Another Effect"),
        ("beta", "Another Effect"),
    ]
    strongest_first = client.get("/api/catalog/findings/").json()["results"]
    assert [r["level"] for r in strongest_first] == ["medium"] * 2 + ["low"] * 4
    assert client.get("/api/catalog/markers/?q=marker a").json()["count"] == 2
    overview = client.get("/api/catalog/").json()
    assert overview["entries"] == 2
    assert {c["name"]: c["count"] for c in overview["categories"]} == {
        "Isolates": 1,
        "exercise": 1,
    }


def test_old_versions_and_withdrawn_entries_are_not_in_the_cross_lists(client):
    load(review("alpha"), review("beta"))
    load(review("alpha", conclusion="Changed."), accept_withdrawals=True)
    assert client.get("/api/catalog/findings/?q=harm").json()["count"] == 1
    assert client.get("/api/catalog/entries/none/").status_code == 404
    assert client.post("/api/catalog/entries/").status_code == 405


# scenario: evidence-catalog::lists-stay-constant-as-the-catalog-grows
@pytest.mark.parametrize("path", ["", "entries/", "findings/", "markers/"])
def test_a_list_needs_the_same_queries_for_more_entries(
    client, path, django_assert_num_queries
):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    load(review("a0"))
    with CaptureQueriesContext(
        connection,
    ) as one:
        client.get(f"/api/catalog/{path}")
    load(*(review(f"a{i}") for i in range(30)))
    with django_assert_num_queries(len(one)):
        client.get(f"/api/catalog/{path}")


def test_the_command_reads_a_folder_and_reports(tmp_path, capsys):
    names = ("evipedia-corpus.jsonl", "reviews.json", "categories.json")
    for name, data in zip(names, files(review("alpha")), strict=True):
        (tmp_path / name).write_bytes(data)
    call_command("import_evipedia", dir=str(tmp_path))
    call_command("import_evipedia", dir=str(tmp_path))
    out = capsys.readouterr().out
    assert "new: 1" in out and "nothing to write" in out
    (tmp_path / names[0]).write_text("{")
    with pytest.raises(CommandError, match="nothing was written"):
        call_command("import_evipedia", dir=str(tmp_path))


def test_the_command_downloads_the_three_files_and_refuses_a_huge_one(
    monkeypatch, capsys
):
    data = files(review("alpha"))
    published = dict(zip(import_evipedia.FILES, data, strict=True))
    asked = []

    def fake_urlopen(request, timeout):
        asked.append(request.full_url)
        return BytesIO(published[request.full_url.rsplit("/", 1)[-1]])

    monkeypatch.setattr(import_evipedia, "urlopen", fake_urlopen)
    monkeypatch.setattr(import_evipedia, "MAX_BYTES", 10)
    with pytest.raises(CommandError, match="larger than 10 bytes"):
        call_command("import_evipedia")
    assert not Entry.objects.exists()
    asked.clear()
    monkeypatch.setattr(import_evipedia, "MAX_BYTES", max(map(len, data)))
    call_command("import_evipedia")
    assert asked == [f"https://evipedia.ai/{name}" for name in import_evipedia.FILES]
    assert "new: 1" in capsys.readouterr().out


def test_reading_does_not_change_the_input():
    row = review("alpha")
    before = copy.deepcopy(row)
    load(row)
    assert row == before
