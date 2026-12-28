# [review] SocialAccountAdapter repeats allauth's default and documents behaviour that lives elsewhere

Labels: review
Parent: #401

Part of #401

Finding `c003-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability · Severity: low
- Evidence: `backend/accounts/adapters.py:14-20`; `allauth/socialaccount/adapter.py:215-224` (the default
  already asks the account adapter); `backend/biohackit/settings.py:147`.
- Why it matters: the override returns what the default would return. The docstring says the
  username stays unset on social sign-up, but that is the effect of
  `ACCOUNT_USER_MODEL_USERNAME_FIELD = None` in the settings, not of this class. If that setting is
  changed later (plausible now that the model has a username), allauth will write provider handles
  into `username` without the rules of `usernames.py`, and this docstring will still say the
  opposite.
- Fix: move the note next to the setting; keep the class for the `populate_user` override of F5
  and say in one line why the method is spelled out, or remove the method.

Source: docs/audit/2026-12-27/files/c003.md
