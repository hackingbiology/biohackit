# [review] The model comment on username contradicts the adapter

Labels: review
Parent: #401

Part of #401

Finding `c004-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability. Severity: low.
- Evidence: `backend/accounts/models.py:32-33` says the username is null until "a social
  sign-in fills it in". `backend/accounts/adapters.py:15-17` says it is left unset on social
  sign-up on purpose, and `backend/tests/test_username.py:93-99` asserts that.
- Suggested fix: correct the comment to say that the user confirms a suggestion.

Source: docs/audit/2026-12-27/files/c004.md
