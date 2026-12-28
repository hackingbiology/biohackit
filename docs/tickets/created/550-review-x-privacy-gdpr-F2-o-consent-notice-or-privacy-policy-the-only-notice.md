# [review] No consent, notice or privacy policy; the only notice is skipped by the only sign-up path and promises controls that do not exist

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High.

**Evidence**
- No consent is stored anywhere. There is no consent model in `backend/accounts/models.py`; a search of backend code for "consent" finds only a label string (`backend/accounts/views.py:159`) and two comments about genomics (`backend/protocols/facets.py:155`, `backend/protocols/publication.py:5`).
- The onboarding page is static text with a "Continue" link; it calls no API and stores nothing: `frontend/src/app/onboarding/page.tsx:8-37`.
- It tells the user "You can make any individual measurement or the whole profile private at any time" (`frontend/src/app/onboarding/page.tsx:24-25`). No such control exists (F1), and the project's own user guide lists "Privacy controls to keep a single item private" under "Coming later" (`docs/user-guide.md:35`).
- The page is reached only after an e-mail-code or passkey sign-in started from "Get started" (`frontend/src/app/(auth)/sign-up/page.tsx:14-15`, `:29`). A provider sign-in always returns to `/today` (`frontend/src/components/SignInForm.tsx:105-109`).
- The user guide confirms both facts: "A new account is created today only when you continue with the forum button" and "If you sign in with a provider button, you go to the dashboard address instead" (`docs/user-guide.md:10`, `:12`). So every account created through the interface today skips the notice.
- There is no privacy notice, terms page or controller contact anywhere in `frontend/src/app` (the only "privacy" strings are in generated documentation content).
- The requirement exists and is open: `openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42`, `openspec/changes/s01-spec-discovery/tasks.md:18`.
- The erase screen points to a "consent model in analytics-and-open-data" (`backend/accounts/views.py:159`), but `openspec/specs/analytics-and-open-data/spec.md` contains no consent requirement.
- The only gate that exists today for "aggregations and public statistics" is a data-quality flag: a result counts when it has laboratory, method and a confirmed state (`backend/core/models.py:210-213`, `:347-352`), and a CSV import sets the confirmed state by itself (`backend/core/lab_import.py:275-278`). No statistics are built yet; when they are, this flag must not be read as the person's agreement.

**Why it matters**
- Health data may be processed, and certainly published, only on a basis the controller can show. For publication the project chose explicit consent (`docs/hackingbiology-project-spec.md:264`); GDPR Art. 7(1) asks the controller to be able to demonstrate it, and Art. 13 asks that the person is told who processes what, why, for how long and with whom, at the time of collection.
- A notice that promises controls that are not there is worse than no notice: consent given on a wrong description is not informed.

**Suggested fix**
1. Add an append-only consent record (user, scope, version or hash of the text shown, time, withdrawal time). The pattern is already in the code: `ActivationAcknowledgment` (`backend/protocols/models.py:170-192`).
2. Make the onboarding step a gate, the same way the username step is a gate (`frontend/src/components/RequireSignIn.tsx:45-51`), so every sign-in method passes through it once.
3. Remove the sentence about privacy controls until F1 fix 2 exists.
4. Add a privacy notice page (controller and contact, purposes, legal basis per purpose, recipients such as the sign-in providers, retention, rights and how to use them) and link it from the sign-in form.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
