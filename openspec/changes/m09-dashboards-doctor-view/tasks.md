# M09 tasks

- The overview was approved by Fabio on 2026-12-29. The parts added on that day (first block, adherence, public page) follow Q2605 to Q2610.
- **(core)** = done by the core team. All other tasks can go to a contributor. Order = dependency, unless "after" says otherwise.
- Each task includes its tests, with a `scenario:` comment for each scenario it covers, and passes the gates. Slugs belong to `dashboards-and-doctor-view`.
- Screens, words and states: `design.md` section 6. **If something is not written there, stop and ask on the ticket; do not choose.**
- Do not add a dependency, a number, a range, a LOINC code or a source.

## A. Before the code (core)
- [ ] s1 (core) Ecosystem scan `docs/ecosystem/m09-dashboards-doctor-view.md`: charts, print to PDF, password-protected sharing, trend detection. Regenerate the ecosystem page data. Done when: the ecosystem tests pass.
- [ ] s2 (core) Contract `openspec/contracts/m09/api.json` and `docs/contracts/m09.md` for the routes of design 5. Scenario: `series-result-is-mapped-view-models-are-not`. Done when: `tools/contracts/check.py` passes.
- [ ] r1 (core) Reference data proposal `docs/research/m09-reference-data.md`: cited sources for groups, ranges, safety thresholds, a trend rule and the PhenoAge uncertainty of the markers in the demo. Each number quoted with its source, or "not found". Fabio approves before any row is stored.

## B. Backend: markers over time
- [ ] a1 App `dashboards`, its settings, routes and throttles; `GET /api/dashboard/` for a user without data; `ports.py`. Scenarios: `a-module-that-is-not-present-is-reported-as-not-available`. Done when: the answer validates against the contract and another user's data never appears. After s2.
- [ ] a2 `series.py` and the biomarker route: points, previous result, excluded results, change points. Scenarios: `series-across-reports`, `retracted-and-disputed-results-are-left-out-of-the-computations`, `a-change-of-laboratory-is-flagged`, `a-result-in-another-unit-is-listed-not-plotted`.
- [ ] a3 Three ranges per point, with age and sex at that date; a variant of `core/result_ranges.py` that uses rows loaded once. Scenarios: `stratified-range-applies-when-the-profile-is-complete`, `missing-birth-date-is-named`. Done when: the existing range tests are unchanged and pass.
- [ ] a4 `spans.py`; `_start_date` in `protocols/omop.py` becomes public. Scenarios: `a-dose-change-ends-one-span-and-starts-another`, `a-paused-protocol-closes-its-spans`, `a-draft-gives-no-span`.
- [ ] a5 `TrendRule` and the trend evaluation, in the order of design 3. Scenarios: `sustained-trend`, `sudden-jump`, `too-few-points`, `no-rule-no-trend`, `fewer-than-three-results-is-always-insufficient`, `a-rule-below-the-floor-is-refused`, `a-trend-is-not-fitted-across-a-change-of-laboratory`, `a-raised-trend-names-its-rule-and-its-source`, `no-trend-rule-is-seeded`.
- [ ] a6 Critical-value signal. Scenarios: `latest-value-beyond-the-stored-threshold`, `no-threshold-no-signal`.

- [ ] a7 `ports.py` for M05: `plan(person)` and `adherence(person, protocol, first, last)`, with a fake used by the tests and by the page fixtures. Until M05 is merged the real one answers `unavailable`. Done when: the dashboard works with the M05 apps absent and with them present.

## C. Backend: dashboard
- [ ] b1 `groups.py`: groups, tiles, reasons, safety markers, protocol list. Scenarios: `group-shows-its-rationale`, `efficacy-and-safety-in-one-tile`, `no-grouping-is-stored`, `a-marker-without-a-recorded-reason-says-so`, `safety-marker-never-measured`, `overdue-needs-a-cadence-rule`, `a-missing-reference-is-named-not-hidden`, `same-data-same-dashboard`, `two-results-are-shown-as-two-facts`, `a-paused-protocol-is-shown-as-paused`. After a2 to a6.
- [ ] b2 `clocks.py`, `ClockUncertainty`, clocks route and headline; a variant of `core/phenoage_binding.py` that uses results loaded once. Scenarios: `headline-then-grid`, `graceful-fallback-when-the-clock-is-missing`, `no-uncertainty-source-no-headline-delta`, `multiple-clocks-shown-honestly`, `a-computed-clock-names-its-inputs-and-constants`, `a-clock-that-cannot-be-computed-says-why`, `the-delta-orders-nothing`.
- [ ] b3 `actions.py`. Scenarios: `each-action-explains-itself`, `an-action-that-no-longer-applies-is-not-offered`.
- [ ] b5 `attention.py` (design 6.7) and adherence on the protocols. After a5, a6, a7, b1. Scenarios: `the-order-of-the-first-block-is-fixed`, `nothing-to-do-is-not-said-to-be-fine`, `a-test-never-done-is-not-called-overdue`, `the-dashboard-and-the-log-agree`.
- [ ] b6 Public routes of the dashboard. After b2, b5 and M05 p1 (`is_public`). Scenarios: `anyone-reads-the-dashboard-of-a-person`, `no-public-dashboard-before-the-acceptance`. Done when: a test walks the whole answer and finds no e-mail, no date of birth and no sheet.
- [ ] b4 (core) `seed_reference` accepts groups, trend rules and clock uncertainties, source mandatory. No seed file. After a5 and b2.

## D. Backend: sheet and link
- [ ] e1 `sheet.py`: options, selection keys, composition, preview. Scenarios: `everything-taken-is-listed-with-its-start-date`, `a-per-weight-dose-stays-per-weight`, `a-part-that-is-not-available-is-named-on-the-sheet`. After b1 and b2.
- [ ] e2 `DoctorSheet`: store, list, read with withdrawn marks, delete; the erasure notice names sheets and links. Scenarios: `preview-equals-the-stored-sheet`, `a-stored-sheet-does-not-change`, `a-value-withdrawn-later-is-marked`.
- **e3, e4 and f8 wait for Q2609 (password or plain link).**
- [ ] e3 `ShareLink` for the owner: create, list, revoke. Lifetimes are a setting (Q2599). Scenarios: `secrets-are-shown-once-and-stored-only-as-hashes`, `a-link-without-an-expiry-cannot-be-created`, `deleting-a-sheet-removes-its-links`.
- [ ] e4 Opening a link. Limit and lock time are settings (Q2600). Scenarios: `recipient-opens-the-link`, `link-expired-or-revoked`, `wrong-password`, `repeated-wrong-passwords-are-throttled`, `link-shows-only-selected-items`, `refusals-reveal-nothing`, `a-locked-link-refuses-even-the-right-password`, `no-trace-of-the-recipient-is-stored`. **Reviewed by the core team for security before the merge.**

## E. Pages
Each page: axe test, entry in `frontend/e2e/routes.json` with a fixture, every state of design 6.
- [ ] f1 Fetchers `lib/dashboard.ts`, `lib/doctor.ts`, `lib/share.ts` and strings. Scenario: `every-code-has-a-sentence`. After s2.
- [ ] f2 `/dashboard` (design 6.1) and its navigation (Q2603). Scenarios: `status-is-readable-without-colour`, `no-ai-on-the-dashboard`.
- [ ] f2b The block "What to do first" and the adherence line (design 6.7). After b5 and f2. Done when: each row of the table in 6.7 has a test, with the empty and the more-than-five case.
- [ ] f3 Chart and table components. Scenarios: `the-table-says-what-the-chart-says`, `the-three-ranges-stay-three-bands`, `accessible-alternative`.
- [ ] f4 `/dashboard/biomarkers/[code]` (design 6.2); add the route to `DYNAMIC_ROUTES`. Scenario: `chart-shows-when-an-intervention-was-active`.
- [ ] f5 `/dashboard/clocks` (design 6.3).
- [ ] f6 `/doctor` (design 6.4).
- [ ] f7 `/doctor/sheets/[id]` with print layout and links (design 6.5); add to `DYNAMIC_ROUTES`. Scenarios: `handover-artifact`, `the-shared-sheet-prints-without-navigation`.
- [ ] f8 `/share` (design 6.6). Scenario: `the-link-token-never-reaches-the-server-in-an-address`.
- [ ] f10 Public dashboard tab and public marker page (design 6.8). After b6, f2b and f4. Done when: the page holds no control that writes.
- [ ] f9 Documentation: `docs/api-dashboard.md`, user guide, AI surfaces map ("deterministic"), architecture, changelog.

## F. Demo and review
- [ ] g1 Demo records of design 8, built through the services; only the demo loader may set past version dates. After x05 b3c.
- [ ] g2 Walkthrough `docs/review/walkthrough-m09.md` with a staging link and mobile and desktop screenshots per step.
- [ ] g3 Demo check: every reference exists, every date is inside the persona's timeline, and each scenario without a demo record is listed by name.

## Later (not tasks)
Wellness series on a chart;  assigned manager (M11b); alerts and safety rules (M08); literature vs observed (M07); cohort and percentile (M12); PDF file made by the server; uploaded clocks; link to a whole profile; Chinese text.
