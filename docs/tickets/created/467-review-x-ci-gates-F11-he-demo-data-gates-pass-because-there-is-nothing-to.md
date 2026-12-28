# [review] The demo-data gates pass because there is nothing to check

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- `tools/demo/check_dataset.py:214-216`: a missing dataset folder prints "nothing to check" and exits 0. `data/demo/` does not exist. The step runs in `gates.sh:75` and `ci.yml:178`. Local state: the gate printed exactly that line on 2026-12-25.
- The test of the committed dataset is skipped for the same reason (F2).
- The definition of done says: "A feature with no demo data that shows it is not done" and "the demo check fails on a feature with none" (`docs/ROADMAP.md:51-53`). No such check exists. `openspec/changes/x05-product-walkthrough/tasks.md:53` (g1, coherence check) is open, and `check_dataset.py` checks privacy and provenance only.
- `tools/demo/stubs.py:31` accepts a marker whose task is ticked (`- [x]`). A stub that should have been replaced when its task was closed still passes. The only `demo_stub(...)` in the tree is in a test file (`backend/tests/test_demo_stubs.py:35`), and it names task a4b2, which is ticked (`openspec/changes/x05-product-walkthrough/tasks.md:17`).
- The same pattern elsewhere: a missing contracts folder passes (`tools/contracts/check.py:448-449`), and a landscape dataset with no entries is valid (`tools/landscape/validate.py:16`). Both have content today (5 contracts, 32 entries).

**Why it matters**

- The roadmap makes the demo dataset the test of "done". The step that carries its name is green while no dataset exists.
- A reader of the gate list takes "demo stubs + dataset" as a working check.

**Suggested fix**

1. Make the absence of the dataset a failure once it is expected: a `--require` flag set in `gates.sh` and CI.
2. Build g1 (each walkthrough feature maps to demo records) as part of the same check.
3. In `stubs.py`, fail on a marker whose task is ticked.
4. Give the contract and landscape checks a minimum count.

Source: docs/audit/2026-12-27/cross/ci-gates.md
