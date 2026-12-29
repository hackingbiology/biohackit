# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Offline tests of tools/crawl: the opener, clock and sleep are all fakes."""

import base64
import hashlib
import importlib.util
import json
import re
import sys
import urllib.error
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures" / "crawl"
spec = importlib.util.spec_from_file_location(
    "crawl", ROOT / "tools" / "crawl" / "crawl.py"
)
assert spec and spec.loader
crawl: ModuleType = importlib.util.module_from_spec(spec)
sys.modules["crawl"] = crawl
spec.loader.exec_module(crawl)

BASE = "https://forum.example"
ROBOTS_OPEN = b"User-agent: *\nDisallow:\n"


class FakeWeb:
    """Records requests; answers from a url-prefix -> Response table."""

    def __init__(self, routes: dict[str, object]) -> None:
        self.routes = routes
        self.requests: list[tuple[str, dict[str, str]]] = []
        self.times: list[float] = []
        self.now = 0.0

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def __call__(self, url: str, headers: dict[str, str]):
        self.requests.append((url, headers))
        self.times.append(self.now)
        for prefix, answer in self.routes.items():
            if url.startswith(prefix):
                if isinstance(answer, list):
                    return answer.pop(0) if len(answer) > 1 else answer[0]
                return answer
        return crawl.Response(404, {}, b"")


def ok(name: str) -> object:
    return crawl.Response(200, {}, (FIXTURES / name).read_bytes())


def make(web: FakeWeb, tmp_path: Path, delay: float = 2.0):
    return crawl.Crawler(
        out_dir=tmp_path,
        delay=delay,
        opener=web,
        sleep=web.sleep,
        clock=web.clock,
        now=lambda: datetime(2026, 12, 7, 9, 30, tzinfo=UTC),
    )


def source(
    kind: str = "discourse", queries: tuple[str, ...] = (), pages: int = 2, **extra
):
    if kind == "discourse" and not extra:
        extra = {"tags": ("alpha",)}
    return crawl.Source("forum.example", BASE, kind, queries, 2.0, pages, **extra)


def discourse_web(robots: bytes = ROBOTS_OPEN) -> FakeWeb:
    return FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, robots),
            f"{BASE}/tag/alpha.json": [
                ok("tag_page.json"),
                crawl.Response(200, {}, b'{"topic_list": {"topics": []}}'),
            ],
            f"{BASE}/t/": ok("topic.json"),
        }
    )


# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_robots_disallowed_path_not_fetched(tmp_path: Path) -> None:
    web = discourse_web(b"User-agent: *\nDisallow: /t/\n")
    crawler = make(web, tmp_path)
    crawl.run(source(), crawler)
    urls = [u for u, _ in web.requests]
    assert not any("/t/" in u for u in urls)
    assert any(u.startswith(f"{BASE}/tag/alpha.json") for u in urls)
    assert not (tmp_path / "index.jsonl").read_text().count("/t/")


# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_robots_disallowed_tag_path_is_skipped(tmp_path: Path) -> None:
    web = discourse_web(b"User-agent: *\nDisallow: /tag/\n")
    crawl.run(source(), make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    assert not any("/tag/" in u or "/t/" in u for u in urls)
    assert not (tmp_path / "index.jsonl").exists()


def listing_web(routes: dict[str, object]) -> FakeWeb:
    robots = crawl.Response(200, {}, ROBOTS_OPEN)
    return FakeWeb(
        {f"{BASE}/robots.txt": robots, **routes, f"{BASE}/t/": ok("topic.json")}
    )


EMPTY = crawl.Response(200, {}, b'{"topic_list": {"topics": []}}')


# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_tag_pages_walked_until_empty_and_topics_deduped(tmp_path: Path) -> None:
    web = listing_web(
        {
            f"{BASE}/tag/alpha.json?page=0": ok("tag_page.json"),
            f"{BASE}/tag/alpha.json?page=1": ok("tag_page2.json"),
            f"{BASE}/tag/alpha.json?page=2": EMPTY,
            f"{BASE}/tag/beta.json?page=0": ok("tag_page2.json"),
            f"{BASE}/tag/beta.json?page=1": EMPTY,
        }
    )
    src = source(pages=5, tags=("alpha", "beta"))
    crawl.run(src, make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    topics = [u for u in urls if "/t/" in u]
    assert topics == [f"{BASE}/t/{i}.json" for i in (101, 102, 103)]
    assert f"{BASE}/tag/alpha.json?page=2" in urls
    assert f"{BASE}/tag/alpha.json?page=3" not in urls
    assert f"{BASE}/tag/beta.json?page=1" in urls


# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_category_listed_and_page_without_new_ids_stops(tmp_path: Path) -> None:
    web = listing_web(
        {
            f"{BASE}/c/supps/6.json?page=0": ok("tag_page.json"),
            f"{BASE}/c/supps/6.json?page=1": ok("tag_page.json"),
        }
    )
    src = source(pages=5, tags=(), categories=(("supps", 6),))
    crawl.run(src, make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    assert f"{BASE}/c/supps/6.json?page=1" in urls
    assert f"{BASE}/c/supps/6.json?page=2" not in urls


# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_search_is_never_requested(tmp_path: Path) -> None:
    web = discourse_web()
    src = source(tags=("alpha",), categories=(("supps", 6),))
    crawl.run(src, make(web, tmp_path))
    assert not any("/search" in u for u, _ in web.requests)


# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_topic_ids_read_defensively() -> None:
    assert crawl._topic_ids({"topic_list": {"topics": [{"id": 1}, {"x": 2}, 5]}}) == [1]
    assert crawl._topic_ids({"topic_list": None}) == []
    assert crawl._topic_ids([]) == []


# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_rapamycin_source_uses_www_and_default_tags() -> None:
    src = crawl.load_source("rapamycin.news")
    assert src.base_url == "https://www.rapamycin.news"
    assert src.tags == ("blood-test", "dosing", "side-effect", "supplements")


# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_generic_user_agent_and_robots_checked_first(tmp_path: Path) -> None:
    web = discourse_web()
    crawl.run(source(), make(web, tmp_path))
    assert web.requests[0][0] == f"{BASE}/robots.txt"
    agents = {h["User-Agent"] for _, h in web.requests}
    assert agents == {crawl.USER_AGENT}
    assert not re.search(r"@|biohack|fabio", crawl.USER_AGENT, re.I)


# scenario: product-walkthrough::rate-limit-between-requests
def test_rate_limit_between_requests(tmp_path: Path) -> None:
    web = discourse_web()
    crawl.run(source(), make(web, tmp_path, delay=2.0))
    gaps = [b - a for a, b in zip(web.times, web.times[1:])]
    assert len(web.requests) > 3
    assert all(gap >= 2.0 for gap in gaps)


# scenario: product-walkthrough::rate-limit-between-requests
def test_delay_never_below_one_second(tmp_path: Path) -> None:
    web = discourse_web()
    crawl.run(source(), make(web, tmp_path, delay=0.0))
    gaps = [b - a for a, b in zip(web.times, web.times[1:])]
    assert all(gap >= 1.0 for gap in gaps)


# scenario: product-walkthrough::rate-limit-between-requests
def test_retry_after_on_429(tmp_path: Path) -> None:
    limited = crawl.Response(429, {"Retry-After": "7"}, b"")
    web = FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, ROBOTS_OPEN),
            f"{BASE}/wp-json/": [limited, ok("wp_posts.json")],
        }
    )
    crawl.run(source("wordpress", ("",), 1), make(web, tmp_path))
    wp_times = [t for (u, _), t in zip(web.requests, web.times) if "wp-json" in u]
    assert len(wp_times) == 2
    assert wp_times[1] - wp_times[0] >= 7.0


# scenario: product-walkthrough::rate-limit-between-requests
def test_pagination_stops_at_max_pages(tmp_path: Path) -> None:
    web = FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, ROBOTS_OPEN),
            f"{BASE}/wp-json/": ok("wp_posts.json"),
        }
    )
    count = crawl.run(source("wordpress", ("",), 3), make(web, tmp_path))
    assert count == 3


# scenario: product-walkthrough::snapshot-records-url-date-hash
def test_snapshot_records_url_date_hash(tmp_path: Path) -> None:
    web = discourse_web()
    crawl.run(source(), make(web, tmp_path))
    topic_url = f"{BASE}/t/101.json"
    entries = [
        json.loads(line) for line in (tmp_path / "index.jsonl").read_text().splitlines()
    ]
    entry = next(e for e in entries if e["url"] == topic_url)
    record = json.loads((tmp_path / entry["file"]).read_text())
    body = (FIXTURES / "topic.json").read_bytes()
    assert record["url"] == topic_url
    assert record["fetched_at"] == "2026-12-07T09:30:00Z"
    assert record["sha256"] == hashlib.sha256(body).hexdigest() == entry["sha256"]
    assert record["http_status"] == 200
    assert record["body"] == body.decode()


# scenario: product-walkthrough::recrawl-skips-unchanged-snapshot
def test_recrawl_skips_unchanged_snapshot(tmp_path: Path) -> None:
    crawl.run(source(), make(discourse_web(), tmp_path))
    files = {p.name: p.read_bytes() for p in tmp_path.glob("*.json")}
    index = (tmp_path / "index.jsonl").read_text()
    crawl.run(source(), make(discourse_web(), tmp_path))
    assert {p.name: p.read_bytes() for p in tmp_path.glob("*.json")} == files
    assert (tmp_path / "index.jsonl").read_text() == index


# scenario: product-walkthrough::recrawl-skips-unchanged-snapshot
def test_recrawl_rewrites_changed_snapshot(tmp_path: Path) -> None:
    crawl.run(source("wordpress", ("",), 1), make(wp_web(b"[]x"), tmp_path))
    crawl.run(source("wordpress", ("",), 1), make(wp_web(b'[{"id": 1}]'), tmp_path))
    lines = (tmp_path / "index.jsonl").read_text().splitlines()
    assert len(lines) == 2


def wp_web(body: bytes) -> FakeWeb:
    return FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, ROBOTS_OPEN),
            f"{BASE}/wp-json/": crawl.Response(200, {}, body),
        }
    )


def long_topic(stream: list[object], body_ids: list[int]) -> crawl.Response:
    """A hand-written topic body: ``stream`` ids, posts only for ``body_ids``."""
    posts = [{"id": i, "post_number": n + 1} for n, i in enumerate(body_ids)]
    body = {"id": 101, "post_stream": {"posts": posts, "stream": stream}}
    return crawl.Response(200, {}, json.dumps(body).encode())


def thread_web(topic: crawl.Response, robots: bytes = ROBOTS_OPEN) -> FakeWeb:
    return FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, robots),
            f"{BASE}/tag/alpha.json": [ok("tag_page.json"), EMPTY],
            f"{BASE}/t/101/posts.json": crawl.Response(200, {}, b'{"post_stream": {}}'),
            f"{BASE}/t/101.json": topic,
            f"{BASE}/t/": ok("topic.json"),
        }
    )


def chunk_ids(url: str) -> list[int]:
    query = url.split("?", 1)[1]
    return [int(v) for k, v in urllib.parse.parse_qsl(query) if k == "post_ids[]"]


# scenario: product-walkthrough::full-thread-fetched-in-chunks
# scenario: product-walkthrough::topics-listed-by-tag-and-category-never-by-search
def test_missing_stream_ids_requested_once_in_chunks(tmp_path: Path) -> None:
    body_ids = list(range(1, 21))
    stream = body_ids + list(range(21, 66)) + [30, True, "x"]
    web = thread_web(long_topic(stream, body_ids))
    crawl.run(source(), make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    chunks = [u for u in urls if u.startswith(f"{BASE}/t/101/posts.json?")]
    assert [len(chunk_ids(u)) for u in chunks] == [20, 20, 5]
    assert sorted(i for u in chunks for i in chunk_ids(u)) == list(range(21, 66))
    assert urls.index(f"{BASE}/t/101.json") < urls.index(chunks[0])
    assert all("post_ids[]=" in u for u in chunks)
    assert not any("/search" in u for u in urls)
    manifest = (tmp_path / "index.jsonl").read_text()
    assert all(json.dumps(u) in manifest for u in chunks)
    gaps = [b - a for a, b in zip(web.times, web.times[1:])]
    assert all(gap >= 2.0 for gap in gaps)


# scenario: product-walkthrough::full-thread-fetched-in-chunks
def test_topic_whose_body_holds_every_post_gets_no_chunk(tmp_path: Path) -> None:
    web = thread_web(long_topic([1, 2, 3], [1, 2, 3]))
    crawl.run(source(), make(web, tmp_path))
    assert not any("/posts.json" in u for u, _ in web.requests)
    assert crawl._missing_post_ids({"post_stream": {"stream": None}}) == []
    assert crawl._missing_post_ids([]) == []


# scenario: product-walkthrough::full-thread-fetched-in-chunks
# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_disallowed_chunk_urls_skipped_and_logged(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    robots = b"User-agent: *\nDisallow: /t/101/posts.json\n"
    web = thread_web(long_topic(list(range(1, 31)), list(range(1, 21))), robots)
    with caplog.at_level("INFO", logger="crawl"):
        crawl.run(source(), make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    assert f"{BASE}/t/101.json" in urls
    assert not any("/posts.json" in u for u in urls)
    assert "/posts.json" not in (tmp_path / "index.jsonl").read_text()
    skips = [r.getMessage() for r in caplog.records if "disallows" in r.getMessage()]
    assert len(skips) == 1 and "/t/101/posts.json?post_ids[]=" in skips[0]


def test_sources_file_is_valid() -> None:
    for name in ("rapamycin.news", "lifespan.io"):
        src = crawl.load_source(name)
        assert src.kind in crawl.ADAPTERS
        assert src.base_url.startswith("https://")


def test_crawl_imports_only_standard_library() -> None:
    text = (ROOT / "tools" / "crawl" / "crawl.py").read_text()
    assert not re.search(
        r"^\s*(import|from)\s+(requests|scrapy|httpx|aiohttp)\b", text, re.M
    )


@pytest.mark.parametrize("status", [401, 403, 429, 503])
def test_unreadable_robots_means_nothing_fetched(tmp_path: Path, status: int) -> None:
    web = FakeWeb({f"{BASE}/robots.txt": crawl.Response(status, {}, b"")})
    crawl.run(source(), make(web, tmp_path))
    assert {u for u, _ in web.requests} == {f"{BASE}/robots.txt"}


# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_cross_host_redirect_is_checked_against_its_own_robots(tmp_path: Path) -> None:
    other = "https://other.example"
    web = FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, ROBOTS_OPEN),
            f"{BASE}/wp-json/": crawl.Response(
                302, {"Location": f"{other}/wp-json/wp/v2/posts"}, b""
            ),
            f"{other}/robots.txt": crawl.Response(
                200, {}, b"User-agent: *\nDisallow: /\n"
            ),
        }
    )
    crawl.run(source("wordpress", ("",), 1), make(web, tmp_path))
    urls = [u for u, _ in web.requests]
    assert f"{other}/robots.txt" in urls
    assert f"{other}/wp-json/wp/v2/posts" not in urls


# scenario: product-walkthrough::snapshot-records-url-date-hash
def test_redirect_final_url_recorded(tmp_path: Path) -> None:
    final = f"{BASE}/moved/posts"
    web = FakeWeb(
        {
            f"{BASE}/robots.txt": crawl.Response(200, {}, ROBOTS_OPEN),
            f"{BASE}/wp-json/": crawl.Response(301, {"Location": "/moved/posts"}, b""),
            final: ok("wp_posts.json"),
        }
    )
    crawl.run(source("wordpress", ("",), 1), make(web, tmp_path))
    entry = json.loads((tmp_path / "index.jsonl").read_text().splitlines()[0])
    assert entry["final_url"] == final
    assert entry["url"].startswith(f"{BASE}/wp-json/")


# scenario: product-walkthrough::snapshot-records-url-date-hash
def test_every_index_line_matches_its_file(tmp_path: Path) -> None:
    crawl.run(source("wordpress", ("",), 1), make(wp_web(b"[]x"), tmp_path))
    crawl.run(source("wordpress", ("",), 1), make(wp_web(b'[{"id": 1}]'), tmp_path))
    lines = (tmp_path / "index.jsonl").read_text().splitlines()
    assert len(lines) == 2
    for line in lines:
        entry = json.loads(line)
        body = json.loads((tmp_path / entry["file"]).read_text())["body"]
        assert hashlib.sha256(body.encode()).hexdigest() == entry["sha256"]


# scenario: product-walkthrough::snapshot-records-url-date-hash
def test_non_utf8_body_is_stored_exactly(tmp_path: Path) -> None:
    body = b'{"x": "\xff\xfe"}'
    crawler = make(FakeWeb({}), tmp_path)
    assert crawler.snapshot(f"{BASE}/x.json", crawl.Response(200, {}, body))
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert "body" not in record
    stored = base64.b64decode(record["body_b64"])
    assert hashlib.sha256(stored).hexdigest() == record["sha256"]


# scenario: product-walkthrough::robots-disallowed-path-not-fetched
def test_network_failure_is_not_fatal_and_nothing_fetched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Broken:
        def open(self, request, timeout):  # type: ignore[no-untyped-def]
            raise urllib.error.URLError("down")

    monkeypatch.setattr(crawl, "_OPENER", Broken())
    assert crawl.urllib_opener(BASE, {}).status == 0
    crawler = crawl.Crawler(out_dir=tmp_path, delay=1.0, sleep=lambda s: None)
    assert crawl.run(source(), crawler) == 1
    assert list(tmp_path.iterdir()) == []
