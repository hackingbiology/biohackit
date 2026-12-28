# [review] Two public identifiers (username, display_name) with different rules

Labels: review
Parent: #401

Part of #401

Finding `c004-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift. Severity: medium.
- Evidence:
  - `backend/accounts/models.py:34`, `:46-50`: `username`, unique ignoring case, chosen and
    changed by the user (`backend/accounts/views.py:112-128`).
  - `backend/accounts/models.py:68`: `display_name`, a case-sensitive unique slug. It is set
    once (`backend/accounts/serializers.py:55`: `user-<id>`; `backend/accounts/social.py:15-20`:
    the slug of the forum handle; `backend/demo/load.py:208`) and no endpoint changes it.
  - `backend/accounts/urls.py:16`: the public profile is addressed by `display_name`.
  - `docs/QUESTIONS.md:56-57` (Q2 default: display name as public handle, "reverse if you want
    a separate username field") and `docs/QUESTIONS.md:657` (answer to Q1095: users have a
    username).
  - `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4`: the
    username "SHALL be how the user is shown publicly".
- Consequences:
  1. The public address of a profile stays `user-17`, or the forum handle, after the user
     chooses or changes the username.
  2. On a forum sign-up the forum handle becomes the public slug at once
     (`backend/accounts/social.py:24`, `:15`), although the username is left unset so that the
     user can "keep or change it before it becomes public" (`backend/accounts/adapters.py:15-17`).
  3. `Alice` and `alice` can be two different profiles; for usernames that is refused.
- Suggested fix: decide on one public identifier. Either address the public profile by
  username (ignoring case) and keep `display_name` as a free label or drop it, or give
  `display_name` the username rules: unique ignoring case, editable by the owner, never taken
  from a third-party handle without the user's confirmation.

Source: docs/audit/2026-12-27/files/c004.md
