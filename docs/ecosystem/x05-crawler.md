# Ecosystem decision — x05 demo crawler (`tools/crawl/`)

Method and categories: [README.md](README.md).

**Decision: write a small crawler on the Python standard library instead of adopting Scrapy.**

- Need: fetch a few hundred public JSON documents from two sites, politely, with snapshots keyed by URL, date and hash. No HTML parsing, no JavaScript rendering, no concurrency (one request at a time per host by design).
- Scrapy would cover robots.txt, throttling and retries, but it adds a large dependency tree (this task allows no new dependency) and a project/pipeline structure for roughly 200 lines. Its licence and activity were **not fetched** in this task, so no claim about them is made here; revisit if the crawler grows (HTML sources, queues).
- Reused from the standard library: `urllib.robotparser` (robots.txt rules), `urllib.request`, `hashlib`, `json`.
- Shared with the M03 peptide ranking (Q111).
- Give-back: none identified.
