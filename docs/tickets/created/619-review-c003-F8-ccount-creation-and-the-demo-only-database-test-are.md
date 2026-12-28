# [review] Account creation and the "demo-only database" test are each written several times, with different rules

Labels: review
Parent: #401

Part of #401

Finding `c003-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability · Severity: low
- Evidence: `backend/accounts/management/commands/seed_demo.py:38-62`; `backend/demo/load.py:196-212`;
  `backend/accounts/social.py:11-20`; `backend/accounts/serializers.py:52-57`; `backend/accounts/demo.py:16` and
  `backend/demo/load.py:188-193` (the same query, two messages); `seed_demo.py:31` against
  `backend/biohackit/settings.py:161`; `seed_demo.py:33-37`; `backend/accounts/usernames.py:12`;
  `backend/accounts/models.py:68`; `backend/accounts/urls.py:16`.
- Why it matters:
  - Profile slug: `ensure_profile` slugifies and makes the name unique; the seed and the loader
    copy the username into the slug field as it is (a username may hold a dot, which a slug and
    the `<slug:display_name>` route do not accept, and `get_or_create` does not validate).
  - E-mail row and password: `get_or_create` and set-once in the seed, `update_or_create` and
    reset in the loader (F3).
  - Lookup then create in the seed is not safe for two processes that start together on one
    PostgreSQL database: the second exits with `IntegrityError`.
  - Two things are called "demo": the module `accounts/demo.py` (the guard) and the `demo` app (the
    loader, with its own copy of the guard's query).
  - Naming: `DEMO_USERNAME` holds the e-mail, while the real username is the constant
    `DEMO_HANDLE`. It is the only demo value without the `BIOHACKIT_` prefix and the only one read
    outside `settings.py`. When exactly one of the two values is set the command skips with exit 0
    and a message that does not say which one is missing.
- Fix: one function in `accounts` (for example `ensure_demo_account(email, username, password)`),
  built on `ensure_profile` and used by both commands; one `has_real_users()` used by the guard and
  by `load_demo`; a `BIOHACKIT_DEMO_EMAIL` setting with `DEMO_USERNAME` kept as a fallback;
  `CommandError` when only one of the two values is set.

Source: docs/audit/2026-12-27/files/c003.md
