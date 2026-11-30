# x04 — Self-contained runtime: one process, one data file, runs on a desktop

## Why
Fabio, 2026-11-30 (design principle): the running server must be as self-contained as possible, so that the whole application can also be run easily on a person's own desktop. The packaging is unusual for a web platform, but setting up the application must not require orchestrating many services.

Today a run needs four pieces: a TimescaleDB server (`timescale/timescaledb-ha:pg16`), the Django backend, a Node.js server for the Next.js frontend (`output: "standalone"`, rewrites and a middleware), and docker-compose to wire them. Inventory (2026-11-30):
- **TimescaleDB** is used in one place only: the `core.Measurement` hypertable (`core/migrations/0002_measurement_hypertable.py`) and the `django-timescaledb` engine wrapper. No continuous aggregate, compression or time_bucket is used. At personal scale (one user, or a community instance) an ordinary table with an index on (subject, time) is enough.
- **PostgreSQL-specific code** is limited to the LOINC/terminology search: `django.contrib.postgres` full-text `SearchVector`, the `pg_trgm` extension and GIN indexes (`terminology/search.py`, `terminology/models.py`, migrations 0005 and 0007). SQLite has FTS5 with a trigram tokenizer that covers the same use.
- **Node at runtime** is needed only because of `output: "standalone"`, the API rewrites and a trivial middleware (a cookie presence check on `/dashboard`). A static export served by Django removes the second server.
- Measured: the full LOINC 2.83 import is 459 MB in PostgreSQL; a single SQLite file handles that size.

## What changes
- **One process:** `biohackit serve` starts the whole application — API, user interface and background jobs — in one process, with no other service to install or start. It runs the database migrations on first start and prints (or opens) the local URL.
- **One data directory, one database file:** the default database is SQLite (WAL mode) in a per-user data directory (`~/.local/share/biohackit/` or the OS equivalent, overridable). Backup is a copy of that directory. TimescaleDB is removed. PostgreSQL stays possible through `DATABASE_URL` for large hosted instances only as long as the code is ORM-portable (Q727).
- **Portable search:** the terminology search goes through one adapter with an SQLite FTS5 implementation (trigram tokenizer for partial names); no `django.contrib.postgres` import outside that adapter.
- **Static frontend served by Django:** Next.js builds with `output: "export"`; Django serves the exported files (one origin, no rewrites, no CORS); dynamic routes fetch their data in the browser; the `/dashboard` guard moves to the client (the backend already checks every data request).
- **No required external service:** e-mail defaults to a file/console backend (SMTP optional), AI narration optional, OCR optional; background work runs in-process from a jobs table (Q110 answer: no queue library).
- **Packaging:** one installable Python package that contains the built frontend (`pipx install` / `uv tool install`, then `biohackit serve`); the Docker image becomes one container with one volume. A single-file desktop binary is evaluated later (Q731).
- **Rule from now on:** no new PostgreSQL- or TimescaleDB-specific code, no new long-running service, no new runtime dependency that needs its own server.

## Impact
- Changes the frozen stack line of `docs/ROADMAP.md` criterion 5 (Fabio's decision, 2026-11-30) and `openspec/project.md`.
- Touches `backend/biohackit/settings.py`, `core` (Measurement table), `terminology` (search, indexes, LOINC import speed on SQLite), `frontend/next.config.ts` and every route that reads server-side state, `docker-compose*.yml`, CI and `tools/autodev2/gates.sh` (tests run on SQLite).
- Staging moves to the single container; it holds demo data only, migrated with `dumpdata`/`loaddata`.

## Decisions (defaults, not decisions — see docs/QUESTIONS.md Q726–Q735)
Q726 SQLite as the default and tested database; Q727 PostgreSQL kept optional (ORM-portable only, secondary CI job); Q728 WSGI server inside the process; Q729 frontend static export and client-side routing for dynamic pages; Q730 background jobs in-process; Q731 single-file desktop binary later; Q732 data directory location and backup; Q733 hosted-instance concurrency limits of SQLite.
