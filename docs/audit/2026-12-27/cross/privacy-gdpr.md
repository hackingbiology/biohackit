# Cross-cutting review — Privacy and GDPR for health data

- Date: 2026-12-27
- Scope: consent, purpose, data minimisation, erasure and export completeness, logs, public profiles and publication of protocols, demo data taken from public forum posts (attribution, takedown list `backend/demo/removals.txt`), special-category data handling; gaps between what the specs promise and what the code does.
- Method: read-only inspection of the working tree (specs, backend, frontend, tools, docs). No tests, builds, servers, network calls or git commands were run, so every statement about behaviour comes from reading the code, not from running it. Line numbers are those of the working tree on 2026-12-27.
- This is an engineering review, not legal advice. GDPR articles are named to show which duty a gap touches; a lawyer should confirm the reading before launch.
- Security note: seven findings with a plausible exploit path (x-privacy-gdpr-F17 to F23) are **not** described in this file. They are in the private audit file `x-privacy-gdpr.security.md`, outside the repository.

## Summary

The code that exists is careful in many places (see "Controls already in place"). The gaps are mostly promises that are specified but not built, and a few places where the default exposes more than the person was asked about.

The three points that matter most before any real user signs up:

1. **Nothing records consent and nothing explains the processing.** The profile is public from the first second, the only notice page is skipped by the only sign-up path that creates accounts, and it promises privacy controls that do not exist (F1, F2).
2. **The two rights the project itself calls non-negotiable are half built.** Export ("full export always") does not exist beyond single lab reports; erasure works at account level through the API only, has no page, and leaves copies outside the database (F4, F5, F6).
3. **The demo dataset design re-publishes health values of identifiable forum members with their pseudonym and post link.** No dataset is committed yet, so this can still be changed at no cost (F9, F10).

| Id | Title | Severity |
|---|---|---|
| x-privacy-gdpr-F1 | Public profile is on by default and serves date of birth, sex, ethnicity, height and social handles to anonymous callers | High |
| x-privacy-gdpr-F2 | No consent, notice or privacy policy; the only notice is skipped by the only sign-up path and promises controls that do not exist | High |
| x-privacy-gdpr-F3 | Forum sign-in publishes the link between the profile and the forum identity at once, with no way to remove it | Medium |
| x-privacy-gdpr-F4 | "Full personal data export" is not implemented; existing exports cover single lab reports only | High |
| x-privacy-gdpr-F5 | Account erasure leaves personal data outside the database cascade, has no page, and its notice is incomplete | Medium |
| x-privacy-gdpr-F6 | No item-level erasure or rectification for most record types | Medium |
| x-privacy-gdpr-F7 | Erasure tests cover the lab tree only; latent cascade side effects on other users | Low |
| x-privacy-gdpr-F8 | Published protocols always expose title, goals, cycles and live state; the publish form does not say so and can make earlier withheld items public | Medium |
| x-privacy-gdpr-F9 | Demo data: health values of identifiable forum posters re-published with pseudonym and post URL; no lawful-basis record; attribution not shown; banner says "not real measurements" | High (latent: no dataset committed yet) |
| x-privacy-gdpr-F10 | Takedown list: a public list of objectors, effective only on the next build, keyed by pseudonym only | Medium |
| x-privacy-gdpr-F11 | Lab import: raw original kept by default with no expiry and no choice in the UI; file names stored; redaction not offered in the UI | Medium |
| x-privacy-gdpr-F12 | Special-category data have no dedicated controls and, today, no working purpose | Medium |
| x-privacy-gdpr-F13 | Logs and operational copies hold e-mail addresses, sign-in codes and an age, with no retention rule | Low |
| x-privacy-gdpr-F14 | Controller-level GDPR duties are not specified; data protection is treated as a hosting-layer matter | Medium (High before real users) |
| x-privacy-gdpr-F15 | Spec-level conflict: raw-by-default publication of lab originals and gVCF versus the project spec's GDPR section and the whitepaper | High (design, not built) |
| x-privacy-gdpr-F16 | Public staging and demo: "demo data only" is a sentence in the docs, not a configuration | Medium |
| x-privacy-gdpr-F17 … F23 | Recorded only in the private security file | 1 High, 4 Medium, 2 Low |
| x-privacy-gdpr-F24 | The interface has no sign-out control, so the "shared phone" protection never runs | Medium |

## Spec promise versus code

| Promise (source) | State of the code |
|---|---|
| "record one explicit consent to the public-by-default posture at onboarding" — `openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-37` | Not built (`openspec/changes/s01-spec-discovery/tasks.md:18` unchecked). No consent model exists; the only match for "consent" in backend code is a label in `backend/accounts/views.py:159`. |
| "let the user revoke that consent or withhold or unpublish any item at any time" — same file `:32`, `:39-42` | Protocols: unpublish works. Profile: no control at all. Labs: nothing is public yet. |
| "Full personal data export" — same file `:3-13`; `docs/foundation.md:26`; `docs/hackingbiology-project-spec.md:119` | Not built (`tasks.md:15` unchecked). See F4. |
| "Personal data erasure" — same file `:15-29` | "Delete everything" works through the API only; no page; research-retention choice refused with 409 (`backend/accounts/views.py:197-201`). See F5. |
| "Analytics pipeline works on pseudonymised data" — `openspec/changes/s01-spec-discovery/specs/analytics-and-open-data/spec.md:27-32` | Not built (`tasks.md:33`); no analytics exist yet. |
| "Public-by-default reasoning and opt-out are stated publicly" — same file `:46-57` | Not built (`tasks.md:35`). The onboarding page gives three bullet points, one of them inaccurate (F2). |
| "offer PII obfuscation of imported documents as an option with a reviewable diff" — `openspec/specs/biomarkers-and-labs/spec.md:110-116` | API only, exact user-typed terms only (`backend/core/redaction.py:1-5`). The import page never sends terms (`frontend/src/app/labs/import/page.tsx:64`, `:84`). |
| "retain the original lab report file and make it public by default in its raw original format" — `openspec/specs/biomarkers-and-labs/spec.md:118-124` | Kept privately, never served (`backend/core/models.py:216-218`). The code is safer than the spec; the spec was not changed (Q62, `docs/QUESTIONS.md:191`). See F15. |
| Genomics "public by default ... gated by an explicit heightened-consent step" — `openspec/specs/genomics/spec.md:25-31` | Not built. Items flagged genomic are never published (`backend/protocols/publication.py:174`), which fails closed. |
| Demo: pseudonym and post URL "SHALL show ... as attribution wherever the record is displayed" — `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:22` | Provenance rows are stored (`backend/demo/load.py:215-228`) but no API returns them and no page shows them. See F9. |
| Demo takedown: "dropped on the next build" — same file `:22`, `:28-30` | Built for the build pipeline only (F10). |
| A username "SHALL be how the user is shown publicly" — `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4` | The public profile is addressed by `display_name`, a second identifier that never follows the username (F3). |
| "Moderation policy for community-contributed protocols" — `openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:62-71` | Not built (`tasks.md:27`). Protocols can already be published. |
| "Hosting UE" — `docs/hackingbiology-project-spec.md:264` | No requirement; left open (Q39, `docs/QUESTIONS.md:115`). See F14. |

## Findings

### x-privacy-gdpr-F1 — Public profile is on by default and serves date of birth, sex, ethnicity, height and social handles to anonymous callers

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

### x-privacy-gdpr-F2 — No consent, notice or privacy policy; the only notice is skipped by the only sign-up path and promises controls that do not exist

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

### x-privacy-gdpr-F3 — Forum sign-in publishes the link between the profile and the forum identity at once, with no way to remove it

**Severity:** Medium.

**Evidence**
- On a forum sign-up or sign-in the code creates a public `SocialHandle` with the forum username and profile URL without asking: `backend/accounts/social.py:23-36`, wired to three signals at `:39-53`.
- The profile's public slug is derived from the forum handle: `backend/accounts/social.py:11-20` (called with the handle at `:24`).
- The adapter's own comment says the username is left unset "so they keep or change it before it becomes public" (`backend/accounts/adapters.py:15-17`). The slug and the handle are already public at that point (F1), so the choice comes too late.
- Changing the username later updates only `User.username` (`backend/accounts/views.py:112-128`); `Profile.display_name` and the `SocialHandle` stay. The spec says the username "SHALL be how the user is shown publicly" (`openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4`).
- No API or page lets the owner delete or hide a social handle (`backend/accounts/urls.py:7-17`).
- The main spec asks to "strongly invite" the user to link identities (`openspec/specs/accounts-and-profiles/spec.md:45-51`), and one scenario says the profile "gets" the handle on forum sign-up (`:81-85`). An invitation and an automatic link are different things.
- The forum payload is kept with the real name and e-mail next to the handle: `backend/accounts/providers/discourse_connect/provider.py:64-71`. The e-mail is already stored on the user, and the name has no use in the code. For the other providers the stored payload is whatever the sign-in library keeps by default (not checked per provider).
- The provider's name is also passed on as a common field (`backend/accounts/providers/discourse_connect/provider.py:73-79`), and the sign-in library copies it into the account's first-name and last-name columns (library behaviour, read in the installed package, not run). No code under `backend/` reads those columns and they are not in the account's own view (`backend/accounts/serializers.py:60-65`), so a real name can be stored that the person can neither see nor remove.

**Why it matters**
A forum account carries years of posts. Linking it publicly to a health profile is the user's decision to make, and one they must be able to reverse. Keeping two public identifiers that drift apart also makes it hard for the person to know under which name they are visible.

**Suggested fix**
1. Do not create the handle or derive the slug automatically. Pre-fill and ask, as the username step already does.
2. Let the owner remove a handle. Remove it when the sign-in link is disconnected.
3. Use one public identifier: make the profile address follow the chosen username, or drop `display_name`.
4. Store only what is used from a provider payload (the provider's user id, and the handle for the suggestion).

---

### x-privacy-gdpr-F4 — "Full personal data export" is not implemented; existing exports cover single lab reports only

**Severity:** High (a founding promise and a legal right, GDPR Art. 15 and Art. 20).

**Evidence**
- The promise: "Il biohacker è il proprietario del dato. Export completo sempre, senza attriti." (the biohacker owns the data; full export always, without friction; `docs/hackingbiology-project-spec.md:119`); "Data belongs to the person. Full export always" (`docs/foundation.md:26`); requirement `openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:3-13`; task open at `openspec/changes/s01-spec-discovery/tasks.md:15`.
- The only export routes are per lab report: FHIR and OMOP (`backend/core/urls.py:10-11`).
- The intake export says of itself "no HTTP route" (`backend/protocols/intake_export.py:4`). The protocol OMOP mapping is a pure function with no route (`backend/protocols/omop.py:1-7`; routes in `backend/protocols/urls.py:6-37`).
- Nothing exports the profile, protocols with their versions and change events, publications, intake events, therapies and sessions, the nutrition plan and log, the exercise profile and sessions, products, or staged extractions.
- The retained original file cannot be downloaded by its owner: "no route serves it" (`backend/biohackit/settings.py:290-291`; `backend/core/models.py:216-218`).
- The per-report FHIR export is not a full copy of the stored record: "The stored `device`, normalised value and validation state have no mapping yet" (`docs/fhir/lab-report-mapping.md:51-53`). A withdrawn result is written like any other (`backend/core/fhir.py:45-64`, `:70-74`), while the OMOP export leaves it out (`backend/core/views.py:390-395`). The get-based provenance and the import metadata are in neither.
- No page offers an export (`frontend/src/app/settings/page.tsx:14-90`).

**Why it matters**
Export is the right that makes the others credible: a person who cannot take the data out cannot leave, and cannot check what is held. The project uses it as a selling point against "walled gardens" (`docs/hackingbiology-project-spec.md:41`).

**Suggested fix**
1. One owner-only endpoint that returns an archive: a JSON document per record type plus the retained originals. Offer it in settings whenever the user has data (scenario "Export is always available").
2. Build it from a registry of "models that belong to a user", and add a test that walks every model with a foreign key to the user model and fails when one is missing from the registry. The same registry can drive the erasure test of F7.
3. State the validation state in every export so a withdrawn value is never read as a valid one.

---

### x-privacy-gdpr-F5 — Account erasure leaves personal data outside the database cascade, has no page, and its notice is incomplete

**Severity:** Medium.

**Evidence**
- Erasure is one call, `request.user.delete()`, inside a transaction: `backend/accounts/views.py:202-203`. By reading the models, every table with a foreign key to the user is removed by cascade, and retained lab files are deleted after commit (`backend/core/models.py:277-285`). That part is sound.
- What the cascade does not reach:
  - **Mail files.** By default every sign-in code and confirmation is written as a file under `<data dir>/mail` (`backend/biohackit/settings.py:28`, `:40-46`; `backend/biohackit/dboptions.py:42-47`; `docs/services.md:5-7`). Each file holds the recipient address. Nothing deletes them, on erasure or ever.
  - **Console mail on staging.** The same messages go to the container log (`docker-compose.staging.yml:23`; `docs/STAGING.md:28-34`).
  - **Admin log.** When staff change a user or profile in the admin, Django's admin log keeps the object's text form. For a user that is the e-mail address (`backend/accounts/models.py:52-53`; `backend/accounts/admin.py:8-23`). The log row belongs to the staff member, so it survives the erased person.
  - **Sessions and tokens.** The view does not sign the session out (`backend/accounts/views.py:185-204`); refresh tokens are not revoked (known as Q1603, `docs/QUESTIONS.md:730`).
  - **Review queue.** A substance name the user typed that did not resolve is kept in a staff queue with no link to the user and is "never dropped" (`backend/substances/models.py:132-144`; `backend/substances/synonyms.py:120-133`).
  - **Backups.** "Backup is a copy of the directory" (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:59-61`). No rule says how long a backup lives or how an erased person leaves it.
  - **Files, if a deletion fails.** Each retained file is deleted by its own after-commit callback with no error handling (`backend/core/models.py:277-285`). In Django, when one after-commit callback raises, the later ones of the same transaction do not run. The rows are already gone at that point, so the remaining files stay on disk with nothing pointing to them, and no command sweeps orphaned files.
- The notice shown before erasure lists four things: "account and profile", "lab reports and results", "measurements", "retained original lab files" (`backend/accounts/views.py:171-183`). It does not mention protocols and their published view, intake, therapy, nutrition and exercise logs, products or sign-in links (all deleted), nor copies other users made by forking a published protocol (kept, lineage link removed: `backend/protocols/models.py:97-110`; Q136, `docs/QUESTIONS.md:362`), nor backups and mail files.
- There is no erasure page; the task says "the UI remain[s]" (`openspec/changes/s01-spec-discovery/tasks.md:16-17`). Erasing is possible only for someone who can call the API by hand.
- The research-retention choice is offered and refused (`backend/accounts/views.py:151-160`, `:197-201`). When it is built it needs an answer to a question the spec does not ask: after the account is gone, how does the person withdraw that consent?

**Why it matters**
"Diritto all'export e alla cancellazione implementati davvero" (the right to export and to erasure, really implemented) is the project's own bar (`docs/hackingbiology-project-spec.md:264`). An e-mail address that stays in mail files, logs and an admin log is still personal data of someone who asked to be forgotten, and a notice that is silent about it is not accurate.

**Suggested fix**
1. In the erase transaction: sign out and delete the user's sessions; revoke tokens; delete mail files addressed to the user; blank the admin-log text for the erased objects. Delete files in one callback that catches and records each failure, and add a command that lists files with no row.
2. Give mail files a short life in any case (delete after the code is used or after a fixed number of days).
3. Complete the `deletes` list, and add a `kept` list: forks by others, backups until they rotate (state the period), anything detached such as review-queue text.
4. Build the erasure page in settings.
5. Before building "keep for research", specify how consent is withdrawn after the account is gone (for example a one-time code given at erasure).

---

### x-privacy-gdpr-F6 — No item-level erasure or rectification for most record types

**Severity:** Medium.

**Evidence**
- A lab report typed by hand cannot be deleted: only an import can be rolled back, anything else is a 409 (`backend/core/views.py:351-362`).
- A single result cannot be deleted or corrected. It can be marked `retracted`, which is "kept for audit" and "cannot be restored" (`backend/core/views.py:583-620`; `docs/QUESTIONS.md:233`; `frontend/src/lib/i18n.ts:968`).
- A protocol has no delete route in any state, draft included (`backend/protocols/views.py:140-156`; `backend/protocols/urls.py:28-36`). Versions and change events, with their free-text reasons, are immutable (`backend/protocols/models.py:15-47`).
- No delete route for a therapy, a therapy type, a product (only its ingredients), the nutrition plan, the exercise profile or a staged extraction (`backend/protocols/therapy_views.py:87-176`; `backend/substances/product_views.py:62-104`; `backend/protocols/nutrition_views.py:64-75`; `backend/protocols/exercise_views.py:37-48`; Q124, `docs/QUESTIONS.md:338`).
- Deletion does exist for a nutrition day and an exercise session mark (`backend/protocols/nutrition_views.py:104-107`; `backend/protocols/exercise_views.py:82`).
- So the only way to remove one mistyped manual lab report, or a draft protocol created by mistake, is to erase the whole account.

**Why it matters**
GDPR Art. 16 and Art. 17 apply to single records as well as to accounts. Immutable history is a good scientific rule for *published* or *aggregated* data; for a private record that the owner says is wrong, "kept for audit" needs a stated purpose and a stated period, or it is just retention.

**Suggested fix**
1. Allow the owner to delete their own manual report, a single result, a draft protocol, a never-published protocol, a therapy and a product.
2. For published protocols: unpublish, then delete; forks keep their copy, as the unpublish text already says (`frontend/src/lib/i18n.ts:1797`).
3. Where history must stay for the integrity of statistics, keep a tombstone without the value, and say so in the interface with the period.

---

### x-privacy-gdpr-F7 — Erasure tests cover the lab tree only; latent cascade side effects on other users

**Severity:** Low.

**Evidence**
- The erasure test creates a profile, lab reports, results, measurements and one retained file, and checks those (`backend/tests/test_account_erasure.py:113-146`). It creates no protocol, version, publication, intake event, therapy, nutrition or exercise row, product, extraction or sign-in link.
- The untested part is where the delicate rules are: models whose `delete()` raises on purpose (`backend/protocols/models.py:15-47`) and `RESTRICT` relations (`backend/protocols/models.py:162-164`, `:381-383`, `:398-400`). By reading, the cascade passes; nothing proves it, and a later `PROTECT` or `RESTRICT` would turn erasure into a server error without a failing test.
- Some relations delete *another person's* rows when an actor is erased: `IntakeEvent.state_set_by` (`backend/protocols/models.py:223-229`), `TherapySessionEvent.state_set_by` (`:431-437`), `ProtocolVersion.actor` (`:123-125`), `ChangeEvent.actor` (`:145-147`), `IntakeConstraint.created_by` (`:293-295`). Today the actor is always the owner. With managers acting for users (`openspec/specs/management-and-delegation/spec.md:25-39`), erasing a manager would delete the managed user's history.

**Why it matters**
Erasure is the one operation that must never half-work. It is also the one most likely to break quietly as modules are added.

**Suggested fix**
1. A test that builds one row of every model reachable from a user, erases, and asserts that nothing of that user is left and nothing of a second user is touched.
2. Before delegation is built, change the actor relations to `SET_NULL` with a kept label, as was done for reviewers (Q119, `docs/QUESTIONS.md:328`).

---

### x-privacy-gdpr-F8 — Published protocols always expose title, goals, cycles and live state; the publish form does not say so and can make earlier withheld items public

**Severity:** Medium.

**Evidence**
- Only interventions and measures can be withheld: `backend/protocols/publication.py:17`, `:47-56`.
- The public view always includes `title`, `cycles`, `goals`, `level` and the *live* `state`: `backend/protocols/publication.py:156-176`. This is a recorded default, not a decision (Q135, `docs/QUESTIONS.md:360`), and it is documented (`docs/api-protocols.md:54`).
- Goals and cycle labels are free text (`backend/protocols/facets.py:204-211`, `:231-232`). A goal can name a condition. A cycle has no link to an intervention, so its label is the only place to say which substance it is for; withholding an intervention does not withhold a cycle whose label names it.
- The live state means that a pause or a completion after publication is visible at once, although the content of later versions stays private until the owner publishes again (`backend/protocols/publication.py:1-5`, `:164`).
- The publish form explains withholding of items only: `frontend/src/lib/i18n.ts:1786-1791`. It does not say that title, goals, cycles and state are public, and it shows no preview of the public view.
- The owner cannot see which items are withheld now. The owner's protocol answer carries only `published: true/false` (`backend/protocols/views.py:57-84`), and the page reads nothing else (`frontend/src/lib/protocols.ts:59-60`). When the owner ticks "change which items are kept private", the list starts with every box empty (`frontend/src/components/ProtocolActions.tsx:113`), and what is sent replaces the earlier choice (`frontend/src/components/ProtocolActions.tsx:146`; `frontend/src/lib/i18n.ts:1789-1790`). An owner who only wants to hide one more item, and does not tick the earlier ones again, publishes them. The server-side carry-over is careful (`backend/protocols/publication.py:28-44`); the form undoes that care.
- The genomic rule depends on a flag the owner sets by hand (`backend/protocols/facets.py:153-161`); an unflagged genomic item is published like any other (Q134, `docs/QUESTIONS.md:358`).
- There is no way to report a published protocol, and no moderation policy, although the requirement exists (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:62-71`; `openspec/changes/s01-spec-discovery/tasks.md:27`). Free text can name third parties (a clinician, a clinic).
- In favour of the design: publishing is an explicit act with a mandatory reason (`backend/protocols/publication.py:92-116`), the public view carries no owner identifier, and product details are removed (`backend/protocols/publication.py:18`, `:136-139`).

**Why it matters**
"Withhold" only protects the person if it covers what they think it covers. Someone who ticks an intervention as private and sees it gone from the list will not expect its name to remain in a cycle label.

**Suggested fix**
1. Show the exact public view before the publish button, and name the fields that are always public. Return the current withheld items to the owner, tick them in the form, and list "these items will become public" when a box is cleared.
2. Let goals and cycles be withheld, or attach each cycle to an intervention so it follows that intervention's choice.
3. Decide whether the public state should be the pinned version's state; if it stays live, say so in the form.
4. Add a report link and the policy page before public protocols are indexed.

---

### x-privacy-gdpr-F9 — Demo data: health values of identifiable forum posters re-published with pseudonym and post URL; no lawful-basis record; attribution not shown; banner says "not real measurements"

**Severity:** High by design; latent today because no dataset is committed (`docs/DEMO-DATA.md:8-13`).

**Evidence**
- The first default recognised the problem: "Lab values and therapies posted publicly are health data of identifiable people (GDPR art. 9; public does not mean free to re-publish)" and kept identities out of the dataset (Q843, `docs/QUESTIONS.md:631`, confirmed at `:634`).
- It was reversed three days later: "Demo records keep the forum pseudonym and post URL as attribution ... a takedown list removes a pseudonym on request" (`docs/QUESTIONS.md:641`), now a requirement (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:21-30`, `:40-49`).
- The pipeline implements it: each record carries pseudonym, site, post URL and post date (`backend/demo/extract.py:356-376`, `:379-406`); a persona prefers the real series of one poster (`backend/demo/personas.py:92-102`, `:117-122`); the loader stores the pseudonym and URL per value (`backend/demo/load.py:215-228`; `backend/demo/models.py:25-57`).
- The dataset is meant to be committed to the repository (`docs/DEMO-DATA.md:135-137`; task b3a2, `openspec/changes/x05-product-walkthrough/tasks.md:26`). The repository is public by design ("ADRs and specs are public from day one (this repository)", `docs/foundation.md:32`) and its licence allows redistribution, so a committed file cannot be recalled.
- The terms-of-use analysis is not done: task a1 is unchecked (`openspec/changes/x05-product-walkthrough/tasks.md:6`) and the file it should produce, `docs/analysis/crawl-sources.md`, does not exist. The instruction was to "proceed ... regardless of what their terms say" (`docs/QUESTIONS.md:639`). The real crawl has already run: 117 snapshots, 1121 posts (`docs/DEMO-DATA.md:24-27`; `docs/QUESTIONS.md:667`).
- The site owners' agreement is cited (`docs/QUESTIONS.md:639`); the posters themselves are not asked or told. No balancing test, no record of why the special-category rule allows it, no notice to the posters is in the repository.
- Raw snapshots are kept with no end date and no access rule (`docs/QUESTIONS.md:634`, `:641`; `docs/DEMO-DATA.md:155`).
- The crawler names no operator and no contact in its user agent (`tools/crawl/crawl.py:26`), so neither the site staff nor a poster can find out who collected the posts.
- The spec's own condition for keeping the pseudonym is not met in code: it "SHALL show them as attribution wherever the record is displayed" (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:22`). No view reads `DemoProvenance` (it appears only in `backend/demo/models.py`, `backend/demo/load.py` and migrations) and no frontend file mentions it. A real poster's series would be shown as the persona's own typed report (`backend/demo/load.py:265-283`).
- The banner on every demo page says the data "are examples, not real measurements" (`frontend/src/lib/i18n.ts:90-91`). With attributed series loaded that sentence is false.
- Attribution at corpus level is also not yet right: the dataset would credit a source that gave no value. The repository already says this must be fixed before a dataset is committed (`docs/DEMO-DATA.md:45-52`).
- The recogniser is context-free: any whole line of the form analyte, number, unit in a post is taken as the poster's own value (`backend/demo/extract.py:431-450`). Quoted text is skipped (`backend/demo/extract.py:72-73`), but a value the poster reports for a relative, or copies from a paper, would be attributed to the poster. The post date is stored as the collection time (`backend/demo/load.py:267-275`).
- "Sampled" values are not always synthetic. A distribution needs one value only (`backend/demo/distributions.py:36-45`; `tools/demo/check_dataset.py:41-42`; `backend/demo/personas.py:40-53`). With one contributor the sampled value *is* that person's value (`backend/demo/personas.py:56-61`, `:123-131`), shown without attribution; the minimum and maximum are always real values. The distributions file also lists the contributing post URLs (`backend/demo/distributions.py:44`).

**Why it matters**
- A forum pseudonym with a link to the post is an identifier. Lab values and drug doses tied to it are health data. That the posts are public may lift the Art. 9 prohibition ("manifestly made public by the data subject"), but a legal basis under Art. 6, a notice to the people concerned (Art. 14) and a working right to object (Art. 21) are still needed, and the purpose here (making a product demo look real) is far from the purpose of the post.
- A demo does not need real identities. The first default delivered the same screens with none of this risk.
- Attaching a wrong value to a named person, in a public repository, is an accuracy problem that cannot be undone.

**Suggested fix** (in order of preference)
1. Return to the first Q843 default before any dataset is committed: no pseudonym and no post URL in `data/demo/`; provenance at corpus level only; all persona values sampled from distributions with a declared minimum number of distinct posters; drop `post_urls` from the distributions file.
2. If attribution is kept: write the balancing test and the Art. 9 reasoning down; finish task a1; get the forum operator's agreement in writing; announce it to the posters (a pinned forum thread) with an opt-out period before the first load; never commit the attributed file (load it from a private path); build the attribution display the spec requires; correct the banner; give raw snapshots a retention period and restricted access.
3. Wherever a single poster's values are used as such, require a check that the line is about the poster, and store the post date as "posted on", not as the sample time.

---

### x-privacy-gdpr-F10 — Takedown list: a public list of objectors, effective only on the next build, keyed by pseudonym only

**Severity:** Medium (the list is empty today: `backend/demo/removals.txt:1-4` holds only comments).

**Evidence**
- The list is a committed text file, "One forum pseudonym per line, exactly as published" (`backend/demo/removals.txt:1`), in a public repository. A person who objects is therefore named, permanently, in the file and its history, next to the earlier dataset versions that still hold their values.
- It acts at build time only: extraction skips the pseudonym (`backend/demo/extract.py:418-420`, `:440-442`), the persona builder filters again (`backend/demo/personas.py:35-37`, `:186-195`), the check fails if the name is still in `data/demo/` (`tools/demo/check_dataset.py:178-184`).
- The procedure stops at "Commit the rebuilt file together with `removals.txt`" and adds "The raw snapshots stay" (`docs/DEMO-DATA.md:144-155`). Nothing covers rows already loaded in a running demo database (`backend/demo/models.py:52-55`), earlier commits and clones of the dataset, or the raw snapshots, which still hold the full posts.
- Matching is on the exact pseudonym (`backend/demo/extract.py:100-105`). It does not cover a forum account that was renamed after the crawl, a request to remove one post, or the same person on a second site. The three places that compare names fold case differently (`backend/demo/extract.py:105` lower-case; `backend/demo/personas.py:36` casefold; `tools/demo/check_dataset.py:161-162` normalisation plus casefold); the final check is the strictest, so a mismatch fails the build rather than leaking, but the rule should be one function.
- No contact address, response time or private log of requests is defined anywhere in the repository.

**Why it matters**
An objection must take the data out of every place the controller holds it, and must not create a new public record about the person. A public "removals" file does the opposite of what the person asked.

**Suggested fix**
1. Keep the list outside the repository (operator configuration), or store keyed hashes of a stable identifier (the site plus the forum's own user id, if the snapshot carries one; the snapshots were not opened in this review).
2. Define the procedure end to end: rebuild, reload every demo instance, delete or redact the person's posts in the raw snapshots, and, if an attributed dataset was ever committed, state what happens to history and forks.
3. Publish how to ask (address, what is needed, response time) on the demo banner or page.
4. One shared matching function, with removal by post URL as well as by person.
5. F9 fix 1 removes most of the need for this list.

---

### x-privacy-gdpr-F11 — Lab import: raw original kept by default with no expiry and no choice in the UI; file names stored; redaction not offered in the UI

**Severity:** Medium.

**Evidence**
- Without redaction terms the uploaded CSV is stored byte for byte, with no expiry (`backend/core/lab_import.py:330-339`, `:377-379`; Q76, `docs/QUESTIONS.md:240`; Q57 answer, `:226`).
- The import page says "Nothing is stored until you save" (`frontend/src/lib/i18n.ts:530-531`) and tells the user only afterwards that "The original file was kept privately" (`frontend/src/lib/i18n.ts:564`; `frontend/src/app/labs/import/page.tsx:286`). There is no question before saving and no way to keep the results but drop the file: the only removal is rolling back the whole import (`backend/core/views.py:351-362`).
- The owner cannot download the retained file (F4).
- Redaction exists in the API but the page never sends terms: `previewCsv(file)` and `confirmCsv(file)` (`frontend/src/app/labs/import/page.tsx:64`, `:84`); `confirmCsv` has no parameter for them (`frontend/src/lib/labs.ts:115-121`). So the "optional PII obfuscation ... with a reviewable diff" of the spec (`openspec/specs/biomarkers-and-labs/spec.md:110-116`) is not reachable by a normal user. Redaction also removes only strings the user types exactly; there are no patterns (`backend/core/redaction.py:1-5`; Q72, `docs/QUESTIONS.md:213`).
- The file's name is stored as `import_name` (`backend/core/lab_import.py:73-77`, `:291-302`; `backend/core/models.py:231`), while the code states that "the user's file name can hold PII" and for that reason uses a generated name on disk (`backend/core/models.py:221-223`).
- The same inconsistency in the get-based import: the upload name is replaced by a fixed one "because it can carry the client's name" (`backend/core/getbased_import.py:479-480`; `docs/api-labs.md:291`), but the report file name recorded per marker inside the archive is stored verbatim, unbounded, and returned by the API (`backend/core/getbased_import.py:508`; `backend/core/models.py:469`; `backend/core/views.py:158-163`; field meaning at `docs/ecosystem/getbased-archive-format.md:82`).
- A get-based "all-clients bundle" holds several people's data; the user picks one profile and it is stored as their own (`backend/core/getbased_import.py:202-215`; `frontend/src/lib/i18n.ts:644`). Nothing asks whether the chosen profile is the account holder.
- Good: the get-based archive itself is never kept (`backend/core/getbased_views.py:27-29`), and its identity fields are never read (`backend/core/getbased_import.py:1-7`, `:162-199`).

**Why it matters**
A lab export often carries the name, date of birth and an identifier in its content or file name. Today these are private; the specs plan to make originals public (F15), a full export and a clonable snapshot. File names and raw files stored now are what those features will publish later.

**Suggested fix**
1. Ask on the save step whether to keep the original, and say for how long. Add "delete the original, keep the results".
2. Store a generated label instead of the uploaded file name, or run the redaction over it by default.
3. For get-based: store whether a value came from a file (yes or no), not the file name; or store a hash.
4. Put the redaction terms and the diff in the import page.
5. On choosing a profile from a bundle, ask the user to confirm it is their own data.

---

### x-privacy-gdpr-F12 — Special-category data have no dedicated controls and, today, no working purpose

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

### x-privacy-gdpr-F13 — Logs and operational copies hold e-mail addresses, sign-in codes and an age, with no retention rule

**Severity:** Low.

**Evidence**
- Default mail backend: one file per message, kept for ever, under `<data dir>/mail` (`backend/biohackit/settings.py:28`, `:40-46`; `backend/biohackit/dboptions.py:42-47`). Good: the folder is owner-only.
- Staging: the console backend writes address and code to the container log (`docker-compose.staging.yml:23`; `docs/STAGING.md:28-34`).
- The PhenoAge route says "nothing is stored" (`backend/core/views.py:453-455`) but takes the person's age in the query string (`backend/core/views.py:441-450`), so the age travels in the URL with the report id and is recorded by any server or proxy that logs request lines (which servers do so in a given deployment was not checked).
- There is no logging configuration and no retention statement (`backend/biohackit/settings.py` has no `LOGGING`).
- Finished jobs and their error text (up to 2000 characters of an exception message) are kept with no purge (`backend/jobs/models.py:28-39`; `backend/jobs/worker.py:26`, `:88-98`). The registry asks for small payloads, "identifiers, not the data itself" (`backend/jobs/registry.py:7-9`), which is the right rule; nothing enforces it.
- Good: the import code and the get-based reader log nothing (`backend/core/getbased_import.py:2-7`); the only `logger` calls in the backend are in the jobs worker; the frontend writes nothing to the console and keeps only an install-prompt flag in local storage (`frontend/src/components/InstallPrompt.tsx:20`, `:28`).

**Why it matters**
Logs are where personal data outlive the record they came from. They are also the copies that erasure (F5) does not reach.

**Suggested fix**
1. Delete a mail file once its code is used or after a fixed number of days. On a host that listens beyond the local machine, require a real mail service.
2. Send the age in a request body, or read it from the stored profile once that exists.
3. Add a logging configuration with a retention period and the rule "no health values and no e-mail addresses in logs".
4. Purge finished jobs after a fixed period.

---

### x-privacy-gdpr-F14 — Controller-level GDPR duties are not specified; data protection is treated as a hosting-layer matter

**Severity:** Medium now, High before the first real user.

**Evidence**
- The project spec names the duties: explicit, granular, revocable consent; "Hosting UE" (hosting in the EU); pseudonymisation in analytics; export and erasure "implementati davvero" (really implemented) (`docs/hackingbiology-project-spec.md:264`).
- The register that maps that section to requirements has rows for consent, pseudonymised analytics, export and erasure, and none for EU hosting; it notes "hosting jurisdiction is open" (`docs/spec-discovery/project-spec.md:110-112`).
- The foundation document says "data-protection duties are met at the hosting/technical layer, independently of the Próspera seat" (`docs/foundation.md:18`, repeated at `:56`), and lists the hosting jurisdiction as "still open" (`:64`). The default taken was "no requirement, no code change" (Q39, `docs/QUESTIONS.md:115`).
- Q21 asks whether erasure plus a clonable public snapshot is acceptable "under your reading of GDPR art. 9" (`docs/QUESTIONS.md:37`). No answer is recorded.
- Nothing in the repository names the controller, a contact for data-protection requests, a representative in the EU, a data-protection officer, an impact assessment, a record of processing, a breach procedure, a retention schedule (for example for accounts that were never verified or are no longer used) or a list of recipients. Recipients already exist in code: six sign-in providers (`backend/biohackit/settings.py:208-236`), and hosted AI is being evaluated (the proposal itself says it needs "explicit consent, ... de-identification, and ... a GDPR transfer assessment", `openspec/changes/ai02-lingsante-evaluation/proposal.md:32`).
- Self-hosting is a supported path (`openspec/specs/accounts-and-profiles/spec.md:19-25`); nothing tells the operator of an instance that they become the controller for its users.

**Why it matters**
Where the servers stand settles only the transfer question. Who decides the purposes, on what basis, who answers a request and who reports a breach are duties of the organisation, wherever it is incorporated. A platform that publishes health and, later, genomic data at scale, run by an entity outside the EU for EU users, will be expected to have an impact assessment (Art. 35) and an EU representative (Art. 27) before launch. The foundation document already plans a "legal review before public launch" for the medical-device question (`docs/foundation.md:55`); the same review should cover this.

**Suggested fix**
1. Add a short requirement set (a new capability or a section of `accounts-and-profiles`): controller identity and contact shown in the product; privacy notice; impact assessment done before public beta; hosting region as a deployment requirement; breach procedure; recipients list kept with the AI surfaces map.
2. Record answers to Q21, Q36 and Q39.
3. Add a page for self-hosters: "you are the controller of your instance".

---

### x-privacy-gdpr-F15 — Spec-level conflict: raw-by-default publication of lab originals and gVCF versus the project spec's GDPR section and the whitepaper

**Severity:** High as a design risk. Nothing of it is built, and the code written so far took the safer path.

**Evidence**
- `openspec/project.md:18-22`: everything public is OpenData, "public genomic data (including the gVCF) and original lab report files are included"; "Raw by default ... no forced obfuscation".
- `openspec/specs/biomarkers-and-labs/spec.md:118-124`: the original report is public by default "exactly as uploaded". `openspec/specs/accounts-and-profiles/spec.md:60` repeats it. `openspec/specs/analytics-and-open-data/spec.md:9-27`: originals and gVCF are in the clonable snapshot.
- The whitepaper puts both behind a gate: "behind a heightened and explicit consent gate, genomic data and original lab reports" (`whitepaper/whitepaper.src.html:316`). The register marks that sentence "covered" by the genomics requirement (`docs/spec-discovery/whitepaper.md:71`), which covers genomic data only (`openspec/specs/genomics/spec.md:25-31`). The mismatch was noticed for another document and left: "the existing spec stands" (Q36, `docs/QUESTIONS.md:105`).
- The code keeps originals private; the default recorded for it is "the original stays private until the user explicitly publishes it" with the question "Should the main spec be changed with a MODIFIED requirement?" (Q62, `docs/QUESTIONS.md:191`). No such requirement was written: the m02 change touches originals only for rollback (`openspec/changes/m02-blood-layer/specs/biomarkers-and-labs/spec.md:111-122`). The roadmap rule is "any deviation updates the spec in the same commit" (`docs/ROADMAP.md:7-9`).
- `openspec/project.md:13-22` lists what supersedes spec v0.3 (the local-first question, Principle 2, Principle 9). It does not mention the GDPR paragraph, which still says "con default privato" (with a private default; `docs/hackingbiology-project-spec.md:264`) and warns that "un protocollo molto peculiare identifica una persona" (a very unusual protocol identifies a person; `:270`).
- Third parties are not considered anywhere: a lab report names the laboratory staff or the requesting physician; a genome exposes relatives. The genomics spec flags the relatives and asks to "confirm it is sufficient" (`openspec/specs/genomics/spec.md:33`); no answer is recorded.
- Other designed surfaces with the same question and no built code: the doctor sheet "as a public link" (`openspec/specs/dashboards-and-doctor-view/spec.md:46-52`; a protected link is specified separately and open, `openspec/changes/s01-spec-discovery/tasks.md:76`); indexable public profile pages (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:51-60`); agent access with "no special genomics carve-out" (`openspec/specs/agent-access/spec.md:24-30`); manager access with permission scopes left open (`openspec/specs/management-and-delegation/spec.md:49`).

**Why it matters**
If the main specs are implemented as written, an original lab PDF with name, date of birth and identifiers becomes public and clonable by default, with redaction off by default. The person's consent cannot cover the third parties named in the file, and a clone cannot be recalled (Q21). The code and the whitepaper already disagree with that text; the text should be brought in line before M12 and the genomics module are built from it.

**Suggested fix**
1. Write the MODIFIED requirement Q62 asks for: originals are private until the owner publishes each one, behind the heightened consent the whitepaper promises, with redaction offered first.
2. Correct the register row `docs/spec-discovery/whitepaper.md:71`.
3. Add to `openspec/project.md` a line on what replaces the GDPR paragraph of spec v0.3, including the rule that publication always follows an act of the user (F1).
4. Add a third-party rule: names of clinicians and laboratories' staff are removed or the file stays private; genomic publication states the effect on relatives and is never the default of a bulk action.
5. Record the answers to Q21 and Q36.

---

### x-privacy-gdpr-F16 — Public staging and demo: "demo data only" is a sentence in the docs, not a configuration

**Severity:** Medium. Technical details are in the private file (x-privacy-gdpr-F21).

**Evidence**
- The policy: "demo data only ... Never put real health data here" (`docs/STAGING.md:5-6`).
- The switch that would enforce it exists (`backend/biohackit/settings.py:159-160`; `backend/accounts/demo.py:9-24`) but the staging compose file does not set it (`docker-compose.staging.yml:16-31`), and the task that turns it on is open (b3b, `openspec/changes/x05-product-walkthrough/tasks.md:27`).
- The demo banner, the only on-screen warning, is shown in demo mode only (`frontend/src/components/DemoBanner.tsx:12-19`).
- Demo accounts are shared and writable; the nightly reset is not built (a4c, `openspec/changes/x05-product-walkthrough/tasks.md:18`). What one visitor types into a demo account is shown to the next. A known ticket adds that a demo account can be erased by any visitor (`docs/tickets/created/271-1796785630--review-residual-medium-findings-on-x05-.md`).

**Why it matters**
A visitor who tries the product with a real lab report on staging has no on-screen sign that this instance is not meant for it.

**Suggested fix**
Finish b3b (demo mode on for the public instance) and a4c (nightly reset); add a visible "test instance, do not enter real data" line for any instance that is not production.

---

### x-privacy-gdpr-F17 to F23 — recorded only in the private security file

Seven findings (one High, four Medium, two Low) concern account lifecycle, sign-in, public endpoints, the staging deployment and transport or storage hardening. They have a plausible exploit path and are therefore not described here. File: `x-privacy-gdpr.security.md` in the private audit folder for 2026-12-27.

---

### x-privacy-gdpr-F24 — The interface has no sign-out control, so the "shared phone" protection never runs

**Severity:** Medium. (Numbered after the private range because it was found late; it has no exploit detail to hide: any user of the interface sees it.)

**Evidence**
- A sign-out function exists and does the right two things, ending the session and clearing the page caches: `frontend/src/lib/auth.ts:49-58`, `frontend/src/lib/sw-routing.ts:29-36`.
- No page or component calls it. It is imported only by a test (`frontend/src/__tests__/session.test.ts:3`). The navigation has four links and none is sign-out (`frontend/src/components/BottomNav.tsx:16-21`); the "More" page lists nine sections and none is sign-out (`frontend/src/lib/i18n.ts:2106-2121`); the settings page has the username form and the services list only (`frontend/src/app/settings/page.tsx:39-89`).
- No session lifetime is set in `backend/biohackit/settings.py`, so the framework default applies.
- The caching decision was justified by sign-out: "on a shared phone nothing of the user stays in the cache after sign-out" (Q503, `docs/QUESTIONS.md:533`).
- The gap is written down but has no task: "No page calls `logout()` yet (there is no sign-out control)" (`docs/pwa.md:9`).

**Why it matters**
The app is a mobile-first installable page for health data. Without a sign-out, whoever next picks up the phone or sits at the computer has the lab reports, protocols and daily log open, for as long as the session lasts.

**Suggested fix**
Add a sign-out entry to the "More" page and the settings page that calls the existing function; set a session lifetime on purpose (shorter on shared-device mode if one is offered); list the open sessions in settings once the erasure and export controls are built there.

## Controls already in place

These were checked and found sound; they should be kept as the modules grow.

- Every owner route filters by the signed-in user; another user's record is a 404 (for example `backend/core/views.py:352`, `:365`; `backend/protocols/views.py:116-117`; `backend/protocols/therapy_views.py:154`, `:171`; `backend/substances/product_views.py:55`). Nutrition and exercise routes take no id at all (`backend/protocols/nutrition_views.py:1-7`).
- Retained originals: generated file name, storage with no URL, no route, deleted after the row delete commits (`backend/core/models.py:216-223`, `:277-285`).
- get-based import: fields are copied from an allow-list; identity, chat, wallet and credentials are never read; the archive is never kept (`backend/core/getbased_import.py:1-7`, `:162-199`; `backend/core/getbased_views.py:27-29`).
- Redaction never returns the removed text (`backend/core/redaction.py:1-5`); a hit in a value column blocks the row instead of changing the value (`backend/core/lab_import.py:164-186`).
- Protocols are private until an explicit publish with a reason; the public view has no owner identifier and no product details; a fork copies only the public view; lineage to an unpublished source is hidden (`backend/protocols/publication.py:92-116`, `:136-176`; `backend/protocols/forking.py:18-59`).
- Genomic items fail closed (`backend/protocols/publication.py:174`; `backend/protocols/forking.py:22`).
- A private profile and an unknown name give the same answer (`backend/accounts/views.py:136-138`; `docs/api-accounts.md:54`).
- The service worker never caches `/api/` or `/_allauth/` responses, and the sign-out function clears the page caches (`frontend/public/sw-routing.js:8-9`, `:23`, `:31-46`; `frontend/src/lib/sw-routing.ts:29-36`); F24 notes that nothing calls that function yet. No tracker, analytics or third-party script is loaded by the frontend or by the public site pages.
- The data directory and the mail folder are created owner-only; `biohackit serve` puts uploads inside it (`backend/biohackit/dboptions.py:35-47`; `backend/biohackit/cli.py:94-95`).
- Demo: e-mail addresses use a reserved, non-routable domain (`backend/demo/load.py:41`); the loader refuses a database with a real user (`backend/demo/load.py:188-193`); the dataset check rejects e-mail addresses and avatar links (`tools/demo/check_dataset.py:26-28`, `:191-194`); raw snapshots are git-ignored (`.gitignore:38`); the gap report prints counts and shapes, never a pseudonym or value (`backend/demo/unit_gap.py:8`); crawl test fixtures are invented text (`backend/tests/fixtures/crawl/topic.json`).
- The erasure notice states plainly that cloned copies cannot be recalled (`backend/accounts/views.py:162-165`).
- Staging sends `X-Robots-Tag: noindex` (`backend/core/middleware.py:10-20`; `docker-compose.staging.yml:19`).

## Not checked

- **Runtime behaviour.** Nothing was executed. Cascade results on erasure, the sign-in flows and the public responses are read from code and tests, not observed.
- **Git history.** No git command was run. Whether an earlier commit ever held a dataset with pseudonyms, a secret or personal data is unknown. `docs/DEMO-DATA.md:13` states that `git ls-files data/demo` was empty on 2026-12-11.
- **Content of the raw crawl snapshots** under the git-ignored `data/vendor/crawl/`. Only the directory listing was read (file counts and dates); no snapshot was opened.
- **The sign-in library's internals per provider**: what each provider's payload contains and what is stored from it. Statements about the library rest on reading the installed package, not on running it, and are marked as such.
- **The deployed staging instance** and any production host: actual TLS, proxy, log retention, volume encryption, backups, who has shell access.
- **The frontend build output** and third-party packages: only source files were read; no dependency was audited for telemetry.
- **Draft specifications** under `docs/drafts/` (M05 to M10): they were being written during this review and are not part of the specs or the code.
- **Documents in binary form**: the whitepaper PDF, slide PDFs and brand assets. `docs/AUTODEV-LOG.md` and the daily digests were searched for e-mail addresses only (none outside example and organisation domains), not read in full.
- **Modules that are not built**: genomics, analytics and open data, dashboards and doctor view, agent access, management and delegation, community features, wearables, AI narration. They are covered at spec level only (F15).
- **Terms of use of the crawled sites and their robots rules**: not fetched (no network). The repository's own analysis task is open (F9).
- **Legal conclusions.** Whether a given basis or exemption holds is for counsel; this review only shows where the code and the specs leave the question open.
- **Security in general.** Authentication and authorisation were read only where they touch personal data; a full security review is a separate cross-cutting topic.
