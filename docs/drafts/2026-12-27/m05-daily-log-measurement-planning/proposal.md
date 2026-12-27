# M05 Daily Log and Adherence, Measurement Planning — OpenSpec Change Proposal (DRAFT)

**Status:** DRAFT, 2026-12-27. Written by a static drafting lane: repository files were read; no test, build, server, network call or git command was run. Every statement about the code cites `path:line`.
**Target change id:** `m05-daily-log-measurement-planning`, to live in `openspec/changes/m05-daily-log-measurement-planning/` once accepted (x05 task c05, `openspec/changes/x05-product-walkthrough/tasks.md:30`).
**Roadmap row:** 5, "Daily log & adherence, measurement planning", status `todo` (`docs/ROADMAP.md:32`).
**Capabilities in scope:** `daily-log-and-adherence`, `measurement-planning`.
**Module issue:** none found for M05 in `docs/tickets/`. One ticket per work item must be opened before each task starts and cited by its commits (project rule of 2026-12-13).
**Replaces:** the partial skeleton `docs/drafts/2026-12-20/m05-daily-log-measurement-planning/` (its findings are kept and extended here).
**Companion files:** `design.md` (decisions, data model, API, pages, privacy, migration, risks), `tasks.md`, `specs/daily-log-and-adherence/spec.md`, `specs/measurement-planning/spec.md`, `QUESTIONS.md`.

## Why

The two capabilities are specified but only their edges are built.

What the specifications ask:

- `daily-log-and-adherence`, main spec, four requirements: a daily check-off with dose and slot already resolved, four adherence states with daily and cumulative adherence, a daily wellness check, adherence made available to analytics (`openspec/specs/daily-log-and-adherence/spec.md:9-38`).
- The M04 delta on the same capability: one stored name per state, set only by the user; the intake export; in-app reminders (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md:3-75`).
- The s01 delta: reminders for an intake due, a measurement coming due and a stock about to run out (`openspec/changes/s01-spec-discovery/specs/daily-log-and-adherence/spec.md:3-13`).
- `measurement-planning`, main spec, five requirements: a computed panel, phase-dependent cadence, pooling into one draw, Overdue as a safety signal that pauses with the protocol, and calendar, year and table views with the Study timeline overlaid (`openspec/specs/measurement-planning/spec.md:9-49`).
- The s01 delta: a lab request generated from a pooled draw, and appointments that are closed by the recorded result (`openspec/changes/s01-spec-discovery/specs/measurement-planning/spec.md:3-20`).
- Four scenarios of other capabilities end with a clause that only a calendar can satisfy: pill schedule on the calendar (`openspec/specs/pills-management/spec.md:48-54`), exercise on the weekly plan (`openspec/specs/exercise-reporting/spec.md:32-37`), therapy session on the calendar (`openspec/specs/therapeutics-management/spec.md:32-37`), eating window on the calendar (`openspec/specs/nutrition-management/spec.md:20-23`). They were left uncovered on purpose until M05 (Q163, `docs/QUESTIONS.md:417`; Q377, `docs/QUESTIONS.md:509`; Q455, `docs/QUESTIONS.md:519`).
- The Today screen must list measurements, and the Today read leaves them out "until M05 exists" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:4`, `:41`; `backend/protocols/today.py:6`).
- `protocols` asks that Overdue pauses with a Paused protocol (`openspec/specs/protocols/spec.md:87-90`), and M03 left "measurements bound to the version in effect" and "the Paused overdue effect" waiting for "a measurement-planning link" (`openspec/changes/m03-interventions-protocols/tasks.md:29`).

What the code already provides:

- Stored intake events with the four states, set only by the owner (`backend/protocols/models.py:195-264`, `backend/protocols/intake.py:91-110`).
- A read-only daily intake list with dose and slot from the version snapshot (`backend/protocols/daily_schedule.py:71-86`), the Today list of intakes, therapy sessions and exercise sessions (`backend/protocols/today.py:74-83`), and one-call marking (`backend/protocols/daily_log_views.py:60-91`).
- The pages `/today` and `/intakes` (`frontend/src/app/today/page.tsx:75-160`, `frontend/src/app/intakes/page.tsx:18-88`).
- A typed cadence with a pure due-date function (`backend/core/cadence.py:101-126`).
- Therapy sessions, exercise sessions and nutrition days, each logged by an explicit owner action (`backend/protocols/therapy.py:266-278`, `backend/protocols/exercise.py:187-214`, `backend/protocols/nutrition.py:156-179`).
- The protocol `measures` facet: a LOINC code and a purpose `efficacy | safety | baseline` (`backend/protocols/facets.py:12`, `:214-225`).
- Immutable protocol versions whose snapshot holds the state, so the Active and Paused history can be read back (`backend/protocols/services.py:31`, `:126-158`).
- The exposure start rule for an intervention (`backend/protocols/omop.py:43-70`).
- Lab results with a collection date and a validation state (`backend/core/models.py:293-345`), organ-system panels as cited rows with none seeded (`backend/core/models.py:553-572`), and the three range tables as structure only (`backend/terminology/models.py:176-195`).

What is missing (each point was checked in the code):

1. **Nothing makes an intake due.** `generate_intake_events` is defined at `backend/protocols/intake.py:26` and is called only from tests (no caller under `backend/` outside `backend/tests/`). A protocol intervention has a free-text `schedule` and no typed cadence (`backend/protocols/facets.py:164-173`; Q162, `docs/QUESTIONS.md:415`). A user who activates a protocol therefore sees an empty daily log.
2. **No adherence figure exists.** No code computes a daily or cumulative adherence, and nutrition days feed nothing (Q451, `docs/QUESTIONS.md:511`).
3. **No wellness check exists**: no model, endpoint or page (no match for "wellness" under `backend/` or `frontend/src/`).
4. **No planner entity exists**: no Safety Core, no safety rule with a cadence, no pre-analytic requirement, no plan, no draw, no appointment, no calendar. The substance catalog stores no safety marker (`backend/substances/models.py:19-41`; follow-up noted at `openspec/changes/m03-interventions-protocols/tasks.md:9`).
5. **An intervention is not linked to the catalog.** It has a name as text and, optionally, a product (`backend/protocols/facets.py:164-186`; Q1448, `docs/QUESTIONS.md:681`). A safety rule keyed by substance cannot find it.
6. **An intervention has no phase.** The main spec asks for a denser cadence "during initiation/titration" (`openspec/specs/measurement-planning/spec.md:17-22`); nothing stores a phase.
7. **The demo cannot show any of this today.** No demo dataset is committed (`docs/DEMO-DATA.md:8-15`), and a demo protocol is a Draft without a version (Q1445 to Q1447, `docs/QUESTIONS.md:675-679`), so it has no due intake and no active intervention for a planner.

## What changes

### Daily log and adherence

- **What is due is computed from the protocol versions, and only marks are stored.** A pure function gives the intakes due on a day from the version in effect on that day and the typed cadence of each intervention. A row is stored when the owner first marks an occurrence; a pending occurrence has no row. The same day and the same versions always give the same list, whenever the question is asked. This replaces the M04 working assumption that pending events are stored rows (question M05-Q1 in `QUESTIONS.md`; design decision D1 and D2).
- **Typed keys on a protocol intervention.** Optional keys, written only when set: `cadence` (the typed cadence of `backend/core/cadence.py`, with an optional first day), `substance_id` (a catalog substance) and `phase` (`initiation | titration | maintenance`). An intervention without a cadence is never due; the daily log lists it as "no typed schedule" instead of dropping it silently. A measure can carry the owner's own interval in days and can be declared optional.
- **One protocol timeline.** A pure module answers "which version was in effect on this date" and "on which days was this protocol active". The daily log, the planner and the M03 binding of measurements to versions use the same function.
- **Adherence is counts first, then one fraction.** For a day or a period and for one kind of event the system returns the number done, partial, skipped, missed and not marked, and the fraction "taken as planned among the marked ones". An event that is not marked is never counted as taken or missed (Q150, `docs/QUESTIONS.md:391`); it is reported apart. No fraction is shown when nothing is marked. Kinds (intakes, therapy sessions, exercise sessions, nutrition days) are never mixed into one figure. No threshold, weight or minimum count is set in this change.
- **Wellness check.** One optional entry per day: mood, energy and sleep quality on the 1 to 5 scale of the main spec, the sleep duration of the night before, and a free note. Any part may be left empty. The note is never published by any code of this change.
- **History as a table**: one row per day with the counts, the fraction and the wellness values.
- **Reminders stay in the app** (Q144, `docs/QUESTIONS.md:378`). The Today read gains measurement items (coming due, overdue, today's appointment) and a count summary. No push message and no e-mail is sent.
- **Marks can be corrected and cleared** by the owner, with the same explicit-action rule as today.

### Measurement planning

- **The panel is computed on read and never stored.** Sources, in the order of the main spec: approved Safety Core items; approved safety rules of the substances linked to the interventions of the active protocol versions; the measures the owner declared in the protocol; optional deep-dives the owner declared. Every marker carries every reason it is in the panel, with the source of each rule.
- **Safety rules and the Safety Core are cited, reviewed reference rows. None is seeded by this change.** A rule says: for this substance, measure this analyte, for this stated reason, at this interval in this phase, from this source. A row counts only after a named curator approved it; a proposal changes nothing (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-29`). A cadence number can only come from the cited source.
- **Fail loudly.** The planner lists what it could not evaluate: an intervention not linked to a catalog substance, a marker with no cited cadence, a measure whose LOINC code is not in the analyte registry. A safety view of a partly understood protocol must not look complete (principle 6, `docs/hackingbiology-project-spec.md:124`).
- **Phase-dependent cadence.** The phase is declared by the owner on the intervention and is versioned with the protocol. The planner applies the interval the rule gives for that phase. With no cited interval there is no due date, and the marker is shown as "to measure, timing not known".
- **Due and Overdue.** The due date of an analyte is the date of its last valid result plus the interval, or the day the requirement started when no result exists. Overdue counts only the days on which the responsible protocol was active, so a Paused protocol stops the count (`openspec/specs/measurement-planning/spec.md:40-42`). The Overdue sentence is built by code from a fixed, translated template: no AI writes it.
- **Pooling.** Analytes of the same collection type that fall due within the owner's chosen horizon are proposed as one draw on the earliest due date of the group, so pooling never makes a test late. Pre-analytic requirements (fasting, time of day, wash-out) are cited reference rows; requirements that cannot hold together split the draw, and the split names the reason. The method is deterministic.
- **Lab request.** A printable list made from a proposed draw or an appointment: analyte names, LOINC codes, preparation. It names no laboratory, brand or price and says that it is a personal list, not a medical order.
- **Appointments.** The owner records a date and a place for a set of planned analytes. The appointment is closed when a lab report is recorded for it, by an explicit link; a date is never used to guess the link.
- **Views.** A month calendar, a year view and a table, filtered by type and status. The calendar also shows the day's intake count, therapy sessions, exercise sessions and the eating window, which completes the four calendar clauses listed above. The table holds everything the calendar shows and is the accessible equivalent. Study timepoints enter through a small plan-source interface that M06 fills.
- **Settings.** The pooling horizon and the reminder lead time are the owner's own choices; with nothing chosen both are zero (same day only).

### Shared rules

- **No AI in this module.** Every number, date, status and sentence comes from deterministic code. The AI surfaces map gains rows under "Deterministic, not AI" (`docs/ai-surfaces.md`).
- **No dependency is added.** No calendar component, recurrence library, solver or push library is installed by this change.
- **Self-contained runtime.** No broker, no scheduled job and no new process: nothing in this change needs the process to be running at a given time (x04; `docs/ROADMAP.md:21`).
- **Contracts.** A new `openspec/contracts/m05/api.json` describes the new routes. Every schema states `x-mapping: none` unless a repository document states its FHIR or OMOP mapping; candidate mappings are questions, not assumptions (see `design.md`, "API").
- **Accessibility and languages.** Every page passes the mobile gate (320, 375 and 768 CSS px; x03), WCAG 2.2 AA, and takes its texts from the language catalogue with English first.

## Impact

- **Specs:** deltas for the two capabilities in this directory. Three sentences in other open changes must be edited in the same commit as the spec task, because they describe the situation before M05: "Planned measurements SHALL be left out until M05 exists" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:4`), "the event is stored without a state" (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md:8`), and the rule on persona values, which gains one sentence on generated interaction records (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:41`). The exact edits are in `design.md`, section 11.
- **Backend, existing app `protocols`:** new pure modules for the timeline and the due intakes; optional keys on an intervention (`cadence`, `cadence_start`, `substance_id`, `phase`) and on a measure (`interval_days`, `optional`) in `backend/protocols/facets.py`; the intake read rebuilt on the pure due list; a mark and clear route keyed by protocol, version, intervention, date and occurrence; one index migration. The model `IntakeEvent` keeps its columns. `generate_intake_events`, which no production code calls, is removed.
- **Backend, existing apps `substances` and `terminology`:** one new model, `SafetyRule`, on an abstract base for cited and approved reference rows; one migration.
- **Backend, two new apps:** `dailylog` (wellness check, adherence, history) and `planning` (Safety Core items, pre-analytic requirements, the pure planning engine, appointments, settings, calendar). The Today read stays in `protocols` and gets a small registry through which `planning` adds its measurement items. Both are added to `INSTALLED_APPS` (`backend/biohackit/settings.py:49-74`), to `backend/biohackit/api_urls.py:13-22` and to the strict typing list.
- **Frontend:** `/today` and `/intakes` updated; new pages for the wellness check, the history, the planner table, the calendar, the year view, the proposed draws with the lab request, the appointments and the planner settings; new fields in the protocol form; new string groups in `frontend/src/lib/i18n.ts`; new routes in the mobile gate list (`frontend/e2e/routes.json`).
- **Contracts and docs:** a new `openspec/contracts/m05/api.json` for the routes of the two new apps, with `docs/contracts/m05.md`; edits to `openspec/contracts/m03/api.json` (intervention and measure keys, the safety-rules route) and to `openspec/contracts/m04/api.json` (intake and Today schemas, the mark route); `docs/api-daily-log.md`, a new `docs/api-planner.md`, `docs/user-guide.md`, `docs/ai-surfaces.md`, `docs/CHANGELOG.md`.
- **Reference data:** the seed loader (`backend/terminology/seed_loader.py`) learns three row kinds. No seed file is committed by this change.
- **Demo:** `load_demo` learns to activate the personas' protocols, to give their interventions a typed cadence and a catalog link, and to generate their daily-log records by a documented rule. The demo of this module depends on decisions that are still open (below).
- **Other modules:** M06 (studies) gets the adherence service and the plan-source interface; M08 (safety guardrails) extends `SafetyRule`; M09 (dashboards) reads the wellness series and the adherence summary; M11 supplies restock reminders; M12 applies its own declared rule to the adherence figures.

## What blocks a complete demo

The frozen rule says a feature is done only when coherent demo data show it (`docs/ROADMAP.md:50-53`). Four open points stand between this change and that state. Each is a question with a recommended default in `QUESTIONS.md`.

| Blocker | Why it blocks | Question |
|---|---|---|
| No demo dataset is committed (`docs/DEMO-DATA.md:8-15`; x05 b3a2) | no lab result, so no "last measured" date and no closed appointment | already Q1395 and Q1396 (`docs/QUESTIONS.md:688-690`) |
| A demo protocol is a Draft with no level and no version (Q1445, Q1446) | nothing is due and no intervention is active | M05-Q12 |
| No cited source for the Safety Core, for a safety rule with its cadence, or for a pre-analytic requirement | the planner has nothing to compute the safety part from; a demo rule may not be invented | M05-Q8, M05-Q9 |
| No rule says how demo marks and wellness entries are produced | a mark is neither a posted value nor a sample of a distribution, the only two kinds of persona value the demo rules know (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:41`) | M05-Q13 |

Until they are answered, the tasks build everything on fixtures in tests, and the demo tasks are marked blocked.

## Out of scope

- Web Push and e-mail reminders (x03 TG-h; Q144, Q505).
- The offline queue for marks (x03 TG-f). The new mark routes are idempotent, so that queue can replay them.
- Restock reminders and stock (M11, `procurement-and-inventory`); the Today summary leaves a place for them.
- Alerts on measured values, the mandatory baseline before activation, the dose check and interactions (M08). This change delivers only the monitoring part of a safety rule.
- Proposing efficacy markers from the evidence layer (M07), and the Accept-All block of the protocol builder (`openspec/specs/protocols/spec.md:17-20`), which needs M07 and M08.
- Study timepoints and their batteries (M06). This change delivers the interface and the overlay.
- Dashboards and charts of the wellness series and of adherence (M09). This change delivers the series and a table.
- Any public view, open-data export or cohort weighting of adherence, wellness or planner data (M09, M12). Everything here is owner-only.
- Booking with a laboratory, laboratory prices, and a calendar file export (`.ics`).
- Cycle patterns that the typed cadence cannot express, for example "days 1 to 3 of each month" (`openspec/specs/domain-model/spec.md:38-44`). See M05-Q4.
- FHIR and OMOP export of wellness checks, adherence, plans, requests and appointments. No mapping is stated in the repository; the candidates are listed as questions.
- A profile time zone. Dates are the owner's calendar dates as sent by the app, as in M04 (Q454, `docs/QUESTIONS.md:517`). See M05-Q6.

## Ecosystem scan

The x01 rule asks for a scan before a module's change is written (`docs/ecosystem/README.md:7-15`). No `docs/ecosystem/m05-*.md` exists, and this lane may not fetch anything, so the scan is task a1 in `tasks.md` and nothing here states a fact about an external project from memory.

What earlier scans already decided and this change reuses without restating:

- The typed cadence follows get-based's schedule shape and adds no recurrence library; python-dateutil and icalendar are "learn-from only" (`docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:47-63`, `:203`).
- pywebpush is "learn-from only" until the reminder channel is decided (`docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:65-72`).
- OR-Tools and python-constraint2 are not installed (Q140, `docs/QUESTIONS.md:370`). The pooling method of this change is a plain deterministic method written in the repository, as M04 did for the slot allocation.
- FHIR PlanDefinition and CarePlan were read as export targets for a protocol, not as storage (`docs/ecosystem/m03-interventions-protocols.md:77`).

What the scan must cover is listed in task a1.

## Scientific-data policy

This change writes no reference range, dose, cadence, interval, threshold, fasting duration, wash-out period, adherence threshold, weight or code. Where a number is needed it comes from one of three places: a cited reference row entered by a curator, a value the owner declares for their own plan, or an engineering bound that an existing repository file already uses and that is quoted with its path. The scale "1 to 5" of the wellness check is quoted from `openspec/specs/daily-log-and-adherence/spec.md:26`. The adherence figures "35%" and "95%" appear only as the example of the main spec scenario (`openspec/specs/daily-log-and-adherence/spec.md:36-38`). This change seeds nothing.

## Decisions taken (defaults; Fabio may reverse)

The full reasoning and the alternatives are in `design.md`. The questions are in `QUESTIONS.md`.

| # | Decision | Default | Question |
|---|---|---|---|
| D1 | What is due | computed from immutable protocol versions by a pure function | M05-Q1 |
| D2 | What is stored | only marks; a pending intake has no row; existing rows stay valid | M05-Q1 |
| D3 | Typed keys on protocol items | optional `cadence` (with an optional first day), `substance_id`, `phase` on an intervention; optional `interval_days`, `optional` on a measure; no cadence means never due, and listed | M05-Q2, M05-Q3, M05-Q4, M05-Q24 |
| D4 | One protocol timeline | the version in effect on a day is the latest one whose effective day is on or before it; nothing is due before `tracked_since` or while not Active | M05-Q6 |
| D5 | Adherence | counts per state; fraction = done among marked; not marked is reported apart; per kind; none when nothing is marked | M05-Q5, M05-Q15, M05-Q16, M05-Q22 |
| D6 | Wellness check | one per day, any part optional, sleep stored in whole minutes, note never published | M05-Q7 |
| D7 | Reminders | in the app only | (Q144) |
| D8 | Safety rule | one model in the substance catalog with its monitoring fields; M08 extends it; none seeded | M05-Q8, M05-Q25 |
| D9 | Reference rows | cited, used only after a named curator approved them; one rule for a substance and an analyte | M05-Q9, M05-Q17 |
| D10 | Plan | computed on read for a stated day, never stored; only appointments and settings are stored | — |
| D11 | Phase, due date, Overdue | phase declared by the owner and versioned; due = last valid result plus the cited interval; Overdue counts only active days; a fixed translated template | M05-Q3, M05-Q10, M05-Q23 |
| D12 | Pooling | same collection type, earliest due date, never later; horizon chosen by the owner, zero when not chosen | M05-Q11 |
| D13 | Appointment and lab request | an appointment is closed by an explicit link to a lab report; the request is a printable personal list | M05-Q18 |
| D14 | Views and plan sources | table, month calendar, year view; other modules add dated items through one interface | M05-Q26, M05-Q27 |
| D15 | Gaps | what could not be evaluated is listed first | — |
| D16 | Sentences | a code with parameters and an English text; built by code, never by AI | — |
| D17 | Apps | two new apps, `dailylog` and `planning`; no new dependency | — |
| D18 | Bounds | existing constants are reused; no new number | M05-Q20 |
| — | Mappings (`design.md` 4.3) | `x-mapping: none` unless a repository document states one | M05-Q14 |
| — | Privacy (`design.md` 7) | owner-only; the note and the place are never public | M05-Q21 |
| — | Demo (`design.md` 9) | daily-log records of the personas are generated by a documented rule at load time, belong to demo users and are never attributed to a post | M05-Q12, M05-Q13 |
