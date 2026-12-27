# M05 Tasks (DRAFT)

Change: `m05-daily-log-measurement-planning`. Design: `design.md` (decisions D1 to D19). Questions: `QUESTIONS.md` (`M05-Q…`).

How to read this file:

- Groups are in dependency order. One task is one implementer session (about 60 tool calls) and lands as **one commit with one run of the gates**. The gates are the scarce resource on this host (the backend suite takes about ten minutes a run and the gate slots are shared, `docs/STATE.md:10`), so a task is never split into several pushes and analysis or spec tasks touch no code.
- Every task has a ticket before it starts and its commit cites it (project rule of 2026-12-13).
- "Scenarios" are the ids a test of the task declares with `scenario: <capability>::<slug>` (`tools/trace/matrix.py`). An id without a capability prefix belongs to the capability named at the start of the list.
- "Demo" names the demo records that show the feature and the task that produces them. A feature without them is not done (`docs/ROADMAP.md:50-53`).
- Test data: fixtures use fictitious substances, test-only analyte codes and arbitrary intervals that are marked as test data in the test file, as M04 did for units (Q207, `docs/QUESTIONS.md:485`). No fixture value is ever copied into a seed, a default or a document.
- No task adds a dependency, seeds a reference row, or writes a clinical number. A task that would need one stops and records a question.
- Mapping to x05 (`openspec/changes/x05-product-walkthrough/tasks.md:29-53`): c05 = a2; d05 = TG-b; e-m05 = TG-c to TG-l; f-m05 = l5; g1 = z1.

Lanes: after c1 and c2, the daily log (TG-d, TG-e, TG-f) and the planner (TG-g, TG-h, TG-i) touch different files and can run side by side. Shared files that two lanes must not edit at the same time: `backend/biohackit/settings.py`, `backend/biohackit/api_urls.py`, `tools/mypy/strict_apps.txt` (so e1 and g2, which create the two apps, do not run together), `frontend/src/lib/i18n.ts` (each task appends its own string group at the end), `frontend/e2e/routes.json`, `openspec/contracts/m05/api.json` and the `PENDING` list of `backend/tests/test_contract_m05.py`.

## TG-a — Ecosystem scan and spec (x05 c05)

- [ ] a1 (analysis) Ecosystem scan `docs/ecosystem/m05-daily-log-measurement-planning.md`, in the entry format of `docs/ecosystem/README.md:28-42`. Every fact is fetched on the day; what cannot be fetched is `unknown`.
  - Cover: (a) the FHIR R4 pages of the candidate export targets named in `design.md` section 4.3 (Observation, CarePlan, PlanDefinition, ServiceRequest, Appointment), with the licence statement recorded as Fabio's answer on Q55 asks (`docs/QUESTIONS.md:566`); (b) the OMOP CDM tables that could hold a wellness check, at the CDM tag `docs/omop/` already cites; (c) open-source projects with a measurement planner, an adherence log or a daily wellness log, found from the landscape dataset (`data/landscape/`, nodes `measurement-scheduling` and `adherence-tracking`) and read at their source; (d) get-based at its pinned commit (`docs/ecosystem/getbased-archive-format.md`) for any retest schedule or journal component; (e) the entries the M04 scan already holds for recurrence, calendar files and push (`docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:45-72`), re-cited and not re-decided; (f) published wellness questionnaires, only to record their licence before any wording is considered.
  - Output: the scan, a line per decision, give-back ideas in `docs/ecosystem/GIVEBACK.md`, and the page data regenerated (`tools/ecosystem/export_page_data.py`).
  - Tests: `backend/tests/test_ecosystem_docs.py`, `backend/tests/test_ecosystem_page_data.py`.
  - Demo: none (no feature).

- [ ] a2 (spec) Put this change in place.
  - Move `proposal.md`, `design.md`, `tasks.md` and `specs/` to `openspec/changes/m05-daily-log-measurement-planning/`; link the scan of a1 from the proposal.
  - Append the questions of `QUESTIONS.md` to `docs/QUESTIONS.md` with final numbers and replace every `M05-Q…` id in the change.
  - Edit the three sentences listed in `design.md` section 11 (x03 delta line 4, M04 delta line 8, x05 delta line 41).
  - Set roadmap row 5 to "spec written" (`docs/ROADMAP.md:32`); tick c05 (`openspec/changes/x05-product-walkthrough/tasks.md:30`).
  - Open the module ticket and one ticket per task group.
  - Tests: the OpenSpec validation gate (`tools/openspec/validate_gate.py`); `tools/trace/matrix.py --write` lists the new scenario ids; `backend/tests/test_openspec_validate_gate.py`.
  - Demo: none.

## TG-b — Contract (x05 d05)

- [ ] b1 (spec) Contract of the new daily-log routes: `openspec/contracts/m05/api.json` with routes 5 to 8 of `design.md` section 4.1 and their schemas (`WellnessCheck`, `WellnessSeries`, `AdherenceCounts`, `AdherenceSummary`, `HistoryDay`, `History`, `Sentence`, `Refusal`), every schema `x-mapping: none`. Routes 1 to 4 belong to the M04 contract and the safety-rules route to the M03 contract (a route is described in the contract of the URL file it lives in, `design.md` section 4.3); the code tasks d2, d3, i5 and g1 edit those files.
  - Also: `docs/contracts/m05.md` (what is described, statuses, why no mapping), a row in `docs/CONTRACTS.md:14-24`.
  - Tests: `backend/tests/test_contract_m05.py` with the contract check, the route comparison in both directions, and a `PENDING` list that names every route not built yet (the pattern of `docs/QUESTIONS.md:767`); `tools/contracts/check.py`.
  - Depends on: a2. Demo: none.

- [ ] b2 (spec) Contract of the planner routes: routes 9 to 20 in the same file, with `Plan`, `PlanItem`, `PlanReason`, `PlanGap`, `Draw`, `LabRequest`, `LabRequestAnalyte`, `Requirement`, `Appointment`, `AppointmentCoverage`, `PlannerSettings`, `Calendar`, `CalendarDay`, `YearView`, `SafetyCoreItem`, `Source`; every `loinc_code` coded with `http://loinc.org` (`backend/core/fhir.py:19`).
  - Also: the mapping table of `design.md` section 4.3 copied into `docs/contracts/m05.md`, with the candidates marked "not read yet"; a test that fails if an `x-fhir` or `x-omop` key appears without a change of that test.
  - Depends on: b1. Demo: none.

## TG-c — Protocol timeline and typed keys (no behaviour change yet)

- [ ] c1 (code) The timeline: new `backend/protocols/timeline.py` with `effective_day`, `version_on`, `is_active_on`, `segments`, `active_day_count`, `run_start` (the body of `_start_date`, `backend/protocols/omop.py:43-70`, moved here; `omop.py` imports it), `exposure_start` and `active_days_of`. Pure: no write, no clock; the day is always an argument.
  - Tests: `backend/tests/test_protocol_timeline.py` (versions on different days, two on one day, `in_effect_since` before and after creation, pause and resume, completed, Draft, exposure across a dose change); `backend/tests/test_protocols_omop.py` still passes unchanged.
  - Scenarios: `measurement-planning::version-in-effect-on-a-date`, `::two-versions-on-one-day`.
  - Also: add the module and its test to `tools/mutmut/targets.txt` (Q42, `docs/QUESTIONS.md:131`).
  - Demo: the version history of the three personas' protocols (l1).

- [ ] c2 (code) Typed keys on protocol items (D3): `backend/protocols/facets.py` (`cadence`, `cadence_start`, `substance_id`, `phase` on an intervention; `interval_days`, `optional` on a measure), the existence check of `substance_id` in `backend/protocols/services.py`, the new keys in `backend/protocols/diffing.py`, the fork rule in `backend/protocols/forking.py` (keeps `cadence` and `substance_id`, drops `phase` and `cadence_start`), the public view in `backend/protocols/publication.py` (hides `cadence_start`).
  - Also: `openspec/contracts/m03/api.json` (`Intervention`, `StoredIntervention`, `PublicIntervention`, `Measure`), `docs/api-protocols.md`.
  - Tests: `backend/tests/test_protocol_typed_keys.py`; `backend/tests/test_contract_m03_protocols.py`; `backend/tests/test_protocol_fork.py` and `test_protocol_publication.py` additions.
  - Scenarios: `daily-log-and-adherence::cadence-saved-with-the-protocol`, `::a-wrong-cadence-is-refused`, `::a-cadence-change-is-a-new-version`; `measurement-planning::a-phase-change-is-a-versioned-change` (the versioning half; the due-date half is h2).
  - Demo: the typed cadence, link and phase of the personas' interventions (l1).

- [ ] c3 (code) Protocol form, part 1, the typed schedule: `frontend/src/lib/protocol-form.ts` (the new keys become form fields; a key the form has no field for is carried over unchanged, as `KEPT` does today, `:26`), `frontend/src/components/ProtocolForm.tsx` (mode, times a day, days of the week or interval, optional first day; shown on demand so the form stays short), `frontend/src/components/ProtocolDetail.tsx` (shows the typed schedule in words), `protocolStrings` in `frontend/src/lib/i18n.ts`.
  - Tests: `frontend/src/__tests__/protocol-builder.test.tsx` with axe; `frontend/e2e/protocols-builder.spec.ts`; the mobile gate.
  - Depends on: c2. Demo: the personas' protocol pages (l1).

- [ ] c4 (code) Protocol form, part 2: the catalog link (a picker over `GET /api/substances/`, nothing preselected), the phase (three named choices and "not declared"), and on a measure the interval in days and "optional".
  - Files: the same as c3, plus `frontend/src/lib/substances.ts`.
  - Tests: `frontend/src/__tests__/protocol-builder.test.tsx` additions with axe.
  - Depends on: c3. Demo: as c3.

## TG-d — Due intakes and marks

- [ ] d1 (code) The due list (D1): new `backend/protocols/due.py` with `due_intakes(owner, first, last)` (a generator of occurrences: protocol, version number, intervention key, day, index), `count_due`, and `unscheduled(owner, day)`. Built on c1 and `backend/core/cadence.py:118-126`; long ranges are walked in windows of at most `MAX_WINDOW_DAYS`.
  - Tests: `backend/tests/test_due_intakes.py`: follows the version in effect; nothing before the first tracked day; nothing while paused, completed or Draft; two reads give the same list; a regimen of 130 intakes a day over a year is counted with a number of queries that does not grow with the number of intakes (`openspec/specs/pills-management/spec.md:40-46`).
  - Scenarios: `daily-log-and-adherence::due-intakes-follow-the-version-in-effect`, `::nothing-is-due-while-the-protocol-is-not-active`, `::same-day-same-list`.
  - Also: `tools/mutmut/targets.txt`.
  - Depends on: c1, c2. Demo: the personas' due intakes (l1).

- [ ] d2 (code) Marks by natural key (D2): in `backend/protocols/intake.py` add `occurrence_of`, `mark_intake` (creates the row at the first mark and then calls `set_intake_state`, `:91-110`) and `clear_intake`; route 4 in `backend/protocols/daily_log_views.py` and `daily_log_urls.py`; one migration with the two indexes of `design.md` section 3.1.
  - Also: route 4 with `IntakeOccurrence` and `IntakeMark` in `openspec/contracts/m04/api.json`; `docs/contracts/m04.md`.
  - Tests: `backend/tests/test_intake_marks.py` (first mark stores one row; a second mark changes it; clear deletes it; not due is `404`; day bounds; another user's protocol is `404`; a mark under an earlier version of the day is kept; text with a NUL or an unencodable character is `400`); `backend/tests/test_contract_m04.py` for route 4.
  - Scenarios: `daily-log-and-adherence::first-mark-stores-the-event`, `::clearing-a-mark-makes-the-intake-pending-again`, `::an-intake-that-is-not-due-cannot-be-marked`, `::a-day-that-has-not-come-cannot-be-marked`, `::a-day-before-tracking-began-cannot-be-marked`, `::a-mark-made-before-a-plan-change-is-kept`.
  - Depends on: d1. Demo: the personas' marks (l2).

- [ ] d3 (code) The reads on the due list: `backend/protocols/daily_schedule.py` builds its rows from d1 plus the stored marks and adds `unscheduled`; `backend/protocols/today.py` gives intake items a `key`, a nullable `id` and `mark_method`; `generate_intake_events` is removed (`backend/protocols/intake.py:26-62`).
  - Also: `openspec/contracts/m04/api.json` (`Intake`, Today schemas), `docs/api-daily-log.md`, `docs/contracts/m04.md`.
  - Tests: rewritten to declare a typed cadence in the protocol instead of generating rows: `backend/tests/test_daily_intake_schedule.py`, `test_intake_events.py`, `test_today_api.py`, `test_intake_export.py`, `test_contract_m04.py`.
  - Scenarios: `daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped` (the API half), `::intake-reminder` (s01); the M04 ids `::intake-reminder-appears-in-the-app` and `::a-pending-event-has-no-state` keep a test; `mobile-experience::due-items-are-listed-and-marked-in-one-tap` keeps its test.
  - Depends on: d2. Demo: as d1.

- [ ] d4 (code) The pages on natural keys: `frontend/src/lib/intakes.ts` and `frontend/src/lib/today.ts` (a row is named by `key`; the mark goes to `mark_url` with `mark_method`), `frontend/src/app/intakes/page.tsx` and `IntakeRow.tsx` (a "Clear" action; the notice for interventions with no typed schedule; the label "marked before the plan changed"), `frontend/src/app/today/page.tsx`.
  - Tests: `frontend/src/__tests__/intakes.test.tsx`, `today.test.tsx` with axe; `frontend/e2e/fixtures/intakes.json`; the mobile gate.
  - Scenarios: `daily-log-and-adherence::one-tap-logging` (keeps its test), `::an-intervention-without-a-typed-schedule-is-listed-not-dropped` (the page half), `::a-state-is-not-shown-by-colour-alone`.
  - Depends on: d3. Demo: the check-off of each persona on a day of the generated log (l2).

## TG-e — Adherence

- [ ] e1 (code) The app and the intake adherence (D5): new `backend/dailylog/` (`apps.py`, `urls.py`, `adherence.py`), added to `INSTALLED_APPS` (`backend/biohackit/settings.py:49-74`), to `backend/biohackit/api_urls.py:13-22` under `daily-log/`, to `tools/mypy/strict_apps.txt`, and the rate scopes `daily_adherence` and `daily_wellness`. `adherence.py`: counts, fraction and whole-number percent for intakes of a period, of one protocol, and by day; the due list is streamed, never held in memory.
  - Tests: `backend/tests/test_adherence_intakes.py`: the counts of the spec scenario; not marked is not counted; nothing marked gives no fraction; a protocol and a period; two computations agree; the two contributions of the main-spec scenario (35% and 95%, `openspec/specs/daily-log-and-adherence/spec.md:36-38`) are both returned with their counts, and no rule excludes either here.
  - Scenarios: `daily-log-and-adherence::daily-adherence-shows-its-counts`, `::an-intake-that-is-not-marked-is-not-counted`, `::no-marked-intake-no-percentage`, `::cumulative-adherence-over-a-period`, `::intentional-skip-is-distinct-from-forgotten`, `::35-adherence-flagged`, `::adherence-of-a-period-is-reproducible`.
  - Also: `tools/mutmut/targets.txt`.
  - Depends on: d2. Demo: the adherence of each persona's protocol over the generated log (l2); the self-tracker shows every state and a day with nothing marked.

- [ ] e2 (code) The other kinds and the route: `adherence.py` gains therapy sessions (stored rows), exercise sessions (present profile) and nutrition days (logged days only), each with its `basis` code; route 7 in `backend/dailylog/views.py`.
  - Tests: `backend/tests/test_adherence_kinds.py`; contract test for route 7; another user's protocol is `404`.
  - Scenarios: `daily-log-and-adherence::kinds-are-never-mixed-into-one-figure`, `::therapy-adherence-counts-stored-sessions`, `::nutrition-days-give-counts-only`, `::exercise-counts-follow-the-present-plan`.
  - Depends on: e1. Demo: a persona with an exercise profile and a nutrition plan (the M04 demo records; if M04's slice has none yet, the feature is listed as not shown in z1).

## TG-f — Wellness check and history

- [ ] f1 (code) The wellness check: `backend/dailylog/models.py` (`WellnessCheck`, `design.md` section 3.5), migration, `backend/dailylog/wellness.py` (the only write path, day bounds of `backend/protocols/nutrition.py:132-142`), routes 5 and 6.
  - Tests: `backend/tests/test_wellness_check.py` (a partial check; out of scale refused; a second save replaces; a series has no gap row; another user is `404`; NUL and unencodable text refused); contract tests.
  - Scenarios: `daily-log-and-adherence::high-frequency-series-with-zero-cost`, `::a-partial-check-is-stored-as-given`, `::a-value-outside-the-scale-is-refused`, `::one-check-per-day`, `::a-day-without-a-check-has-no-values`, `::the-log-of-another-user-is-not-readable`.
  - Depends on: e1. Demo: the personas' generated wellness checks (l2); the sleep duration needs the answer to M05-Q13 point 2.

- [ ] f2 (code) The wellness page: `frontend/src/app/log/wellness/page.tsx` with its layout (sign-in guard), `frontend/src/lib/wellness.ts`, `wellnessStrings`; three `fieldset` groups of five labelled radio buttons, hours and minutes, a note; save, change, remove; a link from `/today`.
  - Tests: `frontend/src/__tests__/wellness.test.tsx` with axe; `frontend/e2e/routes.json` and a fixture; the mobile gate.
  - Scenarios: `daily-log-and-adherence::a-wellness-scale-is-a-labelled-choice`, `::a-text-not-yet-translated-is-marked-as-english`.
  - Depends on: f1. Demo: as f1.

- [ ] f3 (code) The history route: `backend/dailylog/history.py` and route 8 (at most 31 days; one entry per day).
  - Tests: `backend/tests/test_daily_history.py`; contract test.
  - Scenarios: `daily-log-and-adherence::history-lists-each-day`, `::history-fills-no-gap`.
  - Depends on: e2, f1. Demo: a month of each persona's log (l2).

- [ ] f4 (code) The history page: `frontend/src/app/log/history/page.tsx`, `frontend/src/lib/history.ts`, `historyStrings`; the period picker; per kind the counts, the fraction, its sentence and where the counts come from; the table with one row per day (one block per row at narrow widths); links in `/more` (`frontend/src/lib/i18n.ts:2106-2121`).
  - Tests: `frontend/src/__tests__/history.test.tsx` with axe; routes and fixture for the mobile gate.
  - Scenarios: `daily-log-and-adherence::adherence-figure-with-its-sentence`.
  - Depends on: f3. Demo: as f3.

## TG-g — Planning reference data (structure only; nothing seeded)

- [ ] g1 (code) The safety rule (D8, D9): `ReviewedSourcedModel` in `backend/terminology/models.py`; `SafetyRule` in `backend/substances/models.py` with its constraints (`design.md` section 3.3) and migration; one approval function; admin registration with the note that the approver's name is shown to users; `GET /api/substances/{pk}/safety-rules/` in `backend/substances/urls.py`.
  - Also: the route and the schema `SafetyRule` (`x-mapping: none`) in `openspec/contracts/m03/api.json`; `docs/contracts/m03.md`; `docs/api-substances.md`.
  - Tests: `backend/tests/test_safety_rules.py` (no source refused; a second rule for the pair refused; initiation longer than maintenance refused; a proposal is not returned; the approved rule returns its source, approver name and date; an erased approver leaves the name); `backend/tests/test_contract_m03.py` for the new route.
  - Scenarios: `measurement-planning::a-cadence-without-a-source-is-refused`, `::one-rule-per-substance-and-analyte`, `::an-approved-rule-shows-its-source-and-curator` (the API half).
  - Depends on: b2. Demo: the approved rules of the personas' substances (l3, blocked by M05-Q8).

- [ ] g2 (code) The planning app and its reference rows: new `backend/planning/` (`apps.py`, `models.py`, `urls.py`) with `SafetyCoreItem` and `PreAnalyticRequirement` (`design.md` section 3.4), migration, admin, route 20; added to `INSTALLED_APPS`, to `api_urls.py` under `planner/`, to the strict typing list, with the rate scopes `planner_read` and `planner_write`.
  - Tests: `backend/tests/test_planning_reference.py` (a field that does not belong to the kind is refused; a migrated database holds no row of the three models; route 20 says so).
  - Scenarios: `measurement-planning::no-rule-or-core-item-is-seeded`, `::no-pre-analytic-requirement-is-seeded`.
  - Depends on: g1. Not in flight together with e1 (shared settings files). Demo: as g1.

- [ ] g3 (code) Loading and approving: `backend/terminology/seed_loader.py` learns the row kinds `safety_rule`, `safety_core_item` and `pre_analytic_requirement` (each with a mandatory source block; loaded as `proposed`; a substance is named by a stored code, an analyte by its LOINC code; nothing is created to fill a gap); a command `manage.py approve_reference` that takes the row and the curator's name; `backend/terminology/seed/README.md`.
  - Tests: additions to `backend/tests/test_seed_reference.py`; a row without a source, with an unknown substance or analyte, or with an unknown key refuses the whole file.
  - No seed file is committed by this task.
  - Depends on: g2. Demo: the command that l3 runs.

## TG-h — Planning engine (pure functions; tested on fixtures)

- [ ] h1 (code) Requirements, panel, gaps (D11, D15): `backend/planning/selectors.py` (loads protocols in effect, links, approved rows, declared measures in a fixed number of queries) and `backend/planning/engine.py` part 1 (requirements, one item per analyte with every reason, the gap list).
  - Tests: `backend/tests/test_plan_panel.py`.
  - Scenarios: `measurement-planning::adding-a-nephrotoxic-compound-expands-the-panel`, `::every-marker-states-why-it-is-in-the-panel`, `::removing-the-compound-removes-its-markers`, `::a-proposed-rule-adds-nothing`, `::declared-measures-and-deep-dives-join-the-panel`, `::a-product-links-its-ingredients`, `::an-unlinked-intervention-is-listed-as-not-checked`, `::a-measure-with-an-unknown-code-is-listed`; `interventions-and-catalog::safety-markers-travel-with-the-substance`; `safety-guardrails::inheriting-on-copy`.
  - Depends on: c1, c2, g2. Demo: the panel of each persona: declared measures (l4) and, once M05-Q8 is answered, rule markers (l3).

- [ ] h2 (code) Dates and statuses: engine part 2: the last valid result and its date (`design.md` D11; the selector of `backend/core/completeness.py:21-37` extended with the get-based entry date), the interval by phase, the due date, the statuses, `as_of`.
  - Tests: `backend/tests/test_plan_due.py`.
  - Scenarios: `measurement-planning::titration-cadence`, `::no-cited-cadence-no-due-date`, `::phase-not-declared`, `::a-phase-change-is-a-versioned-change` (the due-date half), `::a-new-result-moves-the-next-due-date`, `::a-retracted-or-disputed-result-does-not-count`, `::a-result-without-a-date-does-not-set-a-due-date`, `::never-measured-counts-from-the-start-of-tracking`, `::same-inputs-same-plan`, `::the-plan-is-given-for-a-stated-day`.
  - Depends on: h1. Demo: due dates from the personas' own lab dates (l4; needs x05 b3a2).

- [ ] h3 (code) Overdue and sentences: engine part 3: Overdue days over active days, the `paused` status, the sentence codes and parameters with their English text (`backend/planning/sentences.py`), optional items never a safety signal. A test reads every template and fails on an instruction word.
  - Tests: `backend/tests/test_plan_overdue.py`.
  - Scenarios: `measurement-planning::overdue-framed-against-the-drug`, `::overdue-pauses-with-the-protocol`, `::overdue-wording-gives-no-advice`, `::an-optional-deep-dive-is-late-not-a-safety-signal`, `::overdue-sentence-is-built-by-code`; `protocols::pausing-stops-overdue-accrual`.
  - Also: `tools/mutmut/targets.txt` for `engine.py`.
  - Depends on: h2. Demo: an overdue declared measure of a persona (l4); the sentence "framed against the drug" needs a rule (l3, M05-Q8).

- [ ] h4 (code) Pooling (D12): `backend/planning/pooling.py`.
  - Tests: `backend/tests/test_plan_pooling.py`: the properties of D12; on small random sets without clashes, an exhaustive search finds no smaller number of draws; the same input gives the same output.
  - Scenarios: `measurement-planning::fewer-needles`, `::pooling-never-makes-a-test-late`, `::conflicting-requirements-split-the-draw`, `::same-items-same-draws`, `::different-collection-types-are-not-pooled`, `::a-chosen-horizon-widens-pooling`.
  - Also: `tools/mutmut/targets.txt`.
  - Depends on: h2. Demo: a proposed draw of a persona whose measures fall due together (l4).

- [ ] h5 (code) Plan sources and projections (D14): `backend/planning/sources.py` (the registry) and the projected later dates in the engine.
  - Tests: `backend/tests/test_plan_sources.py` with a test source.
  - Scenarios: `measurement-planning::a-registered-source-adds-dated-items`, `::study-overlay` (with the test source), `::projected-dates-are-marked-as-projections` (the API half).
  - Depends on: h2. Demo: projections from the personas' measures (l4); the Study overlay is shown when M06 registers its source (M05-Q27).

## TG-i — Planner API

- [ ] i1 (code) Plan and settings: `PlannerSettings` with migration; routes 9 and 17 in `backend/planning/views.py`.
  - Tests: `backend/tests/test_planner_api.py` (filters; `as_of` within one day; another user sees nothing; the settings default to zero); contract tests.
  - Scenarios: `measurement-planning::filter-by-type-and-status` (the API half), `::a-lead-time-shows-a-test-before-it-is-due`, `::the-plan-states-its-gaps-first` (the API half).
  - Depends on: h3, b2. Demo: as h1 to h3; the personas' settings (l4).

- [ ] i2 (code) Draws and lab request: routes 10, 11 and 14.
  - Tests: `backend/tests/test_planner_draws_api.py`; contract tests.
  - Scenarios: `measurement-planning::request-lists-the-pooled-analytes` (s01), `::the-request-shows-codes-and-preparation` (the API half), `::a-fasting-requirement-is-shown-with-its-source`, `::a-wash-out-names-the-intervention-it-concerns`, `::no-horizon-chosen` (the API half).
  - Depends on: h4, i1. Demo: the lab request of a persona's draw (l4); a preparation line needs an approved requirement (l3).

- [ ] i3 (code) Appointments: `Appointment` and `AppointmentItem` with migration; routes 12, 13, 15 and 16; the cap on stored appointments, recorded as a question.
  - Tests: `backend/tests/test_planner_appointments.py` (create from analytes; late items listed; close with the owner's report gives the coverage; another user's report refused; a report alone closes nothing; deleting the report reopens; cancel; erasure removes).
  - Scenarios: `measurement-planning::record-an-appointment` (s01), `::result-closes-the-appointment` (s01), `::recording-the-report-from-the-appointment-closes-it` (the API half), `::a-report-alone-does-not-close-an-appointment`, `::an-appointment-after-a-due-date-is-flagged`, `::deleting-the-report-reopens-the-appointment`, `::the-plan-of-another-user-is-not-readable`, `::erasure-removes-appointments-and-settings`.
  - Depends on: i1. Demo: one done appointment per lab report of a persona and one open appointment (l4).

- [ ] i4 (code) Calendar and year: `backend/planning/calendar.py`; routes 18 and 19; the day's intake counts from d1, therapy sessions from `backend/protocols/therapy_schedule.py:43-53`, exercise sessions from `backend/protocols/exercise.py:141-160`, the eating window from the nutrition plan.
  - Tests: `backend/tests/test_planner_calendar.py`; contract tests.
  - Scenarios: `measurement-planning::daily-schedule-on-the-calendar` (the API half); `pills-management::schedule-appears-where-the-user-acts`; `exercise-reporting::exercise-on-the-weekly-plan`; `therapeutics-management::session-scheduled-and-reminded`. The calendar clause of `nutrition-management::fasting-pattern-declared-and-scheduled` is covered; its id is tagged only when its meal-timed intake clause is covered too.
  - Depends on: i3, h5, d1. Demo: a month of a persona with intakes (l1, l2), measures and appointments (l4), and a therapy, an exercise profile and an eating window (the M04 demo records; where the M04 slice has none yet, z1 lists the entry as not shown).

- [ ] i5 (code) Today with measurements (D7): `backend/protocols/today.py` gets a registry of item providers and the `summary` block; `backend/planning/today.py` gives the `measurement` items (due, overdue, coming due within the lead time) and the `appointment` items of the day, and `backend/planning/apps.py` registers it when the app is loaded. The route and its place do not change.
  - Also: `openspec/contracts/m04/api.json` (Today schemas: two new kinds without a mark URL, `summary`), `docs/contracts/m04.md`, `docs/api-daily-log.md`.
  - Tests: `backend/tests/test_today_api.py` additions; `backend/tests/test_contract_m04.py`; a test that no mail and no push code is called.
  - Scenarios: `daily-log-and-adherence::measurement-coming-due-appears-on-today`, `::overdue-measurement-appears-as-a-safety-signal-on-today`, `::today-counts-what-is-pending`, `::no-message-leaves-the-app`.
  - Depends on: i1, i3. Demo: Today of a persona on a day with a due measure and an appointment (l4).

## TG-j — Planner pages

- [ ] j1 (code) The planner table: `frontend/src/app/planner/page.tsx` with its layout, `frontend/src/lib/planner.ts`, `frontend/src/lib/sentences.ts` (builds a sentence from a code, its parameters and the page's language, with plural rules), `plannerStrings`; the gaps first; filters kept in the address; each reason opens its rule, source and approver.
  - Tests: `frontend/src/__tests__/planner.test.tsx` and `sentences.test.ts` with axe; routes and fixture for the mobile gate.
  - Scenarios: `measurement-planning::the-plan-states-its-gaps-first`, `::filter-by-type-and-status`, `::an-approved-rule-shows-its-source-and-curator`, `::a-sentence-in-another-language-keeps-its-numbers`, `::a-status-is-not-shown-by-colour-alone`, `::no-rule-or-core-item-is-seeded` (the page says so).
  - Depends on: i1. Demo: each persona's planner page.

- [ ] j2 (code) The month calendar: `frontend/src/app/planner/calendar/page.tsx`, `calendarStrings`; a table of days; previous and next month as buttons; every entry is a link.
  - Tests: `frontend/src/__tests__/planner-calendar.test.tsx` with axe and keyboard steps; the mobile gate.
  - Scenarios: `measurement-planning::daily-schedule-on-the-calendar`, `::the-calendar-can-be-used-without-a-pointer`, `::the-table-holds-everything-the-calendar-shows`.
  - Depends on: i4, j1. Demo: as i4.

- [ ] j3 (code) The year view: `frontend/src/app/planner/year/page.tsx`; projected dates marked in words, with the sentence on what they assume.
  - Tests: `frontend/src/__tests__/planner-year.test.tsx` with axe; the mobile gate.
  - Scenarios: `measurement-planning::projected-dates-are-marked-as-projections`.
  - Depends on: i4, j1. Demo: a persona's year.

- [ ] j4 (code) Draws, lab request, settings: `frontend/src/app/planner/draws/page.tsx`, `planner/request/page.tsx` (with a print style), `planner/settings/page.tsx`; `drawStrings`, `plannerSettingsStrings`.
  - Tests: `frontend/src/__tests__/planner-draws.test.tsx`, `planner-request.test.tsx`, `planner-settings.test.tsx` with axe; the mobile gate.
  - Scenarios: `measurement-planning::the-request-shows-codes-and-preparation`, `::the-request-is-not-a-medical-order`, `::no-horizon-chosen`.
  - Depends on: i2, j1. Demo: as i2.

- [ ] j5 (code) Appointments: `frontend/src/app/planner/appointments/page.tsx`, `appointmentStrings`; the form pre-filled from a draw; "Add the results" opens `/labs/new` or `/labs/import` with `?appointment=`; those two pages show which appointment they serve and call the close route after the save (`frontend/src/app/labs/new/page.tsx`, `frontend/src/app/labs/import/page.tsx`); "Link a report", "Reopen", "Cancel".
  - Tests: `frontend/src/__tests__/planner-appointments.test.tsx`, additions to `lab-manual-entry.test.tsx` and `lab-import.test.tsx`, with axe; the mobile gate.
  - Scenarios: `measurement-planning::recording-the-report-from-the-appointment-closes-it`.
  - Depends on: i3, j4. Demo: as i3.

- [ ] j6 (code) Today, substances and links: `/today` gains the "Measurements" group, the line of pending numbers and the two links (`frontend/src/app/today/page.tsx`, `frontend/src/lib/today.ts`, `todayStrings`); a substance shows its approved rules (`frontend/src/components/SubstanceCard.tsx`); `/more` links to the planner.
  - Tests: `frontend/src/__tests__/today.test.tsx`, `substances.test.tsx`, `therapies.test.tsx` (the two-tap test) with axe; the mobile gate.
  - Scenarios: `mobile-experience::due-items-are-listed-and-marked-in-one-tap`, `mobile-experience::today-is-reachable-in-two-taps` keep their tests; `measurement-planning::an-approved-rule-shows-its-source-and-curator` (the catalog page).
  - Depends on: i5, j1. Demo: as i5.

## TG-k — Docs, privacy, hand-over

- [ ] k1 (docs) Documents: `docs/api-daily-log.md` (new routes), new `docs/api-planner.md`, `docs/user-guide.md` (the daily log, the planner, the limit on dates of M05-Q6), `docs/ai-surfaces.md` (rows under "Deterministic, not AI": due intakes, adherence, panel, cadence, Overdue sentence, pooling), `docs/architecture.md` (the two apps), `docs/CHANGELOG.md`; the generated page data regenerated.
  - Tests: `backend/tests/test_api_reference_doc.py`, `test_ai_surfaces_map.py`, `test_architecture_doc.py`, `test_user_guide_doc.py`, `test_changelog_doc.py`.
  - Depends on: i5. Demo: none.

- [ ] k2 (code) Privacy checks: `backend/tests/test_m05_privacy.py`: no route of `dailylog` or `planning` answers without credentials; no public URL file, public serializer or export of a public view names the wellness note, the appointment place or note; erasure with "delete everything" removes marks, wellness checks, appointments and settings and leaves the reference rows; no health value is written to the log by the new views.
  - Scenarios: `daily-log-and-adherence::a-wellness-note-is-never-published`, `::erasure-removes-the-daily-log`.
  - Depends on: f1, i3. Demo: none.

- [ ] k3 (code) Personal data export: the M05 models are added to the list the s01 export reads (`openspec/changes/s01-spec-discovery/tasks.md:15`). If that export is not built when this task is picked, the task adds only a test that names the M05 models as "to export" and fails when the export is built without them.
  - Depends on: f1, i3. Demo: none.

- [ ] k4 (spec) Hand-over notes in the tasks of other changes, one line each: M03 TG-f part 2b uses `timeline.version_on` (`openspec/changes/m03-interventions-protocols/tasks.md:29`); M04 follow-ups from M05-Q15 (therapy sessions computed like intakes) and from risk 11 (plan history for nutrition and exercise); x03 f1 can replay the mark routes (`openspec/changes/x03-mobile-experience/tasks.md:23`); M06 registers the Study source; M08 extends `SafetyRule`; M11 adds restock to the Today summary.
  - Depends on: a2. Demo: none.

## TG-l — Demo data and walkthrough (x05 e-m05, f-m05)

- [ ] l1 (code) Running demo protocols: `backend/demo/load.py` activates each persona's protocol through `protocols.services` with the level and reason of Fabio's answer, gives each intervention the typed cadence derived from its frequency wording (`backend/demo/extract.py:78-83`), the catalog link the loader matched (`backend/demo/load.py:300`) and the declared phase; a demo-only service `backdate_tracking` in `backend/protocols/services.py` sets the first tracked day and refuses outside demo mode.
  - Tests: `backend/tests/test_load_demo.py` additions (three protocols with a version; a reload leaves the same rows; the service refuses with demo mode off; a therapy with a wording outside the closed list gets no cadence).
  - **Blocked by M05-Q12.** Depends on: c2, x05 b3a2 for real personas (tested on the fixture personas before).

- [ ] l2 (code) Generated daily log: new `backend/demo/daily_log.py`, called by `load_demo`: marks and wellness checks for the stated number of days back from the load date, from the fixed seed, by the rule of M05-Q13; `docs/DEMO-DATA.md` gains the heading "Generated interaction records" with the rule in words.
  - Tests: `backend/tests/test_demo_daily_log.py` (same seed and date give the same rows; every mark is for a due intake; no row is attributed to a post; a reload replaces only the demo users' rows).
  - **Blocked by M05-Q13.** Depends on: l1, d2, f1.

- [ ] l3 (code) Demo reference rows: the staging start loads the cited seed file that answers M05-Q8 and approves its rows with `approve_reference`. No row is written by this task itself: the file comes from the curator named in the answer.
  - Tests: `backend/tests/test_staging_container.py` additions (the start command runs the two steps when the file exists and says so when it does not).
  - **Blocked by M05-Q8 and M05-Q9.** Depends on: g3.

- [ ] l4 (code) Demo planner records: `load_demo` declares each analyte of a persona's lab series as a measure with the spacing of that persona's report dates as its interval, creates one done appointment per report date linked to the report and one open appointment on the next proposed draw, and stores the personas' planner settings.
  - Tests: `backend/tests/test_load_demo.py` additions (the interval equals the spacing of the dates in the file; each done appointment points to a report of the same persona and date).
  - **Blocked by M05-Q12, M05-Q13 and x05 b3a2** (no lab series is committed, `docs/DEMO-DATA.md:8-15`). Depends on: l1, i3.

- [ ] l5 (docs) Walkthrough `docs/review/walkthrough-m05.md`: the nine flows of `design.md` section 5 as journeys, each step with its staging link and a mobile and a desktop screenshot (kept outside git, `openspec/changes/x05-product-walkthrough/tasks.md:52`); every scenario of the two capabilities linked to a journey; a table "feature → demo records that show it"; a question ticket asking Fabio to review.
  - Depends on: j6, l2, l4. Demo: this is the map of the demo.

## TG-z — Demo coherence (final)

- [ ] z1 (code) Demo coherence of M05, as an extension of the x05 check g1 (`openspec/changes/x05-product-walkthrough/tasks.md:53`): a check that reads the table of l5 and the loaded demo database and fails, naming the feature or the record, when:
  1. a feature of the table has no demo record;
  2. a mark belongs to a persona's protocol version that does not exist, or to a day outside that persona's tracked period;
  3. a wellness check or an appointment has a day outside the persona's timeline;
  4. a done appointment points to a report of another persona, or to none;
  5. a declared measure names an analyte that is not in the persona's lab series;
  6. a generated record is attributed to a forum post;
  7. a safety rule, Safety Core item or pre-analytic requirement in the demo database has no source or no approval.
  - The check prints the features that are still not shown, each with the question that blocks it. Expected at the time of writing: the three safety-rule scenarios (M05-Q8), the sleep duration (M05-Q13), the Study overlay (M05-Q27, shown by M06), restock reminders (M11).
  - Tests: `backend/tests/test_demo_coherence_m05.py` on fixture personas, one failing case per rule above.
  - Depends on: l1 to l5. This task closes the module: roadmap row 5 is "done" only when it passes with no feature left unshown.
