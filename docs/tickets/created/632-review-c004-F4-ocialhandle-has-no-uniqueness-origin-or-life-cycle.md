# [review] SocialHandle has no uniqueness, origin or life cycle; a duplicate breaks forum sign-in

Labels: review
Parent: #401

Part of #401

Finding `c004-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness. Severity: low today (only staff can create a duplicate); it becomes a
  blocker for the manual entry of handles that the spec asks for.
- Evidence:
  - `backend/accounts/models.py:83-96`: no constraint, no timestamps, no `__str__`.
  - `backend/accounts/social.py:32-36`: `update_or_create(profile=..., platform=...)`, the only
    writer in application code, assumes at most one row per profile and platform.
  - `backend/accounts/admin.py:23` and `backend/tests/test_accounts.py:85-86` create rows freely.
  - `backend/accounts/social.py:50-53`: no handler for allauth's `social_account_removed`.
- Failure scenario. A profile gets two `rapamycin_news` rows (through the admin today; through
  the manual entry of handles that `openspec/specs/accounts-and-profiles/spec.md:45-51` asks
  for, later). On the person's next forum sign-in `update_or_create` raises
  `MultipleObjectsReturned` inside allauth's `social_account_updated` signal, the callback
  answers 500, and it does so on every later attempt.
- Why the rest matters. A handle proven by a signed forum sign-in cannot be told from a typed
  one, so once manual entry exists anyone can show another person's forum name on a public
  profile. A handle stays on the public profile after the forum account is disconnected, and
  the owner has no endpoint to remove it.
- Suggested fix: `UniqueConstraint(fields=["profile", "platform"])` for single-valued platforms
  (or include `handle`), a `source` or `verified_at` field, removal on disconnect, `__str__`,
  and a test with two rows.

Source: docs/audit/2026-12-27/files/c004.md
