# [review] The forum handle becomes the public profile address at sign-in and stays after the user picks another username

Labels: review
Parent: #401

Part of #401

Finding `c005-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift (privacy)
- Severity: medium
- Evidence:
  - `backend/accounts/social.py:24` and `backend/accounts/social.py:15` — at the first forum sign-in the profile is created with `display_name = slugify(<forum handle>)`.
  - `backend/accounts/social.py:32-36` — the `rapamycin_news` handle and the link to the forum profile are stored in the same step.
  - `backend/accounts/models.py:36`, `:75` — account and profile are public by default; `backend/accounts/urls.py:16` with `backend/accounts/views.py:131-139` — the profile is readable by anyone at `/api/profiles/<display_name>/`.
  - `backend/accounts/adapters.py:15-17` — the adapter says the username is left unset "so they keep or change it before it becomes public".
  - `backend/accounts/urls.py:7-17` — no route changes `display_name` or removes a handle.
  - Spec: `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4` ("the user MAY override it", "how the user is shown publicly"); `openspec/specs/accounts-and-profiles/spec.md:84` (m00b: the profile gets the forum handle); `openspec/specs/accounts-and-profiles/spec.md:46-51` (handles are added on a "strong invitation"); `openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42` (one explicit, recorded and revocable consent to public-by-default at onboarding; still an open task, `openspec/changes/s01-spec-discovery/tasks.md:18`).
- Failure scenario: a member signs in with the forum account. Before the username screen is even shown, `GET /api/profiles/<forum handle in slug form>/` answers 200 to anyone, with the forum handle and the link to the forum profile. The member then chooses a different username because they do not want the two identities tied together. The profile address is still the forum handle, the handle is still listed, and no page or API lets the member change or remove either (see c005-F8).
- Why it matters: the specs pull in different directions (m00b stores the handle automatically; the x05 delta and the adapter comment promise a choice before anything is public; the s01 delta asks for a recorded consent before anything is public by default) and today the automatic one wins without the user being asked. The profile and the handle are public from the moment the account exists, before any consent is recorded.
- Suggested fix: decide which name is the public one (Q1095 says the username; Q2, `docs/QUESTIONS.md:56-57`, chose the display name and added "Reverse if you want a separate username field"). Create the profile with a neutral address, or address the public profile by username. Show the profile and the forum handle publicly only after the member has confirmed them (the username screen can carry the s01 consent). Record the decision as a new question for the project owner.

Source: docs/audit/2026-12-27/files/c005.md
