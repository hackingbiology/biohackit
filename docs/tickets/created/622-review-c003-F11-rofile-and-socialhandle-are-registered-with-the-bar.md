# [review] Profile and SocialHandle are registered with the bare ModelAdmin

Labels: review
Parent: #401

Part of #401

Finding `c003-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability · Severity: low
- Evidence: `backend/accounts/admin.py:22-23`; `backend/accounts/models.py:52-53` (a user is shown as its
  e-mail), `:83-96` (no `__str__`).
- Why it matters: the `user` and `profile` foreign keys are drawn as a `<select>` with one option
  per row, so every user's e-mail is written into each profile form: slow on a large instance,
  and all addresses are shown to any staff member allowed to edit profiles. Social handles appear
  as "SocialHandle object (n)" in lists, delete confirmations and the admin log. There is no
  search and no list column.
- Fix: `ModelAdmin` classes with `autocomplete_fields` or `raw_id_fields`, `list_display` and
  `search_fields`; a `__str__` on `SocialHandle`; the profile as an inline of the user.

Source: docs/audit/2026-12-27/files/c003.md
