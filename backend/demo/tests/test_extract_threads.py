# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Later posts of a thread and corpus credit (x05 a2c); hand-written fixtures."""

import hashlib
import json
from pathlib import Path

import pytest

from demo.extract import REASON_DUPLICATE_POST, REASON_STALE_CHUNK

from .test_extract import TOPIC_URL, post, run, terminology  # noqa: F401

pytestmark = pytest.mark.usefixtures("terminology")

CHUNK_URL = f"{TOPIC_URL}/posts.json?post_ids[]=921&post_ids[]=922"
LAB = "<p>synthetic ferritin {} ng/mL</p>"


def snapshot(
    root: Path,
    url: str,
    body: object,
    *,
    source: str = "forum.example",
    fetched_at: str = "2026-12-09T10:00:00Z",
) -> str:
    """Append one verified snapshot and its manifest line; returns the hash."""
    source_dir = root / source
    source_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(body)
    sha = hashlib.sha256(text.encode()).hexdigest()
    name = f"{hashlib.sha256(url.encode()).hexdigest()[:16]}-{sha[:16]}.json"
    record = {"url": url, "sha256": sha, "body": text}
    (source_dir / name).write_text(json.dumps(record), encoding="utf-8")
    entry = {"url": url, "fetched_at": fetched_at, "sha256": sha, "file": name}
    with (source_dir / "index.jsonl").open("a", encoding="utf-8") as index:
        index.write(json.dumps(entry) + "\n")
    return sha


def topic(*posts: dict, stream: tuple[int, ...] = ()) -> dict:
    """A topic body (with its ``stream`` of post ids) or a chunk (no stream)."""
    body: dict = {"posts": list(posts)}
    if stream:
        body["stream"] = list(stream)
    return {"post_stream": body}


def with_id(post_id: int, item: dict) -> dict:
    return {**item, "id": post_id}


# scenario: product-walkthrough::later-posts-extracted-with-their-post-url
# scenario: product-walkthrough::record-carries-provenance
def test_chunk_snapshot_posts_carry_their_topic_post_url(tmp_path):
    root = tmp_path / "snap"
    body = topic(with_id(900, post(1, "alice", LAB.format(10))), stream=(900, 921))
    snapshot(root, TOPIC_URL + ".json", body)
    day = "2026-05-02T08:00:00Z"
    chunk = topic(with_id(921, post(25, "bob", LAB.format(30), day)))
    sha = snapshot(root, CHUNK_URL, chunk)
    records, summary = run(root, tmp_path / "out" / "records.json")
    later = next(r for r in records if r["pseudonym"] == "bob")
    assert later["post_url"] == f"{TOPIC_URL}/25"
    assert later["post_date"] == "2026-05-02"
    assert later["snapshot_hash"] == later["snapshot_sha256"] == sha
    assert summary["corpus"]["posts"] == 2
    assert summary["corpus"]["queries"] == []


# scenario: product-walkthrough::later-posts-extracted-with-their-post-url
def test_post_in_two_snapshots_is_read_once_from_the_newest(tmp_path):
    root = tmp_path / "snap"
    bob_old = with_id(921, post(21, "bob", LAB.format(1)))
    old = topic(with_id(900, post(1, "alice", LAB.format(10))), bob_old,
                stream=(900, 921))  # fmt: skip
    snapshot(root, TOPIC_URL + ".json", old, fetched_at="2026-12-09T10:00:00Z")
    new = topic(with_id(921, post(21, "bob", LAB.format(2))))
    sha = snapshot(root, CHUNK_URL, new, fetched_at="2026-12-10T10:00:00Z")
    records, summary = run(root, tmp_path / "out" / "records.json")
    bob = [r for r in records if r["pseudonym"] == "bob"]
    assert [(r["value"], r["snapshot_hash"]) for r in bob] == [("2", sha)]
    assert summary["corpus"]["posts"] == 2
    assert summary["skipped"][REASON_DUPLICATE_POST] == 1


# scenario: product-walkthrough::later-posts-extracted-with-their-post-url
def test_chunk_post_no_longer_in_the_topic_stream_is_not_read(tmp_path):
    root = tmp_path / "snap"
    old_chunk = f"{TOPIC_URL}/posts.json?post_ids[]=924&post_ids[]=925"
    first, second = "2026-12-09T10:00:00Z", "2026-12-20T10:00:00Z"
    alice = with_id(900, post(1, "alice", LAB.format(10)))
    snapshot(root, TOPIC_URL + ".json", topic(alice, stream=(900, 921, 925)),
             fetched_at=first)  # fmt: skip
    snapshot(root, old_chunk, topic(with_id(925, post(25, "carol", LAB.format(5)))),
             fetched_at=first)  # fmt: skip
    # Recrawl: post 925 was deleted, so the new stream and chunk omit it.
    snapshot(root, TOPIC_URL + ".json", topic(alice, stream=(900, 921)),
             fetched_at=second)  # fmt: skip
    snapshot(root, CHUNK_URL, topic(with_id(921, post(24, "bob", LAB.format(30)))),
             fetched_at=second)  # fmt: skip
    records, summary = run(root, tmp_path / "out" / "records.json")
    assert sorted(r["pseudonym"] for r in records) == ["alice", "bob"]
    assert summary["corpus"]["posts"] == 2
    assert summary["skipped"][REASON_STALE_CHUNK] == 1


# scenario: product-walkthrough::later-posts-extracted-with-their-post-url
def test_unchanged_chunk_still_read_after_its_topic_body_changed(tmp_path):
    root = tmp_path / "snap"
    first, second = "2026-12-09T10:00:00Z", "2026-12-20T10:00:00Z"
    alice = with_id(900, post(1, "alice", LAB.format(10)))
    snapshot(root, TOPIC_URL + ".json", topic(alice, stream=(900, 921)),
             fetched_at=first)  # fmt: skip
    sha = snapshot(root, CHUNK_URL, topic(with_id(921, post(25, "bob", LAB.format(30)))),
                   fetched_at=first)  # fmt: skip
    # Recrawl: the body changed (new post 930 in the body); the chunk body is
    # byte-identical, so the crawler wrote no new snapshot nor manifest line.
    newer = topic(alice, with_id(930, post(26, "dave", LAB.format(7))),
                  stream=(900, 921, 930))  # fmt: skip
    snapshot(root, TOPIC_URL + ".json", newer, fetched_at=second)
    records, summary = run(root, tmp_path / "out" / "records.json")
    bob = [r for r in records if r["pseudonym"] == "bob"]
    assert [(r["post_url"], r["snapshot_hash"]) for r in bob] == [
        (f"{TOPIC_URL}/25", sha)
    ]
    assert summary["corpus"]["posts"] == 3
    assert REASON_STALE_CHUNK not in summary["skipped"]


# scenario: product-walkthrough::source-with-no-post-read-not-credited
def test_source_with_no_post_read_and_its_queries_not_credited(tmp_path):
    root = tmp_path / "snap"
    snapshot(root, TOPIC_URL + ".json", topic(post(1, "alice", LAB.format(10))))
    snapshot(root, "https://forum.example/tag/dosing.json?page=0", {"topic_list": {}})
    snapshot(
        root,
        "https://blog.example/wp-json/wp/v2/posts?per_page=20&page=1&search=x",
        [{"id": 1}],
        source="blog.example",
    )
    snapshot(
        root, "https://empty.example/tag/z.json?page=0", {}, source="empty.example"
    )
    _, summary = run(root, tmp_path / "out" / "records.json")
    corpus = summary["corpus"]
    assert corpus["sources"] == ["forum.example"]
    assert corpus["queries"] == ["/tag/dosing.json"]
    assert corpus["snapshots"] == 4
