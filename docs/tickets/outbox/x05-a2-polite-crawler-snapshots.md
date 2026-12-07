# [X05] a2: polite crawler with traceable raw snapshots

Labels: autodev, feature
Milestone: X05
Parent: unknown

Goal: `tools/crawl/` fetches public Discourse and WordPress posts with the standard library only, honouring robots.txt, a generic user agent and a delay of at least 1 s, and writes raw snapshots (URL, date, sha256) to git-ignored `data/vendor/crawl/`. Spec: x05-product-walkthrough, requirement "The demo crawler is polite and its snapshots are traceable". Acceptance: 4 scenarios covered in backend/tests/test_crawl.py, no network in tests, ALL GATES PASSED.
