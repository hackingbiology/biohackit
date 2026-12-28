# [review] is_public exists twice and the owner can change neither

Labels: review
Parent: #401

Part of #401

Finding `c004-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap. Severity: medium.
- Evidence:
  - `backend/accounts/models.py:36` (user) and `:75` (profile);
    `backend/accounts/views.py:136-138` requires both.
  - No owner-facing writer: `backend/accounts/urls.py:7-17`; `MeView` is read-only
    (`backend/accounts/views.py:86-88`). Only staff can change them
    (`backend/accounts/admin.py:15`, `:22`).
  - `frontend/src/app/onboarding/page.tsx:24-25` tells the user: "You can make any individual
    measurement or the whole profile private at any time."
  - `openspec/specs/accounts-and-profiles/spec.md:27-33`: public by default "while allowing
    per-item withholding".
  - `docs/user-guide.md:35` lists privacy controls for a single item under "Coming later",
    and `backend/tests/test_user_guide_doc.py:131-135` keeps the guide from promising them.
    The onboarding page is not covered by that test, and the whole-profile switch is
    mentioned nowhere as missing.
  - Tests set only the profile flag (`backend/tests/test_accounts.py:113`,
    `backend/tests/test_contract_m00.py:434`). Remove `user__is_public=True` from the view and
    the suite still passes.
- Why it matters. A user who does not want date of birth, sex, ethnicity or forum handle on
  the open endpoint has no way to hide them except erasing the account, and the onboarding
  text says otherwise. Two flags for one switch will drift when the next public surface checks
  only one.
- Suggested fix: one flag; an owner-only PATCH; withholding per attribute; the onboarding text
  aligned with what exists; a test for each flag that remains.

Source: docs/audit/2026-12-27/files/c004.md
