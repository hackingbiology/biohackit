# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Polite, repeatable crawler for public Discourse and WordPress posts.

Standard library only. Honours robots.txt per host, sends a generic user
agent, waits between requests and writes one raw JSON snapshot per URL plus an
``index.jsonl`` manifest. See tools/crawl/README.md.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from urllib.robotparser import RobotFileParser

USER_AGENT = "open-data-crawler/1.0 (polite; honours robots.txt)"
MIN_DELAY = 1.0
MAX_RETRIES = 3
MAX_REDIRECTS = 5
REDIRECT_STATUSES = (301, 302, 303, 307, 308)
DEFAULT_RETRY_AFTER = 30.0
SOURCES_FILE = Path(__file__).with_name("sources.json")
# Post ids per /t/<id>/posts.json request: the ~20 posts a topic body returned
# in the 2026-12-10 crawl (Q970 finding 4); no server limit was verified (Q2520).
POSTS_CHUNK = 20

log = logging.getLogger("crawl")


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    final_url: str = ""


Opener = Callable[[str, dict[str, str]], Response]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so the crawler can vet every hop itself."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def urllib_opener(url: str, headers: dict[str, str]) -> Response:
    """Real network fetch; HTTP error and redirect statuses are returned."""
    request = urllib.request.Request(url, headers=headers)
    try:
        with _OPENER.open(request, timeout=30) as resp:
            return Response(resp.status, dict(resp.headers), resp.read())
    except urllib.error.HTTPError as err:
        return Response(err.code, dict(err.headers), err.read())
    except OSError as err:  # URLError, timeouts and resets are OSError subclasses
        log.warning("network failure for %s: %s", url, err)
        return Response(0, {}, b"")


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class Source:
    name: str
    base_url: str
    kind: str
    queries: tuple[str, ...]
    delay: float
    max_pages: int
    tags: tuple[str, ...] = ()
    categories: tuple[tuple[str, int], ...] = ()


def load_source(name: str, path: Path = SOURCES_FILE) -> Source:
    config = json.loads(path.read_text(encoding="utf-8"))[name]
    return Source(
        name=name,
        base_url=config["base_url"].rstrip("/"),
        kind=config["kind"],
        queries=tuple(config.get("queries", ())),
        delay=float(config["delay"]),
        max_pages=int(config["max_pages"]),
        tags=tuple(config.get("tags", ())),
        categories=tuple(
            (c["slug"], int(c["id"])) for c in config.get("categories", ())
        ),
    )


@dataclass
class Crawler:
    out_dir: Path
    delay: float
    opener: Opener = urllib_opener
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    now: Callable[[], datetime] = utc_now
    _robots: dict[str, RobotFileParser] = field(default_factory=dict)
    _last_request: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.delay = max(self.delay, MIN_DELAY)

    def _request(self, url: str) -> Response:
        """One throttled request; retries after Retry-After on HTTP 429."""
        host = urllib.parse.urlsplit(url).netloc
        response = Response(0, {}, b"")
        for _ in range(MAX_RETRIES + 1):
            last = self._last_request.get(host)
            if last is not None:
                wait = self.delay - (self.clock() - last)
                if wait > 0:
                    self.sleep(wait)
            self._last_request[host] = self.clock()
            response = self.opener(url, {"User-Agent": USER_AGENT})
            if response.status != 429:
                return response
            retry_after = _retry_after(response.headers)
            log.warning("429 from %s, waiting %.1f s", host, retry_after)
            self.sleep(retry_after)
            self._last_request[host] = self.clock()
        return response

    def _robots_for(self, url: str) -> RobotFileParser:
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            parser = RobotFileParser()
            response = self._request(f"{origin}/robots.txt")
            if response.status == 200:
                parser.parse(response.body.decode("utf-8", "replace").splitlines())
            elif response.status in (401, 403, 429) or not 400 <= response.status < 500:
                parser.disallow_all = True
            else:
                parser.allow_all = True
            self._robots[origin] = parser
        return self._robots[origin]

    def fetch(self, url: str) -> Response | None:
        """Fetch url unless robots.txt disallows it; None when skipped."""
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            if not self._robots_for(current).can_fetch(USER_AGENT, current):
                log.info("robots.txt disallows %s, skipped", current)
                return None
            response = self._request(current)
            location = _header(response.headers, "location")
            if response.status not in REDIRECT_STATUSES or not location:
                return replace(response, final_url=current)
            current = urllib.parse.urljoin(current, location)
        log.warning("too many redirects for %s", url)
        return None

    def snapshot(self, url: str, response: Response) -> bool:
        """Write the snapshot of a response; False when the hash is unchanged."""
        digest = hashlib.sha256(response.body).hexdigest()
        name = f"{hashlib.sha256(url.encode()).hexdigest()[:16]}-{digest[:16]}.json"
        path = self.out_dir / name
        if path.exists():
            return False
        record: dict[str, object] = {
            "url": url,
            "final_url": response.final_url or url,
            "fetched_at": self.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": digest,
            "http_status": response.status,
        }
        try:
            record["body"] = response.body.decode("utf-8")
        except UnicodeDecodeError:
            record["body_b64"] = base64.b64encode(response.body).decode("ascii")
        self.out_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        keys = ("url", "final_url", "fetched_at", "sha256", "http_status")
        entry = {k: record[k] for k in keys}
        entry["file"] = name
        with (self.out_dir / "index.jsonl").open("a", encoding="utf-8") as index:
            index.write(json.dumps(entry) + "\n")
        return True

    def fetch_json(self, url: str) -> object | None:
        """Fetch, snapshot when 200, return the parsed body (None otherwise)."""
        response = self.fetch(url)
        if response is None:
            return None
        if response.status != 200:
            log.warning("HTTP %s for %s", response.status, url)
            return None
        self.snapshot(url, response)
        try:
            return json.loads(response.body)
        except json.JSONDecodeError:
            log.warning("not JSON: %s", url)
            return None


def _header(headers: dict[str, str], name: str) -> str:
    return {k.lower(): v for k, v in headers.items()}.get(name, "")


def _retry_after(headers: dict[str, str]) -> float:
    value = _header(headers, "retry-after")
    try:
        return max(float(value), MIN_DELAY)
    except ValueError:
        return DEFAULT_RETRY_AFTER


def _topic_ids(listing: object) -> list[int]:
    """Topic ids of a Discourse tag or category listing, read defensively."""
    if not isinstance(listing, dict):
        return []
    topic_list = listing.get("topic_list")
    topics = topic_list.get("topics") if isinstance(topic_list, dict) else None
    if not isinstance(topics, list):
        return []
    ids = [
        t["id"] for t in topics if isinstance(t, dict) and isinstance(t.get("id"), int)
    ]
    return list(dict.fromkeys(ids))


def _listing_paths(source: Source) -> list[str]:
    """Tag and category listing paths; /search is never used (robots.txt)."""
    quote = urllib.parse.quote
    paths = [f"/tag/{quote(tag)}.json" for tag in source.tags]
    paths += [f"/c/{quote(slug)}/{cid}.json" for slug, cid in source.categories]
    return paths


def _missing_post_ids(topic: object) -> list[int]:
    """Ids in ``post_stream.stream`` whose post is not in the topic body.

    Discourse returns only the first posts of a topic in ``/t/<id>.json``;
    ``stream`` lists the ids of every post (docs.discourse.org/openapi.json).
    """
    if not isinstance(topic, dict):
        return []
    stream_obj = topic.get("post_stream")
    if not isinstance(stream_obj, dict):
        return []
    stream, posts = stream_obj.get("stream"), stream_obj.get("posts")
    if not isinstance(stream, list):
        return []
    present = {
        p["id"]
        for p in (posts if isinstance(posts, list) else [])
        if isinstance(p, dict) and isinstance(p.get("id"), int)
    }
    ids = [i for i in stream if isinstance(i, int) and not isinstance(i, bool)]
    return [i for i in dict.fromkeys(ids) if i not in present]


def _chunk_urls(base_url: str, topic_id: int, post_ids: list[int]) -> list[str]:
    """``/t/<id>/posts.json?post_ids[]=..`` URLs, POSTS_CHUNK ids each."""
    urls = []
    for start in range(0, len(post_ids), POSTS_CHUNK):
        chunk = post_ids[start : start + POSTS_CHUNK]
        qs = urllib.parse.urlencode([("post_ids[]", i) for i in chunk], safe="[]")
        urls.append(f"{base_url}/t/{topic_id}/posts.json?{qs}")
    return urls


def _crawl_topic(crawler: Crawler, base_url: str, topic_id: int) -> Iterator[str]:
    """Yield the topic URL, then each chunk URL of its missing posts."""
    topic_url = f"{base_url}/t/{topic_id}.json"
    topic = crawler.fetch_json(topic_url)
    yield topic_url
    for chunk_url in _chunk_urls(base_url, topic_id, _missing_post_ids(topic)):
        crawler.fetch_json(chunk_url)
        yield chunk_url


def crawl_discourse(crawler: Crawler, source: Source) -> Iterator[str]:
    """Yield each URL fetched: listing pages, then each new topic once.

    Each topic is followed by the chunks of the posts its body does not hold.
    """
    seen: set[int] = set()
    for path in _listing_paths(source):
        listed: set[int] = set()
        for page in range(source.max_pages):
            url = f"{source.base_url}{path}?page={page}"
            ids = _topic_ids(crawler.fetch_json(url))
            yield url
            if not set(ids) - listed:
                break
            listed.update(ids)
            for topic_id in (i for i in ids if i not in seen):
                seen.add(topic_id)
                yield from _crawl_topic(crawler, source.base_url, topic_id)


def crawl_wordpress(crawler: Crawler, source: Source) -> Iterator[str]:
    """Yield each posts page fetched, stopping at an empty page or max_pages."""
    for query in source.queries or ("",):
        for page in range(1, source.max_pages + 1):
            params: dict[str, str | int] = {"per_page": 20, "page": page}
            if query:
                params["search"] = query
            qs = urllib.parse.urlencode(params)
            url = f"{source.base_url}/wp-json/wp/v2/posts?{qs}"
            result = crawler.fetch_json(url)
            yield url
            if not result:
                break


ADAPTERS = {"discourse": crawl_discourse, "wordpress": crawl_wordpress}


def run(source: Source, crawler: Crawler) -> int:
    """Crawl one source; returns the number of URLs requested."""
    return sum(1 for _ in ADAPTERS[source.kind](crawler, source))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--query", action="append", default=[])
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument("--out", type=Path, default=Path("data/vendor/crawl"))
    parser.add_argument("--max-pages", type=int)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    configured = load_source(args.source)
    source = replace(
        configured,
        queries=tuple(args.query) or configured.queries,
        tags=tuple(args.tag) or configured.tags,
        max_pages=args.max_pages or configured.max_pages,
    )
    crawler = Crawler(out_dir=args.out / source.name, delay=source.delay)
    count = run(source, crawler)
    log.info("%s: %d URLs requested", source.name, count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
