# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Substances, compound codes and names of the catalog entries (E01 t4a).

Entries, names, answers and compound numbers are invented; nothing calls the network.
"""

import json
import socket
from datetime import date
from http.client import HTTPException
from io import BytesIO
from urllib.error import HTTPError

import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from accounts.models import User
from catalog import importer, linking, pubchem
from catalog.linking import agreement
from catalog.management.commands import link_substances
from catalog.models import (
    CompoundAnswer,
    CompoundResult,
    Entry,
    FailedLookup,
    MarkerRow,
)
from catalog.pubchem import (
    LookupFailedError,
    PubChem,
    Reply,
    ServiceUnavailableError,
    address,
    read_cids,
)
from demo.extract import _substance_names
from substances.models import Substance, SubstanceCode, SubstanceSynonym
from substances.synonyms import accept_by_rule, resolve_name
from tests.test_catalog import load, review

pytestmark = pytest.mark.django_db
FETCHED = "2026-01-05"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test reached the network")

    monkeypatch.setattr(pubchem, "build_opener", refuse)


@pytest.fixture(autouse=True)
def _no_wikidata_item(monkeypatch):
    """Wikidata holds none of the compounds here: see test_catalog_wikidata.py."""

    class Empty:
        def ask(self, url):
            return []

    monkeypatch.setattr(link_substances, "Wikidata", Empty)


@pytest.fixture
def run(tmp_path, capsys):
    """Run the command on saved answers: {name: [cids]}."""

    def _run(answers):
        rows = [
            {"name": name, "cids": cids, "fetched_on": FETCHED}
            for name, cids in answers.items()
        ]
        text = "\n".join(json.dumps(r) for r in rows)
        (tmp_path / "answers.jsonl").write_text(text, encoding="utf-8")
        call_command("link_substances", dir=str(tmp_path))
        return capsys.readouterr().out

    return _run


@pytest.fixture
def staff():
    client = APIClient()
    client.force_authenticate(
        User.objects.create_user(email="s@example.com", password=None, is_staff=True)
    )
    return client


def entry(slug="alpha"):
    return Entry.objects.select_related("substance").get(slug=slug)


def outcome(slug="alpha"):
    return CompoundResult.objects.get(entry__slug=slug).outcome


def codes(slug="alpha"):
    return list(entry(slug).substance.codes.values_list("code", flat=True))


def shown(client, slug="alpha"):
    return client.get(f"/api/catalog/entries/{slug}/").json()


@pytest.mark.parametrize(
    ("main", "others", "expected"),
    [
        ([11], [[11]], ("agreed", 11)),
        ([11], [[11], []], ("agreed", 11)),
        ([11], [[]], ("only_main_name", None)),
        ([11], [], ("only_main_name", None)),
        ([11], [[11], [22]], ("names_disagree", None)),
        ([11], [[11], [11, 22]], ("names_disagree", None)),
        ([11], [[11, 22]], ("names_disagree", None)),
        ([11, 22], [[11]], ("main_name_several", None)),
        ([], [[11], [11]], ("main_name_not_found", None)),
        ([], [[], []], ("no_compound", None)),
    ],
)
def test_the_agreement_rule(main, others, expected):
    assert agreement(main, others) == expected


# scenario: evidence-catalog::a-code-needs-two-names-that-agree
def test_a_code_is_written_only_when_two_names_agree(run, staff):
    load(
        review("alpha", alternate_names=["Beside", "Third"]),
        review("beta", alternate_names=["beta two"]),
        review("gamma", alternate_names=["gamma two", "gamma three"]),
        review("delta", alternate_names=["delta two"]),
    )
    out = run(
        {
            "Alpha": [11],
            "Beside": [11],
            "Third": [],
            "Beta": [22],
            "beta two": [],
            "Gamma": [33],
            "gamma two": [33],
            "gamma three": [34],
            "Delta": [44],
            "delta two": [44, 45],
        }
    )
    assert codes("alpha") == ["11"]
    code = entry().substance.codes.get()
    assert (code.system, code.provisional) == ("pubchem_cid", True)
    assert (code.source, code.fetched_on) == (address("Alpha"), date(2026, 1, 5))
    assert codes("beta") == codes("gamma") == codes("delta") == []
    assert "agreed: 1" in out and "names_disagree: 2" in out

    rows = staff.get("/api/catalog/code-review/").json()["results"]
    assert {r["entry"]["slug"]: r["outcome"] for r in rows} == {
        "beta": "only_main_name",
        "gamma": "names_disagree",
        "delta": "names_disagree",
    }
    gamma = next(r for r in rows if r["entry"]["slug"] == "gamma")
    assert gamma["found"] == [
        {"name": "Gamma", "cids": [33]},
        {"name": "gamma two", "cids": [33]},
        {"name": "gamma three", "cids": [34]},
    ]


def test_the_code_review_list_is_for_staff_only(client):
    assert client.get("/api/catalog/code-review/").status_code in (401, 403)
    member = APIClient()
    member.force_authenticate(User.objects.create_user(email="m@example.com"))
    assert member.get("/api/catalog/code-review/").status_code == 403


# scenario: evidence-catalog::a-plant-has-no-compound-code
def test_a_plant_is_complete_without_a_code(run, client, staff):
    load(review("alpha"))
    assert shown(client)["no_single_compound"] is False
    run({"Alpha": []})  # one of its two names was not looked up yet
    assert shown(client)["no_single_compound"] is False
    assert "entries not looked up yet: 0" in run({"alpha other": []})
    body = shown(client)
    assert body["no_single_compound"] is True
    assert body["substance"] == entry().substance_id
    assert codes() == []
    assert staff.get("/api/catalog/code-review/").json()["results"] == []
    # a new name was not looked up: the sentence waits for the next run
    load(review("alpha", alternate_names=["alpha other", "newer"]))
    assert shown(client)["no_single_compound"] is False


def test_a_found_or_undecided_compound_is_not_called_absent(run, client):
    load(review("alpha"), review("beta"))
    run({"Alpha": [11], "alpha other": [11], "Beta": [22], "beta other": []})
    assert shown(client, "alpha")["no_single_compound"] is False
    assert shown(client, "beta")["no_single_compound"] is False


# scenario: evidence-catalog::a-shared-name-does-not-resolve
def test_a_shared_or_ambiguous_name_gives_candidates(run):
    load(
        review("alpha", "Shared"),
        review("beta", alternate_names=["shared"]),
        review("gamma", "Doubtful", alternate_names=["gamma two"]),
        review("delta"),
        ambiguous={"gamma": ["Doubtful"]},
    )
    run({"Doubtful": [33], "gamma two": [33], "Delta": [44], "delta other": [44]})
    shared = resolve_name("Shared")
    assert (shared.status, shared.reason) == ("ambiguous", "unreviewed_synonym")
    assert set(shared.candidate_ids) == {
        entry("alpha").substance_id,
        entry("beta").substance_id,
    }
    doubtful = resolve_name("doubtful")
    assert doubtful.substance is None
    assert doubtful.candidate_ids == [entry("gamma").substance_id]
    # the main name of one entry resolves; another name of it waits for a person
    assert resolve_name("DELTA").substance == entry("delta").substance
    assert resolve_name("delta other").reason == "unreviewed_synonym"
    # the extraction of public posts follows the same condition
    known = _substance_names()
    assert "shared" not in known and "doubtful" not in known
    assert known["delta"] == {entry("delta").substance_id}


def test_an_accepted_name_stores_the_rule_its_date_and_its_source(run, staff):
    load(review("alpha"))
    run({})
    rows = staff.get("/api/substances/synonyms/").json()
    main, other = rows
    assert (main["name"], main["language"]) == ("Alpha", "en")
    assert main["source"] == other["source"] == "https://evipedia.ai/alpha"
    assert (main["accepted_by"], main["reviewer"]) == ("rule", None)
    assert main["accepted_on"] and main["accepted_sources"] == [main["source"]]
    assert (other["accepted_by"], other["accepted_on"]) == ("", None)
    assert other["accepted_sources"] == []


def test_a_client_cannot_accept_by_rule_and_the_table_needs_a_date(staff):
    substance = Substance.objects.create(name="Invented")
    body = {"substance": substance.pk, "name": "x", "language": "en", "source": "s"}
    for key, value in (
        ("accepted_by", "rule"),
        ("accepted_on", "2026-01-01"),
        ("accepted_sources", ["s"]),
    ):
        answer = staff.post(
            "/api/substances/synonyms/", {**body, key: value}, format="json"
        )
        assert (answer.status_code, list(answer.json())) == (400, [key])
    synonym = SubstanceSynonym(
        substance=substance, name="x", normalised_name="x", language="en", source="s"
    )
    with pytest.raises(ValueError, match="sources"):
        accept_by_rule(synonym, [])
    synonym.accepted_by = "rule"
    with pytest.raises(IntegrityError), transaction.atomic():
        synonym.save()


def test_an_accepted_name_without_a_code_is_still_queued(run):
    """Q2672: the behaviour of a reviewed name without a code is kept."""
    load(review("alpha"))
    run({"Alpha": [], "alpha other": []})
    result = resolve_name("alpha")
    assert (result.status, result.reason) == ("ambiguous", "no_code")
    assert result.candidate_ids == [entry().substance_id]


def test_a_later_import_ends_the_acceptance_of_a_name_that_became_shared(run):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    assert resolve_name("alpha").status == "resolved"
    load(review("alpha"), review("beta", alternate_names=["ALPHA"]))
    assert resolve_name("alpha").status == "ambiguous"


def test_a_review_by_a_person_outlives_the_rule(run, staff):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    pk = SubstanceSynonym.objects.get(name="Alpha").pk
    assert staff.post(f"/api/substances/synonyms/{pk}/approve/").status_code == 200
    load(review("alpha"), review("beta", alternate_names=["ALPHA"]))
    synonym = SubstanceSynonym.objects.get(pk=pk)
    assert synonym.accepted_by == "" and synonym.reviewer is not None
    assert resolve_name("alpha").status == "resolved"


def test_two_entries_with_the_same_compound_are_shown_never_merged(run, staff):
    """Q2673: each keeps its substance and gets the code; staff see both."""
    load(review("alpha"), review("beta"))
    run({"Alpha": [11], "alpha other": [11], "Beta": [11], "beta other": [11]})
    assert entry("alpha").substance != entry("beta").substance
    assert codes("alpha") == codes("beta") == ["11"]
    rows = staff.get("/api/catalog/code-review/").json()["results"]
    assert [(r["entry"]["slug"], r["outcome"]) for r in rows] == [
        ("alpha", "agreed"),
        ("beta", "agreed"),
    ]
    beta = entry("beta").substance
    assert rows[0]["same_compound"] == [{"id": beta.pk, "name": beta.name}]


def test_a_second_run_and_a_later_import_keep_everything(run):
    load(review("alpha"), review("beta"))
    answers = {"Alpha": [11], "alpha other": [11], "Beta": [], "beta other": []}
    run(answers)

    def stored():
        models = (
            Substance,
            SubstanceSynonym,
            SubstanceCode,
            CompoundAnswer,
            CompoundResult,
        )
        links = Entry.objects.order_by("pk").values_list("pk", "substance")
        return [list(m.objects.order_by("pk").values()) for m in models], list(links)

    before = stored()
    out = run(answers)
    assert "substances created: 0, reused: 0" in out and "answers stored: 0" in out
    assert stored() == before
    load(review("alpha", conclusion="Changed."), review("beta"))
    assert stored() == before


def test_a_kind_changed_away_and_back_keeps_one_substance(run, monkeypatch):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    substance = entry().substance
    monkeypatch.setattr(importer, "load_kinds", lambda: ({"compound": "practice"}, {}))
    load(review("alpha", conclusion="Second."))
    assert (entry().kind, entry().substance) == ("practice", None)
    assert substance.codes.count() == 1
    assert resolve_name("alpha").status == "ambiguous"
    monkeypatch.undo()
    load(review("alpha", conclusion="Third."))
    assert "reused: 1" in run({})
    assert entry().substance == substance
    assert Substance.objects.count() == 1
    assert resolve_name("alpha").status == "resolved"


def test_only_live_substances_get_a_substance(run):
    load(review("alpha"), review("beta", category="exercise"), review("gamma"))
    load(review("alpha"), review("beta", category="exercise"), accept_withdrawals=True)
    run({})
    assert [s.name for s in Substance.objects.all()] == ["Alpha"]


def test_a_substance_typed_by_staff_is_reused_only_when_the_name_is_clear(run):
    typed = Substance.objects.create(name="ALPHA")
    unclear = Substance.objects.create(name="Beta")
    load(review("alpha"), review("beta"), ambiguous={"beta": ["Beta"]})
    run({})
    assert entry("alpha").substance == typed
    assert entry("beta").substance != unclear


def test_a_code_typed_by_staff_is_never_replaced(run):
    typed = Substance.objects.create(name="Alpha")
    SubstanceCode.objects.create(
        substance=typed,
        system="pubchem_cid",
        code="99",
        source="invented source",
        fetched_on=FETCHED,
    )
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    assert (codes(), outcome()) == (["99"], "stored_code_differs")


def test_a_code_goes_when_a_new_name_disagrees(run):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    load(review("alpha", alternate_names=["alpha other", "newer"]))
    assert codes() == ["11"]
    run({"newer": [12]})
    assert (codes(), outcome()) == ([], "names_disagree")


def add_staff_code(code):
    SubstanceCode.objects.create(
        substance=entry().substance,
        system="pubchem_cid",
        code=code,
        source="invented source",
        fetched_on=FETCHED,
    )


def test_a_staff_code_is_not_called_absent_when_no_name_is_found(run, client, staff):
    load(review("alpha"))
    run({"Alpha": [], "alpha other": []})
    assert shown(client)["no_single_compound"] is True
    add_staff_code("99")
    # at once, before the next run
    assert shown(client)["no_single_compound"] is False
    run({})
    assert (codes(), outcome()) == (["99"], "stored_code_differs")
    assert shown(client)["no_single_compound"] is False
    (row,) = staff.get("/api/catalog/code-review/").json()["results"]
    assert (row["entry"]["slug"], row["cid"]) == ("alpha", None)
    assert [f["cids"] for f in row["found"]] == [[], []]
    # without the code the entry is complete again
    SubstanceCode.objects.all().delete()
    run({})
    assert outcome() == "no_compound"
    assert shown(client)["no_single_compound"] is True
    assert staff.get("/api/catalog/code-review/").json()["results"] == []


def test_the_rule_still_owns_its_code_after_staff_add_another(run):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    add_staff_code("99")
    run({})
    assert (codes(), outcome()) == (["11", "99"], "stored_code_differs")
    run({})
    load(review("alpha", alternate_names=["alpha other", "newer"]))
    run({"newer": [12]})
    assert (codes(), outcome()) == (["99"], "names_disagree")
    assert CompoundResult.objects.get().written_cid is None


def test_a_code_corrected_by_staff_is_no_longer_owned_by_the_rule(run):
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    SubstanceCode.objects.update(source="invented source")
    load(review("alpha", alternate_names=["alpha other", "newer"]))
    run({"newer": [12]})
    assert codes() == ["11"]


def test_long_names_are_reported_and_never_cut(run):
    for_synonym, for_lookup = "x" * 201, "y" * 260
    load(review("alpha", alternate_names=[for_synonym, for_lookup]))
    out = run({"Alpha": [11], for_synonym: [11]})
    assert f"alpha: {for_synonym}" in out and f"alpha: {for_lookup}" in out
    assert not SubstanceSynonym.objects.exclude(name="Alpha").exists()
    assert codes() == [] and "entries not looked up yet: 1" in out


@pytest.mark.parametrize(
    "line",
    [
        "{",
        '{"name": "a"}',
        '{"name": 1, "cids": [], "fetched_on": "2026-01-01"}',
        '{"name": "a", "cids": [0], "fetched_on": "2026-01-01"}',
        '{"name": "a", "cids": "1", "fetched_on": "2026-01-01"}',
        '{"name": "a", "cids": [1], "fetched_on": "2999-01-01"}',
    ],
)
def test_a_wrong_file_of_answers_writes_nothing(line, tmp_path):
    load(review("alpha"))
    (tmp_path / "answers.jsonl").write_text(line)
    with pytest.raises(CommandError, match="line 1"):
        call_command("link_substances", dir=str(tmp_path))
    assert not Substance.objects.exists()


def test_wrong_options_are_refused(tmp_path):
    with pytest.raises(CommandError, match="nothing was written"):
        call_command("link_substances", dir=str(tmp_path / "none"))
    with pytest.raises(CommandError, match="--limit"):
        call_command("link_substances", limit=-1)


# --- without the network ---


def _refuse_every_connection(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test reached the network")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(link_substances, "PubChem", refuse)
    monkeypatch.setattr(link_substances, "Wikidata", refuse)


def _tables():
    models = (Substance, SubstanceSynonym, SubstanceCode, Entry, MarkerRow)
    return [list(m.objects.order_by("pk").values()) for m in models]


# scenario: evidence-catalog::substances-are-linked-without-the-network
def test_offline_links_the_catalog_and_a_second_run_changes_nothing(
    monkeypatch, capsys
):
    load(review("alpha"), review("beta"), review("gamma", category="exercise"))
    _refuse_every_connection(monkeypatch)
    call_command("link_substances", offline=True)
    out = capsys.readouterr().out
    assert "substances created: 2, reused: 0\nnames added: 4\n" in out
    assert "names accepted by rule: 2, no longer accepted: 0" in out
    assert "marker rows linked to a biomarker: 0, as written: 6" in out
    assert "answers stored" not in out and "Wikidata" not in out
    assert entry("alpha").substance and entry("beta").substance
    assert entry("gamma").substance is None
    before = _tables()
    call_command("link_substances", offline=True)
    out = capsys.readouterr().out
    assert "substances created: 0, reused: 0\nnames added: 0\n" in out
    assert "names accepted by rule: 0, no longer accepted: 0" in out
    assert _tables() == before
    # The block works: without --offline the command does ask.
    with pytest.raises(AssertionError, match="reached the network"):
        call_command("link_substances")


# scenario: evidence-catalog::substances-are-linked-without-the-network
def test_offline_with_an_empty_catalog_writes_nothing(monkeypatch, capsys):
    typed = Substance.objects.create(name="Invented")
    before = _tables()
    _refuse_every_connection(monkeypatch)
    call_command("link_substances", offline=True)
    assert "substances created: 0, reused: 0" in capsys.readouterr().out
    assert _tables() == before
    assert Substance.objects.get() == typed


# scenario: evidence-catalog::substances-are-linked-without-the-network
@pytest.mark.parametrize("other", [{"dir": "."}, {"dir": ""}, {"limit": 0}])
def test_offline_is_refused_with_dir_or_limit(other):
    load(review("alpha"))
    with pytest.raises(CommandError, match="--offline cannot be used"):
        call_command("link_substances", offline=True, **other)
    assert not Substance.objects.exists()


# --- PubChem ------------------------------------------------------------------------


def reply(status, body, throttling=""):
    return Reply(status, json.dumps(body).encode(), throttling)


def found(*cids):
    return reply(200, {"IdentifierList": {"CID": list(cids)}})


NOT_FOUND = reply(404, {"Fault": {"Code": "PUGREST.NotFound"}})


class FakePubChem:
    """Stands in for the client of the command; `answers` maps a name to its reply."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def __call__(self):
        return self

    def ask(self, url):
        self.asked.append(url)
        answer = self.answers.get(url)
        if answer is None:
            raise ServiceUnavailableError("no connection")
        if isinstance(answer, BaseException):
            raise answer
        return answer


def test_a_stopped_run_continues_and_asks_nothing_twice(monkeypatch, capsys):
    load(review("alpha"), review("beta"))
    fake = FakePubChem({address("Alpha"): [11], address("alpha other"): [11]})
    fake.answers[address("Beta")] = KeyboardInterrupt()
    monkeypatch.setattr(link_substances, "PubChem", fake)
    with pytest.raises(KeyboardInterrupt):
        call_command("link_substances")
    assert CompoundAnswer.objects.count() == 2
    fake.asked.clear()
    fake.answers |= {address("Beta"): [], address("beta other"): []}
    call_command("link_substances", limit=1)
    assert fake.asked == [address("Beta")]
    call_command("link_substances")
    call_command("link_substances")
    assert fake.asked == [address("Beta"), address("beta other")]
    assert (outcome("alpha"), outcome("beta")) == ("agreed", "no_compound")
    assert Substance.objects.count() == 2


def test_a_failure_is_never_stored_as_not_found(monkeypatch, capsys):
    load(review("alpha"), review("beta"))
    fake = FakePubChem({address("Alpha"): [11]})
    monkeypatch.setattr(link_substances, "PubChem", fake)
    with pytest.raises(CommandError, match="does not answer"):
        call_command("link_substances")
    assert [a.asked_as for a in CompoundAnswer.objects.all()] == ["Alpha"]
    assert "alpha other: no connection" in capsys.readouterr().out
    assert not CompoundResult.objects.exists()


def test_refused_names_do_not_keep_the_others_waiting(monkeypatch, capsys):
    names = ["alpha b", "alpha c"]
    load(review("alpha", alternate_names=names), review("beta"))
    refused = [address(n) for n in ("Alpha", *names)]
    fake = FakePubChem({url: LookupFailedError("status 400") for url in refused})
    fake.answers |= {address("Beta"): [], address("beta other"): []}
    monkeypatch.setattr(link_substances, "PubChem", fake)
    call_command("link_substances")
    assert outcome("beta") == "no_compound"
    assert "still to ask: 3" in capsys.readouterr().out
    # a refusal is not an answer: the names are asked again, and later answered
    assert not CompoundResult.objects.filter(entry__slug="alpha").exists()
    fake.answers |= {refused[0]: [11], refused[1]: [11], refused[2]: []}
    call_command("link_substances")
    assert outcome("alpha") == "agreed" and not FailedLookup.objects.exists()


def test_names_that_failed_are_asked_last_and_in_turn(monkeypatch, capsys):
    load(review("alpha", alternate_names=["alpha b", "alpha c"]), review("beta"))
    fake = FakePubChem({address("Beta"): [], address("beta other"): []})
    monkeypatch.setattr(link_substances, "PubChem", fake)
    with pytest.raises(CommandError, match="does not answer"):
        call_command("link_substances")
    failing = [address(n) for n in ("Alpha", "alpha b", "alpha c")]
    assert fake.asked == failing
    fake.asked.clear()
    call_command("link_substances", limit=3)
    assert fake.asked == [address("Beta"), address("beta other"), failing[0]]
    assert outcome("beta") == "no_compound"
    fake.asked.clear()
    call_command("link_substances", limit=1)
    assert fake.asked == [failing[1]]


def test_only_the_not_found_of_pubchem_is_not_found():
    assert read_cids(NOT_FOUND) == []
    assert read_cids(found(3, 2, 3)) == [2, 3]
    for bad in (
        Reply(404, b"<html>"),
        reply(404, {"Fault": {"Code": "Other"}}),
        reply(200, {"IdentifierList": {"CID": []}}),
        reply(200, {"IdentifierList": {"CID": [0]}}),
        reply(200, {"IdentifierList": {}}),
        reply(200, []),
        reply(400, {"Fault": {"Code": "PUGREST.BadRequest"}}),
    ):
        with pytest.raises(LookupFailedError) as refused:
            read_cids(bad)
        assert not isinstance(refused.value, ServiceUnavailableError)
    for status in (302, 403, 429, 503):
        with pytest.raises(ServiceUnavailableError):
            read_cids(reply(status, {}))


def test_the_client_waits_retries_and_gives_up():
    def client(*replies):
        waiting, slept = list(replies), []

        def fetch(url):
            answer = waiting.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer

        return PubChem(fetch, slept.append), slept

    busy = reply(503, {"Fault": {"Code": "PUGREST.ServerBusy"}})
    asker, slept = client(busy, OSError(), HTTPException(), found(5))
    assert asker.ask("u") == [5]
    assert slept == [0.5, 5, 0.5, 30, 0.5, 60, 0.5]
    for replies in ([OSError()] * 4, [busy] * 4):
        with pytest.raises(ServiceUnavailableError):
            client(*replies)[0].ask("u")
    with pytest.raises(LookupFailedError):
        client(reply(400, {}))[0].ask("u")
    near_limit = Reply(200, found(5).body, "Request Count status: Red (80%)")
    asker, slept = client(near_limit)
    assert asker.ask("u") == [5] and slept == [0.5, 60]


def test_a_request_names_nobody_follows_no_redirect_and_has_limits(monkeypatch):
    seen = []

    class Answer(BytesIO):
        status = 200
        headers = {"X-Throttling-Control": "Request Count status: Green (0%)"}

    class Opener:
        def __init__(self, body):
            self.body = body

        def open(self, request, timeout):
            seen.append((request, timeout))
            if isinstance(self.body, Exception):
                raise self.body
            return Answer(self.body)

    monkeypatch.setattr(pubchem, "build_opener", lambda *a: Opener(b"{}"))
    url = address("a/b & c")
    assert url.startswith("https://") and url.endswith("?name=a%2Fb%20%26%20c")
    assert pubchem.fetch(url).throttling.endswith("Green (0%)")
    request, timeout = seen[0]
    assert timeout == 35
    assert request.header_items() == [("User-agent", "catalog-name-lookup/1")]
    assert pubchem._NoRedirect().redirect_request(None, None, 302, "", {}, "") is None
    gone = HTTPError(url, 404, "Not Found", {}, BytesIO(b"{}"))
    monkeypatch.setattr(pubchem, "build_opener", lambda *a: Opener(gone))
    assert pubchem.fetch(url).status == 404
    monkeypatch.setattr(pubchem, "MAX_BYTES", 1)
    monkeypatch.setattr(pubchem, "build_opener", lambda *a: Opener(b"{}"))
    with pytest.raises(LookupFailedError, match="larger"):
        pubchem.fetch(url)


def test_linking_uses_names_from_evipedia_only(run):
    """No text of the review and nothing else from PubChem reaches the registry."""
    load(review("alpha"))
    run({"Alpha": [11], "alpha other": [11]})
    synonyms = entry().substance.synonyms.values_list("name", flat=True)
    assert sorted(synonyms) == ["Alpha", "alpha other"]
    assert entry().substance.substance_class == ""
    assert linking.names_to_ask() == ({}, [])
