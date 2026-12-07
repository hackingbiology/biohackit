# tools/crawl: polite crawler for public posts

Standard library only (urllib, urllib.robotparser, hashlib, json). Spec: openspec change `x05-product-walkthrough`, requirement "The demo crawler is polite and its snapshots are traceable".

```
python3 tools/crawl/crawl.py --source rapamycin.news --query "<search words>" --out data/vendor/crawl/
python3 tools/crawl/crawl.py --source lifespan.io --max-pages 2
```

- `sources.json` holds, per source: `base_url`, `kind` (`discourse` or `wordpress`), `queries`, `delay` (seconds), `max_pages`. `queries` is empty on purpose; pass `--query` (repeatable).
- Discourse: `/search.json?q=&page=` then `/t/<id>.json` for each topic found. WordPress: `/wp-json/wp/v2/posts?per_page=&page=&search=`.
- Generic user agent; `robots.txt` read once per host and checked before every fetch (disallowed URLs are skipped and logged; an unreadable `robots.txt`, HTTP 401/403/429/5xx or a redirect, means nothing is fetched). Redirects are never followed by the opener: the crawler follows `Location` itself (max 5 hops), checking robots.txt and throttling for each hop’s host, and records `final_url`. At least `delay` seconds between requests to a host, never below 1 s; `Retry-After` honoured on 429 (3 retries).
- Output: `<out>/<source>/<sha256(url)[:16]>-<sha256(body)[:16]>.json` with `url`, `final_url`, `fetched_at` (UTC), `sha256` of the body, `http_status`, and the exact body as `body` (UTF-8 text) or `body_b64` (base64, when the bytes are not valid UTF-8), plus `index.jsonl`. Files are never overwritten, so every index line keeps matching its file; a recrawl whose body hash is unchanged writes nothing.
- Snapshots are raw public posts (they contain pseudonyms). `data/vendor/` is git-ignored (`.gitignore`): **never commit them**.
- Tests (`backend/tests/test_crawl.py`) use a fake opener; no network.
- The Discourse/WordPress field names used (`topics[].id`, `posts[].topic_id`, page parameters) were not verified against a live site in this task (no live crawl allowed); see Q970.
