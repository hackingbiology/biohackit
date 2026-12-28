# [review] Username rules live in one view; the model accepts anything

Labels: review
Parent: #401

Part of #401

Finding `c004-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness. Severity: low.
- Evidence:
  - `backend/accounts/models.py:34`: no validator on the field.
  - `backend/accounts/usernames.py:28-41` is applied by `PATCH /api/me/username`
    (`backend/accounts/views.py:115`) and by the suggestion helper (`usernames.py:53`); no
    other writer calls it.
  - `backend/accounts/models.py:13` passes `**extra` through; `backend/demo/load.py:202`, `:206`
    write usernames without the rules.
  - `backend/accounts/usernames.py:11` and `models.py:34` each state the limit of 30.
  - SQLite, the default database, does not enforce `max_length`.
  - `frontend/src/components/RequireSignIn.tsx:50`: "choose it before continuing" is enforced
    by the web app only; the API serves an account without a username everywhere.
- Why it matters. Any writer other than `PATCH /api/me/username` can store a username with an
  `@`, a space or 200 characters, which
  `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4` forbids. An
  empty string is a value under the `Lower()` constraint, so a second empty username fails
  with an integrity error.
- Suggested fix: move the character and length rules into a validator on the field, call it
  from `UserManager._create`, keep one constant, and add a check constraint against the empty
  string.

Source: docs/audit/2026-12-27/files/c004.md
