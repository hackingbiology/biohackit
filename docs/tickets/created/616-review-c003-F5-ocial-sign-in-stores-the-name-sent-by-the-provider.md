# [review] Social sign-in stores the name sent by the provider on the user row, where nobody sees it

Labels: review
Parent: #401

Part of #401

Finding `c003-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap (privacy) · Severity: medium
- Evidence: `backend/accounts/adapters.py:14-20` (no `populate_user` override);
  `allauth/socialaccount/adapter.py:165-191` (splits `name` into `first_name` and `last_name`);
  `backend/accounts/models.py:29` (`AbstractUser`, so both columns exist: `backend/accounts/migrations/0001_initial.py:47`, `:53`);
  `backend/accounts/providers/discourse_connect/provider.py:73-79` (passes `name`), `:64-71` (keeps `name` and
  `email` in `extra_data`); `backend/accounts/serializers.py:65` (not returned); `backend/accounts/admin.py:13-16`
  (not shown); `backend/tests/test_username.py:94-99` (asserts the username only).
- Why it matters: the docstring explains that the username is left unset on purpose, so that
  nothing becomes public before the user chooses. The same default method also saves the name the
  provider sends. No API returns it, no page shows it, the admin does not list it, and the user
  can neither see nor correct it short of erasing the account. It is personal data kept without
  use, next to health data, in a product whose public identity is a chosen pseudonym
  (`backend/tests/test_username.py:196-207` shows the care taken for the e-mail).
- Fix: override `populate_user` in `SocialAccountAdapter` to clear both fields (or remove the
  columns with `first_name = None`, `last_name = None` on the model and a migration), keep in
  `extra_data` only the keys the code reads (`username`, `_base_url`, the external id), blank the
  existing rows in a data migration, and add a test whose provider payload has a name.

Source: docs/audit/2026-12-27/files/c003.md
