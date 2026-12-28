# [review] seed_demo only creates: it never brings an existing demo account back to the configured state

Labels: review
Parent: #401

Part of #401

Finding `c003-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug · Severity: medium
- Evidence: `backend/accounts/management/commands/seed_demo.py:44-50`, `:51-53`, `:58-62`;
  `backend/accounts/views.py:50`; `backend/demo/load.py:204-211`;
  `backend/accounts/migrations/0003_user_username.py:5-10`; `backend/accounts/migrations/0002_user_is_demo.py:11-15`.
- Scenarios:
  - Password rotation. The operator changes `BIOHACKIT_DEMO_PASSWORD` and restarts. The seed
    prints "demo user exists" and keeps the old hash. In demo mode `/api/demo/personas` publishes
    the new setting value for every demo user, so `/demo` fills in a password the account refuses:
    "Wrong username or password" for that persona. `load_demo` resets the password on every run;
    the two commands disagree on one setting.
  - Username. An account that received `member-<id>` from the backfill of migration 0003 keeps
    it; the "demo-user" of the docstring holds only on a fresh database.
  - E-mail row. An existing row that is unverified or not primary is left as it is, although line
    57 says the row exists so that sign-in is not blocked. `load_demo` uses `update_or_create`.
  - Upgrade. A seed account created before migration 0002 has `is_demo=False` afterwards, so the
    command raises `CommandError` at every start and the compose chain stops; the message names no
    way out.
- Fix: for an existing `is_demo` account, set the password when `check_password` fails and ensure
  username, profile, verified primary e-mail row and `is_active`; share that code with
  `demo/load.py:_persona_user`. For the upgrade case, say in the message what to do (remove the
  account, or an explicit `--adopt` option). Test: after a changed password, `/api/demo/login` with
  the new one succeeds.

Source: docs/audit/2026-12-27/files/c003.md
