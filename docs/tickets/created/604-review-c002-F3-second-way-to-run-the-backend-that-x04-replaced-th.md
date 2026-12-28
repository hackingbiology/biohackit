# [review] A second way to run the backend that x04 replaced; the development stack runs other code paths than users get

Labels: review
Parent: #401

Part of #401

Finding `c002-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift
- Severity: medium
- Evidence:
  - x04: "one container image, built by the `Dockerfile` at the repository root"
    (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:37-38`); one
    process started by `biohackit serve`, no database server (`:3-4`); background jobs run in a worker
    thread of `serve` (`:19`, `backend/biohackit/cli.py:163-165`). `openspec/project.md:74` names the
    same stack.
  - This file: Django's development server, API only, no worker, no data directory
    (`backend/Dockerfile:21`). Its caller connects it to a PostgreSQL/TimescaleDB container
    (`docker-compose.yml:3,27`).
  - m00 still requires that older stack
    (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:14-18,30-31,75-76`).
    Both changes are open, and the x04 delta only adds requirements
    (`…/self-contained-runtime/spec.md:1`): it does not modify or remove the m00 ones.
  - The removal is planned but not scheduled: `openspec/changes/x04-self-contained-runtime/tasks.md:29-30`
    (e2 unchecked; part 2 = "dev `docker-compose.yml`, remove `backend/Dockerfile` and
    `frontend/Dockerfile`"), `docs/tickets/created/300-x04-e2a-staging-one-container-one-volume.md:22-23`,
    `docs/QUESTIONS.md:610` (Q1551). No ticket file for part 2 exists under `docs/tickets/`.
- Why it matters: the development stack does not exercise the code users get.
  - On PostgreSQL the exact-decimal guard always passes (`backend/core/decimal_storage.py:22-26`). On
    the shipped default, SQLite, a value with more than 15 significant digits is refused
    (`…/self-contained-runtime/spec.md:107-112`). A change checked in this stack is not checked
    against the rule that numbers are stored exactly.
  - The LOINC search uses the PostgreSQL adapter, not the SQLite one
    (`backend/terminology/search_backends/__init__.py:14-22`).
  - No worker runs under `runserver`, so a queued job would wait for ever. No job handler is
    registered yet, so nothing shows today.
  - A person who wants to host an instance
    (`openspec/specs/accounts-and-profiles/spec.md:19-24`) and looks for a backend image finds this
    one, whose default command is a development server (see c002-F10).
- Suggested fix: open the ticket for e2 part 2 and do it. One development service built from the root
  `Dockerfile` (SQLite, a volume on `/data`); delete `backend/Dockerfile`, `backend/.dockerignore`
  and `frontend/Dockerfile`; shrink `tools/portability/compose_services.json`; add the
  MODIFIED/REMOVED delta for the m00 requirements "Fresh-clone dev start", "Technology stack"
  (database rows) and "TimescaleDB hypertable for measurements".

Source: docs/audit/2026-12-27/files/c002.md
