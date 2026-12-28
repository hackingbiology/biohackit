# [review] Two public names: the profile address is display_name, case-sensitive and never changeable

Labels: review
Parent: #401

Part of #401

Finding `c005-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift
- Severity: medium
- Evidence: `backend/accounts/urls.py:16` (the public route is keyed by `display_name`), `backend/accounts/serializers.py:43-46` (the name is compared in exact case), `backend/accounts/models.py:68` (case-sensitive unique column), `backend/accounts/usernames.py:38` (usernames are unique ignoring case), `backend/accounts/urls.py:7-17` (no route changes `display_name`); spec delta `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4`, `:14-16`; `docs/QUESTIONS.md:56-57` (Q2).
- Failure scenarios:
  - `Alice` and `alice` can be two different public profiles, while two usernames that differ only by case are refused.
  - A profile address may be equal to another member's username (the two lists are never compared), so `/api/profiles/<name>/` can show a different person than the member known by that username.
  - A user who changes the username keeps the first address for ever (`user-<id>`, or the forum handle of c005-F4). The scenario "Override later ... shown on public pages" is met only by the `username` field inside the answer.
- Suggested fix: address the public profile by username (ignoring case), or make `display_name` follow the username and compare it ignoring case; keep or redirect old addresses on purpose; settle Q2 against Q1095 with the project owner.

Source: docs/audit/2026-12-27/files/c005.md
