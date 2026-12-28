# [review] Public profile is on by default and serves date of birth, sex, ethnicity, height and social handles to anonymous callers

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High (design). Today's real exposure is smaller: see the last paragraph of "Evidence".

**Evidence**
- Both visibility flags default to public: `backend/accounts/models.py:36` (`User.is_public`), `backend/accounts/models.py:75` (`Profile.is_public`).
- The public endpoint needs no credentials and returns the whole serializer: `backend/accounts/views.py:131-139`.
- The serializer lists `date_of_birth`, `sex`, `ethnicity`, `height_cm`, `social_handles` and `username`: `backend/accounts/serializers.py:15-30`.
- The behaviour is pinned by tests and by the contract, so it is intended: `backend/tests/test_accounts.py:28` (new profile is public), `backend/tests/test_accounts.py:61-78` (anonymous read returns the four biological fields), `openspec/contracts/m00/api.json:272-296` and `:448-478`, `docs/api-accounts.md:52-54`.
- No endpoint and no page lets the owner change either flag. `is_public` is written only in the Django admin (`backend/accounts/admin.py:11-16`); the settings page offers the username and a services list only (`frontend/src/app/settings/page.tsx:14-90`).
- The spec makes the profile public by default and asks for these traits "as specifically as possible" (`openspec/specs/accounts-and-profiles/spec.md:27-43`). It does not say which profile fields are public; the code publishes all of them.
- Current exposure: no API lets a user fill in date of birth, sex, ethnicity or height (the only writers are tests and the admin), so for a real account these four fields are empty today. What is public today is the username, the `display_name` and any forum handle with its URL (F3).

**Why it matters**
- Ethnicity is special-category data in its own right (racial or ethnic origin, GDPR Art. 9), and the profile exists to be read next to health data. A full date of birth plus sex, height, ethnicity and a forum handle is enough to single out a person.
- GDPR Art. 25(2) asks that, by default, personal data are not made accessible to an indefinite number of people *without the individual's intervention*. A flag that is public before the person has done anything is the opposite. "Public by default" can still be the product posture, but the publication has to follow from an act of the user (the onboarding consent the s01 change already specifies).
- The person has no way to undo it, which also breaks the "revocable" half of the project's own rule (`docs/hackingbiology-project-spec.md:264`).

**Suggested fix**
1. Serve the public profile only after the onboarding consent of F2 is recorded; until then answer 404. Keep the product default "public" as the pre-selected answer of that step if wanted.
2. Give the owner an endpoint and a settings control for profile visibility and for each field.
3. Publish an age band or the year of birth instead of the full date. Never publish ethnicity without its own explicit opt-in.
4. Update `openspec/contracts/m00/api.json`, `docs/api-accounts.md` and the two tests in the same change.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
