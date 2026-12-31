#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Export skills/ (facts on each AI and the instructions file) to the start page (#717).

The page shows the same text that a person can load as a skill, so the two cannot differ.
``--check`` exits 1 when the committed JSON differs. ``--age`` lists the AIs whose facts
are older than ``max_age_days``: somebody has to read the official pages again.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
CLIENTS = REPO / "skills" / "clients.json"
SKILL = REPO / "skills" / "biohackit" / "SKILL.md"
OUTPUT = REPO / "frontend" / "src" / "content" / "ai-start.json"
FACTS = (
    "photos",
    "pdf",
    "video_file",
    "live_video",
    "skill_upload",
    "mcp",
    "mcp_on_phone",
    "cards",
    "scheduled",
)


def build(clients: dict[str, Any], skill: str) -> dict[str, Any]:
    """Validate the facts and return what the page needs."""
    values = set(clients["values"])
    out = []
    for client in clients["clients"]:
        facts = client["facts"]
        if tuple(facts) != FACTS:
            raise ValueError(f"{client['id']}: the facts must be {', '.join(FACTS)}")
        for name, fact in facts.items():
            if fact["value"] not in values:
                raise ValueError(
                    f"{client['id']}, {name}: unknown value {fact['value']}"
                )
            if fact["value"] != "unknown" and not fact.get("source", "").startswith(
                "https://"
            ):
                raise ValueError(f"{client['id']}, {name}: a source is missing")
        dt.date.fromisoformat(client["checked"])
        kept = {
            name: {k: fact[k] for k in ("value", "source") if k in fact}
            for name, fact in facts.items()
        }
        out.append(
            {
                **{k: client[k] for k in ("id", "name", "open", "checked", "level")},
                "facts": kept,
            }
        )
    body = skill.split("---\n", 2)[2].strip()
    return {"clients": out, "instructions": body}


def old(clients: dict[str, Any], today: dt.date) -> list[str]:
    limit = dt.timedelta(days=clients["max_age_days"])
    return [
        c["id"]
        for c in clients["clients"]
        if today - dt.date.fromisoformat(c["checked"]) > limit
    ]


def main(argv: list[str]) -> int:
    clients = json.loads(CLIENTS.read_text(encoding="utf-8"))
    if "--age" in argv:
        late = old(clients, dt.datetime.now(dt.UTC).date())
        print(f"To read again: {', '.join(late)}" if late else "All facts are recent.")
        return 1 if late else 0
    expected = (
        json.dumps(
            build(clients, SKILL.read_text(encoding="utf-8")),
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    if "--check" in argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
            print(f"{OUTPUT} is out of date: run python3 tools/docs/export_ai_start.py")
            return 1
        return 0
    OUTPUT.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
