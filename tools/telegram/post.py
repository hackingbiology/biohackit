#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Post a project update (English, plain text or Telegram HTML) to the project Telegram chat.

Usage: post.py --project biohack.it|hackingbiology.com|biohack-funding --kind daily|weekly [--html] < message
Credentials come from ~gl-auditor/.telegram-env (TG_BOT_TOKEN, TG_CHAT_ID), never from the repo
and never printed. Without credentials the message is only written to the outbox, so nothing is lost.
Every message is kept in ~gl-auditor/telegram-outbox/<date>-<project>-<kind>.txt.
"""

import argparse
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HOME = Path("/home/gl-auditor")
ENV = HOME / ".telegram-env"
OUTBOX = HOME / "telegram-outbox"
LIMIT = 4000  # Telegram allows 4096 characters per message


def creds() -> tuple[str, str] | None:
    if not ENV.exists():
        return None
    vals = {}
    for line in ENV.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"')
    tok, chat = vals.get("TG_BOT_TOKEN"), vals.get("TG_CHAT_ID")
    return (tok, chat) if tok and chat else None


def chunks(text: str) -> list[str]:
    out, cur = [], ""
    for para in text.split("\n\n"):
        piece = (cur + "\n\n" + para) if cur else para
        if len(piece) <= LIMIT:
            cur = piece
            continue
        if cur:
            out.append(cur)
        while len(para) > LIMIT:
            out.append(para[:LIMIT])
            para = para[LIMIT:]
        cur = para
    if cur:
        out.append(cur)
    return out


def send(tok: str, chat: str, text: str, html: bool) -> None:
    data = {"chat_id": chat, "text": text, "disable_web_page_preview": "true"}
    if html:
        data["parse_mode"] = "HTML"
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{tok}/sendMessage",
        data=urllib.parse.urlencode(data).encode(),
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            ok = json.load(r).get("ok")
    except Exception as exc:  # noqa: BLE001 — never echo the URL: it contains the token
        raise SystemExit(f"telegram: send failed ({type(exc).__name__})") from None
    if not ok:
        raise SystemExit("telegram: API returned ok=false")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--project",
        required=True,
        choices=["biohack.it", "hackingbiology.com", "biohack-funding"],
    )
    ap.add_argument("--kind", required=True, choices=["daily", "weekly"])
    ap.add_argument("--html", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    text = sys.stdin.read().strip()
    if not text:
        raise SystemExit("telegram: empty message")
    OUTBOX.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d")
    (OUTBOX / f"{stamp}-{a.project}-{a.kind}.txt").write_text(text + "\n")
    c = None if a.dry_run else creds()
    if c is None:
        print("telegram: saved to outbox only (no credentials or dry run)")
        return
    for part in chunks(text):
        send(*c, part, a.html)
    print(f"telegram: posted {a.project} {a.kind}")


if __name__ == "__main__":
    main()
