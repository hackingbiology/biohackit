# [review] No API to edit the profile, the social handles or the visibility

Labels: review
Parent: #401

Part of #401

Finding `c005-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap (spec requirement without a user path; no demo data)
- Severity: medium
- Evidence:
  - `backend/accounts/urls.py:7-17` — nine routes, none writes `Profile` or `SocialHandle`; `backend/accounts/views.py:86-88` — `MeView` has `get` only.
  - `backend/accounts/serializers.py:15-30` — `ProfileSerializer` is only used to read (nested read-only in `MeSerializer`, `backend/accounts/serializers.py:61`, and returned by the public view, `backend/accounts/views.py:139`); `backend/accounts/serializers.py:16` — handles are read-only.
  - `backend/accounts/models.py:36`, `:75` — two `is_public` flags; nothing outside the admin changes them (`backend/accounts/admin.py:11-16`).
  - `backend/tests/test_accounts.py:69-78`, `:81-90` — the tests for "biological attributes" and "social handles" write the values with the ORM.
  - `backend/protocols/nutrition.py:221-227` — the TDEE read lists the empty profile fields for the user; `docs/QUESTIONS.md` Q455 says "no profile screen exists".
  - `backend/demo/load.py:208` — demo personas get a profile with a name only.
  - Spec: `openspec/specs/accounts-and-profiles/spec.md:27-51` — public by default "while allowing per-item withholding"; "SHALL require the user to configure" date of birth, sex, ethnicity, height; strong invitation to add Telegram, WeChat, Xiaohongshu and the forum nickname. `docs/TRACEABILITY.md:45-46` shows the two scenarios as not covered.
- Why it matters: a user cannot enter any biological attribute, cannot add or remove a handle, and cannot make the profile private, although it is public from the first sign-in (c005-F4). The nutrition page tells the user that parts of the biological profile are empty and offers no way to fill them. The feature has no demo data, so by the project's own rule it is not done. `openspec/changes/m00-foundations/tasks.md:39-47` marks the models and the read route as done; the write side is in no task list.
- Suggested fix: a ticket for the write side: `PATCH` of the own profile with a write serializer (date of birth not in the future, height above zero, sex from the list), add, change and remove handles, one visibility switch instead of two flags, the M00 contract and tests, and demo values for the three personas.

Source: docs/audit/2026-12-27/files/c005.md
