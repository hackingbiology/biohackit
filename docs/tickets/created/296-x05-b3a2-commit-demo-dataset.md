# [X05] b3a part 2: commit data/demo/personas.json once the pipeline yields a lab series
Labels: autodev, data
Milestone: X05 Product walkthrough
Parent:

Goal: commit the demo dataset built by `extract_demo` and `build_personas --seed 0` from the real crawl snapshots. The run of 2026-12-11 accepted 0 lab and 0 therapy records (117 snapshots, 1121 posts), so no file is committed yet.
Blocked on: Q1395 (no UCUM `Unit` rows on a migrated database), Q1396 (the corpus holds almost no whole-line lab values), Q1397 (empty substance registry).
Also: `corpus.sources` must list only sources with at least one post read (Q1400: lifespan.io gave 1 listing snapshot and 0 posts but is listed), with a test, before the file is committed.
Spec refs: x05-product-walkthrough b3a2; requirement "Committed demo dataset"; `docs/DEMO-DATA.md` (rebuild commands and counts).
Acceptance: `git ls-files data/demo` lists only `personas.json`; `python3 tools/demo/check_dataset.py` exits 0; two seed-0 builds have the same sha256, recorded in `docs/DEMO-DATA.md`; `backend/tests/test_committed_demo_dataset.py` runs unskipped and passes; no value, pseudonym, URL or hash typed by hand.
