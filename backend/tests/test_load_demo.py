# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""load_demo (x05 a4b): hand-written personas fixture, no crawl data, no network.
Substance names, codes and doses are synthetic."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from demo.models import DemoProvenance, current_provenance
from protocols.models import Protocol, ProtocolVersion
from substances.models import Substance, SubstanceCode, SubstanceSynonym
from terminology.models import Source, Unit

HASH = "ab" * 32
POST = {
    "kind": "post",
    "pseudonym": "poster-one",
    "site": "forum.example.org",
    "post_url": "https://forum.example.org/t/1",
    "post_date": "2024-01-05",
    "snapshot_hash": HASH,
}
SAMPLED = {"kind": "sampled", "note": "sampled from distribution 9999-1/mg/L"}


def persona(pid: str, labs: list) -> dict:
    return {"id": pid, "title": pid.title(), "labs": labs, "therapies": []}


def series(code: str, unit: str, points: list) -> dict:
    return {"loinc_code": code, "ucum": unit, "points": points}


def point(day: str, value: str, prov: dict) -> dict:
    return {"date": day, "value": value, "provenance": prov}


CODE = {"system": "unii", "code": "SYNTHETIC01"}
DAILY = {"frequency": 1, "period": 1, "periodUnit": "d"}
TWICE_DAILY = {"frequency": 2, "period": 1, "periodUnit": "d"}


def therapy(name: str, dose: str, day: str, prov: dict, **extra) -> dict:
    return {
        "substance_name": name,
        "substance_codes": [],
        "ucum": "mg",
        "timing": DAILY,
        "dose": dose,
        "date": day,
        "provenance": prov,
        **extra,
    }


THERAPIES = [
    # Found by its code: the name in the file is not a registry name.
    therapy("not a registry name", "2.50", "2024-03-01", POST, substance_codes=[CODE]),
    # Found by a reviewed synonym, after case and whitespace normalisation.
    therapy("Synthetic  Alias", "0.5", "2024-01-05", SAMPLED, timing=TWICE_DAILY),
    therapy("nothing known", "1", "2024-01-05", SAMPLED),
    therapy("synthetic twin", "1", "2024-01-05", SAMPLED),
    therapy("synthetic unreviewed", "1", "2024-01-05", SAMPLED),
    therapy("synthetic-drug-x", "1", "2024-01-05", SAMPLED, ucum="zz"),
    therapy(
        "synthetic-drug-x",
        "1",
        "2024-01-05",
        SAMPLED,
        timing={"frequency": 3, "period": 1, "periodUnit": "d"},
    ),
]


@pytest.fixture
def registry(catalogue) -> Substance:
    drug = Substance.objects.create(name="synthetic-drug-x")
    SubstanceCode.objects.create(
        substance=drug, source="test fixture", fetched_on=date(2026, 12, 1), **CODE
    )
    reviewer = User.objects.create_user(
        email="reviewer@demo.invalid", password="x-y-z-12345", is_demo=True
    )
    for name, reviewed in (("synthetic alias", True), ("synthetic unreviewed", False)):
        SubstanceSynonym.objects.create(
            substance=drug,
            name=name,
            normalised_name=name,
            language="en",
            source="test fixture",
            reviewer=reviewer if reviewed else None,
            reviewed_at=datetime(2026, 12, 1, tzinfo=UTC) if reviewed else None,
        )
    Substance.objects.create(name="synthetic twin")
    Substance.objects.create(name="Synthetic Twin")
    return drug


@pytest.fixture
def catalogue(db):
    source = Source.objects.create(
        name="fixture",
        licence="test only",
        url="https://example.org/fixture",
        retrieved_at=date(2026, 12, 1),
    )
    unit = Unit.objects.create(ucum_code="mg/L", display="mg/L", source=source)
    Unit.objects.create(ucum_code="mg", display="mg", source=source)
    Biomarker.objects.create(
        name="Fixture analyte",
        loinc_code="9999-1",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=source,
    )
    return unit


@pytest.fixture
def personas_file(tmp_path: Path) -> Path:
    data = {
        # Integers as build_personas writes them: exact, and not values.
        "seed": 7,
        "corpus": {"posts": 2, "snapshots": 1},
        "personas": [
            persona(
                "self-tracker",
                [
                    series(
                        "9999-1",
                        "mg/L",
                        [
                            point("2024-01-05", "1.20", POST),
                            point("2024-02-01", "3.1415", SAMPLED),
                        ],
                    ),
                    series("0000-0", "mg/L", [point("2024-01-05", "5", SAMPLED)]),
                    series("9999-1", "zz/zz", [point("2024-01-05", "5", SAMPLED)]),
                ],
            ),
            persona("clinician-guided-protocol", []),
            persona(
                "n-of-1-researcher",
                [series("9999-1", "mg/L", [point("2024-01-05", "7", SAMPLED)])],
            ),
        ],
    }
    data["personas"][1]["therapies"] = THERAPIES
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def password(settings):
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


def run(path: Path) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(path), stdout=out)
    return out.getvalue()


def snapshot() -> list[tuple]:
    return sorted(
        (
            r.report.owner.username,
            r.biomarker.loinc_code,
            r.reported_value,
            r.reported_unit,
            r.demo_provenance.kind,
        )
        for r in LabResult.objects.select_related("report__owner", "biomarker")
    )


def protocol_snapshot() -> list[tuple]:
    return [
        (
            p.owner.username,
            p.title,
            p.state,
            p.in_effect_since,
            p.interventions,
            sorted(
                p.demo_provenance.values_list("intervention_index", "kind", "post_url")
            ),
        )
        for p in Protocol.objects.select_related("owner")
    ]


LAB_PROVENANCE = DemoProvenance.objects.filter(result__isnull=False)
THERAPY_PROVENANCE = DemoProvenance.objects.filter(protocol__isnull=False)


# scenario: product-walkthrough::demo-personas-loaded-with-provenance
def test_personas_loaded_with_provenance(catalogue, personas_file):
    run(personas_file)
    users = User.objects.order_by("username")
    assert [u.username for u in users] == [
        "clinician-guided-protocol",
        "n-of-1-researcher",
        "self-tracker",
    ]
    assert all(u.is_demo and u.check_password("demo-pass-phrase-9") for u in users)
    assert LabResult.objects.count() == 3
    assert LAB_PROVENANCE.count() == LabResult.objects.count()
    for result in LabResult.objects.all():
        assert result.demo_provenance.result_id == result.pk
    post = LAB_PROVENANCE.get(kind="post")
    assert (post.pseudonym, post.site, post.post_url) == (
        "poster-one",
        "forum.example.org",
        "https://forum.example.org/t/1",
    )
    assert post.post_date == date(2024, 1, 5)
    assert post.snapshot_hash == HASH
    assert post.result.reported_value == Decimal("1.2")
    sampled = DemoProvenance.objects.get(result__reported_value=Decimal("3.1415"))
    assert sampled.kind == "sampled"
    assert sampled.note.startswith("sampled from distribution")
    assert LabReport.objects.filter(owner__username="self-tracker").count() == 2
    assert LabResult.objects.get(reported_value=Decimal("7")).reported_unit == "mg/L"


# scenario: product-walkthrough::demo-therapies-loaded-with-provenance
def test_therapies_loaded_with_provenance(registry, personas_file):
    out = run(personas_file)
    assert "load_demo: 1 protocols, 2 therapies" in out
    protocol = Protocol.objects.get()
    owner = protocol.owner
    assert owner.is_demo and owner.username == "clinician-guided-protocol"
    assert protocol.title == "Clinician-Guided-Protocol"
    assert (protocol.state, protocol.level) == ("draft", "")
    assert protocol.in_effect_since == date(2024, 1, 5)
    assert protocol.interventions == [
        {
            "name": "synthetic-drug-x",
            "amount": "2.50",
            "unit": "mg",
            "schedule": "daily",
        },
        {
            "name": "synthetic-drug-x",
            "amount": "0.5",
            "unit": "mg",
            "schedule": "twice daily",
        },
    ]
    assert THERAPY_PROVENANCE.count() == 2
    post = protocol.demo_provenance.get(intervention_index=0)
    assert (post.kind, post.pseudonym, post.site) == (
        "post",
        "poster-one",
        "forum.example.org",
    )
    assert (post.post_url, post.snapshot_hash) == (POST["post_url"], HASH)
    assert post.post_date == date(2024, 1, 5)
    sampled = protocol.demo_provenance.get(intervention_index=1)
    assert sampled.kind == "sampled"
    assert sampled.note.startswith("sampled from distribution")
    assert LAB_PROVENANCE.count() == LabResult.objects.count() == 3


# scenario: product-walkthrough::demo-therapies-loaded-with-provenance
def test_protocol_returned_by_the_api_for_its_demo_user_only(registry, personas_file):
    run(personas_file)
    client = APIClient()
    client.force_authenticate(User.objects.get(username="clinician-guided-protocol"))
    rows = client.get("/api/protocols/").json()
    assert [row["id"] for row in rows] == [Protocol.objects.get().pk]
    assert [i["amount"] for i in rows[0]["interventions"]] == ["2.50", "0.5"]
    client.force_authenticate(User.objects.get(username="self-tracker"))
    assert client.get("/api/protocols/").json() == []


# scenario: product-walkthrough::unmapped-demo-therapy-skipped
def test_unmapped_therapies_skipped(registry, personas_file):
    before = (
        Substance.objects.count(),
        Unit.objects.count(),
        Biomarker.objects.count(),
    )
    out = run(personas_file)
    # Unknown name and unreviewed synonym; two substances share a name; zz; 3x daily.
    assert "skipped 2 therapies (no-substance)" in out
    assert "skipped 1 therapies (ambiguous-substance)" in out
    assert "skipped 1 therapies (no-unit)" in out
    assert "skipped 1 therapies (no-timing)" in out
    assert before == (
        Substance.objects.count(),
        Unit.objects.count(),
        Biomarker.objects.count(),
    )
    assert len(Protocol.objects.get().interventions) == 2
    assert DemoProvenance.objects.count() == 5


# scenario: product-walkthrough::unmapped-demo-therapy-skipped
def test_persona_with_no_loadable_therapy_gets_no_protocol(catalogue, personas_file):
    out = run(personas_file)
    assert "load_demo: 0 protocols, 0 therapies" in out
    assert "skipped 7 therapies (no-substance)" in out
    assert not Protocol.objects.exists()
    assert not Substance.objects.exists()
    assert not THERAPY_PROVENANCE.exists()


# scenario: product-walkthrough::edited-demo-therapy-loses-its-provenance
def test_edited_intervention_loses_its_provenance(registry, personas_file):
    run(personas_file)
    protocol = Protocol.objects.get()
    assert sorted(current_provenance(protocol)) == [0, 1]
    client = APIClient()
    client.force_authenticate(protocol.owner)
    edited = [dict(protocol.interventions[0]), dict(protocol.interventions[1])]
    edited[1]["amount"] = "40"  # typed by the user, in no post and no distribution
    url = f"/api/protocols/{protocol.pk}/"
    response = client.patch(url, {"interventions": edited}, format="json")
    assert response.status_code == 200, response.content
    protocol.refresh_from_db()
    assert protocol.interventions[1]["amount"] == "40"
    # The untouched intervention keeps its post; the edited one has no row left.
    assert list(protocol.demo_provenance.values_list("intervention_index", "kind")) == [
        (0, "post")
    ]
    assert sorted(current_provenance(protocol)) == [0]
    # Removing the first one moves the other to position 0: the post row must not
    # follow the position and vouch for the user's dose.
    response = client.patch(url, {"interventions": edited[1:]}, format="json")
    assert response.status_code == 200, response.content
    protocol.refresh_from_db()
    assert not protocol.demo_provenance.exists()
    assert current_provenance(protocol) == {}
    # A reload puts the loaded therapies and their provenance back.
    run(personas_file)
    assert sorted(current_provenance(Protocol.objects.get())) == [0, 1]


# scenario: product-walkthrough::edited-demo-therapy-loses-its-provenance
def test_reader_ignores_a_row_whose_intervention_changed_without_a_save(
    registry, personas_file
):
    run(personas_file)
    protocol = Protocol.objects.get()
    changed = [{**protocol.interventions[0], "amount": "9"}, protocol.interventions[1]]
    # A queryset update sends no signal, so the row is still there.
    Protocol.objects.filter(pk=protocol.pk).update(interventions=changed)
    protocol.refresh_from_db()
    assert protocol.demo_provenance.count() == 2
    assert sorted(current_provenance(protocol)) == [1]


def test_provenance_points_to_exactly_one_target(registry, personas_file):
    run(personas_file)
    protocol, result = Protocol.objects.get(), LabResult.objects.first()
    on_protocol = {"protocol": protocol, "intervention_hash": HASH}
    bad = [
        {},
        {"result": result, **on_protocol, "intervention_index": 5},
        {"result": result, "intervention_hash": HASH},
        on_protocol,
        {"protocol": protocol, "intervention_index": 5},  # vouches for nothing
        {**on_protocol, "intervention_index": 0},  # already has its row
    ]
    for target in bad:
        with pytest.raises(IntegrityError), transaction.atomic():
            DemoProvenance.objects.create(kind="sampled", note="n", **target)


def _therapy_file(tmp_path: Path, **changes) -> Path:
    one = {**therapy("synthetic-drug-x", "1", "2024-01-05", SAMPLED), **changes}
    data = {"personas": [{**persona("self-tracker", []), "therapies": [one]}]}
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"dose": 1.5}, "decimal strings"),
        ({"dose": 1}, "lacks a text value for 'dose'"),
        ({"dose": "1e3"}, "cannot be stored"),
        ({"dose": " 1"}, "would not be stored exactly"),
        ({"date": "05/01/2024"}, "bad date"),
        ({"substance_codes": {}}, "substance_codes must be a list"),
        ({"timing": "daily"}, "timing must be an object"),
    ],
)
def test_malformed_therapy_refused(registry, tmp_path, changes, message):
    with pytest.raises(CommandError, match=message):
        run(_therapy_file(tmp_path, **changes))
    assert not Protocol.objects.exists()
    assert not User.objects.filter(username="self-tracker").exists()


# scenario: product-walkthrough::load-demo-refused-on-real-database
def test_refused_on_real_database(registry, personas_file):
    User.objects.create_user(email="real@example.com", password="x-y-z-12345")
    with pytest.raises(CommandError, match="not a demo user"):
        run(personas_file)
    assert User.objects.count() == 2  # the fixture's reviewer and the real user
    assert LabResult.objects.count() == 0
    assert Protocol.objects.count() == 0
    assert DemoProvenance.objects.count() == 0


def test_refused_when_dataset_check_fails(catalogue, tmp_path):
    bad = tmp_path / "personas.json"
    bad.write_text(json.dumps({"personas": [{"id": "x"}]}), encoding="utf-8")
    with pytest.raises(CommandError, match="fails the dataset check"):
        run(bad)
    assert User.objects.count() == 0


def test_unset_password_skips(catalogue, personas_file, settings):
    settings.BIOHACKIT_DEMO_PASSWORD = ""
    assert "unset, skipping" in run(personas_file)
    assert User.objects.count() == 0


# scenario: product-walkthrough::load-demo-reload-idempotent
def test_reload_is_idempotent(registry, personas_file):
    def counts() -> tuple[int, ...]:
        return (
            User.objects.count(),
            LabReport.objects.count(),
            LabResult.objects.count(),
            Protocol.objects.count(),
            ProtocolVersion.objects.count(),
            DemoProvenance.objects.count(),
        )

    run(personas_file)
    first, first_protocols, first_counts = snapshot(), protocol_snapshot(), counts()
    run(personas_file)
    assert snapshot() == first
    assert protocol_snapshot() == first_protocols
    assert counts() == first_counts
    assert first_counts[2:] == (3, 1, 0, 5)


# scenario: product-walkthrough::unmapped-demo-series-skipped
def test_unmapped_series_skipped(catalogue, personas_file):
    biomarkers = Biomarker.objects.count()
    out = run(personas_file)
    assert "skipped 1 series (no-biomarker)" in out
    assert "skipped 1 series (no-unit)" in out
    assert Biomarker.objects.count() == biomarkers
    assert not LabResult.objects.filter(biomarker__loinc_code="0000-0").exists()
    assert LabResult.objects.count() == 3


def _mutated(tmp_path: Path, mutate) -> Path:
    data = {
        "personas": [
            persona(
                "self-tracker",
                [series("9999-1", "mg/L", [point("2024-01-05", "1", dict(POST))])],
            )
        ]
    }
    mutate(data["personas"][0]["labs"][0]["points"][0])
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_numeric_value_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p.update(value=1.2))
    with pytest.raises(CommandError, match="decimal strings"):
        run(path)
    assert not LabResult.objects.exists()


def test_post_without_pseudonym_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p["provenance"].pop("pseudonym"))
    with pytest.raises(CommandError, match="pseudonym"):
        run(path)


def test_seven_decimals_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p.update(value="1.1234567"))
    with pytest.raises(CommandError, match="cannot be stored"):
        run(path)
    assert not LabResult.objects.exists()


def test_non_http_post_url_refused(catalogue, tmp_path):
    path = _mutated(
        tmp_path, lambda p: p["provenance"].update(post_url="javascript:alert(1)")
    )
    with pytest.raises(CommandError, match="http"):
        run(path)
    assert not LabResult.objects.exists()


def test_repeated_persona_id_refused(catalogue, tmp_path):
    labs = [series("9999-1", "mg/L", [point("2024-01-05", "1", SAMPLED)])]
    data = {"personas": [persona("self-tracker", labs), persona("self-tracker", labs)]}
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(CommandError, match="unique"):
        run(path)
    assert User.objects.count() == 0
