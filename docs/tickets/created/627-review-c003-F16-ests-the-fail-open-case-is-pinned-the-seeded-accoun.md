# [review] Tests: the fail-open case is pinned, the seeded account is never signed in for real, spec-named paths are not driven

Labels: review
Parent: #401

Part of #401

Finding `c003-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: test · Severity: medium
- Evidence and points:
  - `backend/tests/test_demo_mode.py:58-65` raises a bare `OperationalError` and expects the guard to
    pass: it fixes the behaviour of F1 and cannot tell a missing table from a missing column or an
    unreachable database. The scenario "the process refuses to start and says why" is tested on the
    function only (`:33-40`); no test starts `biohackit serve` or `manage.py` in demo mode.
  - `backend/tests/test_demo_mode.py:78-86`: the headless sign-up may answer 400, 403 or 409, so an input
    error would count as "closed"; the assertion at `:84` and the direct adapter calls at `:85-86`
    carry the test. Social sign-up, the HTML page and passkey sign-up, all named in
    `product-walkthrough/spec.md:59`, are not driven, although `backend/tests/test_login_providers.py:34-60`
    already has the DiscourseConnect harness.
  - `backend/tests/test_staging.py:159-169`: "can_log_in" uses `client.login`, which goes around allauth.
    The row that the seed creates "so that sign-in is not blocked" is asserted to exist; its effect
    is not tested. No test signs the seeded account in through `/_allauth/browser/v1/auth/login` or
    `/api/demo/login`.
  - No negative case for the seed: upper-case or padded address, a value that is not an address,
    only one of the two values set, a changed password, an account that already has a username.
  - `tools/staging/smoke.py:76-77` runs the seed with both values empty, so the end-to-end check
    covers the skip path only.
  - `backend/accounts/admin.py`: no test opens the add or the change form (the only admin requests in
    the suite check routing: `backend/tests/test_staging_container.py:453-454`, `backend/tests/test_frontend_export_serving.py:128-129`).
  - `backend/tests/test_username.py:94-99` checks one field of what `populate_user` stores (F5).
  - The type gate does not cover the app: `tools/mypy/strict_apps.txt:1-3` lists three other apps, and
    `backend/accounts/adapters.py:10`, `:19` and `backend/accounts/apps.py:9` have unannotated parameters or returns.
- Fix: add those cases; assert 403 exactly for the closed headless sign-up; add `backend/accounts` to
  the strict apps once its functions are annotated.

Source: docs/audit/2026-12-27/files/c003.md
