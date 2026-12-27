# M09 — Dashboards and doctor view — OpenSpec change proposal (DRAFT)

> **Status: DRAFT for review.** Written on 2026-12-27 by a static drafting lane: the repository was
> read, nothing was run (no test, build, server, network call or git command) and no existing file
> was changed. Nothing here is approved. Target location once accepted:
> `openspec/changes/m09-dashboards-doctor-view/` (x05 task c09,
> `openspec/changes/x05-product-walkthrough/tasks.md:34`).
> Companion files in this directory: `design.md`, `tasks.md`,
> `specs/dashboards-and-doctor-view/spec.md`, `QUESTIONS.md`.

**Roadmap row:** 9, "Dashboards + doctor view", capability `dashboards-and-doctor-view`, status `todo` (`docs/ROADMAP.md:36`).
**Capability in scope:** `dashboards-and-doctor-view` only. Other capabilities are read, never changed.
**Earlier skeleton reused:** `docs/drafts/2026-12-20/m09-dashboards-doctor-view/proposal.md` (its four "Why" facts are kept and re-checked below).
**Change id used for task and stub ids:** `m09-dashboards-doctor-view`.

## Why

- **The module is specified but nothing is built.** The capability has 22 scenarios: 11 in
  `openspec/specs/dashboards-and-doctor-view/spec.md:9-87` and 11 added by
  `openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:3-60`. None has a
  test (`docs/TRACEABILITY.md:194-219`, "dashboards-and-doctor-view | 0/22" at line 14).
- **x05 requires the specification before any page.** "Each roadmap module SHALL have an OpenSpec
  change with proposal, tasks, spec deltas and open questions (each with the default taken) before
  any page of that module is built"
  (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:3-4`).
- **The product already promises a dashboard that does not exist.** The user guide lists "A
  dashboard page, which sign-in already points to" and "Doctor protocol sheet" under "later"
  (`frontend/src/content/user-guide.json:24-25`, `:40-41`); Q45 records that the `/dashboard` page
  does not exist (`docs/QUESTIONS.md:161`). Sign-in now lands on `/today`
  (`frontend/src/lib/safe-next.ts:12`).
- **The data the dashboard needs is stored but can only be read one report at a time.** Lab results,
  three ranges per result, organ-system completeness, calculated ratios and PhenoAge all exist as
  reads of one report, one result or one count per panel (`backend/core/urls.py:7-16`). There is no read of one analyte
  across reports, so no chart, no trend and no doctor sheet can be built today.
- **The doctor is a recipient of an output, not a user.** "Non sono utenti registrati: sono
  destinatari di un output" (`docs/hackingbiology-project-spec.md:66`). The sheet and its link are
  the only part of the platform a physician sees, and the safety module hands over to it
  ("Escalation with a ready sheet", `openspec/specs/safety-guardrails/spec.md:47-53`).
- **Definition of done.** A feature counts only when coherent demo data show it: the same three
  personas, one timeline (`docs/ROADMAP.md:50-53`). This change therefore names, per feature, the
  demo records that show it and what still blocks them.

## What changes

One new backend app, `backend/dashboards/`, and the pages that use it. The app reads what M02–M04
store, computes views on read, and stores only four kinds of rows of its own: trend rules, clock
uncertainty statements, the owner's publication choice with withheld markers, and doctor-sheet
snapshots with their sharing links.

1. **Personal dashboard** (`/dashboard`, owner only). First a headline, then quick actions, then a
   grid of groups.
   - The headline is the biological-age delta only when a clock reading can carry its clock, its
     laboratory or provider, and an uncertainty interval from a stored, cited source. Otherwise the
     headline is the data-coverage summary the spec already asks for as fallback
     (`openspec/specs/dashboards-and-doctor-view/spec.md:33-36`). The delta is never a sort key or a
     ranking (`spec.md:24`).
   - Groups are the stored `core.OrganSystemPanel` rows (`backend/core/models.py:553-572`), each
     with its cited source, plus one fixed group for biological clocks and one for markers that
     belong to no group. No group is seeded (Q84, `docs/QUESTIONS.md:256`).
   - Each marker tile says why the marker is monitored. The reason is derived from the `measures`
     facet of the owner's protocols (LOINC code and purpose `efficacy | safety | baseline`,
     `backend/protocols/facets.py:12`, `:214`) and, when M08 exists, from its safety rules. It is
     never typed by an AI and never guessed.
   - Quick actions are a fixed, translated list; each has a title and a subtitle (s01 delta
     `spec.md:3-8`).
2. **Biomarker page** (`/dashboard/biomarkers/<LOINC code>`). One analyte across all the owner's
   reports: points with provenance, the three ranges kept apart, the interventions that were active
   drawn as spans labelled with their protocol version, a flag where the laboratory or the method
   changes, and a table that says the same as the chart (s01 delta `spec.md:25-35`).
3. **Trend, jump and critical-value signals.** Computed by code from stored rules. A trend rule
   (minimum number of points, slope and fit thresholds, jump criterion) is a stored row with a
   cited source. None is seeded, and without a rule no trend is derived. A trend is never derived
   from two measurements (`openspec/specs/statistical-methodology/spec.md:54`). This refines Q25
   (`docs/QUESTIONS.md:13`): thresholds become cited data rows instead of constants in code.
4. **Biological clocks group** (`/dashboard/clocks`). Every clock reading with its method, provider
   or laboratory, date and uncertainty; computed PhenoAge is read from the existing engine
   (`backend/core/phenoage.py:130`, constants version `levine2018-S2+Q77` at `:18`). Clocks are
   listed one by one and never averaged or compared across providers (`spec.md:41-44`).
5. **Percentile, cohort comparison and "literature vs observed".** These three views are specified
   here (states, wording, contract), but their numbers belong to other modules: the percentile and
   the cohort to `analytics-and-open-data` (`openspec/specs/analytics-and-open-data/spec.md:29-34`,
   `:58-70`), the literature column to `evidence-layer`
   (`openspec/specs/evidence-layer/spec.md:39-44`). They arrive through declared ports. A port that
   no module provides yet is shown as "not available yet", never as zero or as an estimate.
6. **Doctor sheet** (`/doctor`). The owner chooses what goes on the sheet, previews it, and stores
   it as an immutable snapshot: what is taken (dose, unit, schedule, route, since when), therapies,
   the monitored markers with the reason, latest values and trend, and open alerts. The sheet has a
   print layout; "Save as PDF" uses the browser's print dialog, so no dependency is added by this
   change. A server-side PDF file is a separate, blocked task group (dependency approval).
7. **Sharing link** (`/share`). A link to one sheet that expires, has a password, can be revoked at
   any time and needs no account (s01 delta `spec.md:37-60`). Only a hash of the link token and of
   the password is stored. Wrong passwords are counted, throttled and shown to the owner. Lifetime
   and attempt limit are settings whose defaults are Fabio's to choose (Q27 and Q31,
   `docs/QUESTIONS.md:17`, `:25`).
8. **Public dashboard** (`/u?name=<username>`). Shows only what the owner has explicitly published:
   nothing is public until the owner makes a logged, revocable choice; single markers can be
   withheld; only results the owner has confirmed are shown; the date of birth is never in the
   payload. This is the fail-closed reading of "public by default" until the onboarding consent of
   `accounts-and-profiles` exists
   (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42`).
9. **Contract.** `openspec/contracts/m09/api.json` (x05 d09), with a FHIR or OMOP mapping only where
   a repository file states one (lab result: `docs/fhir/lab-report-mapping.md`,
   `docs/omop/measurement-mapping.md`; intervention: `docs/omop/drug-exposure-mapping.md`), and
   `x-mapping: none` everywhere else.
10. **Demo data and walkthrough.** The shared demo dataset is extended so that the three personas
    show every feature on one timeline; `docs/review/walkthrough-m09.md` maps each of the scenarios
    to its demo records (x05 f-m09 and g1, `openspec/changes/x05-product-walkthrough/tasks.md:52-53`).

## Scientific-data policy

No reference range, optimal range, safety threshold, trend threshold, minimum number of points,
cohort size, percentile, effect size, clock uncertainty, organ-system grouping or LOINC code is
written in this change. Where one is needed, the requirement says "stored with a cited source", the
row is entered through an existing or new sourced model, and `QUESTIONS.md` asks who supplies it.
The only numbers quoted in this change are copied from repository files with their path (for
example the rule that a trend is not computed from two measurements). The lifetime of a link and
the number of password attempts are product settings, not scientific data; they are asked as
questions and are not fixed by the requirements. This change seeds nothing and commits nothing from
LOINC. All words on the dashboard and the sheet are fixed, translated templates with numbers
inserted by code; no AI model is called or enabled (no LingSante enablement).

## Dependencies on other modules

| Needs | Owner | State today | What this change does meanwhile |
|---|---|---|---|
| Analyte series, ranges, panels, PhenoAge engine | M02 | built, but nothing seeded; PhenoAge LOINC map is empty (Q79, `backend/core/phenoage_binding.py:42`) | reads them; states "not determinable" with the reason |
| Protocol versions, publication, therapies, intake events | M03, M04 | built (`backend/protocols/models.py:116-134`, `:154-167`, `:204-264`, `:374-413`) | derives intervention spans and the "taken" list on read |
| Adherence percentage, due and overdue measurements | M05 | not built | port; "not available yet" |
| Uncertainty conventions, n-of-1 read-outs | M06 | not built | reports slope, fit, points used and standard error only |
| Literature predictions, Outcome↔Biomarker link, AI narration | M07 | not built | port for the literature column; no narration |
| Safety rules (substance → marker), stateful alerts, escalation | M08 | not built | port; M09 supplies the sheet the escalation hands over |
| Cohort aggregation, population percentile, consent model | M12 | not built | ports; own minimal publication choice, fail closed |
| Assigned manager shown on the dashboard | M11 | not built | not in this change |
| Profile edit (date of birth, sex) | accounts (M00/M13) | fields exist, no write path (`backend/accounts/models.py:69-70`; `MeView` is read-only, `backend/accounts/views.py:86-88`) | sex/age-dependent views say what is missing |

In demo mode a port may return a recorded demo result through `demo_stub`
(`backend/demo/stubs.py:21-45`); outside demo mode a stubbed port raises, and the view reports the
port as not available. Every stub id resolves to a wiring task in `tasks.md` (TG-w), as the stub
inventory requires (`tools/demo/stubs.py:31-43`).

## Ecosystem scan

No scan exists for this module (`docs/ecosystem/` holds scans for M00–M04, x04 and x05 only), and a
change must cite its scan
(`openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:3-12`). The scan needs network
access, which this drafting lane did not have, so it is the first task (`tasks.md`, s0). Topics it
must cover, each with URL, licence, AGPL compatibility, last activity and decision, or `unknown`:

- (a) chart drawing: a hand-written SVG component versus a chart library; get-based uses Chart.js
  4.4.7 and five chart plugins, one of them the intervention timeline
  (`docs/getbased-reuse-analysis.md:24`, `:63`); get-based stays "learn-from" (Q283,
  `docs/QUESTIONS.md:473`);
- (b) PDF generation without a second service;
- (c) trend detection in get-based (`docs/getbased-reuse-analysis.md:61`) as a candidate cited
  source for trend rules, and published biological-variation data as another;
- (d) published reference distributions by sex and age (for M12's percentile);
- (e) the password-protected share of get-based (`docs/getbased-reuse-analysis.md:83`) as a design
  reference;
- (f) a FHIR document form for the sheet;
- (g) `LingSante-Pulse-1.0`: evaluate only, as ai02 asks for this module
  (`openspec/changes/ai02-lingsante-evaluation/proposal.md`, candidate use 5); nothing is enabled.

Until the scan exists, this change adds **no dependency** to `backend/pyproject.toml` or
`frontend/package.json`.

## Impact

- **New:** `backend/dashboards/` (models, services, ports, views, urls, migrations `0001`–`0004`),
  `openspec/contracts/m09/api.json`, `docs/contracts/m09.md`, `docs/api-dashboard.md`,
  `docs/ecosystem/m09-dashboards-doctor-view.md`, `docs/review/walkthrough-m09.md`, frontend pages
  `/dashboard`, `/dashboard/biomarkers/[code]`, `/dashboard/biomarkers/[code]/cohort`,
  `/dashboard/clocks`, `/dashboard/evidence`, `/dashboard/visibility`, `/doctor`,
  `/doctor/sheets/[id]`, `/share`, `/u`, `/u/biomarker`, their
  libraries, strings and tests.
- **Changed (small, named in `tasks.md`):** `backend/biohackit/settings.py` (app, throttle scopes),
  `backend/biohackit/api_urls.py` (three includes), `backend/biohackit/frontend_views.py:27-31`
  (three dynamic routes), `backend/accounts/views.py:175-180` (the erasure notice lists sheets and
  links), `backend/protocols/omop.py` (the start-date helper becomes public),
  `backend/core/result_ranges.py` and `backend/core/phenoage_binding.py` (batched variants, same
  behaviour), `backend/terminology/seed_loader.py` (entry path for sourced rows),
  `backend/demo/personas.py` and `backend/demo/load.py` (a registry of persona sections),
  `frontend/e2e/routes.json`, `frontend/src/lib/i18n.ts`, `frontend/src/content/user-guide.json`,
  `docs/ai-surfaces.md` (new "deterministic, not AI" rows), `docs/CONTRACTS.md`.
- **Not changed:** any stored lab, protocol or terminology row; the M02–M04 contracts; the bottom
  navigation (unless Fabio answers M09-Q17).
- **Privacy:** two new places hold health data: sheet snapshots (owner only, deleted with the
  account) and the anonymous sharing and public endpoints. Both are designed fail closed; see
  `design.md` section 8.
- **Traceability:** the 22 existing scenarios get tests, and the delta adds scenarios for the rules
  that make them implementable; counts are in `tasks.md`.

## Out of scope

- Computing a population percentile, a cohort aggregate, a z-score or a literature effect: owned by
  M12 and M07; this change only shows them through ports.
- A composite organ-system index or "organ age" (the project spec gives "rene: +0,3 anni" as an
  example, `docs/hackingbiology-project-spec.md:204`): no cited method is stored; see M09-Q21.
- Upload of measured clocks (epigenetic, glycation) and the Bortz clock: owned by
  `biomarkers-and-labs` (`openspec/specs/biomarkers-and-labs/spec.md:94-100`; Bortz is blocked by
  Q78, `docs/QUESTIONS.md:246`). This change displays whatever clock readings exist.
- AI narration and AI verdicts on tiles (M07); Web Push or e-mail for alerts (Q144).
- Calculated ratio markers as tiles or series: they are computed per report today
  (`backend/core/calculated_markers.py:133`); a later task can add them as series computed on read.
- The Evidence Badge of a public protocol page (`community-and-social`).
- Manager roster and "manager assigned" indication (M11).
- The daily-log screen, the wellness series and the measurement planner (M05); study overlays (M06).
- A server-rendered, crawler-readable public page ("indexable", s01 community delta
  `openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:51-61`): the static export
  renders in the browser; indexing is left to M12.
- A sharing link for the whole profile (the s01 text says "profile or doctor sheet"): the model
  allows it, the first build covers the doctor sheet; see M09-Q16.
- Genomic items: never shown publicly or on a shared sheet by this change, as in
  `backend/protocols/publication.py:174`.

## Decisions taken (defaults; Fabio may reverse)

Each is argued in `design.md` section 2 and asked in `QUESTIONS.md`.

| # | Decision | Default |
|---|---|---|
| D1 | Where the code lives | one new app `dashboards`; `core` is not grown further |
| D2 | Storage of computed views | none; computed on read; only sheet snapshots are stored |
| D3 | Groups | stored `OrganSystemPanel` rows with a cited source; one set serves "family" and "organ system"; none seeded (M09-Q1) |
| D4 | Reason a marker is monitored | derived from protocol `measures` and, later, M08 rules; never typed, never AI |
| D5 | Missing or unsourced input | explicit state with a reason code; no estimate |
| D6 | Headline delta | only with a cited uncertainty; else the coverage fallback (M09-Q3) |
| D7 | Clocks | listed one by one, never averaged; age in completed years (M09-Q4) |
| D8 | Measured versus derived numbers | a measured value may be shown with "uncertainty not reported"; a derived number needs an interval or is "not determinable" (M09-Q5) |
| D9 | Trend thresholds | stored rows with a cited source; none seeded; no rule, no trend; never fewer than three points (M09-Q6) |
| D10 | Doctor sheet | immutable snapshot of selected items, reviewed before sharing (M09-Q11) |
| D11 | PDF | print layout and the browser's "Save as PDF"; a PDF library only after approval (M09-Q12) |
| D12 | Sharing link | token in the URL fragment, only hashes stored, password generated by the system, mandatory expiry, revocable, no address stored (M09-Q8 to Q10, Q13) |
| D13 | Public dashboard | nothing public before an explicit, logged choice; confirmed results only; per-marker withholding; no date of birth (M09-Q14, Q15) |
| D14 | Charts | hand-written SVG, no dependency, table alternative always present (M09-Q18) |
| D15 | Words | fixed translated templates; the API returns codes; EN complete, IT and ZH fall back to EN and are marked `lang="en"` as on the other pages (Q86, `docs/QUESTIONS.md:260`; M09-Q19) |
| D16 | Results used, by audience | owner: all but retracted and disputed; sheet: the same, labelled; public: confirmed only |
| D17 | Upstream modules | typed ports; `demo_stub` only in demo mode; one wiring task per module |
| D18 | Navigation | `/dashboard` linked from `/more` and `/today`; the bottom bar is not changed by default (M09-Q17) |
| D19 | Addresses | codes and ids in the path, as on the existing pages; the public dashboard takes the username as a query parameter, because a username may end in `.txt` (M09-Q17) |
