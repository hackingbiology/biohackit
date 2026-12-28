# [review] The forum name is stored as first and last name; unused inherited columns

Labels: review
Parent: #401

Part of #401

Finding `c004-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability (data minimisation). Severity: low.
- Evidence:
  - `backend/accounts/models.py:29`: `AbstractUser` brings `first_name`, `last_name` and
    `date_joined`; `date_joined` repeats `created_at` (`models.py:38`).
  - `backend/accounts/providers/discourse_connect/provider.py:73-79`: `name` is passed as a
    common field; allauth's `populate_user` splits it into `first_name` and `last_name`.
  - `provider.py:64-71`: `name` and `email` are stored again in `SocialAccount.extra_data`.
  - No code in `backend/` reads `first_name`, `last_name` or `date_joined`.
  - `openspec/changes/archive/m00b-low-friction-login/proposal.md:23` (decision L4): data
    minimisation, "health platform, privacy by design".
- Why it matters. The forum's name field is free text and is often a real name. It is kept in
  two places and used in none, on a platform that holds health data.
- Suggested fix: drop `name` from `extract_common_fields` and `extract_extra_data`, and `email`
  from `extract_extra_data` (allauth keeps the address in its own table); consider
  `AbstractBaseUser` with `PermissionsMixin` for the user model.

Source: docs/audit/2026-12-27/files/c004.md
