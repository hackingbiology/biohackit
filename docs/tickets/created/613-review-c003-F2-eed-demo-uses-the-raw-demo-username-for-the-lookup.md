# [review] seed_demo uses the raw DEMO_USERNAME for the lookup and the e-mail row, a normalised address on the user, no lower-casing and no validation

Labels: review
Parent: #401

Part of #401

Finding `c003-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug · Severity: medium
- Evidence: `backend/accounts/management/commands/seed_demo.py:31`, `:38`, `:40-42`, `:58-62`;
  `backend/accounts/models.py:13`; `django/contrib/auth/base_user.py:23-34` (strips, lower-cases the domain only);
  `allauth/account/internal/userkit.py:162-176` (lower-cases the typed address, then exact match on both
  tables); `allauth/account/managers.py:127-132`; `allauth/account/models.py:66-68` (lower-casing is in
  `clean()`, which `get_or_create` does not call); `allauth/account/forms.py:755-770`;
  `allauth/account/stages.py:166-171`; `docker-compose.staging.yml:12-15`.
- Scenario (a): the value has an upper-case letter in its domain part, or a space before or
  after. First run: the user is stored with the normalised address, the e-mail row with the raw
  one. Second run: line 38 searches the raw value, finds nothing, line 40 creates the same
  normalised address again: `IntegrityError` on the unique e-mail, exit 1, the `&&` chain of the
  compose file stops and the container does not start. The first start works, so the fault appears
  at the first restart.
- Scenario (b): the value has an upper-case letter anywhere, local part included. allauth
  lower-cases what the visitor types and compares exactly, so the seeded account is never found:
  the code sign-in of the user interface sends no code. A password sign-in typed in the stored case
  passes authentication (Django's backend) and then stops at e-mail verification, because the
  verified row is not found under the lower-cased address: the exact block that line 57 says the
  row prevents.
- Scenario (c): the value is not an address (the variable is called "username"). The account is
  created with that string as e-mail, the command prints "demo user created" and exits 0; no
  e-mail sign-in can ever use it.
- Fix: normalise once (`strip().lower()`), validate with `django.core.validators.validate_email`
  (`CommandError` otherwise), and use that one value for the lookup, the user and the e-mail row.
  The root cause is shared with the other creation paths: `UserManager._create` keeps the case of
  the local part while allauth needs lower case; lower-case there and add a unique constraint on
  `Lower("email")`. Tests for the three cases.

Source: docs/audit/2026-12-27/files/c003.md
