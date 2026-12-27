# M06 Tasks (DRAFT)

> Static draft (2026-12-27). Decisions: `design.md`. Open questions: `QUESTIONS.md` (M06-Qnn).
> "Req" names a requirement of this change's deltas (`specs/<capability>/spec.md`) unless it says
> "main". A scenario is written `capability::slug` as `tools/trace/matrix.py` reads it.

Ordering: dependency order, top to bottom. Each task is one implementer session (the size used in
`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:3`). A task is done when its
tests carry the scenario tags listed, the gates of `tools/autodev2/gates.sh` pass, and the demo
records named under "Demo" show it. One commit per task, pushed once, each citing its GitHub
ticket; no push per small step, so that CI and the gate slots are not loaded for nothing.

Rules for every task:
- No task writes a variation value, a level, a minimum count, a threshold, a range or a formula
  constant that is not in `docs/research/nof1-statistics-methods.md` with its source, or in a
  `MethodParameter` row with its decision reference. A missing one is "not determinable", a
  question, or a blocked task. Never a placeholder number.
- No task adds a dependency.
- Test fixtures may hold arbitrary numbers. They are marked as fixtures and are never shown.
- Every task that adds a route documents it in the same commit, in `docs/api-studies.md` (owner
  and public study routes) or `docs/api-method.md` (method and series routes), and runs
  `tools/docs/export_api_reference.py`: `backend/tests/test_api_reference_doc.py` fails on a route
  without documentation. It also removes the route from the `PENDING` list of the contract test
  (k1) and adds its response checks.
- Every page task adds its strings to `frontend/src/lib/i18n.ts` (English; Italian and Chinese fall
  back to English with `lang="en"`), its route to `frontend/e2e/routes.json` with a fixture, and an
  axe unit test.

## TG-s — Specification and prerequisites

- [ ] s1 (spec) Move this draft to `openspec/changes/m06-nof1-statistics-method/`; append
  M06-Q01…Q24 to `docs/QUESTIONS.md` with global numbers and replace the local ids in every file
  of the change; open the module ticket and one ticket per task group. Check: the OpenSpec validation gate
  (`tools/openspec/validate_gate.py`) accepts the three deltas; the two MODIFIED headers match the
  main specs exactly (`openspec/specs/studies-nof1/spec.md:17`,
  `openspec/specs/scientific-method-and-evidence/spec.md:45`). Marks x05 `c06` done.
- [ ] s2 (analysis) Ecosystem scan `docs/ecosystem/m06-nof1-statistics-method.md` in the format of
  `docs/ecosystem/README.md:28-42`, every field fetched, nothing from memory: the candidates named
  in `proposal.md` ("Ecosystem scan"). Each gets a decision; expected: learn-from only for products
  and guidelines, `reuse schema or dataset` for the variation source only if its terms allow it.
  Then `python3 tools/ecosystem/export_page_data.py`. Test: `backend/tests/test_ecosystem_docs.py`
  (entry format). Feeds M06-Q01, M06-Q06, M06-Q17.
- [ ] s3 (analysis) Research record `docs/research/nof1-statistics-methods.md`, in the manner of
  `docs/research/phenoage-coefficients.md`: for each method, the sources fetched with date, the
  formula as each source prints it, the differences between sources, the form chosen and why, and
  worked examples with their source. Methods: change between two results against analytical and
  within-subject variation (symmetric and logarithmic forms, replicates); adjustment of a level for
  several comparisons; lab-relative value from a laboratory's range; expected regression to the
  mean; the reporting guidelines for single-person trials and what they ask a plan to state. Each
  source gets an id (`N1`, `N2`, …) used by `method/engine/constants.py`. No code. Blocks a3, a5.
- [ ] s4 (spec) After Fabio's answers to M06-Q03, Q07, Q08, Q09, Q13: write the answers into
  `docs/QUESTIONS.md` and list, in `docs/scientific-method.md`, each parameter with its decision
  reference. The rows themselves are stored by task b3's command on each instance. Until an answer
  exists the parameter stays unset. Blocked by: Fabio.

## TG-a — Engine (pure functions, no database)

- [ ] a1 (code) `backend/method/engine/{__init__,types,rounding,constants,version}.py`:
  `Observation`, `Interval`, `Estimate` (constructor refuses a missing unit, bound, level, method
  or count), `NotDeterminable` with the closed list of names, the half-even rounding to the largest
  number of decimal places of the inputs, `ENGINE_VERSION`, and the constant registry with source
  ids. Tests `backend/tests/test_method_engine_types.py`, including a check that every source id of
  `constants.py` is a heading id of the research record. Req: statistical "Estimates are complete
  or not determinable", "Computed numbers keep the precision of their inputs", "One deterministic
  statistics engine". Scenarios: `statistical-methodology::estimate-without-an-interval-cannot-be-built`,
  `::not-determinable-names-what-is-missing`, `::no-false-precision`,
  `::constant-without-a-citation-fails-the-check`; main `statistical-methodology::no-interval-no-effect`
  (first clause). Demo: none (library); shown through c9.
- [ ] a2 (code) `backend/method/engine/series.py`: ordering by date, usable and unusable
  observations, change points of laboratory or method (case-insensitive, trimmed), consecutive
  usable pairs. Tests `backend/tests/test_method_engine_series.py`. Req: statistical "Raw values
  from different laboratories or methods are not compared" (flag part). Scenario: main
  `statistical-methodology::laboratory-or-method-changes-mid-series` (flag clause). Demo: shown
  through d1 on the self-tracker's series.
- [ ] a3 (code) `backend/method/engine/noise.py`: the method `reference_change` exactly as recorded
  by s3 (means of replicates, combined variation, interval at a level, outcome, refusals). Tests
  `backend/tests/test_method_engine_noise.py`: the worked examples of the record; order of results
  does not matter; more replicates never widen the interval; each missing input gives
  `NotDeterminable` naming it. Req: statistical "Change between results is judged against sourced
  variation", "One deterministic statistics engine". Scenarios:
  `statistical-methodology::same-input-same-statistic`,
  `::engine-reproduces-the-cited-worked-examples`, `::change-beyond-the-expected-variation`,
  `::replicates-narrow-the-interval`, `::no-variation-row-no-verdict`,
  `::outcome-agrees-with-the-shown-interval`; main
  `::change-within-known-biological-variability`. Depends on: a1, s3. Demo: through c9 (R1).
- [ ] a4 (code) `backend/method/engine/{multiplicity,minimums}.py`: the level adjusted for a
  number of comparisons (form from s3); refusal of a trend or a dispersion estimate below a
  minimum, with the minimum passed in and "unset" a legal input that gives
  `NotDeterminable(parameter:<key>)`; a test that no public name of the engine returns a created
  observation. Tests `backend/tests/test_method_engine_multiplicity_minimums.py`. Req: statistical
  "Multiplicity inside a study", "Minimum data before a trend or a dispersion estimate", "Missing
  timepoints are declared and nothing is imputed". Scenarios:
  `statistical-methodology::trend-below-the-minimum`, `::minimum-not-published`; main
  `::no-interval-no-effect` (trend clause). Demo: through d1 (series too short) and c9 (secondary
  endpoints of R1).
- [ ] a5 (code) `backend/method/engine/{normalise,rtm}.py`: lab-relative value and expected
  regression-to-the-mean component, both as recorded by s3, both returning `NotDeterminable` when
  an input is absent. Tests `backend/tests/test_method_engine_normalise_rtm.py` with the record's
  worked examples. Req: statistical "Raw values from different laboratories or methods are not
  compared", "Regression to the mean is declared for an extreme baseline in a study". Depends on:
  s3, M06-Q16 for the definition of the lab-relative value. Demo: through c9 and d1.
- [ ] a6 (code) Gates: add each engine module with its test file to `tools/mutmut/targets.txt`;
  add `backend/method` to `tools/mypy/strict_apps.txt`; fix what they find; survivors only with a
  written reason in `tools/mutmut/accepted_survivors.txt` (Q42; M06-Q22). No behaviour change.

## TG-b — Reference rows, parameters, registries

- [ ] b1 (code) `backend/terminology/models.py`: `BiologicalVariation`, `AnalyticalVariation`
  (fields and constraints of `design.md` 3.1), migration, admin. Tests
  `backend/tests/test_variation_rows.py`: a row needs a Source; constraints hold; a fresh database
  has no row. Req: statistical "Change between results is judged against sourced variation".
  Scenario: `statistical-methodology::no-variation-value-is-seeded`. Demo: rows loaded by i3.
- [ ] b2 (code) `backend/terminology/selectors.py`: `applicable_biological_variation`,
  `applicable_analytical_variation` (most specific, none on a tie; the laboratory-stated row wins
  over the general one). `backend/terminology/seed_loader.py` and
  `backend/terminology/seed/README.md`: row types
  `biological_variation`, `analytical_variation`. Tests in `test_variation_rows.py` and
  `backend/tests/test_seed_reference.py`. Scenario:
  `statistical-methodology::general-analytical-specification-is-declared` (selector part). No seed
  file is committed.
- [ ] b3 (code) App `backend/method/` (`apps.py`, `models.py`, `parameters.py`, migration with no
  row), added to `INSTALLED_APPS`; `MethodParameter` (append-only), validation per key,
  `current(key)`; `manage.py set_method_parameter <key> <value> --decided-by --decision-ref
  --effective-from`. Tests `backend/tests/test_method_parameters.py`. Req: statistical "Declared
  parameters are data with a decision reference". Scenarios:
  `statistical-methodology::unset-parameter-blocks-never-defaults`,
  `::parameter-change-does-not-rewrite-history`. Demo: the demo instance has only the rows that
  Fabio's answers allow (s4); an unset one is shown as "not set yet" on the method page.
- [ ] b4 (code) `backend/method/registry.py` (hierarchy levels, threats with applicability rules,
  bar criteria, informativeness checks, outcomes; words and rules only) and
  `GET /api/method/` (`views.py`, `urls.py`, mounted in `backend/biohackit/api_urls.py`; public,
  throttled). Tests `backend/tests/test_method_registry_api.py`. Req: statistical "Threats to
  validity are attached to every result"; scientific "Scientific method page" (data part).
  Scenarios: `statistical-methodology::a-mitigation-is-named-not-implied`,
  `scientific-method-and-evidence::unset-parameter-is-shown-as-not-set` (API part). Demo: the
  method page of every persona's session (f2).
- [ ] b5 (code) `backend/method/numbers.py`: builders `measured`, `reference`, `computed`,
  `not_determinable`; the three evidence schemes; a computed value without uncertainty, provenance
  or evidence level cannot be built as a number. Tests `backend/tests/test_number_structure.py`.
  Req: scientific "Evidence confidence on every displayed number" (MODIFIED), "Evidence level has
  one closed vocabulary per kind of number". Scenarios:
  `scientific-method-and-evidence::a-number-without-its-confidence-is-not-shown`,
  `::computed-value-without-uncertainty-is-withheld`, `::schemes-are-not-merged`. Demo: through
  f10 (lab report) and c9.
- [ ] b6 (code) `backend/method/phrasing.py`: causal-expression lists for English, Italian and
  Chinese; `check(text, language)`; the backend sentence keys of results with their parameters.
  Tests `backend/tests/test_phrasing.py`: every key's English template passes; a causal sentence is
  refused; a user's question is not checked. Req: scientific "Result sentences are observational
  templates". Scenarios: `scientific-method-and-evidence::causal-narration-is-refused`,
  `::the-user-s-own-question-is-kept`; main `::aggregate-output-is-phrased-as-observation`
  (template part). Blocked for the Italian and Chinese lists by M06-Q21 (reviewer); English first.

## TG-k — Contract

- [ ] k1 (spec) `openspec/contracts/m06/api.json`: every route of `design.md` section 5, the
  statuses listed there, the mapping and coded-field notes of 5.4. `python3 tools/contracts/check.py`
  passes. `backend/tests/test_contract_m06.py` starts with every route in a `PENDING` list compared
  with `backend/studies/urls.py`, `public_urls.py` and `backend/method/urls.py` in both directions
  (the pattern of `openspec/changes/x05-product-walkthrough/tasks.md:45`); each later task removes
  its routes from the list and adds the response checks. Notes in `docs/contracts/m06.md`; row in
  `docs/CONTRACTS.md`. Marks x05 `d06` done. Blocked for any mapping other than
  `x-mapping: none` by M06-Q17.
- [ ] k2 (code) A test that the six number-structure schemas are identical in every contract file
  that holds them (`backend/tests/test_contracts.py`). Today only `m06` holds them.

## TG-c — Studies (backend)

- [ ] c1 (code) App `backend/studies/`: models of `design.md` 3.3 with their constraints,
  migration, admin (read-only for the append-only models), added to `INSTALLED_APPS` and to
  `tools/mypy/strict_apps.txt`. Tests `backend/tests/test_study_models.py` (constraints;
  append-only rows cannot be updated or deleted; cascade from the owner).
- [ ] c2 (code) `backend/studies/plan.py`: shape validation, completeness with a plain-words list
  of what is missing, canonical form, SHA-256. Tests `backend/tests/test_study_plan.py`. Req:
  studies "Endpoints are coded and exactly one is primary", "Timepoint windows are declared, never
  defaulted". Scenarios: `studies-nof1::unknown-analyte-refused`,
  `::zero-or-two-primary-endpoints-refused`, `::minimal-change-is-the-owner-s-own-declaration`,
  `::battery-must-cover-the-endpoints`. Demo: draft S1 (one item missing).
- [ ] c3 (code) `GET/POST /api/studies/`, `GET/PATCH/DELETE /api/studies/{id}/` for drafts
  (`views.py`, `urls.py`, mounted in `api_urls.py`). Owner only; another user's Study is 404.
  Tests `backend/tests/test_study_drafts_api.py` and contract checks. Req: studies "Study lifecycle
  states". Scenario: `studies-nof1::a-draft-is-private-and-editable`. Demo: S1.
- [ ] c4 (code) `backend/studies/registration.py` and `POST …/register/`: consent required and
  stored; version 1 with time, actor, hash, protocol snapshot and hash; proposal text generated
  from the plan by a fixed English template (`proposal.py`); delete refused from now on. Tests
  `backend/tests/test_study_registration.py`. Req: studies "The registered plan is frozen in
  numbered versions", "Publication of proposal and read-out needs explicit consent", "Study
  lifecycle states". Scenarios: `studies-nof1::registration-stores-a-hash`,
  `::registration-without-consent-is-refused`, `::a-registered-study-cannot-be-deleted`; main
  `::endpoint-declared-before-start`. Demo: R1, R2, S2, C1 (each has a version 1 with a hash).
- [ ] c5 (code) Setting `BIOHACKIT_COMMUNITY_FORUM_URL`; `POST …/proposal-link/` (address must be
  on the configured forum; 409 when none is configured); `GET /api/services/` gains
  `community_forum` (`backend/core/services_status.py`, `docs/services.md`,
  `backend/tests/test_optional_services.py`). Tests `backend/tests/test_study_proposal_link.py`.
  Req: studies "Proposal page and thread link". Scenarios:
  `studies-nof1::thread-on-another-site-refused`, `::proposal-page-and-thread-point-to-each-other`
  (API part); main `::pre-registration-posts-a-proposal` (the page and the link; posting itself is
  M12). Demo: R1 with the demo link of i2.
- [ ] c6 (code) `POST …/amend/` and `POST …/withdraw/`: new version with a required reason;
  `after_data` computed from the results in the endpoint windows; a proposal text per version;
  withdrawal with a reason. Tests `backend/tests/test_study_amend_withdraw.py`. Scenarios:
  `studies-nof1::amendment-is-a-new-version`, `::amendment-without-a-reason-is-refused`,
  `::amendment-after-data-is-labelled` (flag part), `::amended-registration-gets-its-own-proposal-text`,
  `::withdrawn-before-start-stays-listed` (state part); main `::consensus-sought-endpoints-frozen`.
  Demo: C1 (version 2 made after data).
- [ ] c7 (code) `backend/studies/lifecycle.py` and `POST …/start/`: start date between the
  registration date and today; protocol must be active; the version in effect on the start date is
  recorded (`design.md` D21: the first version of a protocol imported as already running counts
  from `in_effect_since`); thread link required when a forum is configured, else the Study is
  labelled as registered on this instance only; `comparability_key` set; deviations = protocol
  versions and pauses inside the declared wash-out days before the start or inside the study
  period. Tests `backend/tests/test_study_start.py`. Req: studies "The study pins the protocol it
  tests", "Start waits for the community proposal", "Baseline is collected after registration".
  Scenarios: `studies-nof1::start-cannot-precede-registration`,
  `::start-needs-an-active-protocol`, `::start-refused-without-a-thread`,
  `::instance-without-a-forum`, `::protocol-change-during-the-study-is-a-deviation` (list part),
  `::wash-out-not-kept` (list part; the threat sentence is c9). Demo: R1, R2, S2, C1 are started;
  none is on a draft protocol.
- [ ] c8 (code) `backend/studies/schedule.py`, `GET …/timepoints/`, `GET /api/studies/due/`: due
  dates and windows; provisional dates from the planned start; results placed by date
  (`design.md` D21); status derived; each result listed as used or not used with the reason
  (not confirmed, no laboratory or method, no value in the analyte's unit, collected before
  registration, outside every window). A running Study returns no comparison. Tests
  `backend/tests/test_study_schedule.py`. Req: studies "Timepoint status is derived from results",
  "Timepoints drive the planner" (MODIFIED), "Only confirmed results with laboratory and method
  enter a read-out", "Read-out only at completion or stop". Scenarios:
  `studies-nof1::result-inside-the-window-counts`, `::result-outside-every-window-is-not-used`,
  `::partly-measured-timepoint`, `::missed-timepoint`, `::earlier-result-is-not-a-baseline`
  (listing part), `::unconfirmed-result-is-listed-not-used`,
  `::result-without-a-comparable-value-is-listed-not-used`,
  `::schedule-readable-before-the-planner-exists`, `::provisional-dates-before-the-start`,
  `::running-study-shows-values-not-a-comparison`. Demo: R2 (a due or missed T1), S2.
- [ ] c9 (code) `backend/studies/readout.py`: a loader that gathers the inputs (plan, usable
  results, variation rows, parameters, protocol versions, the adherence interface of j1 returning
  "not available") and a pure `compute(inputs)` that calls the engine and returns the read-out
  document of `design.md` 6.3: per-endpoint numbers through `method/numbers.py`, outcome, flags,
  comparisons and correction, threats, evidence level, informativeness checks, sentence keys, the
  link to the method page. Tests `backend/tests/test_study_readout.py`. Req: studies "Read-out
  states observation, uncertainty and limits per endpoint"; statistical "Threats…", "Multiplicity…",
  "Regression to the mean…", "Raw values…", "Missing timepoints…"; scientific "Informativeness of an
  N-of-1 is a published checklist". Scenarios:
  `studies-nof1::null-result-reported-with-the-same-elements`,
  `::change-against-the-expectation-is-reported-as-such`,
  `::missing-variation-data-gives-not-determinable`, `::adherence-not-recorded-is-said`,
  `::read-out-carries-no-recommendation`, `::same-inputs-same-read-out`,
  `::amendment-after-data-is-labelled` (label part), `::earlier-result-is-not-a-baseline`
  (outcome part), `::wash-out-not-kept` (threat part); main `::honest-read-out`;
  `statistical-methodology::single-person-read-out-names-its-threats`,
  `::general-analytical-specification-is-declared` (result part),
  `::secondary-endpoints-corrected`, `::absence-of-correction-is-stated`,
  `::extreme-baseline-in-a-study`, `::endpoint-chosen-on-an-unusual-value`,
  `::cross-laboratory-comparison-without-ranges`, `::cross-laboratory-comparison-with-ranges`,
  `::missed-timepoint-in-a-read-out`; main `::many-markers-examined-at-once`;
  `scientific-method-and-evidence::read-out-is-placed-at-n-of-1`,
  `::a-limited-read-out-lists-its-failed-checks`, `::informative-never-means-caused`,
  `::unset-adherence-floor-fails-closed`, `::read-out-links-to-the-method-page` (API part); main
  `::a-claim-is-placed-in-the-hierarchy`. Depends on: a3, a4, a5, b2–b6, c8. Demo: R1 and C1.
- [ ] c10 (code) `POST …/stop/`, `POST …/complete/`, `GET …/readouts/`, `GET …/readouts/{n}/`,
  `POST …/readouts/`: revisions with trigger, engine version, inputs hash; completion refused
  before the declared duration has elapsed; recomputation with a reason; "nothing changed" stores
  nothing. Tests `backend/tests/test_study_lifecycle_end.py`. Req: studies "Stop criteria and early
  stop are recorded", "Read-out only at completion or stop", "Read-outs are immutable revisions".
  Scenarios: `studies-nof1::stopped-on-a-declared-criterion`,
  `::a-stopped-study-keeps-its-place`, `::completion-before-the-declared-duration-is-refused`,
  `::recomputed-after-a-retraction`, `::recomputation-with-nothing-changed`. Demo: R1 (completed),
  C1 (stopped).
- [ ] c11 (code) `POST …/publication/` with stored consent; `backend/studies/public_views.py`,
  `public_urls.py`: registry list, public Study, public read-out; username only; protocol only
  through its public view; throttle scope `public_studies`. Tests
  `backend/tests/test_study_publication_registry.py`. Req: studies "Publication of proposal and
  read-out needs explicit consent", "Public registry of studies"; scientific "Null and unpublished
  results stay visible". Scenarios: `studies-nof1::read-out-stays-private-until-published`,
  `::unpublishing-withdraws-the-read-out`,
  `::completed-study-without-a-published-result-is-visible-as-such`,
  `::registry-needs-no-account`, `::withdrawn-before-start-stays-listed` (registry part); main
  `scientific-method-and-evidence::a-null-result-is-contributed`
  (recorded and shown; the cohort and reputation clause is M12),
  `::evidence-confidence-travels-into-exports` (the public read-out). Demo: R1 published; C1 not
  published; both in the registry.
- [ ] c12 (code) `backend/studies/copying.py` (`copy_of` on create, lineage), comparable count by
  `comparability_key`, `backend/studies/qualification.py` (the six criteria of `design.md` 4.6,
  stored evaluations, label), `GET …/qualification/`, and the job kind
  `studies.evaluate_qualification` registered in `apps.py` (`backend/jobs/registry.py`), enqueued
  when a Study with the same key changes. Tests `backend/tests/test_study_copy_qualification.py`.
  Req: studies "A registered study design can be copied"; scientific "The distributed-trial bar is
  six evaluated criteria". Scenarios: `studies-nof1::copy-keeps-the-design-and-the-lineage`,
  `::edited-copy-is-no-longer-comparable`;
  `scientific-method-and-evidence::bar-with-an-unset-parameter`,
  `::comparable-studies-below-the-minimum`, `::label-comes-only-from-the-evaluation` (API part);
  main `::the-term-is-applied-only-when-earned`. Demo: S2 copied from R1; both show one comparable
  Study and the label "cohort observation" with the unmet criteria.
- [ ] c13 (code) Account erasure: `backend/accounts/views.py:175-180` lists studies, registrations
  and read-outs; a test in `backend/tests/test_account_erasure.py` that erasure removes them and
  that a copy made by another user survives with no lineage. No new behaviour elsewhere.

## TG-d — Personal series

- [ ] d1 (code) `backend/method/series.py` (the lab-result series of one analyte for one owner,
  and the provider interface later used for wellness series), `GET /api/method/series/` (the
  owner's analytes with results: LOINC code, stored name, unit, count, first and last date) and
  `GET /api/method/series/{loinc_code}/`: results with eligibility, change points, the judgement
  of each consecutive usable pair at the published default level (unset → "not determinable"
  naming the parameter), trend status. Tests `backend/tests/test_series_api.py`. Req: statistical
  "Personal analyte series". Scenarios: `statistical-methodology::series-with-a-laboratory-change`,
  `::consecutive-change-inside-expected-variation`, `::series-too-short-for-a-trend`. Demo: the
  self-tracker's series (4 points per series, `backend/demo/personas.py:29`).

## TG-f — Pages

- [ ] f1 (code) `frontend/src/lib/numbers.ts` and `frontend/src/components/EvidenceNumber.tsx`,
  `NotDeterminable.tsx`: value with unit, uncertainty or "not stated", "where this comes from"
  disclosure, evidence level by scheme; the decimal-mark helper (text only). Tests
  `frontend/src/__tests__/evidence-number.test.tsx` (axe; a computed number without an interval
  renders the "not determinable" block). Scenario:
  `scientific-method-and-evidence::schemes-are-not-merged` (page part).
- [ ] f2 (docs, code) `docs/scientific-method.md` (the sections of the requirement; words only; the
  causal-expression lists; parameters as placeholders filled from `GET /api/method/`),
  `tools/docs/export_scientific_method.py` with `--check`,
  `frontend/src/content/scientific-method.json`, page `/docs/scientific-method`, link from `/docs`
  and `/more`. Tests `backend/tests/test_scientific_method_doc.py`,
  `frontend/src/__tests__/scientific-method.test.tsx`. Req: scientific "Scientific method page";
  main "Publicly declared nature and limits", "Evidence hierarchy". Scenarios:
  `scientific-method-and-evidence::method-page-is-public-and-complete`,
  `::unset-parameter-is-shown-as-not-set` (page part); main `::limits-are-stated-before-claims`.
  Wording reviewed by Fabio (M06-Q21). Demo: the page itself, with the demo instance's parameters.
- [ ] f3 (code) `frontend/src/lib/studies.ts` (client and type guards for the owner routes) and
  page `/studies`: own Studies by state, "New study", links to the registry and the method page;
  sign-in guard as the existing pages. Tests `frontend/src/__tests__/studies-list.test.tsx`. Demo:
  each persona's list (researcher: R1, R2; self-tracker: S1, S2; clinician-guided: C1).
- [ ] f4 (code) Builder part 1, `/studies/new` and draft editing: question, protocol and planned
  change, timepoints with windows, batteries and notes; analytes picked from the owner's own
  (`GET /api/method/series/`) or typed as a LOINC code, plus one button that adds the chosen
  protocol's measures that are stored analytes; no pre-filled number; "Save draft". Tests
  `frontend/src/__tests__/study-builder-plan.test.tsx`. Depends on: d1. Demo: S1.
- [ ] f5 (code) Builder part 2: endpoints, analysis plan, duration, wash-out, stop criteria, the
  review list of what is missing, the consent step, registration, the proposal text with "Copy",
  the thread-address field. Tests `frontend/src/__tests__/study-builder-register.test.tsx`.
  Scenario: `studies-nof1::minimal-change-is-the-owner-s-own-declaration` (form part). Demo: S1
  (review list), R1 (registered view).
- [ ] f6 (code) Page `/studies/[id]`: state line, schedule table, registration versions, actions
  (start, amend, stop, complete, withdraw, recompute, publish) with the API's refusals in plain
  words; entry in `DYNAMIC_ROUTES` (`backend/biohackit/frontend_views.py:27-31`). Tests
  `frontend/src/__tests__/study-page.test.tsx`. Scenario:
  `studies-nof1::running-study-shows-values-not-a-comparison` (page part). Demo: R2 (running), C1
  (two versions).
- [ ] f7 (code) `frontend/src/components/StudyReadout.tsx`: the read-out of `design.md` 6.3 with
  the interval figure and its text alternative; the same components and order for every outcome;
  the same publication invitation; one sentence per number (a test fails on a numeric field
  without one); a test that every result template passes the causal-expression list published in
  `scientific-method.json`. Tests `frontend/src/__tests__/study-readout.test.tsx`. Req: scientific
  "Null and unpublished results stay visible", "Result sentences are observational templates".
  Scenarios: `scientific-method-and-evidence::null-outcome-has-the-same-card`,
  `::same-invitation-to-publish`, `::template-set-holds-no-causal-wording`,
  `::read-out-links-to-the-method-page` (page part). Demo: R1 (owner view), C1 (stopped early).
- [ ] f8 (code) Pages `/studies/registry` and `/studies/registry/[id]`
  (`frontend/src/lib/registry.ts`): list with filters by state, result status and outcome of the
  primary endpoint of a published read-out, and no ranking by outcome; entry with
  proposal, versions, thread link marked "recorded by the author", comparable Studies, the six
  criteria, the published read-out or the sentence that none is published, "Run this study
  yourself". Entry in `DYNAMIC_ROUTES`. Tests `frontend/src/__tests__/study-registry.test.tsx`.
  Scenarios: `studies-nof1::proposal-page-and-thread-point-to-each-other` (page part),
  `scientific-method-and-evidence::label-comes-only-from-the-evaluation` (page part). Demo: R1
  (published), C1 (no published result), S2 (copied).
- [ ] f9 (code) Page `/labs/series/[loinc]` (`frontend/src/lib/series.ts`); a link to it from each
  result row of the lab report page; entry in `DYNAMIC_ROUTES`. Tests
  `frontend/src/__tests__/lab-series.test.tsx`. Demo: the self-tracker's series with its change
  point.
- [ ] f10 (code) Lab report page: each result through `EvidenceNumber` (value as reported,
  "uncertainty: not stated", provenance, validation state). `frontend/src/components/LabReportView.tsx`
  and its test. Scenarios:
  `scientific-method-and-evidence::measured-value-without-a-stated-uncertainty`,
  `::a-number-without-its-confidence-is-not-shown` (page part). Demo: any persona's report.
- [ ] f11 (code) Navigation and gates: "Studies" and "Scientific method" on `/more`
  (`moreStrings`); every new route in `frontend/e2e/routes.json` with a fixture; the dynamic-route
  guard test and the mobile-routes test pass.

## TG-h — Documents and maps

- [ ] h1 (docs) Read-through of `docs/api-studies.md` and `docs/api-method.md` (written route by
  route by the tasks above): plain words, one example per route, the refusals explained;
  `tools/docs/export_api_reference.py --check` passes.
- [ ] h2 (docs) `docs/ai-surfaces.md`: rows under "Deterministic, not AI" for the study read-out,
  the noise judgement, the correction for multiplicity and the six-criteria evaluation, each citing
  its code path with status `implemented`; export; `backend/tests/test_ai_surfaces_map.py` passes.
  This change adds no AI surface.
- [ ] h3 (docs) `docs/architecture.md`: rows for `backend/method`, `backend/method/engine`,
  `backend/studies`; export; `backend/tests/test_architecture_doc.py` passes.
- [ ] h4 (docs) `docs/user-guide.md`: "Run a study on yourself" and "Read a result" in plain
  language; export.
- [ ] h5 (docs) `docs/CHANGELOG.md` entry; export.
- [ ] h6 (analysis) `docs/evidence-confidence-audit.md`: every existing surface that shows a number
  (pages and exports), whether it goes through the number structure, and one ticket per surface
  that does not, addressed to its module. Includes the calculated ratios
  (`frontend/src/components/CalculatedMarkers.tsx`) and the conversion view. Feeds M06-Q11.

## TG-j — Connections to M05 (blocked until the M05 change exists)

The roadmap builds M05 before M06 (`docs/ROADMAP.md:32-33`), so these three tasks come before the
demo tasks. If M05 is late, TG-i can still run; its last task then reports the adherence line and
the planner overlay as features without a demo record, and the module stays open.

- [ ] j1 (code) Adherence: `backend/studies/adherence.py` calls the M05 function for adherence
  over a period and passes the figure and its count into the read-out inputs; the adherence check
  and criterion use the published floor. Tests extend `test_study_readout.py` and
  `test_study_copy_qualification.py` with the case of a recorded adherence above and below a
  published floor. Req: main `daily-log-and-adherence` "Adherence qualifies data downstream"
  (`openspec/specs/daily-log-and-adherence/spec.md:33-38`), as far as a single Study goes.
  Blocked by: M05, M06-Q08. Demo: R1's read-out shows the adherence line.
- [ ] j2 (code) Planner: the M05 planner reads `studies.schedule.plan_items` and overlays the
  items on the calendar; Today lists a due study timepoint. Scenarios: main
  `studies-nof1::battery-scheduled`, main `measurement-planning::study-overlay`. Blocked by: M05.
  Demo: R2's T1 on the researcher's calendar.
- [ ] j3 (code) Wellness endpoints: `variable.kind = wellness` in the plan; a series provider for
  wellness items; the method `phase_difference` in `backend/method/engine/dispersion.py` as recorded
  by an extension of the research record (including the quantiles it needs, with reference values
  from a cited table); serial dependence always listed as a threat. Blocked by: M05, M06-Q06,
  M06-Q13. Demo: a second endpoint of R2 on a wellness item.

## TG-i — Demo data

- [ ] i1 (code) Preconditions in the demo loader, each only after its answer: demo results carry
  two example laboratory labels, an example method label and the state `user_confirmed`
  (M06-Q18a); demo protocols are active with the level Fabio names per persona (Q1445, Q1446).
  `backend/demo/load.py`, `backend/tests/test_load_demo.py`. Blocked by: M06-Q18, Q1445, Q1446, and
  x05 b3a2 (a committed dataset).
- [ ] i2 (code) `backend/demo/studies.py`: the Studies R1, R2, S1, S2, C1 of `design.md` section
  10, built by fixed rules from the loaded personas; registration times set by rule; read-outs
  computed by the engine; texts as fixed strings; `demo_thread_link` as the one stub of this
  change, `DEMO-STUB(m06-nof1-statistics-method#i2)`, returning the address of the page
  `/demo/thread` (added here, with its strings and its entry in `frontend/e2e/routes.json`).
  `load_demo` builds the Studies in its transaction; reload is idempotent.
  Tests `backend/tests/test_load_demo_studies.py` on fixture personas; the stub inventory
  (`tools/demo/stubs.py`) resolves `i2`. Depends on: c1–c12, i1.
- [ ] i3 (code) Variation rows for the analytes of the demo endpoints, as a seed file with the
  approved Source, loaded by `seed_reference` on the demo instance. Blocked by: M06-Q01. Without
  it every demo read-out is "not determinable", which is shown but does not complete the demo.
- [ ] i4 (docs) `docs/review/walkthrough-m06.md`: journeys (register a Study; run it; read the
  result; publish or not; copy a Study; read a series; read the method page), the scenario each
  step covers, a staging link and a mobile and a desktop screenshot per step, and a table
  "feature → demo record" covering every feature of the three capabilities. A `question` ticket
  asks Fabio to review. Marks x05 `f-m06`.
- [ ] i5 (code) Demo coherence, the last task of this change. Extend the demo check so that it
  fails when: a Study refers to a persona, protocol, protocol version, analyte or lab result that
  is not in the demo dataset; a Study date lies outside its persona's timeline; a read-out was not
  produced by the engine version in the code (recompute and compare); a feature of the walkthrough
  table has no demo record. The table must show at least: one registration with its hash, one
  version made after data, one running Study with a schedule, one completed and one stopped Study,
  one published and one unpublished read-out, one endpoint for each outcome of the closed list
  including `no_detectable_change` and `not_determinable`, one laboratory change in a series, one
  copied Study with a comparable count, the six criteria with an unset parameter, one read-out
  shown as limited with its failed checks (and one shown as informative once j1 and the parameters
  allow it). If an outcome does not arise from the computed read-outs, the check fails and names
  it; nothing is edited by hand (M06-Q18c). Depends on: i1–i4; j1 for the adherence line and j2
  for the planner overlay. Marks the M06 part of x05 `g1`.
