# Tasks — x04 self-contained runtime

Design principle (Fabio 2026-11-30): one process, one data directory, runs on a desktop, no orchestration of many services. HIGH priority: it changes the base every other module builds on. From now on no task may add PostgreSQL/TimescaleDB-specific code or a new service.

## TG-a Inventory
- [ ] a1 (analysis) List every PostgreSQL/TimescaleDB-specific construct, every server-side Next.js feature (rewrites, middleware, server components reading cookies/headers, dynamic routes) and every external service the code assumes; record them with file:line and the portable replacement in `docs/analysis/self-contained-inventory.md`.

## TG-b Embedded database
- [x] b1 part 1 (code) Unset `DATABASE_URL` means an SQLite file in the data directory (WAL, `transaction_mode="IMMEDIATE"`, busy timeout); `django-timescaledb` and the engine override removed; the hypertable migration is a no-op and an index on (user, time) is added; the Postgres-only LOINC index steps are skipped on SQLite so `migrate` succeeds.
- [x] b1 part 2 (code) CI and gates run the suite on SQLite (Q726), after or together with b2 (search queries are still Postgres-only until then); remove the Postgres service from CI.
- [x] b2 part 1 (code) Search adapter: `terminology/search_backends/` picks postgres.py (today's code, unchanged) or sqlite.py by `connection.vendor`; SQLite FTS5 tables (unicode61 and trigram) kept in sync by triggers (migration 0010 calls the adapter) and rebuilt at the end of `import_loinc`; same ranking contract and limits.
- [x] b2 part 2 (code) Remove `GinIndex`/`SearchVector` from models.py and `django.contrib.postgres` from INSTALLED_APPS.
- [x] b3 (code) Portability gate in `gates.sh` and CI: fails on `django.contrib.postgres` or `RunSQL` outside the adapter, on a TimescaleDB dependency, and on a new service in docker-compose. The gate must allowlist or rewrite the historical migrations `terminology/migrations/0005_loinc_search.py` and `0007_loinc_trgm_names.py`, which still import `django.contrib.postgres`.
- [x] b1 part 3 (code) Exact decimals: stored_exactly guards product amount, normalised_value, UnitConversion.factor and ReferenceRange low/high; Q843 corrected.
- [x] b4 (code) LOINC import on SQLite in minutes: batched inserts in one transaction, FTS rebuild at the end (merges with the LOINC release task 2 speed target; COPY is not portable).

## TG-c Static frontend
- [ ] c1 (code) `output: "export"`; remove rewrites and the middleware (client-side guard); dynamic routes fetch in the browser; locale from the client (Q729).
- [ ] c1 split: part 1 (done, this line) makes the frontend export-ready behind BIOHACKIT_STATIC_EXPORT=1 (client locale, client sign-in guard, one report shell, middleware removed); part 2 = flip the default to export + c2 + staging compose.
- [x] c2 (code) Django serves the export (WhiteNoise or a small static view) with the correct fallback for client routes; one origin for UI and API. Follow-up done 2026-12-20: one `DYNAMIC_ROUTES` table (labs/reports/[id], protocols/[id], protocols/[id]/diff) plus a guard test over `frontend/src/app`.

## TG-d One process
- [x] d1 (code) `biohackit serve`: data directory (Q732), migrate on start, production WSGI server in-process (Q728), print/open the URL; `biohackit` console entry point in `backend/pyproject.toml`. Done 2026-12-11: `backend/biohackit/cli.py` (waitress, docs/ecosystem/x04-wsgi-server.md); open points Q1420–Q1427 (`serve` keeps uploads in `<data directory>/private_media`, Q1425; the command is installed by e1, until then `python -m biohackit.cli serve`, Q1426).
- [x] d2 (code) In-process background jobs from a jobs table (Q730, Q110 answer); no broker. Done 2026-12-12: app `backend/jobs` (table, `registry.register`/`enqueue`, `worker.run_one`/`recover`), worker thread started by `biohackit serve` (`--no-jobs` turns it off), `manage.py run_jobs [--once] [--recover]`; developer notes in docs/jobs.md; defaults and open points Q1520–Q1528. No feature handler is registered yet.
- [x] d3 (code) Optional services: e-mail file backend by default, AI and OCR report "not configured". Done 2026-12-27: file backend under `<data dir>/mail` (explicit `EMAIL_BACKEND` wins), `GET /api/services/`, a services block on `/settings`; notes in docs/services.md; open points Q2470–Q2473.

## TG-e Packaging and hosting
- [ ] e1 (code) Build one Python package that contains the static frontend; `pipx install` / `uv tool install` then `biohackit serve`; a clean-machine smoke test in CI.
- [ ] e2 (code) Docker: one container, one volume; reduce `docker-compose*.yml` to it; staging moved with `dumpdata`/`loaddata` (demo data only).
- [ ] e2 split: part 1 (done 2026-12-12, this line) = root `Dockerfile` + `.dockerignore` (static export + `biohackit serve` on SQLite, data in `/data`), `docker-compose.staging.yml` reduced to one service and one volume on port 18800, file tests in `backend/tests/test_staging_container.py`, non-docker smoke `tools/staging/smoke.py`; the old staging data is not moved (Q1545), open points Q1545–Q1553. Review fixes: staging does not route `/admin/` and the HTML account pages (`BIOHACKIT_HIDE_SERVER_PAGES`, off by default, Q1552); the smoke never uses the database of `backend/.env` (Q1553). Part 2, after one green staging deploy = dev `docker-compose.yml`, remove `backend/Dockerfile` and `frontend/Dockerfile`, x05 demo re-point (b3b), rename the service with `--remove-orphans` (Q1546).
- [ ] e3 (docs) "Run biohack.it on your desktop" guide (EN, then IT/ZH), two commands.
- [ ] e4 (analysis) Single-file desktop binary options (PyInstaller, Briefcase, others): size, signing, licence; recommendation only (Q731).
