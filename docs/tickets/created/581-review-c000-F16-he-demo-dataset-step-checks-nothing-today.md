# [review] The demo dataset step checks nothing today

Labels: review
Parent: #401

Part of #401

Finding `c000-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: low
- Evidence: `.github/workflows/ci.yml:175-178`; `tools/demo/check_dataset.py:214-216` (a missing `data/demo` prints "nothing to check" and exits 0); `docs/DEMO-DATA.md:8` (no dataset is committed); `backend/tests/test_committed_demo_dataset.py:120-122` (skipped while there is no file); `openspec/changes/x05-product-walkthrough/tasks.md:26` (b3a2 open) and `:53` (g1, the coherence check, open).
- Why it matters: the project counts a feature as done only when coherent demo data show it. The step and the test are both green no-ops, so CI gives no signal on that rule. The state is documented; it is listed because the green check can be misread.
- Suggested fix: print a `::warning::` annotation while the dataset is absent; make absence a failure when b3a2 lands; add the g1 check to CI when it exists.

Source: docs/audit/2026-12-27/files/c000.md
