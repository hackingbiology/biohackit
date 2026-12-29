# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Extractor robustness: malformed snapshots are counted, never guessed."""

import base64
import hashlib
import json
from pathlib import Path

from demo.extract import load_removals

from .test_extract import TOPIC_URL, post, run, terminology, write_snapshot  # noqa: F401


def _raw_snapshot(root: Path, url: str, body: bytes, **entry_extra: object) -> None:
    source_dir = root / "forum.example"
    source_dir.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(body).hexdigest()
    name = f"{sha[:16]}.json"
    stored = {"url": url, "sha256": sha, "body_b64": base64.b64encode(body).decode()}
    (source_dir / name).write_text(json.dumps(stored), encoding="utf-8")
    entry = {
        "url": url,
        "fetched_at": "2026-12-09T10:00:00Z",
        "sha256": sha,
        "file": name,
    }
    entry.update(entry_extra)
    with (source_dir / "index.jsonl").open("a", encoding="utf-8") as index:
        index.write(json.dumps(entry) + "\n\n")


def test_unusable_inputs_are_counted_and_never_crash(terminology, tmp_path):  # noqa: F811
    snap = tmp_path / "snap"
    good = json.dumps(
        {
            "post_stream": {
                "posts": [
                    "not a dict",
                    post(1, " ", "<p>x</p>"),
                    post(2, "eve", "<p>x</p>", day="garbage-date"),
                    {
                        "post_number": 3,
                        "username": "eve",
                        "created_at": 5,
                        "cooked": "x",
                    },
                    post(4, "frank", "<p>synthetic ferritin 7 ng/mL<br/>x</p>"),
                ]
            }
        }
    ).encode()
    _raw_snapshot(snap, TOPIC_URL + ".json", good)
    _raw_snapshot(
        snap, "https://forum.example/other.json", b'{"post_stream": {"posts": []}}'
    )
    _raw_snapshot(snap, "https://forum.example/t/7.json", b"not json")
    _raw_snapshot(
        snap, "https://forum.example/t/8.json", b'{"post_stream": {"posts": 3}}'
    )
    _raw_snapshot(snap, "https://forum.example/t/9.json", b"{}", file="../escape.json")
    _raw_snapshot(snap, "https://forum.example/t/10.json", b"{}", file="missing.json")
    _raw_snapshot(snap, "https://forum.example/t/11.json", b"{}", sha256=None)
    folder = snap / "forum.example"
    (folder / "bad.json").write_text("[1]", encoding="utf-8")
    (folder / "bad2.json").write_text(json.dumps({"body_b64": "!!!"}), encoding="utf-8")
    (folder / "bad3.json").write_text("{}", encoding="utf-8")
    with (folder / "index.jsonl").open("a", encoding="utf-8") as index:
        for name in ("bad.json", "bad2.json", "bad3.json"):
            row = {"url": "u", "fetched_at": "x", "sha256": "y", "file": name}
            index.write(json.dumps(row) + "\n")
        index.write("[1]\n")
    records, summary = run(snap, tmp_path / "out.json")
    assert [r["pseudonym"] for r in records] == ["frank"]
    assert summary["corpus"]["posts"] == 1
    assert sum(summary["skipped"].values()) >= 8


def test_newer_snapshot_wins_and_missing_removals_file_is_empty(
    terminology,  # noqa: F811
    tmp_path,
):
    assert load_removals(tmp_path / "nope.txt") == frozenset()
    snap = tmp_path / "snap"
    write_snapshot(snap, [post(1, "old", "<p>synthetic ferritin 1 ng/mL</p>")])
    newer = {
        "post_stream": {"posts": [post(1, "new", "<p>synthetic ferritin 2 ng/mL</p>")]}
    }
    _raw_snapshot(
        snap,
        TOPIC_URL + ".json",
        json.dumps(newer).encode(),
        fetched_at="2026-12-09T11:00:00Z",
    )
    records, _ = run(snap, tmp_path / "out.json")
    assert [r["pseudonym"] for r in records] == ["new"]
