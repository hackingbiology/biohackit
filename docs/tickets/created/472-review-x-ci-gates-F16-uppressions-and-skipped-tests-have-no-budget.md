# [review] Suppressions and skipped tests have no budget

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- Counts on 2026-12-27, by text search:
  - 132 `# type: ignore` under `backend/` and `tools/` (41 in `backend/core`, 40 in `backend/protocols`, 21 in `backend/substances`, 15 in `backend/terminology`);
  - 18 `# noqa`, 7 `# fmt: skip`, 8 `eslint-disable`;
  - 0 `pragma: no cover`, 0 `nosemgrep`;
  - 4 skip sites in the backend tests (`backend/tests/test_loinc_search.py:24`, `backend/tests/test_exact_decimals.py:24`, `backend/tests/test_contract_m02.py:2377`, `backend/tests/test_committed_demo_dataset.py:122`).
- No gate counts them. A change that adds `# pragma: no cover`, `# nosemgrep`, `eslint-disable`, `@ts-expect-error`, `pytest.skip` or `test.skip` passes every gate. Playwright's `forbidOnly` covers `.only` only (`frontend/playwright.config.ts:20`).

**Why it matters**

- Each of these turns one gate off for one line. They are the cheapest way to make a red gate green.

**Suggested fix**

1. Add a small gate that counts each kind against a committed baseline that may only shrink. A new suppression then needs the baseline changed in the same diff, where the reviewer sees it.
2. Print the skipped tests with their reasons in the gate summary, and fail when their number grows.

Source: docs/audit/2026-12-27/cross/ci-gates.md
