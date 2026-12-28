# [review] CHECK constraints and lookups that behave differently on the two engines

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F33` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence and why it matters:
  - `backend/core/models.py:632-636`: a CHECK built on `startswith`. SQLite's `LIKE` ignores ASCII case, PostgreSQL's does not, and the Python rule at `:657` is case-sensitive, so the same row is accepted by one engine and refused by the other.
  - `backend/core/models.py:619-631`: a CHECK built on `regex`. SQLite has no `regexp` function of its own; Django registers one on its own connections. A client without one (confirmed with Python's plain `sqlite3` module; some shells and tools ship their own) can read the table but cannot insert or update any of its rows, `PRAGMA integrity_check` stops with "unknown function", and the table cannot be created from a text dump. Where a function exists it is a different dialect each time: Python's accepts a trailing newline before `$`, PostgreSQL's does not.
  - SQLite does not enforce `max_length`. Lengths are checked in services only, so a row accepted on SQLite can be refused when data is moved to PostgreSQL with `dumpdata`/`loaddata`, the path the project used for staging (`openspec/changes/x04-self-contained-runtime/proposal.md:24`).
  - `backend/protocols/intake.py:42-55`: `bulk_create(ignore_conflicts=True)` is `INSERT OR IGNORE` on SQLite, which also skips rows that break a NOT NULL or CHECK constraint; PostgreSQL ignores only uniqueness conflicts.
  - Decimals are floats on SQLite (F6): any future SQL `Sum` or `Avg` over a decimal column will differ between engines.
  - The move in the other direction is also unsafe: PostgreSQL keeps a decimal of more than 15 significant digits that the SQLite write paths refuse (`backend/core/decimal_storage.py:22-26`, `backend/tests/test_contract_m02.py:2293-2310`), so data taken from a PostgreSQL instance is either refused by the SQLite write rules or, when loaded with `loaddata` (which bypasses every model `save()`), stored rounded with no error. The clonable-snapshot requirement promises that such a load works (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: avoid `LIKE` and `REGEXP` in constraints (compare a stored boolean or a length plus a character class check in Python and a simpler CHECK); add a command that validates every row against field limits before a move between engines; replace `ignore_conflicts` with an explicit "missing rows" query, as `backend/protocols/therapy.py:236-256` already does; compute decimal aggregates in Python.

Source: docs/audit/2026-12-27/cross/data-model.md
