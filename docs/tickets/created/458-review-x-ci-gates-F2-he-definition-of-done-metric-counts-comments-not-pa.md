# [review] The definition-of-done metric counts comments, not passing tests

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High

**Evidence**

- The specification says "covered by at least one passing test that declares the scenario id" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:4`). Roadmap criterion 6: "Tests for every requirement scenario" (`docs/ROADMAP.md:22`).
- `tools/trace/matrix.py:12` and `:43-52`: a scenario is covered when the text `scenario: <capability>::<slug>` occurs anywhere in a file matched by `TEST_GLOBS` (`:11`). The script never runs a test and never reads a test result.
- A skipped test counts. `backend/tests/test_committed_demo_dataset.py:119-123` declares `product-walkthrough::committed-demo-dataset-passes-check-and-loads` and skips when `data/demo/personas.json` is absent. The folder `data/demo/` does not exist, and no other test declares that id. The scenario is reported as covered.
- A declaration need not match what the test does:
  - `frontend/src/__tests__/pnpm-build-policy.test.ts:26`, `:31`, `:43` declare `dev-process::staging-runs-production-servers` on tests of the pnpm pin and build-script policy;
  - `frontend/src/__tests__/pwa-chunks.test.ts:9` declares the offline-start scenario on a string-parsing unit test.
  - Whether a declaration is honest is left to the LLM reviewer (`tools/autodev2/prompts/reviewer.md:5`).
- The globs are wider than what the runners collect:
  - `backend/**/test*.py` against pytest's `python_files = ["tests/test_*.py"]` (`backend/pyproject.toml:44`);
  - `frontend/src/**/*.test.ts(x)` against Jest's `testMatch: ["**/__tests__/**/*.test.{ts,tsx}"]` (`frontend/jest.config.js:22`);
  - `frontend/e2e/**/*.ts` includes helper modules.
  - A test file outside the collected folders would count without ever running. None exists today.
- The gate is weak in what it asks:
  - `gates.sh:33` fails only on an unknown id;
  - `gates.sh:34-36` fails only when the absolute number of covered scenarios drops, and only when `BASE_COVERED` is set. The orchestrator sets it. A manual run or the implementer's own run does not.
  - The number of scenarios may grow without tests: 342 of 602 are covered, 56.8 % (`docs/digest/2026-12-27.md:3`).
  - A covering test may be deleted when another comment is added in the same change.
- Paths that fail open:
  - `orchestrator.py:271-276` returns 0 when the matrix cannot be read. Then nothing can "regress".
  - A declaration with a character outside `[a-z0-9-]` does not match the pattern at `matrix.py:12`. It is neither counted nor reported as unknown.
  - Two scenarios with the same slug in one capability are merged (`matrix.py:35-36`).
- The base is the main checkout at that moment, not the merge base of the branch (`orchestrator.py:271-272`, `:301-302`). With parallel lanes, a branch created before another lane's merge has fewer covered scenarios than main. It fails "scenario coverage regressed" without having removed anything.
- `tools/trace/matrix.py` has no test of its own: no file under `backend/tests/` or `frontend/src/__tests__/` refers to it.
- The committed `docs/TRACEABILITY.md:3` still says "47/334 scenarios covered (14.1%) ... do not edit".

**Why it matters**

- This number is the project's measure of completeness and the first line of every digest.
- It can rise by adding comments, and it says "covered" for a scenario whose test never ran.
- The other gates check that code is clean. This is the only gate that checks that the specified behaviour exists.

**Suggested fix**

1. Join the matrix with test results. Let pytest, Jest and Playwright write a result file (JUnit XML is enough). Map each declaration to the test it stands on. Count a scenario only when at least one declaring test passed in this run. Skipped and expected-fail do not count.
2. Compare sets, not counts: a branch may not remove a scenario id from the covered set of its merge base.
3. For a change that adds scenarios, require either a passing test or an entry in an explicit "not yet covered" list that may only shrink.
4. Compute the base at the merge base. Fail closed when the matrix cannot be computed. Report malformed declarations.
5. Add unit tests for `matrix.py`. Regenerate `docs/TRACEABILITY.md` in the gate with an in-sync test, as for the other generated documents, or delete it.

Source: docs/audit/2026-12-27/cross/ci-gates.md
