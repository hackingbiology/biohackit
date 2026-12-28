# [review] Exact decimals are a per-call convention, and guarantees differ between the two supported databases

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - On SQLite a decimal column holds 15 significant digits, so each write path must call
    `stored_exactly` itself (`backend/core/decimal_storage.py:4-6`, `:22-26`). It is called in
    seven places (`backend/core/models.py:413`, `:441`; `backend/terminology/models.py:51`;
    `backend/terminology/seed_loader.py:105`; `backend/protocols/intake.py:86`;
    `backend/protocols/therapy.py:93`; `backend/substances/products.py:44`) and not in
    `Measurement.save` (`backend/core/models.py:173-182`).
  - The same request is accepted on PostgreSQL and refused on SQLite, and the tests encode both
    (`backend/tests/test_contract_m02.py:2293-2310`).
  - A database check compares decimals after arithmetic:
    `backend/protocols/models.py:516-538`. By reading: on SQLite the columns are binary floating
    point (the repository says so at `backend/core/decimal_storage.py:4-6`, and the installed
    Django backend casts decimal expressions to `NUMERIC` and converts results from floats), so
    three shares that add up to exactly 100 in decimal arithmetic can fail the check.
    Arithmetic illustration (not a recommended split): `100 - 33.3 - 33.4` is
    `33.300000000000004` in IEEE-754 doubles, not `33.3`. The service has already accepted the
    values with exact decimals (`backend/protocols/nutrition.py:83-95`), the failure would be an
    `IntegrityError`, and the view maps only `ValueError` to a `400`
    (`backend/protocols/therapy_views.py:32-36`). The test values happen to compare equal
    (`backend/tests/test_nutrition_plan.py:99-101`). Not executed.
  - One uniqueness rule exists on PostgreSQL only. The constraint of the conversion table uses
    `nulls_distinct=False` (`backend/terminology/models.py:84-88`); by reading the installed
    Django, a constraint with that option is created only on a database that supports it, and
    SQLite does not. On the default database nothing therefore prevents two conversion rows for
    the same units and analyte, and the lookup takes the first one it finds
    (`backend/terminology/services.py:41-45`). The seed loader avoids duplicates in code
    (`backend/terminology/seed_loader.py:294`); the database does not. Not executed.
- Why it matters: M05-M12 add many numeric columns (wellness values, stock, statistics,
  percentiles). A value stored on a PostgreSQL instance with more than 15 digits cannot be loaded
  by a default clone, which the snapshot requirement promises
  (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: one decimal field type that enforces exactness itself (or stores text on
  SQLite), a gate that fails on a bare `DecimalField`, no arithmetic on decimals inside database
  checks, and the digit limit stated in the contracts.

Source: docs/audit/2026-12-27/cross/architecture.md
