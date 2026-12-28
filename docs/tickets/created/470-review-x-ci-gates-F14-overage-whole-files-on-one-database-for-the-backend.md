# [review] Coverage: whole files on one database for the backend; nothing for the frontend and tools/

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- Backend:
  - `tools/coverage/changed_coverage.py:50` takes the line coverage of the whole file, not of the changed lines. Fifty untested lines added to a file of 1,000 lines at 97 % leave it above the 90 % of `:18`.
  - Branch coverage is off (`backend/pyproject.toml:57-59`).
  - The coverage run uses the database of the environment (`changed_coverage.py:66-77`). The SQLite run (`gates.sh:71`) is not measured. A branch of code for one database vendor (`backend/core/decimal_storage.py:24`, `backend/terminology/search_backends/`) counts as covered or not according to the lane's database.
- Frontend: `jest --ci --coverage` (`frontend/package.json:11`) computes coverage and throws it away. `frontend/jest.config.js:15-23` has no `coverageThreshold`, and there is no changed-file rule. A page can be merged with no test.
- `tools/` holds about 5,400 lines of Python, the orchestrator included, and two shell scripts:
  - ruff runs on `backend` only (`gates.sh:20-21`; `ci.yml:14`, `:35-38`);
  - coverage counts `backend/` only (`changed_coverage.py:23`);
  - Semgrep scans `backend` and `frontend/src` (`tools/semgrep/semgrep_gate.py:22-25`);
  - mypy checks three apps.
  - The gate scripts have unit tests in `backend/tests/`. `tools/trace/matrix.py`, `tools/autodev2/orchestrator.py` and `tools/telegram/` have none.

**Why it matters**

- The backend rule can be met without testing the change, when the file is large.
- Frontend code and the gates themselves can change with no test and no static check.

**Suggested fix**

1. Add coverage of the changed lines next to the file floor (`coverage json` gives the missing lines; `git diff -U0` gives the changed ones).
2. Combine the data of both database runs and turn branch coverage on.
3. Frontend: a threshold on changed files, or a global floor that may only rise.
4. Extend ruff, Semgrep and the coverage rule to `tools/`.

Source: docs/audit/2026-12-27/cross/ci-gates.md
