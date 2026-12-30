# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The biomarker of a marker row (E01 t4c). Markers, names and codes are invented."""

from datetime import date

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from accounts.models import User
from catalog.linking import MarkerCounts, apply_marker_rule
from catalog.models import MarkerRow
from core.models import Biomarker, BiomarkerRole
from terminology.models import BiomarkerSynonym, Source, Unit
from tests.test_catalog import files, load, markdown, review

pytestmark = pytest.mark.django_db
ADMIN = "/admin/terminology/biomarkersynonym/"


def biomarker(code, name="Invented biomarker"):
    source, _ = Source.objects.get_or_create(
        name="invented source",
        defaults={
            "licence": "test only",
            "url": "https://example.org/invented",
            "retrieved_at": date(2026, 1, 1),
        },
    )
    unit, _ = Unit.objects.get_or_create(
        ucum_code="u1", defaults={"display": "u1", "source": source}
    )
    return Biomarker.objects.create(
        name=name,
        loinc_code=code,
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )


def named(target, name, *, reviewed=True, language="en", reviewer=None):
    return BiomarkerSynonym.objects.create(
        biomarker=target,
        name=name,
        language=language,
        source=target.source,
        reviewer=reviewer,
        reviewed_at=timezone.now() if reviewed else None,
    )


def with_markers(slug, *markers, **changes):
    head = "Text.\n\n| Biomarker | Optimal Functional Range | Why Measure It? | Context/Notes |\n|---|---|---|---|\n"
    rows = "".join(f"| {m} | none | invented | invented |\n" for m in markers)
    return review(slug, markdown=markdown(markers=head + rows), **changes)


def links():
    return dict(MarkerRow.objects.values_list("marker", "biomarker__loinc_code"))


@pytest.fixture
def staff():
    client = Client()
    client.force_login(
        User.objects.create_superuser(email="s@example.com", password=None)
    )
    return client


# scenario: evidence-catalog::a-marker-is-linked-only-by-a-reviewed-name
def test_only_an_exact_reviewed_name_of_one_biomarker_links(client):
    first, second = biomarker("0000-A", "Biomarker one"), biomarker("0000-B")
    named(first, "Marker A")
    named(first, "Marcatore A", language="it")
    named(first, "Marker C", reviewed=False)
    named(first, "Shared")
    named(second, "shared")
    markers = [
        "MARKER  a",
        "Marcatore A",
        "Marker A1",
        "Marker",
        "Marker A and Marker B",
        "Marker C",
        "Shared",
        # the name of a biomarker itself was reviewed by nobody
        "Biomarker one",
    ]
    load(with_markers("alpha", *markers))
    linked = {"MARKER  a", "Marcatore A"}
    assert links() == {m: "0000-A" if m in linked else None for m in markers}

    shown = client.get("/api/catalog/entries/alpha/").json()["markers"]
    assert [m["marker"] for m in shown] == markers
    assert shown[0]["biomarker"] == {"loinc_code": "0000-A", "name": "Biomarker one"}
    assert shown[2]["biomarker"] is None
    version = client.get("/api/catalog/entries/alpha/versions/1/").json()
    assert version["markers"] == shown
    rows = client.get("/api/catalog/markers/").json()["results"]
    assert {r["marker"]: r["biomarker"] for r in rows} == {
        m["marker"]: m["biomarker"] for m in shown
    }


def test_the_same_name_in_two_languages_is_still_one_biomarker():
    target = biomarker("0000-A")
    named(target, "Marker A")
    named(target, "Marker A", language="it")
    load(with_markers("alpha", "Marker A"))
    assert links() == {"Marker A": "0000-A"}


def test_a_link_ends_when_its_name_is_deleted_or_shared():
    first, second = biomarker("0000-A"), biomarker("0000-B")
    gone = named(first, "Marker A")
    named(first, "Marker B")
    load(with_markers("alpha", "Marker A", "Marker B"))
    assert links() == {"Marker A": "0000-A", "Marker B": "0000-A"}
    gone.delete()
    named(second, "Marker B")
    assert apply_marker_rule() == MarkerCounts(linked=0, as_written=2)
    assert links() == {"Marker A": None, "Marker B": None}
    # a name moved to another biomarker moves its link
    named(second, "Marker A")
    apply_marker_rule()
    assert links() == {"Marker A": "0000-B", "Marker B": None}


def test_a_new_import_links_its_rows_and_a_second_run_writes_nothing():
    named(biomarker("0000-A"), "Marker A")
    load(with_markers("alpha", "Marker A"))
    report = load(
        with_markers("alpha", "Marker A", "Marker B", conclusion="Changed."),
        with_markers("beta", "Marker A"),
    )
    # the rows of the old version are linked too, and are not counted
    assert report.markers == MarkerCounts(linked=2, as_written=1)
    assert MarkerRow.objects.filter(biomarker__isnull=False).count() == 3
    before = list(MarkerRow.objects.order_by("pk").values())
    with CaptureQueriesContext(connection) as queries:
        assert apply_marker_rule() == report.markers
    assert not [q for q in queries if q["sql"].startswith("UPDATE")]
    assert list(MarkerRow.objects.order_by("pk").values()) == before


def test_erasing_the_reviewer_keeps_the_link():
    reviewer = User.objects.create_user(email="r@example.com", password=None)
    row = named(biomarker("0000-A"), "Marker A", reviewer=reviewer)
    load(with_markers("alpha", "Marker A"))
    reviewer.delete()
    row.refresh_from_db()
    assert row.reviewer is None and row.reviewed_at is not None
    apply_marker_rule()
    assert links() == {"Marker A": "0000-A"}


def test_both_commands_apply_the_rule_and_print_the_counts(tmp_path, capsys):
    names = ("evipedia-corpus.jsonl", "reviews.json", "categories.json")
    data = files(with_markers("alpha", "Marker A", "Marker B"))
    for name, content in zip(names, data, strict=True):
        (tmp_path / name).write_bytes(content)
    (tmp_path / "answers.jsonl").write_text("")
    call_command("import_evipedia", dir=str(tmp_path))
    text = "marker rows linked to a biomarker: {}, as written: {}"
    assert text.format(0, 2) in capsys.readouterr().out
    named(biomarker("0000-A"), "Marker A")
    call_command("link_substances", dir=str(tmp_path))
    assert text.format(1, 1) in capsys.readouterr().out
    assert links() == {"Marker A": "0000-A", "Marker B": None}


@pytest.mark.parametrize("path", ["markers/", "entries/alpha/"])
def test_linked_rows_need_no_query_each(client, path, django_assert_num_queries):
    def load_linked(count):
        for i in range(Biomarker.objects.count(), count):
            named(biomarker(f"0000-{i}"), f"Marker {i}")
        load(with_markers("alpha", *(f"Marker {i}" for i in range(count))))
        assert MarkerRow.objects.filter(biomarker__isnull=True).count() == 0

    load_linked(1)
    with CaptureQueriesContext(connection) as one:
        client.get(f"/api/catalog/{path}")
    load_linked(50)
    with django_assert_num_queries(len(one)):
        body = client.get(f"/api/catalog/{path}").json()
    rows = body["results"] if "results" in body else body["markers"]
    assert len({r["biomarker"]["loinc_code"] for r in rows}) == 50


# --- the admin ----------------------------------------------------------------------


def test_saving_in_the_admin_is_the_review(staff):
    target = biomarker("0000-A", "Biomarker one")
    form = staff.get(f"{ADMIN}add/").content.decode()
    assert "Biomarker one (0000-A)" in form
    sent = {
        "biomarker": target.pk,
        "name": " Marker  A ",
        "language": "en",
        "source": target.source_id,
        # what the form does not offer is not read
        "reviewed_at": "2020-01-01",
        "normalised_name": "x",
    }
    before = timezone.now()
    assert staff.post(f"{ADMIN}add/", sent).status_code == 302
    row = BiomarkerSynonym.objects.get()
    assert (row.normalised_name, row.reviewer.email) == ("marker a", "s@example.com")
    assert row.reviewed_at >= before
    assert str(row) in staff.get(ADMIN).content.decode()

    first = row.reviewed_at
    change = staff.post(f"{ADMIN}{row.pk}/change/", {**sent, "name": "Marker B"})
    assert change.status_code == 302
    row.refresh_from_db()
    assert row.normalised_name == "marker b" and row.reviewed_at > first


def test_the_admin_refuses_a_repeated_and_a_too_long_name_in_words(staff):
    target = biomarker("0000-A")
    named(target, "Marker A")
    sent = {"biomarker": target.pk, "language": "en", "source": target.source_id}
    for name, message in (
        ("MARKER a", "already recorded"),
        # one letter that becomes two when case is folded
        ("ß" * 151, "at most 300 characters"),
    ):
        answer = staff.post(f"{ADMIN}add/", {**sent, "name": name})
        assert answer.status_code == 200 and message in answer.content.decode()
    assert BiomarkerSynonym.objects.count() == 1


def test_the_table_refuses_a_reviewer_without_a_time_and_empty_fields():
    target = biomarker("0000-A")
    reviewer = User.objects.create_user(email="r@example.com", password=None)
    for wrong in (
        {"name": "Marker A", "reviewed": False, "reviewer": reviewer},
        {"name": "  "},
        {"name": "Marker A", "language": ""},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            named(target, **wrong)


def test_no_name_is_seeded():
    assert not BiomarkerSynonym.objects.exists()
