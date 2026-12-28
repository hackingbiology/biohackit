# [review] One serializer for the owner and for the public: exact date of birth and ethnicity are public by default

Labels: review
Parent: #401

Part of #401

Finding `c005-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap (privacy by design)
- Severity: medium
- Evidence: `backend/accounts/serializers.py:19-30` (fields), `backend/accounts/serializers.py:60-61` (owner view) and `backend/accounts/views.py:131-139` (public view, no sign-in) use the same class; `backend/tests/test_accounts.py:74-78` asserts that the public answer holds the full date of birth, sex, height and ethnicity; `openspec/specs/accounts-and-profiles/spec.md:38` asks for the "date of birth (for age)" and line 28 for per-item withholding.
- Why it matters: as soon as c005-F8 exists, `GET /api/profiles/<slug>/` gives anyone the exact birth date together with sex, ethnicity and height of a member who uses a pseudonym. That is enough to single a person out, and ethnic origin is a special category of data under the GDPR. The public view has no per-field choice. Default addresses `user-<id>` are sequential (`backend/accounts/serializers.py:55`) and the route has no rate limit (c005-F17), so these profiles can be read one after the other.
- Suggested fix: a separate public serializer (age or year of birth, and only the fields and handles the user chose to show) and an owner serializer with everything. Ask the project owner which fields are public by default before the write side is built (new question), and change the test accordingly.

Source: docs/audit/2026-12-27/files/c005.md
