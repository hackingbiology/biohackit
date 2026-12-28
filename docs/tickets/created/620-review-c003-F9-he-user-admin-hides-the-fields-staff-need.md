# [review] The user admin hides the fields staff need

Labels: review
Parent: #401

Part of #401

Finding `c003-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: low
- Evidence: `backend/accounts/admin.py:10-19`; `backend/accounts/models.py:34`, `:37`;
  `django/contrib/auth/admin.py:46-82` (the defaults that were replaced); `backend/accounts/demo.py:19-24`.
- Why it matters: the field sets leave out `username` (the public name since Q1095: it cannot be
  seen, searched or corrected, so moderating a public name needs a shell), `is_demo` (the flag
  the guard and both loaders depend on), `groups` and `user_permissions` (a staff account can only
  be given everything through `is_superuser`, never one limited permission), `last_login` and
  `date_joined`. Search is by e-mail only; the list shows neither username, `is_demo` nor
  `is_active`. A user added in the admin, or with `createsuperuser`, on a demo instance is a
  non-demo user: nothing warns, and the next start is refused.
- Fix: add `username` (form, list, search), `is_demo` (read-only, list filter), `groups` and
  `user_permissions`, the two dates read-only; refuse a new non-demo user in demo mode in
  `User.save()` (the admin form does not go through the manager) so that every creation path is
  covered.

Source: docs/audit/2026-12-27/files/c003.md
