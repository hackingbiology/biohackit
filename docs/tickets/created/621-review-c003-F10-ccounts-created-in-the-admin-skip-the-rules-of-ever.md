# [review] Accounts created in the admin skip the rules of every other creation path

Labels: review
Parent: #401

Part of #401

Finding `c003-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness · Severity: low
- Evidence: `backend/accounts/admin.py:17-19`; `django/contrib/auth/admin.py:63-71` (the default add form
  includes `usable_password`); `django/contrib/auth/models.py:497-499`; `backend/accounts/models.py:35`;
  `backend/accounts/serializers.py:38-41`, `:52-57`; `backend/accounts/social.py:39-43`.
- Why it matters:
  - No profile and no allauth e-mail row are created (allauth sign-up and both loaders create
    both, the REST sign-up creates the profile), and the form has no inline to add them.
  - E-mail: only Django's domain lower-casing applies and `unique=True` compares case, so the
    admin accepts an address that differs from an existing one by case only (the REST sign-up
    refuses it), and an address with an upper-case letter cannot be found by allauth sign-in (F2).
  - `usable_password` was dropped from the add form: to create an account, staff must invent a
    password (it can be disabled afterwards on the password page), in a product whose own sign-in
    is by e-mail code or passkey.
- Fix: an add form that lower-cases the address and checks it without case; `save_model` calling
  the shared account function of F8; keep `usable_password`.

Source: docs/audit/2026-12-27/files/c003.md
