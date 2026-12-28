# [review] E-mail case is handled differently by REST registration and by allauth

Labels: review
Parent: #401

Part of #401

Finding `c005-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug (data integrity)
- Severity: medium
- Evidence: `backend/accounts/serializers.py:38-41` — the address is checked ignoring case but returned as typed; `backend/accounts/serializers.py:54` with `backend/accounts/models.py:13` — `normalize_email` lower-cases the domain only; `backend/accounts/models.py:35` — the unique column is case-sensitive. allauth lower-cases the whole address and searches the user table with an exact match (`allauth/account/internal/userkit.py`, `filter_users_by_email`).
- Failure scenario: someone registers through `POST /api/auth/register/` with a capital letter before the `@`; the address is stored with the capital. Every allauth flow then searches the lower-case form and finds nothing: the sign-in code of the web app is not sent, a password reset finds no account, and a social sign-in with the same mailbox creates a second account for the same person (the two stored addresses differ by case, so the unique index allows both). `POST /api/auth/token/` works only with the stored spelling (the part before the `@` as typed, the domain in lower case). The route is not used by the web app, so only API users are affected.
- Suggested fix: lower-case the address in `validate_email` and in `UserManager._create`; add a unique constraint on `Lower("email")`; a data migration for existing rows that reports clashes; a test with mixed case through both paths.

Source: docs/audit/2026-12-27/files/c005.md
