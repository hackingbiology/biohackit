# [review] Special-category data have no dedicated controls and, today, no working purpose

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- Ethnicity is a free-text field of up to 100 characters, on the public serializer (`backend/accounts/models.py:71`; `backend/accounts/serializers.py:26`). Sex includes values that can themselves be sensitive (`backend/accounts/models.py:56-61`).
- The stated purpose is "sex/age normalization and stratification" (`openspec/specs/accounts-and-profiles/spec.md:37-43`). No code uses the profile for it: the range lookup runs with an empty subject, "The subject is unknown (no profile data stored)" (`backend/core/views.py:560-563`, `:578`), and PhenoAge takes the age as a request parameter (`backend/core/views.py:441-461`).
- The only readers of the four biological fields are the public profile endpoint (F1) and a list of "missing" inputs for an energy-expenditure figure that the code does not compute because no formula with a cited source is stored (`backend/protocols/nutrition.py:48-49`, `:221-227`, `:238-272`). The user is told their ethnicity is "empty" for a computation that does not exist.
- No field-level protection: the database is a plain SQLite file; the protection is the owner-only directory (`backend/biohackit/dboptions.py:35-39`). No requirement mentions encryption at rest or of backups (a search of `openspec/` for "encrypt" finds only the agent-access title and the get-based passphrase case).
- Staff can open profiles in the admin (`backend/accounts/admin.py:22-23`); reads are not logged.
- No rule about minors: no minimum age, no check, although a date of birth is planned and health data would be public.
- Good: genomic items fail closed (`backend/protocols/publication.py:174`); the research-level acknowledgment is logged (`backend/protocols/services.py:273-284`).

**Why it matters**
Purpose limitation and minimisation (GDPR Art. 5(1)(b) and (c)) ask that a datum is collected for a stated purpose that actually exists. Collecting ethnicity "as specifically as possible" for a stratification that is not built, and publishing it meanwhile, has the cost without the benefit.

**Suggested fix**
1. Write the purpose of each profile field in the spec, and collect a field only when a stored, cited computation uses it. Remove `ethnicity` from the "missing" list until a cited formula needs it.
2. Make the sensitive profile fields private unless separately opted in (see F1).
3. State a minimum age and enforce it at onboarding.
4. For hosted instances, require encrypted volumes and encrypted backups, and log staff reads of personal records.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
