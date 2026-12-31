# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Test bench for the onboarding with one's own AI (#718): MCP server, card and page.

A trial tool, not a part of the site: one secret address for each tester, own SQLite file.
Run: TRIAL_DIR=... TRIAL_URL=https://... python server.py
"""

import contextlib
import html
import json
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from mcp.server import MCPServer
from mcp.server.apps import Apps
from mcp.server.mcpserver.context import Context
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import (
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from starlette.routing import Mount, Route
from store import DraftError, Store, clean_intakes, lab_body, now

HERE = Path(__file__).parent
CARD = "ui://biohackit/draft-1.html"
CATALOG = os.environ.get("TRIAL_CATALOG", "http://127.0.0.1:18800/api/catalog/entries/")
READ = ToolAnnotations(read_only_hint=True, open_world_hint=False)
DRAFT = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, open_world_hint=False
)
GUIDE = (
    "biohack.it, trial. Record what a person takes and their blood tests. Call get_status first. "
    "Ask one question at a time. Copy numbers and units as printed; leave empty what cannot be read. "
    "Send drafts; only the person confirms, on the card or on the page. Never say that something is saved "
    "before its state is confirmed. No medical advice, no doses suggested."
)
ACTIONS = ("decide", "paste", "answer", "erase")
QUESTIONS = (
    ("ai", "Which AI, which plan, phone or computer?"),
    ("way", "Photos, video file, live video or only voice?"),
    ("minutes", "How many minutes, for how many products?"),
    ("voice", "In voice or live video, could the AI use biohack.it? What did it say?"),
    ("card", "Did you see the card with the Confirm button? Did it work?"),
    ("wrong", "Which numbers were wrong?"),
    ("missed", "Which wrong number did you almost not notice?"),
    ("useless", "Which questions were useless or missing?"),
    ("stop", "Where would you have stopped?"),
)


def client_of(ctx: Context) -> str:
    with contextlib.suppress(Exception):
        info = ctx.session.client_params.client_info
        return f"{info.name} {info.version}"[:80]
    return "unknown"


def card_result(draft: dict[str, Any], page: str, message: str) -> CallToolResult:
    shown = {k: v for k, v in draft.items() if k != "key"}
    words = f"{message} Page of the trial, if the card is not visible: {page}"
    return CallToolResult(
        content=[TextContent(type="text", text=words)],
        structured_content={"draft": shown},
        _meta={"biohackit/key": draft["key"]},
    )


def build(tester: str, store: Store, page: str) -> MCPServer:
    apps = Apps()
    apps.add_html_resource(
        CARD,
        (HERE / "card.html").read_text(),
        title="Draft to confirm",
        prefers_border=True,
    )

    def draft(ctx: Context, kind: str, body: dict[str, Any]) -> CallToolResult:
        made = store.add(tester, kind, "mcp", body)
        store.log(tester, client_of(ctx), f"draft {kind}", f"{len(body['rows'])} rows")
        checks = sum(
            len(r["notes"]) + sum(len(p["notes"]) for p in r.get("ingredients", []))
            for r in body["rows"]
        )
        words = f"Draft {made['id']} ready: {len(body['rows'])} rows, {checks} points to check. Not saved: the person has to confirm."
        return card_result(made, page, words)

    @apps.tool(
        resource_uri=CARD, title="Prepare what the person takes", annotations=DRAFT
    )
    def draft_intakes(ctx: Context, intakes: list[dict[str, Any]]) -> CallToolResult:
        """Prepare a draft of products a person takes. Use it after the person answered how much, when, since when.

        Each item: action (add, change, stop), product, brand, barcode,
        ingredients [{name, amount, unit, per, origin}], taken {amount, unit, times, since, until, still_taking}.
        origin is read, told or unreadable. Amounts are text, as printed.
        """
        try:
            return draft(ctx, "intakes", {"rows": clean_intakes(intakes)})
        except DraftError as exc:
            store.log(tester, client_of(ctx), "refused intakes")
            return CallToolResult(
                content=[TextContent(type="text", text=str(exc))], is_error=True
            )

    @apps.tool(resource_uri=CARD, title="Prepare a lab report", annotations=DRAFT)
    def draft_lab_report(
        ctx: Context,
        results: list[dict[str, Any]],
        sample_date: str = "",
        laboratory: str = "",
    ) -> CallToolResult:
        """Prepare a draft of blood test results, at most 50 for each call.

        Each result: name, value, unit, range_as_printed, origin. All as printed on the report, no conversion.
        sample_date is YYYY-MM-DD, empty if the person does not know it.
        """
        try:
            body = lab_body(
                {
                    "results": results,
                    "sample_date": sample_date,
                    "laboratory": laboratory,
                }
            )
            return draft(ctx, "lab_report", body)
        except DraftError as exc:
            store.log(tester, client_of(ctx), "refused lab_report")
            return CallToolResult(
                content=[TextContent(type="text", text=str(exc))], is_error=True
            )

    def decide(ctx: Context, draft_id: str, key: str, state: str) -> CallToolResult:
        try:
            done = store.decide(tester, draft_id, key, state)
        except DraftError as exc:
            store.log(tester, client_of(ctx), f"refused {state}")
            return CallToolResult(
                content=[TextContent(type="text", text=str(exc))], is_error=True
            )
        store.log(tester, client_of(ctx), f"card {state}")
        return card_result(done, page, f"The person set draft {draft_id} as {state}.")

    @apps.tool(
        resource_uri=CARD, visibility=["app"], title="Confirm", annotations=DRAFT
    )
    def confirm_draft(ctx: Context, draft_id: str, key: str) -> CallToolResult:
        """The person confirms the draft with the button on the card."""
        return decide(ctx, draft_id, key, "confirmed")

    @apps.tool(
        resource_uri=CARD, visibility=["app"], title="Discard", annotations=DRAFT
    )
    def discard_draft(ctx: Context, draft_id: str, key: str) -> CallToolResult:
        """The person discards the draft with the button on the card."""
        return decide(ctx, draft_id, key, "discarded")

    server = MCPServer(
        "biohack.it trial",
        instructions=GUIDE,
        version="0.1",
        extensions=[apps],
        log_level="WARNING",
    )

    @server.tool(title="Status and next step", annotations=READ)
    def get_status(ctx: Context) -> dict[str, Any]:
        """What the person has recorded in this trial, open drafts and the next step. Call it first."""
        store.log(tester, client_of(ctx), "status")
        drafts = store.all(tester)
        kinds = {d["kind"] for d in drafts if d["state"] != "discarded"}
        step = (
            "what the person takes"
            if "intakes" not in kinds
            else "blood tests"
            if "lab_report" not in kinds
            else "done"
        )
        return {
            "next_step": step,
            "drafts": [{k: d[k] for k in ("id", "kind", "state")} for d in drafts],
            "confirmed": [d["body"] for d in drafts if d["state"] == "confirmed"],
            "page": page,
        }

    @server.tool(title="Search the catalog", annotations=READ)
    def search_catalog(ctx: Context, name: str) -> dict[str, Any]:
        """Search a substance by name in the open catalog of biohack.it. Returns names and links, no advice."""
        store.log(tester, client_of(ctx), "search")
        try:
            found = (
                httpx.get(CATALOG, params={"q": name[:80]}, timeout=8)
                .raise_for_status()
                .json()["results"][:5]
            )
        except (httpx.HTTPError, KeyError, ValueError):
            return {
                "found": [],
                "note": "The catalog does not answer now. Go on without it.",
            }
        return {
            "found": [{"name": e["name"], "kind": e["kind"]} for e in found],
            "source": "Evipedia, CC BY 4.0",
        }

    return server


STYLE = """<style>:root{color-scheme:light dark}body{font:17px/1.5 system-ui;max-width:640px;margin:0 auto;padding:20px 16px}
textarea,input{width:100%;font:16px/1.4 system-ui;padding:10px;box-sizing:border-box}textarea{height:130px}
button{font:inherit;min-height:44px;padding:8px 16px;margin:6px 6px 6px 0}section{border-top:1px solid #8b939880;padding:12px 0}
label{display:block;margin:12px 0 4px}code{overflow-wrap:anywhere}small{display:block}li{margin:6px 0}</style>"""


def words(row: dict[str, Any]) -> str:
    parts = [
        row.get("product") or row["name"],
        row.get("value"),
        row.get("unit"),
        *(row.get("taken") or {}).values(),
    ]
    line = html.escape(" ".join(str(p) for p in parts if p and p is not True))
    for item in row.get("ingredients", []):
        line += "<small>" + html.escape(
            " ".join(item[f] for f in ("name", "amount", "unit", "per"))
        )
        line += (
            html.escape("".join(f" — to check: {n}" for n in item["notes"]))
            + "</small>"
        )
    return (
        f"<li>{line}"
        + "".join(f"<small>To check: {html.escape(n)}</small>" for n in row["notes"])
        + "</li>"
    )


def page_html(store: Store, tester: str, url: str, message: str) -> str:
    out = [
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
    ]
    out.append(f"<title>Trial with your AI</title>{STYLE}<h1>Trial with your AI</h1>")
    out.append(f"<p role=status>{html.escape(message)}</p>" if message else "")
    out.append(
        "<p>This page is only for you: do not share its address. The data stay in the trial and are deleted at the end.</p>"
    )
    out.append(
        f"<p>Address for your AI:<br><code>{html.escape(url)}mcp</code></p><h2>Drafts</h2>"
    )
    for d in store.all(tester):
        out.append(
            f"<section><b>{html.escape(d['kind'])}</b> · {d['state']} · {d['via']}<ul>{''.join(map(words, d['body']['rows']))}</ul>"
        )
        choices = {
            "open": (("confirmed", "Confirm"), ("discarded", "Discard")),
            "confirmed": (("open", "Undo"),),
        }
        for state, label in choices.get(d["state"], ()):
            out.append(
                f"<form method=post action=decide style=display:inline><input type=hidden name=id value={d['id']}>"
                f"<input type=hidden name=key value='{html.escape(d['key'])}'><button name=state value={state}>{label}</button></form>"
            )
        out.append("</section>")
    out.append(
        "<h2>Paste from your AI</h2><form method=post action=paste><label for=raw>The text your AI wrote</label>"
    )
    out.append(
        "<textarea id=raw name=raw required></textarea><button>Check the text</button></form>"
    )
    out.append("<h2>How did it go?</h2><form method=post action=answer>")
    out += [
        f"<label for={k}>{html.escape(q)}</label><input id={k} name={k}>"
        for k, q in QUESTIONS
    ]
    out.append(
        "<button>Save the answers</button></form><h2>Delete</h2><form method=post action=erase>"
    )
    out.append(
        "<label for=sure>Write DELETE to remove everything you put here</label><input id=sure name=sure><button>Delete my trial data</button></form>"
    )
    return "".join(out)


def create_app(
    testers: dict[str, str], store: Store, base: str, host: str
) -> Starlette:
    """testers: name -> secret part of the address."""
    names = {token: name for name, token in testers.items()}
    security = TransportSecuritySettings(
        allowed_hosts=[host], allowed_origins=[f"https://{host}"]
    )
    servers, mounts = [], []
    for token, name in names.items():
        server = build(name, store, f"{base}/t/{token}/")
        mounts.append(
            Mount(
                f"/t/{token}",
                server.streamable_http_app(
                    stateless_http=False, transport_security=security, host=host
                ),
            )
        )
        servers.append(server)

    def tester_of(request: Request) -> str | None:
        return names.get(request.path_params["token"])

    async def page(request: Request) -> Response:
        tester = tester_of(request)
        if tester is None:
            return PlainTextResponse("Not found", 404)
        body = page_html(
            store,
            tester,
            f"{base}/t/{request.path_params['token']}/",
            request.query_params.get("m", "")[:200],
        )
        return HTMLResponse(
            body,
            headers={
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
                "X-Robots-Tag": "noindex",
            },
        )

    async def act(request: Request) -> Response:
        tester = tester_of(request)
        if tester is None:
            return PlainTextResponse("Not found", 404)
        form = {k: str(v) for k, v in (await request.form()).items()}
        action, message = request.url.path.rsplit("/", 1)[-1], "Done."
        try:
            if action == "decide" and form.get("state") in (
                "confirmed",
                "discarded",
                "open",
            ):
                store.decide(
                    tester, form.get("id", ""), form.get("key", ""), form["state"]
                )
                store.log(tester, "page", f"page {form['state']}")
            elif action == "paste":
                message = f"{len(store.paste(tester, form.get('raw', '')))} drafts ready to check."
                store.log(tester, "page", "paste")
            elif action == "answer":
                kept = {k: form.get(k, "")[:2000] for k, _ in QUESTIONS}
                with store.db:
                    store.db.execute(
                        "INSERT INTO answer VALUES (?,?,?)",
                        (tester, now(), json.dumps(kept, ensure_ascii=False)),
                    )
            elif action == "erase" and form.get("sure") == "DELETE":
                store.erase(tester)
                message = "Everything was deleted."
            else:
                message = "Nothing was changed."
        except DraftError as exc:
            message = str(exc)
        target = httpx.URL(
            f"{base}/t/{request.path_params['token']}/", params={"m": message}
        )
        return RedirectResponse(str(target), 303)

    @contextlib.asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        async with contextlib.AsyncExitStack() as stack:
            for server in servers:
                await stack.enter_async_context(server.session_manager.run())
            yield

    actions = [Route(f"/t/{{token}}/{name}", act, methods=["POST"]) for name in ACTIONS]
    return Starlette(
        routes=[Route("/t/{token}/", page), *actions, *mounts], lifespan=lifespan
    )


def main() -> None:
    folder = Path(os.environ["TRIAL_DIR"])
    base = os.environ["TRIAL_URL"].rstrip("/")
    testers = json.loads((folder / "testers.json").read_text())
    app = create_app(
        testers, Store(folder / "trial.db"), base, httpx.URL(base).netloc.decode()
    )
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(os.environ.get("TRIAL_PORT", "18810")),
        access_log=False,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
