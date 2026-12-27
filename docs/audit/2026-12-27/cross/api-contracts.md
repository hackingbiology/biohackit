# Cross-cutting review — API contracts (2026-12-27)

Scope: every endpoint registered under `backend/*/urls.py` (and the URL files they include)
compared with `openspec/contracts/*/api.json` and with the frontend callers in
`frontend/src/lib` (and the pages that use them). Looked for: endpoints without contract,
contract fields the code does not return, frontend calls to endpoints that do not exist,
inconsistent error shapes.

Method: static reading only. No test, build, linter, server, network call or git command was
run. Where a statement is about runtime behaviour it was derived from the code (and, for
library behaviour, from the packages installed in `backend/.venv`: Django 5.2.20, Django REST
framework 3.18.3, django-allauth 65.21.1, simplejwt 5.5.1) and is marked **by reading**: a test
should confirm it before a fix is planned.

Security-relevant observations made during this review are, by rule of the audit, not written
in this repository; they are in the private audit folder (`x-api-contracts.security.md`).

## What was compared

| Layer | Count | Source |
|---|---|---|
| App routes under `/api/` | 70 paths: accounts 9, terminology 2, labs 14, substances 18, protocols 9 + 12, daily log 4, public protocols 2 | `backend/accounts/urls.py:7-17`, `backend/terminology/urls.py:6-9`, `backend/core/urls.py:6-21`, `backend/substances/urls.py:6-35`, `backend/protocols/urls.py:6-37`, `backend/protocols/daily_log_urls.py:6-11`, `backend/protocols/public_urls.py:6-9` |
| Route mounted in the API root itself | 1 (`services/`) | `backend/biohackit/api_urls.py:16` |
| Routes outside `/api/` | allauth pages and headless API, the Discourse Connect provider (2), admin | `backend/biohackit/urls.py:12-22`, `backend/accounts/providers/discourse_connect/urls.py:6-13` |
| Contract operations | 91 on 70 paths: M00 11, M01 2, M02 16, M03 37, M04 25 | `openspec/contracts/m00..m04/api.json` |
| Operations a page really calls | 64 of the 91, plus `GET /api/services/` and 7 allauth headless calls | `frontend/src/lib/*.ts` |

What is in good order (no finding): every one of the 70 app routes has a contract path with the
same methods, and the tests compare both directions per URL file; the response schemas are strict
(an unlisted property is drift) and the tests call each listed status; no response property of a
contract was found that the code never returns (every optional property is produced on some
branch; what differs is wording and text form, F10 and F13); no frontend call targets an `/api/`
path or method that does not exist (the one wrong address is an allauth one, F3); the
hypermedia `mark_url` values of
`backend/protocols/today.py:37`, `:51`, `:65-68` match the routes and the methods
`frontend/src/lib/today.ts:72-76` uses.

Severity scale used below: **high** (wrong or misleading information reaches a user, or a
principle of `openspec/project.md` is broken), **medium** (a feature cannot work, or a guard has a
hole), **low** (drift, inconsistency, maintainability).

## Findings

By severity: high F1; medium F2, F3, F4, F5, F6, F7, F8, F22, F23; low F9 to F21 and F24.

| Asked for | Findings |
|---|---|
| Endpoints without contract | F5 (and the allauth calls of F3, out of scope by decision) |
| Contract fields the code does not return | none for responses; text-form and wording gaps F10, F13; request side F9 |
| Frontend calls to endpoints that do not exist | F3 (wrong allauth address), F18 (dead client); the reverse direction F4, F8; routes whose resource nothing can write F22, F23 |
| Inconsistent error shapes | F6, F11, F12, F19 |
| Frontend against contract | F1, F2, F7, F17 |

### x-api-contracts-F1 — A stored get-based import is shown as "Imported from a CSV file" and its per-value provenance is never shown again

- Severity: **high**
- Evidence:
  - The API returns it: `backend/core/views.py:138-165` (`flag`, `flag_text`, `edited_label`,
    `imported_with`), `:186-188`, `:202-204` (`import_source`, `import_format`); contract
    `openspec/contracts/m02/api.json:680` (`GetbasedProvenance`), `:829`, `:895`.
  - The page ignores it: `frontend/src/lib/labs.ts:354-377` (`ReportResult` and `StoredReport` have
    no `getbased_provenance` and no `import_source`), `frontend/src/components/LabReportView.tsx:179-184`
    (every `origin: import` is labelled `originCsv`, text at `frontend/src/lib/i18n.ts:903`),
    `:289-311` (result table without a provenance column), `:341-354` (the "I checked it against
    my report" button is offered for every result). No file under `frontend/src` reads
    `getbased_provenance`, `flag_text` or `import_source`.
  - The requirement: `openspec/changes/x01-ecosystem-reuse/specs/biomarkers-and-labs/spec.md:4`
    ("a value read by an AI model, a calculated value or an edited value is never stored or shown
    as an ordinary measured laboratory result").
- Why it matters: the flag "read by an AI model, check against your report" is visible only in
  the import preview (`frontend/src/app/labs/import/getbased/page.tsx:93-95`). After saving, the
  report page presents the value like a typed or CSV value and invites the owner to confirm it,
  which makes it eligible for aggregation. The contract field exists exactly to prevent this.
- Suggested fix: add both fields to the frontend types; label the origin from `import_source`;
  show `flag_text`, `edited_label` and `imported_with` next to each result and next to the
  validation buttons; add a Jest case with a get-based report body taken from the contract.

### x-api-contracts-F2 — The frontend is outside the contract loop: types, fixtures and mocks are copied by hand and have already drifted

- Severity: **medium**
- Evidence:
  - Only comments link the frontend to the contracts: `frontend/src/lib/protocols.ts:6-7`,
    `frontend/src/lib/labs.ts:497`, `:592`. No frontend test, script or build step reads
    `openspec/contracts/`.
  - `frontend/e2e/fixtures/lab-report.json:7-28` lacks seven properties the contract requires of a
    report (`openspec/contracts/m02/api.json:866-883`: `import_name`, `import_source`,
    `import_format`, `import_format_version`, `created_at`, `original_sha256`, `original_size`) and
    the required `getbased_provenance` of every result (`:755-776`); it uses `"normalised_unit": ""`
    and two-decimal values where the API writes null and six or twelve decimals.
  - `frontend/e2e/fixtures/protocols.json:2` says "same shape as openspec/contracts/m03/api.json"
    but its protocols have no `history` and no `lineage_note`
    (`openspec/contracts/m03/api.json:2344-2361`).
  - `frontend/src/__tests__/auth.test.ts:15-26` asserts that `register()` returns tokens; the API
    answers the account (`backend/accounts/views.py:32`, `openspec/contracts/m00/api.json:21-27`).
  - Findings F1, F3, F17, F18 and F22 are all drift of this kind.
- Why it matters: `docs/CONTRACTS.md` promises that a contract never says more than the tests
  check, but that holds for the backend only. The mobile gate and the Jest suite run on bodies the
  API never sends, so a page can pass every gate and still misread the real answer.
- Suggested fix: validate every `frontend/e2e/fixtures/*.json` body and the bodies used in Jest
  mocks against the contract in CI (the helper of `backend/tests/contracts.py` already does the
  validation; a small Python test can load the fixtures). Later, generate the TypeScript types
  from `components.schemas` instead of writing them by hand.

### x-api-contracts-F3 — Passkey sign-in calls the second-factor endpoint, not the passkey sign-in endpoint

- Severity: **medium** (latent today: `docs/user-guide.md:25` says a passkey cannot be added yet)
- Evidence: `frontend/src/lib/allauth.ts:126-140` reads and posts
  `/_allauth/browser/v1/auth/webauthn/authenticate`. In the installed django-allauth that path is
  the two-factor stage view (`allauth/headless/mfa/urls.py`, `AuthenticateWebAuthnView`), which
  answers 401 when no sign-in stage is pending (`allauth/headless/base/views.py:38-47`); the
  passwordless route is `auth/webauthn/login`, enabled by `backend/biohackit/settings.py:183` and
  the one the backend test calls (`backend/tests/test_login_providers.py:157-160`). No frontend
  test covers the call.
- Why it matters (by reading): the "Use a passkey" button of
  `frontend/src/components/SignInForm.tsx:80-89` can only end in the error text, also once
  passkeys can be added. The allauth routes are out of the contracts' scope
  (`docs/CONTRACTS.md:33-34`), so no guard saw it.
- Suggested fix: use `/auth/webauthn/login` for both calls; add a Jest test on the two URLs; list
  the seven allauth calls the pages make in a short "upstream API we rely on" table with one
  backend test each (config, code request, code confirm, session read, session delete, provider
  redirect, passkey sign-in).

### x-api-contracts-F4 — The backend sends users to five frontend addresses that do not exist

- Severity: **medium**
- Evidence: `backend/biohackit/settings.py:172-179` (`HEADLESS_FRONTEND_URLS`:
  `/account/verify-email/{key}`, `/account/password/reset`, `/account/password/reset/key/{key}`,
  `/account/signup`, `/account/login`). The frontend has no `account` route: sign-in and sign-up
  are `frontend/src/app/(auth)/sign-in/page.tsx` and `frontend/src/app/(auth)/sign-up/page.tsx`
  (`/sign-in`, `/sign-up`). `backend/biohackit/frontend_views.py:22` treats `/account/...` as a page
  of the export, so the answer is the 404 page.
- Why it matters (by reading): an e-mail code asked for an address without an account is answered
  "code sent" by the page (`frontend/src/components/SignInForm.tsx:54-56`,
  `backend/tests/test_user_guide_doc.py:140`) while allauth mails a sign-up link built from
  `account_signup` (`allauth/account/internal/flows/signup.py:75-90`); a failed provider sign-in is
  redirected to `socialaccount_login_error` (`allauth/headless/socialaccount/internal.py:56`). Both
  land on a page that is not there.
- Suggested fix: point the five entries at real routes (`/sign-up`, `/sign-in`), or add the routes;
  add a test that every `HEADLESS_FRONTEND_URLS` value resolves to a route of `frontend/src/app`
  (the route list of `frontend/e2e/routes.json` can be reused).

### x-api-contracts-F5 — `GET /api/services/` has no contract and sits outside every route guard

- Severity: **medium**
- Evidence: `backend/biohackit/api_urls.py:16`, `backend/core/services_status.py:45-51`; no
  `/api/services/` path in any `openspec/contracts/*/api.json`; caller
  `frontend/src/lib/services.ts:35` for the page `frontend/src/app/settings/page.tsx`. The route
  comparisons read one app URL file each (`backend/tests/test_contract_m00.py:118-124`,
  `backend/tests/test_contract_m04.py:248-251`, `backend/tests/test_contract_m03_protocols.py:310-320`),
  never the API root.
- Why it matters: the requirement "every endpoint its pages use"
  (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:11`) is not met for
  the settings page, and the promise "a new route fails until it is described"
  (`docs/CONTRACTS.md:53-54`) has a hole: any route added in `api_urls.py` passes unnoticed.
  `frontend/src/lib/services.ts:21-30` already hard-codes the two values `not_configured`, so the
  first real AI or OCR status will be shown as "could not be read".
- Suggested fix: describe the route (in M00 or in a small `x04` contract) with `ai` and `ocr` as
  enums that can grow; add one test that walks the resolver under `/api/` and compares it with the
  union of all contracts, so the guard no longer depends on where a route is mounted.

### x-api-contracts-F6 — Error bodies have no common shape, and the pages recognise refusals by their English text

- Severity: **medium**
- Evidence — the same event, a JSON body that is not an object, has six answers:

  | Routes | Answer | Where |
  |---|---|---|
  | register, token, refresh | 400 `{"non_field_errors": ["…"]}` (list) | serializers; `openspec/contracts/m00/api.json:301` |
  | `POST /api/labs/reports/` | 400 `{"non_field_errors": "Send a JSON object."}` (text) | `backend/core/views.py:315-316` |
  | `PATCH /api/labs/results/{pk}/validation/` | 400 `{"validation_state": "…"}` | `backend/core/views.py:605-611` |
  | substances, products | 400 `{"detail": "Send a JSON object."}` | `backend/substances/views.py:71-74`, `backend/substances/product_views.py:41-44` |
  | protocols, therapies, daily log, nutrition, exercise | 400 `{"detail": "The body must be a JSON object."}` | `backend/protocols/views.py:110-113`, `backend/protocols/therapy_views.py:26-29` |
  | username, erase, demo sign-in, CSV import | 500 (known, `docs/CONTRACTS.md:47-49`, `docs/contracts/m02.md:70-72`) | `backend/accounts/views.py:113`, `:186`, `:69`; `backend/core/lab_import.py:87-92` |

- Evidence — a refused field has four spellings: a list of messages under the field (M00,
  `backend/accounts/views.py:29-30`); one text under the field (M01 to M04, for example
  `backend/core/views.py:62`, `backend/protocols/facets.py:42`); one text under `detail` for most
  M04 rules although the field is known (`backend/protocols/therapy_views.py:32-36`); a nested
  `results.<index>.<field>` list (`backend/core/views.py:268-275`, `:337-339`). Only one route has a
  stable code: `{"code", "detail"}` for the username (`backend/accounts/views.py:124-127`).
- Evidence — the pages therefore match English prose: `frontend/src/lib/therapies.ts:68-96`
  (nineteen patterns, five of them regular expressions on the sentence),
  `frontend/src/lib/nutrition.ts:82-95`, `frontend/src/lib/exercise.ts:62-73`,
  `frontend/src/app/intakes/IntakeRow.tsx:19-20`, and the acknowledgment statement is cut out of an
  error sentence (`frontend/src/components/ProtocolReasonAck.tsx:12`, `:68-71`;
  `backend/protocols/services.py:220-226`).
- Why it matters: rewording a backend message silently turns a translated, plain-language refusal
  into raw English (the frontend tests mock the sentences, so they keep passing); IT and ZH cannot
  be served from prose; each new page writes its own `refusalOf` (there are five copies).
- Suggested fix: one error envelope for every 400, for example
  `{"errors": [{"field": "start_date", "code": "invalid_date", "message": "…"}]}`, produced by one
  `EXCEPTION_HANDLER` (none is set in `backend/biohackit/settings.py:242-268`); keep `detail` for
  401, 403, 404, 429; give the acknowledgment its own response field; one shared frontend reader
  keyed on `code`. Migrate module by module with the contract tests as the safety net.

### x-api-contracts-F7 — CSV import: the client can preview with redaction but cannot confirm with it

- Severity: **medium** (latent: no page passes the option today)
- Evidence: `frontend/src/lib/labs.ts:103-113` (`previewCsv(file, redactTerms)` sends
  `redact_terms`, never `laboratory`) and `:115-134` (`confirmCsv(file, laboratory)` sends
  `laboratory`, never `redact_terms`); the contract and the server want "the same file and options
  as the preview" (`openspec/contracts/m02/api.json:350`, `backend/core/lab_import.py:305-327`,
  `:367-379`). The page passes neither option (`frontend/src/app/labs/import/page.tsx:64`, `:84`).
- Why it matters: the opt-in redaction of `docs/api-labs.md:192` has no way in from the user
  interface, and the first caller that uses the existing preview parameter would see redacted rows
  and then store the unredacted file and keep the original, because the confirm call cannot carry
  the terms. The report-level laboratory has the opposite asymmetry, so a preview can refuse rows
  that the confirm would accept.
- Suggested fix: one options object `{laboratory?, redactTerms?}` used by both functions; a Jest
  test that the two requests carry identical form fields; then build the redaction and laboratory
  inputs of the page.

### x-api-contracts-F8 — 27 contracted operations have no caller in the web app, among them account erasure and the LOINC search

- Severity: **medium** for the user-facing gaps, otherwise informational
- Evidence (searched in `frontend/src`, tests excluded):
  - M00: `GET /api/auth/me/`, `GET` and `POST /api/auth/me/erase/`, `GET /api/profiles/{display_name}/`;
    the three JWT routes are called only by dead code (see F18).
  - M01: both routes (`GET /api/terminology/loinc/`, `GET /api/terminology/biomarkers/{loinc_code}/ranges/`).
  - M02: `fhir/`, `omop/`, `phenoage/`.
  - M03: `POST /api/substances/`, `GET`/`PATCH /api/substances/{pk}/`, both code routes,
    `POST /api/substances/synonyms/`, `GET`/`PATCH /api/substances/products/{pk}/`,
    `GET /api/protocols/{pk}/versions/{number}/`, `GET /api/protocols/{pk}/ingredient-totals/`,
    both public protocol routes.
  - M04: `GET /api/protocols/therapies/{pk}/`, `GET /api/daily-log/therapy-sessions/`,
    `GET /api/protocols/exercise/sessions/{day}/{kind}/{occurrence}/`.
  - Request fields no page sends: `already_running`, `in_effect_since`, `history` and
    `lineage_note` of `POST /api/protocols/` (`backend/protocols/services.py:288-331`;
    `frontend/src/lib/protocol-form.ts:140-163` builds the body without them), so the "imported
    from an already-running regimen" path of `openspec/project.md:28` exists in the API only.
- Why it matters: some of these are the only way to a promised feature. Erasure is specified and
  contracted but `frontend/src/app/settings/page.tsx` has no control for it; manual entry asks for
  a LOINC code by hand (`frontend/src/app/labs/new/page.tsx:27`) while the search exists; a forked
  protocol needs a published source but no page lists `GET /api/public/protocols/`; the FHIR and
  OMOP exports are the portability promise of `openspec/project.md`. The definition of done of
  `docs/ROADMAP.md` (every feature shown in the demo) cannot be met for them.
- Suggested fix: add a column "page that uses it" to the tables of `docs/contracts/*.md` and a
  check that lists contract operations without a caller, so each one is either planned (with its
  module) or marked "API only" on purpose.

### x-api-contracts-F9 — M04 contract: five POST operations have no request body, and five request schemas are orphans

- Severity: **low**
- Evidence: no `requestBody` at `openspec/contracts/m04/api.json:31`, `:85`, `:211`, `:264`, `:398`,
  although the views read a body (`backend/protocols/therapy_views.py:94-101`, `:108-128`, `:161-166`,
  `:170-176`; `backend/protocols/daily_log_views.py:67-80`). The matching schemas exist but nothing
  references them: `TherapyTypeCreate` (`:1246`), `TherapyCreate` (`:1400`), `SessionWindow` (`:1514`),
  `SessionStateRequest` (`:1533`), `IntakeStateRequest` (`:1552`). The nutrition and exercise
  operations of the same file are wired (`:549`, `:696`, `:819`, `:999`).
  `tools/contracts/check.py` has no rule for either case.
- Suggested fix: add the five `requestBody` references; extend the check with "a schema nobody
  references" and "a POST, PUT or PATCH whose view reads a body has a `requestBody`".

### x-api-contracts-F10 — A product ingredient amount is written back as typed but read back with twelve decimals

- Severity: **low** (by reading)
- Evidence: `backend/substances/product_views.py:20-28` formats the in-memory value after a create
  or an edit (`"500"`, asserted at `backend/tests/test_contract_m03.py:1215`), while a later read
  loads the column `backend/substances/models.py:291-293` (twelve decimal places), which Django
  returns quantised, so the same field reads `"500.000000000000"`. No test reads a non-null amount
  back through `GET` (`backend/tests/test_contract_m03.py:1132-1135` uses a null amount). The
  nutrition view avoids exactly this with `plan.refresh_from_db()`
  (`backend/protocols/nutrition_views.py:74`).
- Why it matters: the page shows the text as received (`frontend/src/app/products/ProductCard.tsx:127`)
  and pre-fills the edit form with it (`frontend/src/app/products/IngredientForm.tsx:41`), so a label
  amount changes its look after a reload; the contract text (`openspec/contracts/m03/api.json:1791`)
  describes one form only.
- Suggested fix: choose one text form (the normalised one of `backend/protocols/therapy.py:200`
  keeps what the label says), apply it in `ingredient_data`, state it in the contract and add a
  read-back assertion. The same sentence of the nutrition contract is also inexact:
  `openspec/contracts/m04/api.json:2141` says "such as 40", the API answers `"40.00"`
  (`backend/tests/test_nutrition_plan.py:149-150`).

### x-api-contracts-F11 — Two more requests answer 500 instead of a described status

- Severity: **low** (by reading; same family as the known defects of `docs/CONTRACTS.md:44-52`)
- Evidence:
  - `backend/accounts/views.py:187`: `choice not in ERASE_CHOICES` tests membership in a dict, so a
    `choice` that is a JSON list or object raises a type error. The known defect covers only a body
    that is not an object.
  - `backend/core/lab_import.py:73-77` and `:295-301` with `backend/core/models.py:272-273`: an
    uploaded file whose name is only spaces passes the name check, then `LabReport.save` raises a
    Django validation error that neither CSV view catches (`backend/core/lab_import.py:348-352`,
    `:371-384`).
- Suggested fix: validate `choice` as text before the lookup; refuse a blank file name in
  `upload_name` with the `file` key; add both to the tests that record a 500. More generally, a
  last-resort JSON 500 handler under `/api/` would keep the body shape stable while defects exist.

### x-api-contracts-F12 — `GET /api/labs/reports/` can answer 404, which its contract does not list

- Severity: **low**
- Evidence: the list is paged with Django REST framework's page numbers
  (`backend/core/views.py:278-279`, `:309-311`), which answer 404 "Invalid page." for a page past
  the end or not a number; `openspec/contracts/m02/api.json:26-42` lists only 200 and 401, while the
  same behaviour is described for M01 (`openspec/contracts/m01/api.json:53-60`) and M04
  (`openspec/contracts/m04/api.json:199-208`, `:513-515`). No test asks for a missing page
  (`backend/tests/test_lab_report_list.py:118-131`, `backend/tests/test_contract_m02.py:691-694`).
- Why it matters: `frontend/src/lib/labs.ts:618-631` turns the 404 into a generic error and
  `frontend/src/components/LabReportList.tsx:110-117` offers "retry" on the same page, which cannot
  succeed once the list has become shorter (for example an import undone in another tab).
- Suggested fix: list the 404, test it, and let the page go back to page 1 on it.

### x-api-contracts-F13 — The same concept is spelled differently in neighbouring contracts

- Severity: **low**
- Evidence:
  - Inside a range: `within` in `GET /api/terminology/biomarkers/{loinc_code}/ranges/`
    (`backend/terminology/services.py:51-59`, `openspec/contracts/m01/api.json:325`) and in the
    plausibility of a result (`backend/core/plausibility.py:14`, `openspec/contracts/m02/api.json:1499`),
    but `inside` in `GET /api/labs/results/{pk}/ranges/` (`backend/core/result_ranges.py:50-55`,
    `openspec/contracts/m02/api.json:1647`).
  - A source has three shapes: five fields (`backend/terminology/serializers.py:23-26`,
    `openspec/contracts/m01/api.json:186`), the same plus `id` (`backend/core/views.py:86-94`,
    `openspec/contracts/m02/api.json:649`), and three fields (`backend/core/result_ranges.py:58-59`,
    `openspec/contracts/m02/api.json:666`).
  - Date-times: `…Z` where a datetime object goes through the framework encoder
    (`backend/core/views.py:175-176`, `:206`), `…+00:00` where the view calls `isoformat()`
    (`backend/protocols/views.py:92`, `backend/protocols/nutrition_views.py:41`,
    `backend/protocols/therapy_views.py:75`). Both are typed `date-time`.
  - Decimals as text: fixed scale (lab values, ranges, nutrition shares), normalised (therapy
    values, `backend/protocols/therapy.py:200`), as typed (protocol amounts), and mixed (F10).
  - `Error` and `AuthError` are copied into all five files because a reference must stay inside
    one file (`docs/CONTRACTS.md:159`).
- Why it matters: a page that shows both range endpoints needs two vocabularies for one idea (the
  frontend already has `statusInside` next to `within`), and every copy is a place to drift.
- Suggested fix: a short "common conventions" section in `docs/CONTRACTS.md` (one word for inside a
  range, one source shape, one date-time spelling, one decimal rule) and a test that the shared
  schemas are identical across files; align the outliers when their module is next touched.

### x-api-contracts-F14 — Lists follow three conventions, and nine of them cannot be paged without a breaking change

- Severity: **low**
- Evidence: bare JSON arrays with every row: `backend/substances/views.py:84`, `:156`, `:176`;
  `backend/substances/product_views.py:67`; `backend/protocols/views.py:130` (each protocol with all
  its facets), `:166` (each version with its whole snapshot and events), `:264` (the anonymous list
  of every published protocol); `backend/protocols/therapy_views.py:92`, `:106`. The framework page
  wrapper `{count, next, previous, results}`: `backend/core/views.py:309-311`,
  `backend/terminology/views.py:43-46`, `backend/protocols/therapy_views.py:153-159`. A third,
  hand-made wrapper with `sessions` instead of `results`: `backend/protocols/daily_log_views.py:109-118`.
- Why it matters: the contract fixes the bare array as the response type, so paging the public
  list or the catalog later breaks every client; `frontend/src/lib/substances.ts:47-52` already
  filters the whole catalog in the browser.
- Suggested fix: decide one list envelope now and use it for the lists that will grow (public
  protocols, substances, versions); the others can keep arrays with a stated upper bound.

### x-api-contracts-F15 — Three account routes have no trailing slash; all others have one

- Severity: **low**
- Evidence: `backend/accounts/urls.py:13-15` (`me/username`, `demo/personas`, `demo/login`) against
  every other route; contract `openspec/contracts/m00/api.json:169`, `:221`, `:240`.
- Why it matters: `/api/me/username/` is a 404 while `/api/auth/me` is redirected, so a client
  cannot apply one rule; the development proxy needs both rewrite forms because of it
  (`frontend/next.config.ts:21-24`).
- Suggested fix: add the slash forms and keep the old ones as aliases until the pages are moved.

### x-api-contracts-F16 — Citations and notes around the contracts have drifted since the last change of the settings

- Severity: **low**
- Evidence:
  - Every `settings.py` line cited in a contract is now six lines early and every `api_urls.py`
    line three: for example `openspec/contracts/m00/api.json:322` and
    `openspec/contracts/m02/api.json:504` cite `settings.py:239` for the session authentication (now
    line 245), `openspec/contracts/m01/api.json:11` cites `:247` for the `loinc_search` rate (now
    253), `openspec/contracts/m00/api.json:75` cites `:267` for token rotation (now 273),
    `openspec/contracts/m02/api.json:6` cites `api_urls.py:14` for the labs mount (now 17). The test
    only requires the cited line to be non-blank (`backend/tests/test_contract_m02.py:363-376`), so
    it still passes.
  - `docs/contracts/m02.md:16` lists `reports/` with `POST` only; the contract has the `GET` list
    since `openspec/contracts/m02/api.json:26`.
  - `docs/api-accounts.md:34` and `:42` say "`401` or `403`" where the contract and the tests fix
    `401`; `docs/api-daily-log.md:3` and `backend/protocols/daily_log_views.py:2` call the daily log
    read-only although `:60-91` writes an intake state.
  - `frontend/src/app/(auth)/sign-up/page.tsx:14-15` says an e-mail code creates the account;
    `docs/user-guide.md:10` and `backend/tests/test_user_guide_doc.py:140` say it does not.
- Suggested fix: cite symbols instead of line numbers (`settings.REST_FRAMEWORK`, a view class
  name, as the M04 contract already does), or make the citation test compare a quoted fragment of
  the line; correct the four texts.

### x-api-contracts-F17 — Frontend types disagree with the contract in small ways

- Severity: **low**
- Evidence:
  - Null where the type says text: `frontend/src/lib/labs.ts:357-359`, `:365`, `:374` (`laboratory`,
    `method`, `device`, `normalised_unit`) against `openspec/contracts/m02/api.json:785-790`, `:813-818`;
    `frontend/src/lib/substances.ts:32` (`reason`) against `backend/substances/synonyms.py:154`.
    `frontend/src/components/LabReportView.tsx:295` therefore tests `normalised_unit !== ""`, a
    value the API never sends.
  - A value the API never sends: row status `inferred` (`frontend/src/lib/labs.ts:13`,
    `frontend/src/app/labs/import/page.tsx:128-129`, text at `frontend/src/lib/i18n.ts:555`) against
    `openspec/contracts/m02/api.json:1863-1866`.
  - A shape the API never sends: `frontend/src/lib/labs.ts:303-310` expects a list under `results`
    for a problem with the list itself; the API sends text (`backend/core/views.py:319-323`,
    `openspec/contracts/m02/api.json:628-633`), so "At most 200 results per report." is dropped and
    only the generic "fix the errors" line appears (`frontend/src/app/labs/new/page.tsx:137-143`).
  - Statuses the routes cannot give: 429 branches at `frontend/src/lib/labs.ts:525` and `:581` (the
    two routes are not rate limited).
- Suggested fix: covered by F2 (generated types); until then correct these four places.

### x-api-contracts-F18 — `frontend/src/lib/auth.ts` and `api.ts` are a dead client with the wrong answer type

- Severity: **low**
- Evidence: `frontend/src/lib/auth.ts:19-28` types the answer of `POST /api/auth/register/` as a
  token pair (it is the account, `backend/accounts/views.py:32`); `register`, `login` and
  `refreshToken` are imported only by `frontend/src/__tests__/auth.test.ts:3`; the comment at
  `:15-17` describes Next.js route handlers that a static export cannot have
  (`frontend/next.config.ts:38-46`); `frontend/src/lib/api.ts:25-31` spreads `init` after `headers`,
  so a caller that passes headers loses the JSON content type, and it sends no credentials.
- Why it matters: three contracted routes look "used by the frontend" in a search, and the next
  page that needs a helper may copy this one.
- Suggested fix: delete the three functions, `api.ts` and the test (keep `logout`), or rewrite them
  on the session pattern of the other files. Whether the three routes stay in the API at all is a
  separate decision (see the private file).

### x-api-contracts-F19 — The API also answers HTML and also reads form bodies, which no contract says

- Severity: **low**
- Evidence: `backend/biohackit/settings.py:242-268` sets neither renderers nor parsers, so the
  framework defaults apply (`rest_framework/settings.py:31-34`: JSON and the browsable HTML
  renderer; JSON, form and multipart parsers). A browser navigation to an `/api/` address gets an
  HTML page, also where `BIOHACKIT_HIDE_SERVER_PAGES` hides the other server pages
  (`backend/biohackit/settings.py:165-167`). An unknown `/api/` path and an id that is not digits get
  the site's HTML 404 (`backend/biohackit/urls.py:18`; described at
  `openspec/contracts/m02/api.json:483`), and an unhandled error an HTML 500.
- Why it matters: clients must be ready for three content types on error; the "JSON only" reading
  of the contracts is not enforced.
- Suggested fix: set `DEFAULT_RENDERER_CLASSES` to JSON only (keep the HTML renderer for
  `DEBUG`), set the parsers per view (JSON by default, multipart on the four import routes), and
  add JSON 404 and 500 handlers for the `/api/` prefix.

### x-api-contracts-F20 — The contracts do not say which operations need credentials in a form a tool can read

- Severity: **low**
- Evidence: no `securitySchemes`, `security`, `servers` or `operationId` in any
  `openspec/contracts/*/api.json`; who may call is prose in `info.description` and in summaries
  (for example `openspec/contracts/m02/api.json:6`). The eight operations that read no credentials
  (register, token, refresh, demo personas, demo sign-in, public profile and the two public
  protocol reads; `backend/accounts/views.py:20-21`, `:38-39`, `:63-64`, `:132-133`,
  `backend/protocols/views.py:249-250`) can be told apart only by reading the summaries.
- Suggested fix: declare the two schemes (Bearer token, session cookie with the CSRF header) and
  put `security: []` on the public operations; let the check require one or the other on every
  operation, and let a test compare it with the view's permission classes.

### x-api-contracts-F21 — `CORS_ALLOWED_ORIGINS` is declared and set but nothing reads it

- Severity: **low**
- Evidence: `backend/biohackit/settings.py:25` declares it and `docker-compose.staging.yml:26` sets
  it, but no CORS package is installed or configured (`backend/biohackit/settings.py:49-88`,
  `backend/pyproject.toml:9-19`). Twelve frontend files fall back to `http://localhost:8000` when
  `NEXT_PUBLIC_API_URL` is unset (for example `frontend/src/lib/labs.ts:11`), which is another
  origin for a development page.
- Why it matters: it suggests a cross-origin deployment works; by reading, a browser would block
  the credentialed calls. The supported setups are same-origin (`Dockerfile`, `frontend/next.config.ts`).
- Suggested fix: remove the setting and the fallback (default to the same origin), or add the
  middleware and a test.

### x-api-contracts-F22 — The intake routes describe a resource that no route, job or loader can create

- Severity: **medium** (found last, hence the number; it belongs with F3 to F8)
- Evidence: the only code that creates an intake event is `generate_intake_events`
  (`backend/protocols/intake.py:26-62`), and a search of `backend/` finds it called from five test
  files only (`backend/tests/test_intake_events.py`, `test_daily_intake_schedule.py`,
  `test_today_api.py`, `test_intake_export.py`, `test_contract_m04.py`): no view, no job handler
  (no app registers one: `backend/jobs/registry.py:31` has no caller outside tests), no management
  command and not the demo loader (`backend/demo/load.py`). The readers only list stored rows
  (`backend/protocols/daily_schedule.py:73`, `backend/protocols/daily_log_views.py:67-68`). Compare the
  therapy sessions, which have their creating route (`backend/protocols/therapy_views.py:161-166`).
  A protocol item carries a free-text `schedule` and no cadence (`backend/protocols/facets.py:164-173`),
  while the function needs a typed cadence and a start date, so a caller has nothing to pass.
- Why it matters (by reading): on a real or a demo instance `GET /api/daily-log/intakes/`
  (`openspec/contracts/m04/api.json:344`) always answers empty groups, `POST
  /api/daily-log/intakes/{pk}/state/` (`:386`) can only answer 404, and `GET /api/daily-log/today/`
  never lists an intake. The page built on them (`frontend/src/lib/intakes.ts:115-159`, task note
  `openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:23`) passes its gates on a
  hand-written fixture (`frontend/e2e/fixtures/intakes.json`), which is the blind spot of F2. The
  roadmap's rule that a feature is done only when demo data show it cannot be met.
- Suggested fix: decide where the cadence of an intake comes from (a typed cadence per item of a
  protocol version, as a therapy has), then add the creating step (a route such as the therapy one,
  or creation when a protocol becomes active), describe it in the M04 contract and load demo
  intakes; until then say on the page that the list is not fed yet.

### x-api-contracts-F23 — The profile is described and read by two routes, but no route writes it

- Severity: **medium** (same family as F22)
- Evidence: `backend/accounts/urls.py:7-17` has no route that changes a profile; `GET /api/auth/me/`
  is read-only (`backend/accounts/views.py:86-88`) and so is the public profile (`:131-139`). The
  fields of `openspec/contracts/m00/api.json:448-488` (`date_of_birth`, `sex`, `ethnicity`,
  `height_cm`, `display_name`, `is_public`) and the account's `is_public` are written nowhere
  outside the registration default and the admin (`backend/accounts/serializers.py:52-57`,
  `backend/accounts/admin.py:8-23`; the demo loader sets none of the traits either); only
  `username` has its route.
- Why it matters: the contract answers `null` or empty for these fields for every account, for
  ever. Readers already depend on them: `GET /api/protocols/nutrition/tdee/` lists the four
  traits as missing with nothing the user can do (`backend/protocols/nutrition.py:49`, `:221-227`,
  `:253-261`), and the range placement of a result runs with an unknown subject
  (`backend/core/views.py:562`, `:578`). The requirement "Required biological profile" and the
  per-item withholding of "Public-by-default profile"
  (`openspec/specs/accounts-and-profiles/spec.md:37-38`, `:27-28`) have no API to stand on:
  `is_public` is true for everybody and cannot be changed.
- Suggested fix: add `PATCH /api/auth/me/` (or a profile route) for the four traits and the two
  flags, with the units and value lists of the model, describe it in the M00 contract together
  with its 400 shape, and build the settings fields.

### x-api-contracts-F24 — A mark can be cleared on two of the four markable resources, and most owned resources cannot be corrected or removed

- Severity: **low**
- Evidence:
  - Clearing a mark: nutrition days and exercise sessions have `DELETE`
    (`backend/protocols/urls.py:17-20`, `:24-27`); intakes and therapy sessions have only the
    `POST …/state/` route (`backend/protocols/daily_log_urls.py:9`, `backend/protocols/urls.py:11-14`),
    so a wrong tap can be changed to another state but never back to "not marked"
    (`frontend/src/lib/therapies.ts:174` says so).
  - No route to change or remove: a therapy type and a therapy (`backend/protocols/urls.py:7-9`:
    list, create, read); a product (`backend/substances/urls.py:8-9`: no `DELETE`); a protocol, also
    a draft or a fork made by mistake (`backend/protocols/urls.py:28-29`); a nutrition plan and an
    exercise profile (`:15`, `:22`: read and replace only); a typed lab report
    (`backend/core/views.py:353-357`: only an import can be removed).
- Why it matters: the same four state names behave differently per resource, which the pages must
  explain case by case; and the only way to remove a mistaken therapy, product or draft is to erase
  the whole account. Some of this is deliberate (versions and retracted results are kept for
  audit), but the contracts do not say which omissions are decisions.
- Suggested fix: add `DELETE` on the two state routes (or accept `state: null`) with the same
  semantics as the other two; state in each module's contract notes which resources are
  append-only on purpose, and add the missing edit and delete routes for the rest.

## Not checked

- Nothing was executed: every "by reading" statement (F3, F4, F10, F11, F21, F22 and the library
  behaviour quoted in F12 and F19) needs a confirming test.
- The request schemas of M00 to M03 against the validation code, field by field (only sampled);
  the response schemas were taken as verified by the contract tests and only sampled.
- The correctness of the `x-fhir`, `x-omop` and `x-code-system` statements, and the FHIR and OMOP
  export bodies.
- The allauth headless API beyond the seven calls of `frontend/src/lib/allauth.ts`, and its
  response shapes; the Discourse Connect provider flow.
- `docs/api-*.md` and `frontend/src/content/api-reference.json` in full (sampled; a test keeps the
  second in step with the first, nothing compares them with the contracts).
- The Jest mocks one by one, the Playwright specs, the i18n texts.
- PostgreSQL-only behaviour, behaviour with several worker processes (rate limits use the
  per-process cache), the Next.js standalone mode and its rewrites.
- The service worker beyond its routing prefixes; the admin; the management commands, the jobs and
  the demo loader beyond the searches quoted in F22 and F23.
- The capability specs under `openspec/specs/` against the API (only the x01 and x05 changes were
  read for the requirements quoted above).
