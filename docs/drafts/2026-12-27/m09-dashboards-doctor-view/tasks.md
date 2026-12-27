# M09 Tasks — dashboards and doctor view (DRAFT)

Ordering: by dependency. Groups TG-a to TG-f need only what M02–M04 already store and add **no
dependency**. TG-w and TG-x are waiting lists: each task of TG-w waits for another module, each
task of TG-x for a decision. TG-g (demo data, walkthrough, coherence) needs the shared demo dataset
and is written last because its final task, g3, closes the change. Each task is one implementer run (about 60 tool calls), with its
files, its tests and the demo records that show it.

Conventions.
- A task id is written `- [ ] <id> (kind) …`, as in x05, so that a `DEMO-STUB(m09-dashboards-doctor-view#<id>)`
  marker resolves (`tools/demo/stubs.py:31-43`).
- "Scenarios" lists scenario slugs of `dashboards-and-doctor-view`; the full id is
  `dashboards-and-doctor-view::<slug>` and each test declares it with a `scenario:` comment
  (`tools/trace/matrix.py`). The capability has 22 scenarios today (11 main, 11 from s01) and this
  change adds 59; every one of the 81 is named under at least one task below.
- "Demo" names the demo records that show the task (personas ST = `self-tracker`, CG =
  `clinician-guided-protocol`, NR = `n-of-1-researcher`; `design.md` section 9).
- Tests create their own rows. Any range, threshold, rule or code a test needs is a synthetic,
  test-only value named as such, as the existing tests do (Q79, `docs/QUESTIONS.md:244`). No
  group, range, threshold, rule, clock uncertainty, LOINC code or name is committed as data.
- Backend tests live in `backend/tests/`, frontend tests in `frontend/src/__tests__/`, browser
  tests in `frontend/e2e/`.

## TG-s — Specification and prerequisites

- [ ] s0 (analysis) Ecosystem scan `docs/ecosystem/m09-dashboards-doctor-view.md` (x01): topics
  (a) chart drawing, (b) PDF generation, (c) trend detection and biological-variation sources,
  (d) published reference distributions, (e) password-protected sharing, (f) FHIR document form,
  (g) `LingSante-Pulse-1.0` (evaluate only; nothing is enabled). Each entry: URL, licence, AGPL
  compatibility, last activity, decision, or `unknown`. Regenerate the ecosystem page data
  (`tools/ecosystem/export_page_data.py`); `backend/tests/test_ecosystem_docs.py` and
  `test_ecosystem_page_data.py` stay green. No package is added. Demo: none.
- [ ] s1 (spec) Move this draft to `openspec/changes/m09-dashboards-doctor-view/` (proposal, design,
  tasks, spec delta); append the questions of `QUESTIONS.md` to `docs/QUESTIONS.md` with the next
  free numbers and replace every `M09-Q…` reference; link the scan from the proposal; tick x05 c09
  (`openspec/changes/x05-product-walkthrough/tasks.md:34`). Check: the OpenSpec validator gate
  (`tools/openspec/validate_gate.py`) and the traceability matrix list 81 scenarios. Depends on: s0.
- [ ] s2 (spec) Contract `openspec/contracts/m09/api.json` for the fourteen routes (eighteen
  operations) of `design.md` section 5, with the mappings of section 5.3; notes in
  `docs/contracts/m09.md`; a row in `docs/CONTRACTS.md:14-22` (x05 d09). Check: `tools/contracts/check.py`. Scenarios:
  `series-result-is-mapped-view-models-are-not`. Demo: none.
- [ ] s3 (spec) Reconcile the eight ports of `design.md` section 4.2 with the accepted changes of
  M05, M06, M07, M08 and M12: update the port signatures, the contract and the wiring tasks.
  Blocked by: those changes being accepted.

## TG-a — Series, spans and signals (backend, no new dependency)

- [ ] a1 (code) App skeleton. Files: `backend/dashboards/{__init__,apps,states,subject,scope,urls,views}.py`;
  `backend/biohackit/settings.py` (app, throttle scope `dashboard`); `backend/biohackit/api_urls.py`
  (`dashboard/`). `GET /api/dashboard/` returns a valid, empty `Dashboard`: no group, the coverage
  headline, every port `unavailable`. Tests: `test_dashboard_states.py` (closed list of reason
  codes; age in completed years, with a 29 February birth date; one user never sees another's
  data), `test_contract_m09.py` (routes of the URL files against the contract in both directions;
  the empty answer validates). Scenarios: `a-module-that-is-not-present-is-reported-as-not-available`.
  Demo: any persona signed in sees the empty state. Depends on: s2.
- [ ] a2 (code) One analyte across reports. Files: `backend/dashboards/series.py`; route
  `biomarkers/<loinc_code>/`. Points with identifiers, date and its origin, as-reported value and
  unit, comparison value (`core.result_ranges.comparison_value`), laboratory, method, state,
  `in_series`; undated and not-comparable results listed with their reason; change points; counts
  of excluded results; a constant number of queries. Tests: `test_dashboard_series.py`. Scenarios:
  `series-across-reports`, `retracted-and-disputed-results-are-left-out-of-the-computations`,
  `a-change-of-laboratory-is-flagged`, `a-result-in-another-unit-is-listed-not-plotted`.
  Demo: the lab series of each persona (dataset, x05 b3a2).
- [ ] a3 (code) Ranges with the subject of each date. Files: `series.py`, `subject.py`;
  `backend/core/result_ranges.py` (a variant that takes the analyte's range rows loaded once; the
  existing endpoint and `test_lab_result_ranges.py` are unchanged). Each
  in-series point gets the three statuses from `core.result_ranges.result_ranges` with the age in
  completed years and the sex of the profile at that date; `bands` for today's subject; the payload
  names a missing birth date or sex. Tests: `test_dashboard_ranges.py`. Scenarios:
  `stratified-range-applies-when-the-profile-is-complete`, `missing-birth-date-is-named`.
  Demo: needs a stored, cited range row on the demo database (M09-Q2); until then the page shows
  "no range stored".
- [ ] a4 (code) Intervention spans. Files: `backend/dashboards/spans.py`;
  `backend/protocols/omop.py` (`_start_date` becomes the public `start_date`, one caller). Spans
  from protocol versions and therapies; `spans` and `active_interventions` in the series answer.
  Tests: `test_dashboard_spans.py`; `test_protocols_omop.py` stays green. Scenarios:
  `a-dose-change-ends-one-span-and-starts-another`, `a-paused-protocol-closes-its-spans`,
  `a-draft-gives-no-span`, and the data part of `chart-shows-when-an-intervention-was-active` and
  `accessible-alternative`. A span that starts before `tracked_since` is marked as declared. Demo:
  CG's protocol with two versions (g1; Q1445; M09-Q23 item 5).
- [ ] a5 (code) Trend rules and evaluation. Files: `backend/dashboards/models.py` (`TrendRule`),
  migration `0001`, `admin.py`, `trends.py` (pure: least squares in `Decimal` with a fixed context,
  jump test, order of evaluation of `design.md` D9); `trend` in the series answer. Tests:
  `test_dashboard_trends.py` (rule rows made by the test). Scenarios: `sustained-trend`,
  `sudden-jump`, `too-few-points`, `no-rule-no-trend`,
  `fewer-than-three-results-is-always-insufficient`, `a-rule-below-the-floor-is-refused`,
  `a-trend-is-not-fitted-across-a-change-of-laboratory`,
  `a-raised-trend-names-its-rule-and-its-source`, `no-trend-rule-is-seeded`. Demo: NR's 8-point
  series and a stored rule (M09-Q6, M09-Q2, M09-Q23); without a rule the page shows "no rule stored".
- [ ] a6 (code) Critical-value signal and the signal list. Files: `trends.py`, `series.py`.
  Tests: `test_dashboard_signals.py`. Scenarios: `latest-value-beyond-the-stored-threshold`,
  `no-threshold-no-signal`. Demo: needs a stored, cited safety threshold on the demo database
  (M09-Q2).

## TG-b — Dashboard, groups and clocks (backend, no new dependency)

- [ ] b1 (code) Groups and tiles. Files: `backend/dashboards/groups.py`; `views.py`. Groups from
  `core.OrganSystemPanel` plus "Not in a group"; completeness reused from
  `core.completeness.panel_completeness`; reasons from the `measures` of active and paused
  protocols; facts about unmeasured safety markers; tile with latest value, range statuses, trend
  and signals. Tests: `test_dashboard_groups.py` (a constant number of queries; a fake provider for
  the safety-rule port). Scenarios: `group-shows-its-rationale`, `efficacy-and-safety-in-one-tile`,
  `no-grouping-is-stored`, `a-marker-without-a-recorded-reason-says-so`,
  `safety-marker-never-measured`, `overdue-needs-a-cadence-rule`,
  `a-missing-reference-is-named-not-hidden`, `same-data-same-dashboard`. Demo: CG (a stored group
  and `measures`), ST ("Not in a group"). Depends on: a2–a6.
- [ ] b2 (code) Clocks and headline. Files: `models.py` (`ClockUncertainty`), migration `0002`,
  `clocks.py`; route `clocks/`; setting `DASHBOARD_HEADLINE_CLOCK`. Computed readings per report
  through the binding of `core.phenoage_binding` (a variant that takes the owner's results loaded
  once; `test_phenoage_binding.py` unchanged) and `core.phenoage.evaluate_phenoage` with the age of
  the profile; headline choice and coverage fallback. Tests: `test_dashboard_clocks.py`
  (the LOINC map is patched with synthetic codes, as `backend/tests/test_contract_m02.py` does; a
  fake provider for uploaded clocks; an assertion over the route table that no public route takes a
  sort or filter parameter). Scenarios: `headline-then-grid`,
  `graceful-fallback-when-the-clock-is-missing`, `no-uncertainty-source-no-headline-delta`,
  `multiple-clocks-shown-honestly`, `a-computed-clock-names-its-inputs-and-constants`,
  `a-clock-that-cannot-be-computed-says-why`, `the-delta-orders-nothing`. Demo: NR (headline; needs
  Q79, M09-Q3, M09-Q23), ST (fallback, shown as soon as the dataset exists).
- [ ] b3 (code) Quick actions. Files: `backend/dashboards/actions.py`; `views.py`. Tests:
  `test_dashboard_actions.py`. Scenarios: `an-action-that-no-longer-applies-is-not-offered`, and
  the data part of `each-action-explains-itself`. Demo: any persona.
- [ ] b4 (code) Entry path for sourced rows. Files: `backend/terminology/seed_loader.py`,
  `backend/terminology/seed/README.md`, `backend/dashboards/apps.py`: model `organ_system_panel`
  in the loader, and a registration hook through which `dashboards` adds `trend_rule` and
  `clock_uncertainty` (source mandatory; an unknown analyte is refused; upsert by natural key).
  No seed file is added. Tests: `test_seed_dashboard_rows.py`; `test_seed_reference.py` and
  `test_getbased_mapping_seed.py` stay green. Demo: the path by which sourced rows reach the demo
  database once M09-Q2 is answered.

## TG-c — Ports and the views that use them (backend, no new dependency)

- [ ] c1 (code) Ports. Files: `backend/dashboards/ports.py` (the eight typed ports of `design.md`
  4.2, the default `unavailable / module_not_available`, a registry tests can replace); `ports` map
  in the dashboard answer. Tests: `test_dashboard_ports.py` (defaults; a fake provider's data pass
  through with their sources; a provider that returns a bare number is refused).
- [ ] c2 (code) Percentile on tile, biomarker page and sheet. Files: `groups.py`, `series.py`.
  Tests: `test_dashboard_percentile.py` (fake provider). Scenarios: `percentile-shown-per-marker`,
  `insufficient-reference-data`, `missing-sex-is-named`. Demo: NR with sex and birth date, ST
  without sex (`w7`; M09-Q23).
- [ ] c3 (code) Cohort reference and view. Files: `groups.py`; route
  `biomarkers/<loinc_code>/cohort/`. Tests: `test_dashboard_cohort.py`. Scenarios:
  `inline-reference-on-the-tile`, `dedicated-view-shows-the-distribution-honestly`. Demo: NR
  (enough), ST (too small) (`w6`).
- [ ] c4 (code) Literature versus observed. Files: `backend/dashboards/evidence.py`; route
  `evidence/`. One entry per current intervention; an intervention name is resolved to a registry
  substance by the existing exact-match rule, otherwise `intervention_not_resolved`. Tests:
  `test_dashboard_evidence.py`. Scenarios: `prediction-beside-reality`,
  `one-column-missing-is-said-not-filled`, `evidence-content-is-attributed`. Demo: one of NR's
  substances (`w5`, `w6`).
- [ ] c5 (code) Demo stubs. Files: `backend/dashboards/demo_ports.py` (one `demo_stub` per port,
  ids `w1` to `w8`, each reading the recorded result that `load_demo` stored for the persona);
  `backend/demo/models.py` and a `demo` migration (a table for recorded port results, each row
  tied to a demo user). Tests:
  `test_dashboard_demo_ports.py` (outside demo mode a stubbed port is `unavailable`; in demo mode
  it returns the recorded result; `tools/demo/stubs.py` resolves every id). Demo: the recorded
  results produced by the owning modules' slices; a port with none stays `unavailable`.

## TG-d — Publication choice and public dashboard (backend, no new dependency)

- [ ] d1 (code) Publication choice and withheld markers. Files: `models.py` (`OutcomePublication`,
  `OutcomePublicationEvent`, `WithheldMarker`), migration `0003`, `visibility.py`; route
  `visibility/` (`GET`, `PUT`). Tests: `test_dashboard_visibility.py`. Scenarios:
  `switching-to-private-takes-effect-at-once`, and the owner part of
  `nothing-is-public-before-the-owner-chooses`. Demo: ST public with one withheld marker, NR
  public, CG undecided (g1).
- [ ] d2 (code) Public dashboard. Files: `scope.py` (`Scope.public`), `public_views.py`,
  `public_urls.py`; `api_urls.py` (the `public/` include, after `public/protocols/`); throttle scope
  `public_dashboards`. Tests: `test_public_dashboard.py`; `test_dashboard_scope_matrix.py` (one user with a withheld
  marker, an unconfirmed result, a retracted result, a private protocol and a genomic item; every
  endpoint and scope). Scenarios: `nothing-is-public-before-the-owner-chooses`,
  `a-withheld-marker-is-absent`, `unconfirmed-results-are-not-public`,
  `the-date-of-birth-is-never-public`, `private-and-unknown-users-look-the-same`. Demo: ST's and
  NR's public pages; CG's address answers "not found".

## TG-e — Doctor sheet and sharing link (backend, no new dependency)

- [ ] e1 (code) Composition. Files: `backend/dashboards/sheet.py` (selection keys, sections,
  canonical JSON, hash), `sheet_views.py`, `sheet_urls.py`; `api_urls.py` (`doctor-sheets/`);
  throttle scope `doctor_sheets`; route `preview/`. Tests: `test_doctor_sheet_compose.py`.
  Scenarios: `everything-taken-is-listed-with-its-start-date`, `a-per-weight-dose-stays-per-weight`,
  `a-part-that-is-not-available-is-named-on-the-sheet`. Demo: CG. Depends on: b1, b2, c1.
- [ ] e2 (code) Stored sheets. Files: `models.py` (`DoctorSheet`, `ShareLink`), migration `0004`;
  list, create, read with stale marks, delete. Tests: `test_doctor_sheet_store.py`. Scenarios:
  `preview-equals-the-stored-sheet`, `a-stored-sheet-does-not-change`,
  `a-value-withdrawn-later-is-marked`, and the backend part of `handover-artifact`. Demo: CG's
  stored sheet, generated on the date of CG's last lab point (g1).
- [ ] e3 (code) Links for the owner. Files: `backend/dashboards/sharing.py`; routes
  `<id>/links/` and `links/<id>/revoke/`; settings for the allowed lifetimes; throttle scope
  `share_create`. Tests: `test_share_links_owner.py`. Scenarios:
  `secrets-are-shown-once-and-stored-only-as-hashes`, `a-link-without-an-expiry-cannot-be-created`,
  `deleting-a-sheet-removes-its-links`. Demo: CG's four links (g1). The default lifetimes wait for
  Q27 (M09-Q8); the code reads them from settings.
- [ ] e4 (code) Opening a link. Files: `public_views.py`, `public_urls.py` (route `share/open/`);
  settings for the number of failures and the lock time; throttle scope
  `share_open`; response headers. Tests: `test_share_links_open.py` (also: a JSON body that is not
  an object gets `400`). Scenarios: `recipient-opens-the-link`, `link-expired-or-revoked`,
  `wrong-password`, `repeated-wrong-passwords-are-throttled`, `link-shows-only-selected-items`,
  `refusals-reveal-nothing`, `a-locked-link-refuses-even-the-right-password`,
  `no-trace-of-the-recipient-is-stored`. Demo: CG's active, revoked and expired links. The default
  limit and lock time wait for Q31 (M09-Q9).
- [ ] e5 (code) Erasure. Files: `backend/accounts/views.py` (the notice names doctor sheets, sharing
  links and the publication choice). Tests: `test_account_erasure.py` (every table of `dashboards`
  is empty for the user after "delete everything"). Depends on: d1, e2, e3.

## TG-f — Pages (frontend, no new dependency)

- [ ] f1 (code) Client library and strings. Files: `frontend/src/lib/dashboard.ts`, `doctor.ts`,
  `share.ts` (typed fetchers that return a tagged outcome, the pattern of
  `frontend/src/lib/labs.ts:633-638`); `frontend/src/lib/i18n.ts` (`DashboardStrings`,
  `DoctorStrings`, `ShareStrings`, `PublicDashboardStrings`; English complete; Italian and Chinese
  fall back and are marked `lang="en"`). Tests: `dashboard-codes.test.ts` (every status, reason,
  signal and quick-action code of the contract has an English sentence). Scenarios:
  `every-code-has-a-sentence`. Depends on: s2.
- [ ] f2 (code) `/dashboard`. Files: `frontend/src/app/dashboard/{layout,page}.tsx`;
  `frontend/src/components/dashboard/{Headline,QuickActions,GroupGrid,MarkerTile,PortNotice,Sources}.tsx`;
  links from `/more` and `/today`; `frontend/e2e/routes.json` and fixture `dashboard.json`.
  Tests: `dashboard.test.tsx` (axe; no request other than `GET /api/dashboard/`). Scenarios (page
  part): `each-action-explains-itself`, `headline-then-grid`,
  `graceful-fallback-when-the-clock-is-missing`, `status-is-readable-without-colour`,
  `no-ai-on-the-dashboard`. Demo: ST (fallback headline, "Not in a group"), CG (group with reasons).
- [ ] f3 (code) Chart and table components. Files:
  `frontend/src/components/dashboard/{BiomarkerChart,SeriesTable,RangeBands,SpanBars,TrendNote}.tsx`
  (inline SVG; summary sentence; table; no chart library). Tests: `dashboard-chart.test.tsx`
  (axe; the values printed are the strings of the fixture, unchanged). Scenarios:
  `the-table-says-what-the-chart-says`, `the-three-ranges-stay-three-bands`, and the page part of
  `accessible-alternative` and `a-change-of-laboratory-is-flagged`.
- [ ] f4 (code) `/dashboard/biomarkers/[code]`. Files: `frontend/src/app/dashboard/biomarkers/[code]/page.tsx`
  (shell placeholder); `backend/biohackit/frontend_views.py` (`DYNAMIC_ROUTES`); `routes.json` and
  fixture. Tests: `dashboard-biomarker.test.tsx`; `backend/tests/test_frontend_export_serving.py`
  stays green. Scenarios (page part): `chart-shows-when-an-intervention-was-active`,
  `too-few-points`, `no-rule-no-trend`. Demo: CG (spans), NR (longest series). Depends on: f3.
- [ ] f5 (code) `/dashboard/clocks`. Files: `frontend/src/app/dashboard/clocks/page.tsx`,
  `components/dashboard/ClockList.tsx`; `routes.json`. Tests: `dashboard-clocks.test.tsx`.
  Scenarios (page part): `multiple-clocks-shown-honestly`,
  `no-uncertainty-source-no-headline-delta`. Demo: NR.
- [ ] f6 (code) Cohort reference and `/dashboard/biomarkers/[code]/cohort`. Files: the page,
  `components/dashboard/CohortView.tsx`, the inline reference in `MarkerTile.tsx`;
  `DYNAMIC_ROUTES`; `routes.json`. Tests: `dashboard-cohort.test.tsx`. Scenarios (page part):
  `inline-reference-on-the-tile`, `dedicated-view-shows-the-distribution-honestly`. Demo: NR, ST.
- [ ] f7 (code) `/dashboard/evidence`. Files: the page, `components/dashboard/EvidenceColumns.tsx`.
  Tests: `dashboard-evidence.test.tsx` (the cohort sentence of every locale is the approved
  template; the attribution is rendered). Scenarios: `the-observed-column-never-claims-a-cause`,
  and the page part of `prediction-beside-reality` and `evidence-content-is-attributed`. Demo: NR.
- [ ] f8 (code) `/dashboard/visibility`. Files: the page, `components/dashboard/VisibilityForm.tsx`.
  Tests: `dashboard-visibility.test.tsx`. Scenarios (page part):
  `nothing-is-public-before-the-owner-chooses`, `a-withheld-marker-is-absent`. Demo: CG (undecided,
  sees the invitation), ST (one withheld marker).
- [ ] f9 (code) `/doctor`: choose, preview, store. Files: `frontend/src/app/doctor/{layout,page}.tsx`,
  `components/doctor/{SheetBuilder,SheetView}.tsx`; link from `/more` and from the quick action;
  `routes.json`. Tests: `doctor-builder.test.tsx` (axe). Scenarios (page part): `handover-artifact`,
  `preview-equals-the-stored-sheet`. Demo: CG.
- [ ] f10 (code) `/doctor/sheets/[id]`: stored sheet, print layout, links. Files: the page,
  `components/doctor/ShareLinks.tsx`, print rules in `frontend/src/app/globals.css`;
  `DYNAMIC_ROUTES`; `routes.json`. Tests: `doctor-sheet.test.tsx`; `frontend/e2e/doctor-sheet-print.spec.ts`
  (the print media hides navigation, banner and buttons). Scenarios (page part):
  `secrets-are-shown-once-and-stored-only-as-hashes`, `a-value-withdrawn-later-is-marked`,
  `the-shared-sheet-prints-without-navigation`. Demo: CG's sheet and links.
- [ ] f11 (code) `/share`. Files: `frontend/src/app/share/{layout,page}.tsx` (the layout sets
  `robots` to no index); `BottomNav.tsx` and `InstallPrompt.tsx` (not rendered on `/share` and
  `/u`); `routes.json`. Tests: `share.test.tsx`
  (the token is read from the fragment and sent only in the request body; a wrong password keeps
  the typed value and names the error; paste is not blocked). Scenarios:
  `the-link-token-never-reaches-the-server-in-an-address`, and the page part of
  `recipient-opens-the-link`, `wrong-password`, `link-expired-or-revoked`. Demo: CG's demo link,
  listed on `/demo`.
- [ ] f12 (code) `/u` and `/u/biomarker` (the username and the code are query parameters, so no
  dynamic route is needed; `design.md` D19). Files: the two pages,
  `components/dashboard/PublicDashboard.tsx`; `routes.json`.
  Tests: `public-dashboard.test.tsx`. Scenarios (page part): `unconfirmed-results-are-not-public`,
  `private-and-unknown-users-look-the-same`. Demo: ST and NR.
- [ ] f13 (docs) Documentation. Files: `docs/api-dashboard.md`; `docs/ai-surfaces.md` (rows under
  "Deterministic, not AI") and its generated page; `frontend/src/content/user-guide.json` (the
  dashboard and the doctor sheet leave "later"); `docs/architecture.md`; `docs/CHANGELOG.md`.
  Tests: `test_ai_surfaces_map.py`, `test_api_reference_doc.py`, `test_architecture_doc.py`,
  `test_changelog_doc.py` and `test_user_guide_doc.py` stay green.

## TG-w — Wiring the ports to real modules (each waits for its module)

- [ ] w1 (code) `adherence_summary` reads M05's adherence figures; the stub and its marker go.
- [ ] w2 (code) `measurement_gaps` reads M05's due and overdue measurements.
- [ ] w3 (code) `safety_markers` reads M08's safety rules.
- [ ] w4 (code) `open_alerts` reads M08's alerts (and M07's evidence-change alerts).
- [ ] w5 (code) `literature_predictions` reads M07's claims and the Outcome↔Biomarker link.
- [ ] w6 (code) `cohort_reference` reads M12's cohort aggregates.
- [ ] w7 (code) `population_percentile` reads M12's percentile.
- [ ] w8 (code) `uploaded_clock_readings` reads uploaded clocks once `biomarkers-and-labs` stores them.

For each: the default is replaced by a call into the owning module; the contract test runs on real
rows; the demo record is produced by the owning module's slice; the scenarios that the port serves
are re-tagged on a test without a fake provider.

## TG-x — Waiting for a decision

- [ ] x1 (code) Server-side PDF file of a sheet. Blocked by: M09-Q12 and scan topic (b); until then
  no package is added to `backend/pyproject.toml`.
- [ ] x2 (code) Sharing link for the whole profile. Blocked by: M09-Q16.
- [ ] x3 (code) Chart library instead of the hand-written component. Only if the scan and M09-Q18
  say so; the API does not change.
- [ ] x4 (code) Italian and Chinese text of the doctor-facing pages. Blocked by: M09-Q19; Chinese
  text needs a native reviewer, as decided for substance names (`docs/QUESTIONS.md:569`).
- [ ] x5 (code) A slot for the dashboard in the bottom bar and the sign-in landing page. Blocked
  by: M09-Q17.
- [ ] x6 (code) Headline delta on a real instance. Blocked by: the PhenoAge analyte binding (Q79,
  M09-Q7), a cited uncertainty (M09-Q3) and a profile form for date of birth and sex
  (`accounts-and-profiles`).

## TG-g — Demo data, walkthrough and final coherence

This group is last in the file because its last task closes the change. g1 and g2 start as soon as
TG-f is done; they do not wait for TG-w or TG-x. Every later task that changes a port or a demo
record ends by running the check of g3 again.

- [ ] g1 (code) Demo records of this module. Files: `backend/demo/personas.py` and
  `backend/demo/load.py` (a registry of persona sections, so that `demo` does not import
  `dashboards`); `backend/dashboards/demo_section.py` (builds the publication choice, the
  validation states, CG's protocol history and `measures`, the selection of CG's sheet and the
  link offsets; loads them through `protocols.services`, `dashboards.visibility`,
  `dashboards.sheet` and `dashboards.sharing`, never by direct writes),
  `tools/demo/check_dataset.py` (new keys), `frontend/src/app/demo/page.tsx` (the example doctor
  link with its password). Tests: `backend/demo/tests/test_personas.py` (the file is byte-identical
  for one seed) and `backend/tests/test_load_demo.py` (reload is idempotent; nothing is created on
  a database with a real user). Blocked by: the committed dataset (x05 b3a2), Q1445 to Q1447,
  M09-Q23 (item 5: without a dated import of earlier changes, CG's second version is dated on the
  load day).
- [ ] g2 (docs) Walkthrough `docs/review/walkthrough-m09.md` (x05 f-m09): the six flows of
  `design.md` section 6 with a staging link and a mobile and a desktop screenshot per step
  (`frontend/e2e/walkthrough-m09.spec.ts`, screenshots in git-ignored `data/review/m09/`); the
  table "scenario → demo records" of `design.md` 9.3 filled with record identifiers; every step
  that shows a recorded port result is marked as stubbed. Depends on: g1, TG-f.
- [ ] g3 (code) Demo coherence for this module (final task). Extend the demo check of x05 g1 with
  the five rules of `design.md` 9.4: each record names an existing persona, analyte, protocol and
  version; dates lie inside the persona's timeline; the sheet holds only CG's own items; ST's
  public view is a subset of ST's own; a port without a recorded result is reported. The check
  lists, by name, every one of the 81 scenarios that no demo record shows, and fails on an
  incoherent reference. Tests: `test_demo_coherence_m09.py` on a fixture dataset. Depends on: g1, g2.
