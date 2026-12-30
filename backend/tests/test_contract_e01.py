# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The evidence catalog contract (E01 t5): openspec/contracts/e01/api.json."""

import re
from datetime import date

import pytest
from django.test import Client

from accounts.models import User
from catalog import linking
from catalog import urls as catalog_urls
from catalog.models import Entry, Study
from substances.models import Substance, SubstanceCode
from tests.contracts import assert_matches_contract, check, load_contract
from tests.test_catalog import load, markdown, review
from tests.test_catalog_markers import biomarker, named

CONTRACT = load_contract(check.DEFAULT_ROOT / "e01" / "api.json")
pytestmark = pytest.mark.django_db


def get(client: Client, path: str, status: int = 200) -> None:
    response = client.get(f"/api/catalog/{path}")
    assert response.status_code == status, response.content
    assert_matches_contract(
        CONTRACT, "get", f"/api/catalog/{path}".split("?")[0], status, response.json()
    )


def test_every_answer_matches_the_contract(client):
    get(client, "")  # nothing imported yet
    named(biomarker("0000-A"), "Marker A")  # one row linked, one as written
    load(review("alpha"), review("beta", category="cancer", markdown="# no shape"))
    load(review("alpha", markdown=markdown("### Low 🟩\n")), accept_withdrawals=True)
    substance = Substance.objects.create(name="Substance A")
    SubstanceCode.objects.create(
        substance=substance,
        system="unii",
        code="0000-A",
        source="Invented label",
        fetched_on=date(2026, 1, 5),
    )
    Entry.objects.filter(slug="alpha").update(substance=substance)
    for path in (
        "",
        "entries/",
        "entries/alpha/",
        "entries/beta/",
        "entries/alpha/versions/",
        "entries/alpha/versions/1/",
        "findings/",
        "markers/",
        f"studies/{Study.objects.get().pk}/",
    ):
        get(client, path)


def test_refusals_match_the_contract(client):
    load(review("alpha"))
    for path in (
        "entries/?kind=food",
        "entries/?page=x",
        "findings/?side=x",
        "findings/?level=x",
        "markers/?page=0",
    ):
        get(client, path, 400)
    for path in (
        "entries/none/",
        "entries/none/versions/",
        "entries/alpha/versions/9/",
        "studies/0/",
    ):
        get(client, path, 404)


def test_the_staff_list_matches_the_contract(client):
    load(review("alpha"), review("beta"), review("gamma"))
    linking.link_entries()
    linking.apply_name_rule()
    for name, cids in (
        ("Alpha", [11]),
        ("alpha other", [11]),
        ("Beta", [11]),
        ("beta other", [11]),
        ("Gamma", [22]),
        ("gamma other", []),
    ):
        linking.store_answer(name, cids, date(2026, 1, 5))
    linking.apply_code_rule()
    get(client, "code-review/", 401)
    user = User.objects.create_user(email="u@example.com", password=None)
    client.force_login(user)
    get(client, "code-review/", 403)
    user.is_staff = True
    user.save()
    get(client, "code-review/")
    get(client, "code-review/?page=0", 400)
    assert client.get("/api/catalog/code-review/").json()["count"] == 3
    get(client, "entries/alpha/")


def test_every_route_is_in_the_contract():
    routes = {
        "/api/catalog/" + re.sub(r"<\w+:(\w+)>", r"{\1}", str(p.pattern))
        for p in catalog_urls.urlpatterns
    }
    paths = {p.replace("studies/{id}", "studies/{pk}") for p in CONTRACT["paths"]}
    assert routes == paths
