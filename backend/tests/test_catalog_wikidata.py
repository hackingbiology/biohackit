# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Codes and names from Wikidata, and names that two sources give (E01 t4b).

Substances, compound numbers, items and codes are invented; nothing calls the network.
"""

import json
from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction

from accounts.models import User
from catalog import compounds, importer, pubchem
from catalog.management.commands import link_substances
from catalog.models import (
    CompoundAnswer,
    CompoundResult,
    Entry,
    FailedCompoundLookup,
    WikidataAnswer,
    WikidataRow,
)
from catalog.pubchem import (
    AskedToWaitError,
    LookupFailedError,
    PubChem,
    Reply,
    ServiceUnavailableError,
)
from catalog.wikidata import Wikidata, query_url, read_items
from substances.models import Substance, SubstanceCode, SubstanceSynonym
from substances.synonyms import resolve_name
from tests.test_catalog import load, review

pytestmark = pytest.mark.django_db
FETCHED = "2026-01-05"
REVIEW = "https://evipedia.ai/alpha"
ITEM = "https://www.wikidata.org/wiki/Q900000001"
OTHER_ITEM = "https://www.wikidata.org/wiki/Q900000002"
ALPHA = {"Substance A": [11], "Name A": [11]}


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test reached the network")

    monkeypatch.setattr(pubchem, "build_opener", refuse)


def item(number=1, cid=11, unii=("INVENTED-A",), atc=("0000-A",), **names):
    """An item; names by language, "_" for "-": it=["Nome A"]."""
    return {
        "item": f"Q90000000{number}",
        "cids": [cid],
        "unii": list(unii),
        "atc": list(atc),
        "names": [
            {"language": language.replace("_", "-"), "name": name}
            for language, found in names.items()
            for name in found
        ],
    }


@pytest.fixture
def run(tmp_path, capsys):
    """Run the command on saved answers: names -> CIDs, and CID -> items."""

    def _run(names=None, items=None):
        for file, key, value, answers in (
            ("answers.jsonl", "name", "cids", names or {}),
            ("wikidata.jsonl", "cid", "items", items or {}),
        ):
            lines = [
                json.dumps({key: k, value: v, "fetched_on": FETCHED})
                for k, v in answers.items()
            ]
            (tmp_path / file).write_text("\n".join(lines), encoding="utf-8")
        call_command("link_substances", dir=str(tmp_path))
        return capsys.readouterr().out

    return _run


def alpha(**changes):
    return review("alpha", "Substance A", **{"alternate_names": ["Name A"], **changes})


def substance(slug="alpha"):
    return Entry.objects.get(slug=slug).substance


def codes(slug="alpha"):
    rows = substance(slug).codes.exclude(system="pubchem_cid")
    return sorted(rows.values_list("system", "code"))


def synonym(name, language="en"):
    return SubstanceSynonym.objects.get(name=name, language=language)


def names_in(*languages):
    rows = SubstanceSynonym.objects.filter(language__in=languages)
    return list(rows.values_list("language", "name"))


# scenario: evidence-catalog::a-name-confirmed-by-two-sources-resolves
def test_a_name_that_both_sources_give_resolves(run):
    load(alpha(alternate_names=["Name A", "Only Evipedia"]))
    run({**ALPHA, "Only Evipedia": []}, {11: [item(en=["name a", "Only Wikidata"])]})
    found = resolve_name("NAME A")
    assert (found.status, found.substance) == ("resolved", substance())
    row = synonym("Name A")
    assert (row.accepted_by, row.accepted_sources) == ("rule", [REVIEW, ITEM])
    assert (row.reviewer, row.source) == (None, REVIEW)
    assert resolve_name("Only Evipedia").reason == "unreviewed_synonym"
    assert resolve_name("Only Wikidata").status == "ambiguous"
    assert not SubstanceSynonym.objects.filter(name="Only Wikidata").exists()
    # without the second source the name waits for a person again
    WikidataAnswer.objects.all().delete()
    run()
    assert resolve_name("Name A").reason == "unreviewed_synonym"
    assert synonym("Name A").accepted_sources == []
    assert synonym("Substance A").accepted_sources == [REVIEW]


def test_codes_are_written_with_the_item_and_the_date(run):
    load(alpha())
    out = run(ALPHA, {11: [item(atc=["0000-A", "0000-B"])]})
    assert codes() == [("atc", "0000-A"), ("atc", "0000-B"), ("unii", "INVENTED-A")]
    for code in substance().codes.exclude(system="pubchem_cid"):
        assert (code.source, code.fetched_on) == (ITEM, date(2026, 1, 5))
        assert code.provisional is True
    assert "codes added: 3" in out


def test_italian_and_chinese_names_wait_for_a_person(run):
    load(alpha())
    names = {"it": ["Nome A", "nome  a"], "zh": ["甲"], "zh_hans": ["甲", "乙"]}
    run(ALPHA, {11: [item(mul=["Word"], en=["Word"], **names)]})
    assert names_in("it", "zh", "zh-hans", "mul") == [
        ("it", "Nome A"),
        ("zh", "甲"),
        ("zh-hans", "乙"),
    ]
    row = synonym("Nome A", "it")
    assert (row.source, row.accepted_by, row.reviewed_at) == (ITEM, "", None)
    for name in ("Nome A", "甲", "乙"):
        assert resolve_name(name).reason == "unreviewed_synonym"


def test_an_italian_name_that_the_review_gives_too_is_accepted(run):
    load(alpha())
    run(ALPHA, {11: [item(it=["Name A"])]})
    assert synonym("Name A", "it").accepted_sources == [REVIEW, ITEM]
    assert synonym("Name A", "en").accepted_sources == [REVIEW, ITEM]


@pytest.mark.parametrize(
    "items",
    [
        [item(1, en=["Name A"], it=["Nome A"]), item(2, en=["Name A"])],
        [{**item(en=["Name A"], it=["Nome A"]), "cids": [11, 12]}],
    ],
)
def test_a_compound_without_one_clear_item_gets_nothing(run, items):
    load(alpha())
    out = run(ALPHA, {11: items})
    assert codes() == [] and names_in("it") == []
    assert resolve_name("Name A").status == "ambiguous"
    assert "compounds without one clear item or UNII: 1" in out
    assert "  11: Q900000001" in out


def test_no_item_is_normal_and_several_unii_are_not_chosen(run):
    load(alpha(), review("beta"))
    out = run(
        {**ALPHA, "Beta": [22], "beta other": [22]},
        {11: [], 22: [item(2, cid=22, unii=["INVENTED-B", "INVENTED-C"])]},
    )
    assert codes() == [] and codes("beta") == [("atc", "0000-A")]
    assert "or UNII: 1" in out and "22: Q900000002, several UNII" in out


def test_a_shared_or_ambiguous_name_is_not_accepted_with_two_sources(run):
    load(
        alpha(alternate_names=["Name A", "Shared", "Doubtful"]),
        review("beta", alternate_names=["shared"]),
        ambiguous={"alpha": ["Doubtful"]},
    )
    names = {**ALPHA, "Shared": [11], "Doubtful": [11], "Beta": [22]}
    run(names, {11: [item(en=["Name A", "Shared", "Doubtful"])]})
    assert resolve_name("Name A").status == "resolved"
    for name in ("Shared", "Doubtful"):
        assert resolve_name(name).reason == "unreviewed_synonym"


def test_a_name_wikidata_gives_for_two_compounds_is_not_accepted(run):
    load(alpha(), review("beta"))
    run(
        {**ALPHA, "Beta": [22], "beta other": [22]},
        {11: [item(en=["Name A"])], 22: [item(2, cid=22, it=["name a"])]},
    )
    assert resolve_name("Name A").reason == "unreviewed_synonym"


def test_a_confirmed_name_that_becomes_shared_stops_at_the_import(run):
    load(alpha())
    run(ALPHA, {11: [item(en=["Name A"])]})
    assert resolve_name("Name A").status == "resolved"
    load(alpha(), review("beta", alternate_names=["Name A"]))
    assert resolve_name("Name A").status == "ambiguous"
    load(alpha(), accept_withdrawals=True)
    # the withdrawn entry still holds the name
    assert resolve_name("Name A").status == "ambiguous"


def add_code(system, code):
    return SubstanceCode.objects.create(
        substance=substance(),
        system=system,
        code=code,
        source="invented source",
        fetched_on=FETCHED,
    )


@pytest.mark.parametrize("code", ["TYPED-A", "INVENTED-A"])
def test_a_code_typed_by_staff_stays_and_nothing_is_added_to_it(run, code):
    load(alpha())
    run(ALPHA)
    for system in ("unii", "atc"):
        add_code(system, code)
    before = list(substance().codes.values())
    run(items={11: [item()]})
    assert list(substance().codes.values()) == before
    SubstanceCode.objects.filter(system="pubchem_cid").delete()
    CompoundAnswer.objects.update(cids=[12])
    run()
    assert codes() == [("atc", code), ("unii", code)]


def test_a_code_corrected_by_staff_is_theirs(run):
    load(alpha())
    run(ALPHA, {11: [item(atc=["0000-A", "0000-B"])]})
    SubstanceCode.objects.filter(code="0000-A").update(code="0000-Z")
    SubstanceCode.objects.filter(code="INVENTED-A").update(source="invented source")
    run()
    kept = [("atc", "0000-B"), ("atc", "0000-Z"), ("unii", "INVENTED-A")]
    assert codes() == kept
    CompoundAnswer.objects.update(cids=[])
    run()
    assert codes() == kept[1:]


def test_a_cid_typed_by_staff_is_used_unless_pubchem_contradicts_the_name(run):
    load(alpha(alternate_names=["Name A", "Name B"]))
    run({"Substance A": [], "Name A": [], "Name B": [12]})
    assert codes() == []
    add_code("pubchem_cid", "11")
    run(items={11: [item(en=["Name A", "Name B"])]})
    assert ("unii", "INVENTED-A") in codes()
    assert resolve_name("Name A").status == "resolved"
    assert resolve_name("Name B").status == "ambiguous"
    # with a second CID nothing says which compound is meant
    add_code("pubchem_cid", "12")
    run()
    assert codes() == [] and resolve_name("Name A").status == "ambiguous"


def test_a_cid_that_is_not_a_number_is_not_asked(run):
    load(alpha())
    run({"Substance A": [], "Name A": []})
    add_code("pubchem_cid", "CID 11")
    assert compounds.cids_to_ask() == []


@pytest.mark.parametrize("cids", [[], [12]])
def test_a_removed_or_changed_cid_withdraws_what_it_gave(run, cids):
    load(alpha())
    run(ALPHA, {11: [item(en=["Name A"], it=["Nome A", "Nome B"])]})
    approved = synonym("Nome B", "it")
    person = User.objects.create_user(email="r@example.com", is_staff=True)
    approved.reviewer, approved.reviewed_at = person, "2026-01-06T00:00:00Z"
    approved.save()
    CompoundAnswer.objects.update(cids=cids)
    out = run()
    assert "withdrawn: 3" in out
    assert codes() == []
    assert names_in("it") == [("it", "Nome B")]  # a person approved it
    assert synonym("Name A").accepted_by == ""
    assert synonym("Substance A").accepted_sources == [REVIEW]
    assert not WikidataRow.objects.exists()
    if cids:
        run(items={12: [item(2, cid=12, en=["Name A"], it=["Nome C"])]})
        assert ("unii", "INVENTED-A") in codes()
        assert set(
            substance().codes.exclude(system="pubchem_cid").values_list("source")
        ) == {(OTHER_ITEM,)}
        assert synonym("Name A").accepted_sources == [REVIEW, OTHER_ITEM]
        assert names_in("it") == [("it", "Nome B"), ("it", "Nome C")]


def test_a_substance_without_its_entry_keeps_the_codes_of_its_cid(run, monkeypatch):
    load(alpha())
    run(ALPHA, {11: [item(en=["Name A"])]})
    left = substance()
    monkeypatch.setattr(importer, "load_kinds", lambda: ({"compound": "practice"}, {}))
    load(alpha(conclusion="Second."))
    assert substance() is None
    run()
    assert left.codes.count() == 3
    assert resolve_name("Name A").status == "ambiguous"


def test_long_names_and_codes_are_reported_and_never_cut(run):
    load(alpha())
    name, code = "x" * 201, "C" * 65
    out = run(ALPHA, {11: [item(atc=[code], it=[name], en=["y" * 201])]})
    assert "names and codes too long: 2" in out
    assert f"11: {name}" in out and f"11: {code}" in out and "yyy" not in out
    assert names_in("it") == [] and codes() == [("unii", "INVENTED-A")]


def test_a_row_is_a_code_or_a_synonym():
    with pytest.raises(IntegrityError), transaction.atomic():
        WikidataRow.objects.create(kind="it", text="Nome A", source=ITEM)


# --- Runs ---------------------------------------------------------------------------


class Fake:
    """Stands in for a client of the command; `answers` maps an address to its reply."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def __call__(self):
        return self

    def ask(self, url):
        self.asked.append(url)
        answer = self.answers[url]
        if isinstance(answer, BaseException):
            raise answer
        return answer


@pytest.fixture
def three(run, monkeypatch):
    """Three entries with a CID each, and a Wikidata that is still to be asked."""
    load(alpha(), review("beta"), review("gamma"))
    others = {
        f"{n}{s}": [c] for n, c in (("beta", 22), ("gamma", 33)) for s in ("", " other")
    }
    run({**ALPHA, **others})
    fake = Fake({})
    monkeypatch.setattr(link_substances, "Wikidata", fake)
    monkeypatch.setattr(link_substances, "PubChem", Fake({}))
    return fake


def test_a_stopped_run_continues_and_a_second_one_writes_nothing(three):
    first, second, third = (query_url(cid) for cid in (11, 22, 33))
    three.answers = {first: [item(en=["Name A"], it=["Nome A"])]}
    three.answers[second] = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        call_command("link_substances")
    assert [a.cid for a in WikidataAnswer.objects.all()] == [11]
    three.asked.clear()
    three.answers |= {second: [item(2, cid=22)], third: []}
    call_command("link_substances", limit=1)
    assert three.asked == [second]
    assert codes() and codes("beta") and resolve_name("Name A").status == "resolved"
    call_command("link_substances")
    assert three.asked == [second, third]

    def stored():
        models = (
            Substance,
            SubstanceSynonym,
            SubstanceCode,
            CompoundResult,
            WikidataAnswer,
            WikidataRow,
        )
        return [list(m.objects.order_by("pk").values()) for m in models]

    before = stored()
    call_command("link_substances")
    assert three.asked == [second, third]
    assert stored() == before


def test_a_failure_is_not_an_answer_and_is_asked_again_last(three, capsys):
    first, second, third = (query_url(cid) for cid in (11, 22, 33))
    three.answers = {first: LookupFailedError("status 400"), second: [], third: []}
    call_command("link_substances", limit=2)
    assert [a.cid for a in WikidataAnswer.objects.all()] == [22]
    assert "11: status 400" in capsys.readouterr().out
    three.asked.clear()
    three.answers[first] = [item()]
    call_command("link_substances")
    assert three.asked == [third, first]
    assert codes() and not FailedCompoundLookup.objects.exists()


def test_the_run_stops_when_wikidata_does_not_answer_or_asks_to_wait(three):
    urls = [query_url(cid) for cid in (11, 22, 33)]
    three.answers = dict.fromkeys(urls, AskedToWaitError("status 429"))
    with pytest.raises(CommandError, match="^Wikidata does not answer"):
        call_command("link_substances")
    assert len(three.asked) == 1
    three.answers = dict.fromkeys(urls, ServiceUnavailableError("no connection"))
    with pytest.raises(CommandError, match="^Wikidata does not answer"):
        call_command("link_substances")
    assert len(three.asked) == 4
    assert not WikidataAnswer.objects.exists()


@pytest.mark.parametrize(
    "row",
    [
        {"cid": 0, "items": []},
        {"cid": 11},
        {"cid": 11, "items": {}},
        {"cid": 11, "items": [{**item(), "item": "P1"}]},
        {"cid": 11, "items": [{**item(), "extra": 1}]},
        {"cid": 11, "items": [{**item(), "atc": [" "]}]},
        {"cid": 11, "items": [item(fr=["Nom A"])]},
        {"cid": 11, "items": [item(it=[""])]},
        {"cid": 11, "items": [], "fetched_on": "2999-01-01"},
    ],
)
def test_a_wrong_file_of_answers_writes_nothing(row, tmp_path):
    load(alpha())
    (tmp_path / "answers.jsonl").write_text("")
    line = json.dumps({"fetched_on": FETCHED, **row})
    (tmp_path / "wikidata.jsonl").write_text(line)
    with pytest.raises(CommandError, match="wikidata.jsonl line 1"):
        call_command("link_substances", dir=str(tmp_path))
    assert not Substance.objects.exists()


# --- Client -------------------------------------------------------------------------


def test_the_request_holds_only_the_cid_and_the_properties():
    url = urlsplit(query_url(11))
    assert (url.scheme, url.netloc, url.path) == (
        "https",
        "query.wikidata.org",
        "/sparql",
    )
    sent = parse_qs(url.query)
    assert sent.keys() == {"format", "query"} and sent["format"] == ["json"]
    assert sent["query"] == [
        'SELECT ?item ?property ?value WHERE { ?item wdt:P662 "11" . '
        "VALUES ?property { wdt:P662 wdt:P652 wdt:P267 rdfs:label skos:altLabel } "
        "?item ?property ?value . "
        'FILTER(lang(?value) IN ("", "en", "mul", "it", "zh", "zh-cn", "zh-hans", '
        '"zh-hant", "zh-hk", "zh-mo", "zh-my", "zh-sg", "zh-tw")) }'
    ]
    assert pubchem.USER_AGENT == "catalog-name-lookup/1"


def fact(prop, value, language="", number=1):
    literal = {"type": "literal", "value": value}
    if language:
        literal["xml:lang"] = language
    return {
        "item": {"value": f"http://www.wikidata.org/entity/Q90000000{number}"},
        "property": {"value": prop},
        "value": literal,
    }


def answer(*rows, status=200):
    body = json.dumps({"results": {"bindings": rows}}).encode()
    return Reply(status, body)


DIRECT = "http://www.wikidata.org/prop/direct/"
LABEL = "http://www.w3.org/2000/01/rdf-schema#label"
ALIAS = "http://www.w3.org/2004/02/skos/core#altLabel"


def test_an_answer_is_read_with_the_labels_first():
    rows = [
        fact(ALIAS, "Altro A", "it"),
        fact(LABEL, "Nome A", "it"),
        fact(DIRECT + "P662", "11"),
        fact(DIRECT + "P652", "INVENTED-A"),
        fact(DIRECT + "P267", "0000-A"),
        fact(DIRECT + "P662", "11", number=2),
    ]
    first, second = read_items(answer(*rows, rows[0]))
    assert first == item(it=["Nome A", "Altro A"])
    assert second == item(2, unii=[], atc=[])
    assert read_items(answer()) == []


def test_only_a_whole_answer_of_wikidata_is_an_answer():
    for bad in (
        Reply(200, b'{"results": {"bindings": [ timeout'),
        Reply(200, b"[]"),
        answer({}),
        answer(fact(DIRECT + "P662", "x")),
        answer(fact(DIRECT + "P1", "x")),
        answer(fact(LABEL, "Nom A", "fr")),
        answer(status=400),
    ):
        with pytest.raises(LookupFailedError) as refused:
            read_items(bad)
        assert not isinstance(refused.value, ServiceUnavailableError)
    for status in (302, 403, 429, 500):
        with pytest.raises(ServiceUnavailableError):
            read_items(answer(status=status))


def client(kind, *replies):
    waiting, slept = list(replies), []
    return kind(lambda url: waiting.pop(0), slept.append), slept


def busy(retry_after):
    return Reply(429, b"", retry_after=retry_after)


def test_the_client_waits_as_long_as_it_is_asked():
    asker, slept = client(Wikidata, busy("20"), busy("3"), answer())
    assert asker.ask("u") == []
    assert slept == [1, 20, 1, 30, 1]
    for kind in (Wikidata, PubChem):
        for wait in ("121", "Tue, 05 Jan 2027 00:00:00 GMT"):
            asker, slept = client(kind, busy(wait))
            with pytest.raises(AskedToWaitError):
                asker.ask("u")
            assert len(slept) == 1
    with pytest.raises(AskedToWaitError):
        client(Wikidata, *[busy("1")] * 4)[0].ask("u")
