# [review] Local gates test a shared, hand-maintained environment, not the one the lockfiles describe

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- Python:
  - In every worktree `backend/.venv` is a link to the environment of the main checkout (`orchestrator.py:322-325`). `gates.sh` runs ruff, pytest, coverage and `manage.py` from it (`gates.sh:20-23`, `:42`, `:71`). Nothing syncs it to the `uv.lock` of the branch.
  - The licence gate reads the packages installed there, not the lock (`tools/licence/check_licences.py:174-179`). A dependency added on a branch is not licence-checked until someone installs it. `docs/QUESTIONS.md:590`: "waitress is declared and locked but was not installed into the shared backend/.venv".
  - The scenario says "WHEN a dependency with an AGPL-incompatible licence is added THEN the gates fail" (`openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:17-19`). For a backend dependency that is added to the lock and not installed, the gate does not see it.
  - Seen consequence: the gates ran the serve tests "against a standard-library stand-in" (`docs/QUESTIONS.md:590`, `:609`; `tools/staging/smoke.py:84-101`, `:160-166`).
  - In the same run mypy, mutmut and pip-audit use the lock. One `gates.sh` run therefore mixes two sets of dependencies.
  - The implementer's tool list allows `backend/.venv/bin/pip` and `python3` (`orchestrator.py:49-53`), so one lane can change the environment under the others.
- Node.js:
  - eslint, tsc and jest run on the host's Node 18.19.1 (`docs/mobile-gate.md:76`; "installed on Node 18", `docs/QUESTIONS.md:609`);
  - the mobile gate runs on 20.20.2 (`tools/mobile/mobile_gate.py:42`), CI on "20" (`ci.yml:113`), the image on `node:20-slim` (`Dockerfile:10`);
  - `frontend/package.json:51-53` still says `>=18`.
  - `make_worktree` falls back to a link to the shared `node_modules` when the frozen install fails (`orchestrator.py:321-322`). A lockfile that does not install is then tested against the old packages.
- Database: the local PostgreSQL runs use TimescaleDB (`tools/autodev2/prompts/_rules.md:13`), CI uses plain `postgres:16` (`ci.yml:52`).

**Why it matters**

- "The gates passed" then refers to an environment that no user and no deploy gets.
- The difference shows only where nobody looks: in CI (F3) or on staging (F4).

**Suggested fix**

1. Build one environment per worktree from the branch's lockfile. With the shared uv cache this takes seconds.
2. Let the licence gate read the lock (`uv export`) and, in addition, the metadata of that synced environment.
3. Fail when the frozen frontend install fails. Do not fall back.
4. Use one Node.js version for every step, on the host as in CI.
5. Run the local PostgreSQL tests on plain PostgreSQL, or write down why not.

Source: docs/audit/2026-12-27/cross/ci-gates.md
