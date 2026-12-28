# [review] E-mail identity is case-sensitive in the model; allauth assumes lower case

Labels: review
Parent: #401

Part of #401

Finding `c004-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug. Severity: medium.
- Evidence:
  - `backend/accounts/models.py:13`: `normalize_email` lower-cases the domain only; the local
    part is stored as typed.
  - `backend/accounts/models.py:35`: `unique=True` is a case-sensitive index on SQLite and
    PostgreSQL. The username gets `Lower()` (`models.py:46-50`); the sign-in identifier does
    not.
  - `backend/accounts/models.py:41-43`: `USERNAME_FIELD = "email"` with a manager that inherits
    Django's `get_by_natural_key`, an exact match.
  - `backend/accounts/serializers.py:38-41` and `:54`: the REST registration checks
    `email__iexact`, then stores the address as typed.
  - django-allauth `filter_users_by_email` lower-cases the address it is given and then filters
    the user table by exact equality; allauth stores the addresses it creates in lower case.
- Failure scenario. Someone registers through `POST /api/auth/register/` and types the address
  with capitals: local part `Bob`, domain `Example.org`. The stored value has local part `Bob`
  and domain `example.org`.
  1. `POST /api/auth/token/` with exactly what was typed at registration answers 401. Django's
     backend looks for the typed spelling (the domain is not normalised at sign-in), allauth's
     backend looks for the all-lower-case spelling; neither equals the stored value. Only the
     stored spelling works.
  2. E-mail code sign-in or forum sign-in with the same mailbox: allauth finds no account. The
     code request is treated as an unknown address. The forum sign-in creates a second account
     with the lower-case address, which the unique index accepts. The person's lab reports are
     then split over two accounts.
  3. Case-insensitive uniqueness rests on the serializer pre-check alone (not atomic), and on
     nothing for `create_user`, `createsuperuser` and the admin.
- No test uses a mixed-case address (`backend/tests/test_accounts.py`,
  `backend/tests/test_login_providers.py`, `backend/tests/test_username.py`).
- Suggested fix: lower-case the whole address in `UserManager._create`; migrate existing rows
  and report collisions instead of merging them; add `UniqueConstraint(Lower("email"))` next to
  `unique=True`; override `get_by_natural_key` with a case-insensitive lookup; add tests with a
  mixed-case address on the register, token, e-mail code and forum paths.

Source: docs/audit/2026-12-27/files/c004.md
