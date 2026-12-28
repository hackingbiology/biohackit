# [review] The profile and handle sync can make sign-in fail, once or for good

Labels: review
Parent: #401

Part of #401

Finding `c005-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness (concurrency, missing constraint)
- Severity: medium
- Evidence:
  - `backend/accounts/social.py:32-36` — `update_or_create(profile=..., platform=...)`; `backend/accounts/models.py:83-96` — `SocialHandle` has no uniqueness rule on profile and platform; `backend/accounts/admin.py:23` — rows can be added freely in the admin.
  - `backend/accounts/social.py:16-20` — the free slug is found with "look, then create", without a transaction or a retry.
  - `backend/accounts/social.py:39-47` — the handlers run inside allauth's `Signal.send`, which does not catch exceptions; `backend/accounts/social.py:50-53`.
- Failure scenarios:
  - Two `rapamycin_news` rows for one profile. Nothing forbids them: staff can add a second row in the admin, a future handle API (c005-F8; the spec invites users to type their forum nickname) can do the same, and on PostgreSQL two sign-ins of one member that race while the row does not exist yet both insert (`update_or_create` has no unique constraint to rely on; this last case is unlikely). From then on `update_or_create` raises `MultipleObjectsReturned` at every forum sign-in of that member: a 500 each time, until someone repairs the table by hand.
  - Two new accounts whose slug base is the same arrive together (for example two forum names that `slugify` maps to the same text). The second `Profile.objects.create` raises `IntegrityError`. allauth has already saved the user, so the answer is a 500 and the account exists without a profile. For a forum sign-up the next sign-in repairs it; for an e-mail sign-up nothing creates the profile later, and `GET /api/auth/me/` keeps answering `profile: null`.
- Suggested fix: add a unique constraint for the handle that the sync owns (conditional on the platform, or a link to the social account) and update with `filter(...).first()`; wrap `ensure_profile` in `transaction.atomic` and retry on `IntegrityError`; in the handlers, catch and log an unexpected error so that a profile problem does not abort a sign-in; create a missing profile on demand where one is needed.

Source: docs/audit/2026-12-27/files/c005.md
