# [review] Profile has one visibility flag; two public identifiers and two public flags

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/accounts/models.py:64-80` (full `date_of_birth`, `sex`, `ethnicity`, `height_cm`, one `is_public`); `backend/accounts/models.py:36,75` (`User.is_public` and `Profile.is_public`, both default true); `backend/accounts/models.py:34,68` (`username` and `display_name`, both public); `backend/accounts/serializers.py:15-30` (the profile representation holds all these fields); `docs/api-accounts.md:52-54` (the public route returns the same fields); `openspec/specs/accounts-and-profiles/spec.md:27-33,37-43`.
- Why it matters: the spec makes the profile public by default "while allowing per-item withholding" and asks for a date of birth "for age". The model can only publish or hide the whole profile, and the public representation carries the full date of birth. A user who wants a public protocol but a private birth date has no option. Two identifiers and two flags for one concept will drift. Abuse details are in the private note (S2, S3).
- Suggested fix: add per-field visibility to `Profile`; publish an age band or year instead of the date; keep one public identifier and one flag.

Source: docs/audit/2026-12-27/cross/data-model.md
