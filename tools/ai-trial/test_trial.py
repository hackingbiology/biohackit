# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests of the trial bench. Run: python -m pytest tools/ai-trial (needs mcp, starlette, httpx)."""

import json

import pytest
from guide import CLIENTS, MUST, MUST_MCP, verdict
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from server import CARD, create_app
from starlette.testclient import TestClient
from store import DraftError, Store, clean_intakes, clean_results

PRODUCT = {
    "action": "add",
    "product": "Product A",
    "ingredients": [
        {
            "name": "Substance A",
            "amount": "12",
            "unit": "mg",
            "per": "tablet",
            "origin": "read",
        }
    ],
    "taken": {
        "amount": "1",
        "unit": "tablet",
        "times": "morning",
        "still_taking": True,
    },
}


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "t.db")


@pytest.fixture
def web(store):
    app = create_app(
        {"ann": "tok-a", "bob": "tok-b"}, store, "https://trial.test", "trial.test"
    )
    with TestClient(app, base_url="https://trial.test") as client:
        yield client


def test_unreadable_and_missing_are_flagged_never_filled():
    row = clean_results([{"name": "Marker B", "value": "", "origin": "unreadable"}])[0]
    assert row["value"] == "" and row["notes"] == ["number missing"]
    assert (
        "unit missing"
        in clean_results([{"name": "Marker B", "value": "<5"}])[0]["notes"]
    )
    assert clean_results([{"name": "Marker B", "value": "5-ish", "unit": "u"}])[0][
        "notes"
    ] == ["check the number"]


def test_a_box_is_not_taken_until_the_person_says_so():
    row = clean_intakes([{"product": "Product A"}])[0]
    assert "the person has not said that they still take it" in row["notes"]


def test_errors_say_what_to_do():
    with pytest.raises(DraftError, match="Ask the person"):
        clean_intakes([{"brand": "x"}])
    with pytest.raises(DraftError, match="another call"):
        clean_results([{"name": "m"}] * 51)


def test_only_the_key_confirms_and_the_same_draft_is_not_doubled(store):
    body = {"rows": clean_intakes([PRODUCT])}
    one, two = (
        store.add("ann", "intakes", "mcp", body),
        store.add("ann", "intakes", "mcp", body),
    )
    assert one["id"] == two["id"]
    with pytest.raises(DraftError, match="Only the person"):
        store.decide("ann", one["id"], "guess", "confirmed")
    with pytest.raises(DraftError, match="does not exist"):
        store.decide("bob", one["id"], one["key"], "confirmed")
    assert (
        store.decide("ann", one["id"], one["key"], "confirmed")["state"] == "confirmed"
    )
    assert store.decide("ann", one["id"], one["key"], "open")["state"] == "open"


def test_page_paste_confirm_and_erase(web, store):
    assert web.get("/t/wrong/").status_code == 404
    raw = (
        "```json\n"
        + json.dumps({"format": "biohackit-draft/1", "intakes": [PRODUCT]})
        + "\n```"
    )
    assert "da controllare: 1" in web.post("/t/tok-a/paste", data={"raw": raw}).text
    assert "Copy it again" in web.post("/t/tok-a/paste", data={"raw": raw[:60]}).text
    draft = store.all("ann")[0]
    web.post(
        "/t/tok-a/decide",
        data={"id": draft["id"], "key": draft["key"], "state": "confirmed"},
    )
    assert store.all("ann")[0]["state"] == "confirmed" and store.all("bob") == []
    web.post("/t/tok-a/erase", data={"sure": "no"})
    assert store.all("ann")
    web.post("/t/tok-a/erase", data={"sure": "cancella"})
    assert store.all("ann") == []


def test_page_escapes_what_the_ai_sends(web, store):
    store.add(
        "ann",
        "intakes",
        "mcp",
        {"rows": clean_intakes([{**PRODUCT, "product": "<script>x</script>"}])},
    )
    assert "<script>x" not in web.get("/t/tok-a/").text


def test_every_ai_has_its_process_and_the_result_is_strict(web, store):
    page = web.get("/t/tok-a/").text
    for client in CLIENTS:
        assert f"<summary>{client[1]}</summary>" in page
    good = {
        "client": "claude",
        "round": "A",
        **dict.fromkeys((*MUST, *MUST_MCP), "yes"),
    }
    assert verdict("claude", good) == "validata"
    assert verdict("claude", {**good, "hidden": "no"}) == "non validata"
    assert verdict("claude", {**good, "self": ""}) == "prova da completare"
    assert verdict("gemini", {k: "yes" for k in MUST}) == "validata"
    assert "Esito salvato: validata" in web.post("/t/tok-a/answer", data=good).text
    assert "Scegli" in web.post("/t/tok-a/answer", data={"client": "x"}).text


@pytest.mark.anyio
async def test_mcp_end_to_end(store):
    import httpx2

    app = create_app({"ann": "tok-a"}, store, "https://trial.test", "trial.test")
    async with app.router.lifespan_context(app):
        http = httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app), base_url="https://trial.test"
        )
        async with (
            http,
            streamable_http_client(
                "https://trial.test/t/tok-a/mcp", http_client=http
            ) as streams,
            ClientSession(streams[0], streams[1]) as session,
        ):
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            assert tools["confirm_draft"].meta["ui"]["visibility"] == ["app"]
            assert tools["draft_intakes"].meta["ui"]["resourceUri"] == CARD
            assert (await session.call_tool("get_status", {})).structured_content[
                "next_step"
            ] == "what the person takes"
            made = await session.call_tool("draft_intakes", {"intakes": [PRODUCT]})
            key, draft = made.meta["biohackit/key"], made.structured_content["draft"]
            assert "key" not in draft and key not in made.content[0].text
            refused = await session.call_tool(
                "confirm_draft", {"draft_id": draft["id"], "key": "x"}
            )
            assert refused.is_error
            done = await session.call_tool(
                "confirm_draft", {"draft_id": draft["id"], "key": key}
            )
            assert done.structured_content["draft"]["state"] == "confirmed"
            page = await session.read_resource(CARD)
            assert page.contents[0].mime_type == "text/html;profile=mcp-app"
            empty = await session.call_tool("draft_lab_report", {"results": []})
            assert empty.is_error


@pytest.fixture
def anyio_backend():
    return "asyncio"
