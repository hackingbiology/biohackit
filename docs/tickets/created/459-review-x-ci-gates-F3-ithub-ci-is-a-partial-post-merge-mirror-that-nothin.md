# [review] GitHub CI is a partial, post-merge mirror that nothing reads

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High

**Evidence**

- A merge is a direct push to main from the server after the local gates (`orchestrator.py:359`). `ci.yml:3-6` runs on a push to main and on pull requests. For the normal flow CI therefore runs after the merge.
- Not in CI (see the table above): secret scan, traceability, licences, changed-file coverage, pip-audit, OpenSpec validate, Semgrep, mypy, mutmut, pnpm audit, landscape, and an explicit migrations step. That is 12 of the 24 steps.
- Only in CI:
  - the suite on plain PostgreSQL 16 (`ci.yml:47-93`). The local PostgreSQL is a TimescaleDB instance (`tools/autodev2/prompts/_rules.md:13`);
  - a clean install from both lockfiles (`ci.yml:32`, `:118`).
- Nothing reads the result. `tools/autodev2/orchestrator.py` and the prompts contain no call to the Actions API. The planner sees the local gates on main and the staging deploy log only (`orchestrator.py:372-382`). Autodev v1 did read the last CI result (`tools/autodev/run.sh:22-27`, `tools/autodev/PROMPT.md:36`). Version 2 dropped it.
- `docs/mobile-gate.md:80`: "The CI job was written from the local run and has not run on GitHub yet."
- `docs/QUESTIONS.md:578` (Q727) relies on "a secondary CI job" for the PostgreSQL option.
- No test compares `ci.yml` with `gates.sh`: neither file is named in `backend/tests/` or `frontend/src/__tests__/`.
- There is no documented command for a person to run the full suite. `Makefile:22-37` offers ruff, pytest, eslint and jest only. `Makefile:3` holds one machine's path to pnpm.
- Other routes to main skip the local gates: a pull request, or a commit made in the main checkout, which the next `sync()` pushes (`orchestrator.py:102-110`).

**Why it matters**

- Roadmap criterion 6 says "CI green before moving on" (`docs/ROADMAP.md:22`). The process cannot know whether CI is green.
- A defect that only CI can see stays invisible: a lockfile that does not install from scratch, or a failure on plain PostgreSQL.
- A change that reaches main by another route is checked by the CI subset only: no licence, audit, Semgrep, typing, coverage or traceability check.

**Suggested fix**

1. Keep one list of gates. Give `gates.sh` a mode that CI calls (or add a `make gates` target), so that a new gate cannot exist in one place only. Put the slow steps (mutmut, the audits) on a nightly schedule if they are too slow for every push.
2. Feed the result back. The orchestrator reads the conclusion of the last CI run on main and treats "failure" as a red main, naming the failed job. Version 1 shows how to read it without a token.
3. Until 1 is done, add a test that fails when a step of `gates.sh` has no counterpart in `ci.yml`.
4. Say in the roadmap and the developer documents what CI covers today.

Source: docs/audit/2026-12-27/cross/ci-gates.md
