# [X04] b1 part 1: SQLite default, TimescaleDB removed
Labels: autodev, feature
Milestone: X04
Parent: 

Goal: with no DATABASE_URL the app uses one SQLite file in the data directory; every migration applies on a fresh SQLite file; TimescaleDB is gone; PostgreSQL stays available through DATABASE_URL.

Spec refs: openspec/changes/x04-self-contained-runtime (data lives in one data directory; database-portable code, measurements without a hypertable).

Acceptance:
- `manage.py migrate` with DATABASE_URL unset creates a WAL-mode SQLite file with all migrations applied.
- No `timescale` in backend/ outside migration 0002's docstring.
- Suite passes on the existing Postgres DATABASE_URL; CI moves to SQLite in b1 part 2.
