# [review] The "SQLite" test step does not make sure it runs on SQLite

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `gates.sh:71` unsets `DATABASE_URL`.
- `backend/biohackit/settings.py:31` then fills missing variables from `backend/.env` (`overwrite=False`). A checkout whose `.env` names PostgreSQL, as `.env.example:16` suggests, runs the "sqlite default" step on PostgreSQL.
- `tools/staging/smoke.py:124-127` describes this trap and sets the variable to empty instead.
- Orchestrator worktrees have no `.env`, because the file is git-ignored. The trap is for a person who runs the gates in a checkout.
- The step does not assert which engine ran.

**Why it matters**

- SQLite is the default runtime (x04). A person can get "ALL GATES PASSED" without one test having run on it.

**Suggested fix**

1. Set `DATABASE_URL` to empty instead of unsetting it.
2. Assert the engine: an environment variable such as `EXPECT_DB_VENDOR=sqlite`, checked in `conftest.py`. Do the same for the PostgreSQL run and for the two CI jobs.

Source: docs/audit/2026-12-27/cross/ci-gates.md
