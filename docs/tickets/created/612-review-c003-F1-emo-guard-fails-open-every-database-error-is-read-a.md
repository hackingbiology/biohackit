# [review] Demo guard fails open: every database error is read as "not migrated yet"

Labels: review
Parent: #401

Part of #401

Finding `c003-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness · Severity: medium
- Evidence: `backend/accounts/demo.py:15-18`; `backend/biohackit/cli.py:157-158`;
  `backend/accounts/migrations/0002_user_is_demo.py:11-15`; `backend/tests/test_demo_mode.py:58-65`;
  spec `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:54-56`.
- Scenario A (deterministic). A database last migrated before migration 0002 (real users, no
  `is_demo` column) is started with `BIOHACKIT_DEMO_MODE` on through `biohackit serve`. `get_wsgi_application()`
  runs `ready()`; the query fails with "no such column" (`OperationalError` on SQLite,
  `ProgrammingError` on PostgreSQL); the guard returns. `serve` then runs `migrate`, which gives every
  real user `is_demo=False`, and serves in demo mode on a real database. The guard is not run
  again. (In the staging compose chain the second command would catch it; `biohackit serve` alone
  and any WSGI start do not.)
- Scenario B. With `DATABASE_URL` set to PostgreSQL, a database that is unreachable while a WSGI
  worker imports the application raises `OperationalError`; the guard is skipped and the worker
  serves as soon as the database answers. A passing lock or I/O error on SQLite at that moment has
  the same effect.
- Why it matters: this function is the only thing between demo mode and real data, and the spec
  scenario is "the process refuses to start and says why". The comment "tables not migrated yet:
  no users can exist" is true only for a missing table. Today demo mode on a real database closes
  sign-up and shows the example-data banner over real data; the impact grows with the first
  DEMO-STUB and with the nightly reset (`openspec/changes/x05-product-walkthrough/tasks.md:18`).
  Nothing at run time backs the guard up: `backend/biohackit/settings.py:159` says "only is_demo users
  allowed", but no sign-in path checks `is_demo` (`backend/accounts/adapters.py:9-20`), so after such a start
  real users sign in as usual.
- Fix: decide by introspection, not by exception. No user table: nothing to protect. Table without
  the `is_demo` column: every row is a real user, so refuse when any row exists. Any other database
  error: let it propagate (fail closed). Run the check again after migrations (a `post_migrate`
  receiver, or a call in `cli.serve` after `call_command("migrate")`). As a second line, refuse the
  sign-in of a non-demo user in demo mode (the account adapter's `pre_login`, and the token
  endpoint). Replace the test at `test_demo_mode.py:58-65` with one per case.

Source: docs/audit/2026-12-27/files/c003.md
