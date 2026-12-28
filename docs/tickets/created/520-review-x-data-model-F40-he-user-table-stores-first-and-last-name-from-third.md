# [review] The user table stores first and last name from third-party sign-in, and nothing uses them

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F40` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/accounts/models.py:29` (the model extends `AbstractUser`) and `backend/accounts/migrations/0001_initial.py:46-56` (`first_name`, `last_name` columns); `backend/accounts/adapters.py:14-20` (the social adapter overrides only `is_open_for_signup`); the installed allauth 65.21.1 default (`socialaccount/adapter.py`, `populate_user`) writes the provider's name into those two columns; `backend/accounts/providers/discourse_connect/provider.py:64-79` (the forum provider passes `name`, and keeps `name` and `email` in `extra_data` as well); `backend/accounts/serializers.py:60-65` (no representation returns the names).
- Why it matters: the product shows a chosen username and a public slug, never a real name. Yet a person who signs in with a third-party account gets their real name stored in the user row, and again in the provider payload kept by allauth. This is personal data held for no purpose, next to health data, in the one file that users are told to back up by copying.
- Suggested fix: override `populate_user` so no name is stored; blank the existing values in a migration; keep in `extra_data` only what the code reads (the forum username and base URL).

Source: docs/audit/2026-12-27/cross/data-model.md
