# M09 design

## 1. Decisions
| # | Decision |
|---|---|
| D1 | One new app `backend/dashboards/`. It imports from `core`, `protocols`, `terminology`, `accounts`, `demo`; none of them imports it. |
| D2 | Views are computed at request time and never stored. A constant number of queries per request, asserted by a test. Only doctor sheets, links, trend rules and clock uncertainties are stored. |
| D3 | A group is a stored `core.OrganSystemPanel` row with its source. Code adds "Biological clocks" and "Not in a group". One set of groups serves "family" and "organ system" (Q2595). |
| D4 | The reason a marker is monitored comes from the `measures` of the owner's active or paused protocols (`efficacy`, `safety`, `baseline`). Never typed, never AI. |
| D5 | A derived element has `status`: `ok`, `not_determinable` (data or cited reference missing) or `unavailable` (module not built), with a `reason` code from section 4. |
| D6 | Headline: the age delta needs a clock reading, a birth date and a cited uncertainty. Otherwise the coverage summary is the headline and says why (Q2597). |
| D7 | Age = completed years at the date of the result. |
| D8 | Used for latest value, ranges, trend and sheet: every result except `retracted` and `disputed`. Those stay listed with their state. Date = `collected_at`, else `reported_at`. |
| D9 | Trend only with a stored, cited `TrendRule`; never with fewer than three results (Q2598). Signals have no life cycle. |
| D10 | A doctor sheet is a fixed snapshot. The server composes it; the client sends only the selection, a name and a note (Q2601). |
| D11 | PDF = print layout and the browser's "Save as PDF" (Q2601). |
| D12 | Link = `/share#<token>`. The token is in the fragment and in a POST body, never in a requested address. Token and password are generated, shown once, stored as hashes. |
| D13 | Charts are one inline SVG component without a library. The table is always available. |
| D15 | Overdue, to do now and adherence come only from M05 (`planning`, `dailylog`), through `ports.py`. Until those apps exist the port answers `unavailable`, so M09 can be built and tested before M05. Nothing is computed twice. |
| D16 | One service builds the answer for an owner; the public route calls it with the person and removes the actions. No second serializer with its own rules. |
| D14 | The API returns codes, never sentences. Each code has a string in `frontend/src/lib/i18n.ts`. |

## 2. Data model (nothing seeded)
**`TrendRule`** (extends `terminology.SourcedModel`): `biomarker` (FK, null = generic rule); `min_points` (CHECK ≥ 3); `min_span_days` (null); `slope_basis` (blank, `analyte_unit_per_365_days`, `fraction_of_mean_per_365_days`), `slope_threshold`, `min_r_squared` (all three set or none); `jump_basis` (blank, `analyte_unit`, `fraction_of_previous_value`), `jump_threshold` (both or none); `unit` (required for an analyte-unit basis, equal to the analyte's unit). At least one of slope or jump. One rule per analyte, one generic; a generic rule cannot use an analyte-unit basis.

**`ClockUncertainty`** (extends `SourcedModel`): `clock_key`, `constants_version` (blank = any), `half_width_years` (> 0), `meaning` (what the source says the interval is). Unique on the first two.

**`DoctorSheet`**: `owner` (CASCADE), `created_at`, `schema_version`, `patient_label` (blank), `note` (blank), `selection` (JSON list), `payload` (JSON, decimals as text), `payload_sha256`. `save()` refuses an update.

**`ShareLink`**: `sheet` (CASCADE), `token_hash` (SHA-256, unique), `password_hash` (Django hasher), `created_at`, `expires_at` (not null, after creation), `revoked_at`, `failed_attempts`, `last_failed_at`, `locked_until`, `open_count`, `last_opened_at`. Counters change with `F()`. No address or browser is stored.

Decimals go through `require_exact`, like the ranges in `terminology`. Sheets and links are not registered in the admin.

## 3. Services
| File | Does |
|---|---|
| `states.py`, `subject.py` | codes; age and sex at a date |
| `series.py` | all results of one analyte: points, comparison value (`core.result_ranges.comparison_value`), three ranges per point, previous result, change points |
| `spans.py` | intervention spans |
| `trends.py` | pure `Decimal` arithmetic: least squares, jump, critical value |
| `groups.py` | groups, tiles, reasons, protocol list |
| `clocks.py` | PhenoAge readings and headline |
| `actions.py` | quick actions |
| `attention.py` | the block "What to do first": pure function over signals, plan and adherence |
| `ports.py` | plan and adherence from M05; cohort, percentile and evidence later. A missing module returns `unavailable / module_not_available` |
| `sheet.py`, `sharing.py` | sheet composition and hash; links |

**Change point.** Between two consecutive results that count, when laboratory or method differ (trimmed, case-folded; "not stated" is a value).

**Spans.** Walk the versions of each protocol. An item is active in a version that contains it with state `active`. A span starts by the rule of `backend/protocols/omop.py` `_start_date` (made public, not copied) and ends on the date of the first later version where the item is not active; otherwise it is open. A Draft has no version, so no span. A therapy gives one open span from its start date. A start before `tracked_since` is marked "declared by you".

**Trend, in this order.** (1) Keep the latest run of results with the same laboratory and method. (2) Fewer than three: `insufficient_points`. (3) No rule: `no_rule`. (4) Fewer points or days than the rule asks: `insufficient_points` or `insufficient_span`. (5) Least squares on days since the first point; slope shown per 365 days with R², standard error, points used and the rule's source.

**Critical value.** The latest result is outside the single stored `SafetyThreshold`. None or several stored: no signal.

**Safety marker.** A marker with purpose `safety`: "never measured", or days since the last result, plus since when the protocol has been active. "Overdue" and "to do now" only as the plan of M05 gives them.

**Quick actions.** `add_lab_report` and `prepare_for_doctor` always; `import_csv` when there is no report; `describe_protocol` when there is no protocol; `mark_today` when an active protocol exists; `confirm_results` when a result is still `entered`.

## 4. Codes
- Data: `no_results`, `no_dated_result`, `no_value_in_analyte_unit`, `all_results_excluded`.
- Ranges: `no_range`, `ambiguous_several_thresholds`, `no_birth_date`, `no_sex`. Groups: `no_groups_defined`.
- Clocks: `no_clock_reading`, `inputs_undated`, `no_uncertainty_source`, and the codes `core.phenoage` and `core.phenoage_binding` already return.
- Trend: `no_rule`, `insufficient_points`, `insufficient_span`. Later parts: `module_not_available`.
- Signals: `sustained_trend`, `sudden_jump`, `critical_value`.

## 5. API
| Route | Methods | Notes |
|---|---|---|
| `/api/dashboard/` | GET | headline, actions, protocols, groups, later parts |
| `/api/dashboard/biomarkers/{loinc_code}/` | GET | 404 for a code not in the registry; 200 with `no_results` when the owner has none |
| `/api/dashboard/clocks/` | GET | |
| `/api/public/people/{display_name}/dashboard/`, `…/biomarkers/{loinc_code}/`, `…/clocks/` | GET | same schemas; `actions` is an empty list; no session read; 404 with one body for an unknown name and for a person who has not accepted the public posture |
| `/api/doctor-sheets/options/` | GET | everything selectable, with the default selection |
| `/api/doctor-sheets/preview/` | POST | 400 on an unknown selection key; nothing stored |
| `/api/doctor-sheets/` | GET, POST | 409 at the maximum number of sheets (setting) |
| `/api/doctor-sheets/{id}/` | GET, DELETE | 404 for another user's sheet; GET marks withdrawn values |
| `/api/doctor-sheets/{id}/links/` | GET, POST | POST returns token and password once; 400 on a lifetime not allowed |
| `/api/doctor-sheets/links/{id}/revoke/` | POST | |
| `/api/public/share/open/` | POST `{token, password}` | 404 with one body for unknown, expired, revoked, deleted; 403 wrong password; 429 locked, with `Retry-After` |

Owner routes use the default authentication and hold no user id. The public route reads no session, sets no cookie, is throttled, and answers with `Cache-Control: no-store`, `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`. A body that is not an object is a 400. Every decimal is text. Mappings: a series point is FHIR Observation and OMOP MEASUREMENT; a span is OMOP DRUG_EXPOSURE without its end; everything else is `x-mapping: none`.

**Selection keys.** `taking:<protocol>:<version>:<index>`, `therapy:<id>`, `marker:<loinc_code>`, `profile:age_sex`, `section:nutrition`, `section:exercise`. Default: all interventions of active protocols, all therapies, all markers with a reason or a result, and `profile:age_sex`.

**Never on a sheet:** e-mail, date of birth, original files, genomic items, `product_id`, `units_per_day`. A dose per body weight stays per body weight.

## 6. Screens
Words below are the English text. `‹…›` is a value from the API. On every screen: loading uses `role="status"`; a failure says "We could not load this. Try again." with a button; offline shows the same.

### 6.1 `/dashboard`
In this order, one column at 320 px:
0. **What to do first** (6.7).
1. **Headline.** With a delta: "‹delta› years (± ‹half width›) compared with your age", then "‹clock› · ‹laboratory› · ‹date›" and what the interval means. Without: "You have results in ‹k› of ‹m› groups. Newest result: ‹n› days ago." and "Why no biological age: ‹reason›."
2. **What you can do.** Quick actions, each with title and subtitle.
   - Add a lab report — Type in the results of a blood test.
   - Import a file — Read results from a CSV file.
   - Describe your protocol — Write down what you take and why.
   - Mark today — Say what you took today.
   - Confirm your results — ‹n› results are not confirmed yet.
   - Prepare for my doctor — Make a sheet you can print or share.
3. **Your protocols.** "‹title› — ‹level› — ‹state›"; paused: "paused since ‹date›". Active: "Taken as planned: ‹percent›% — ‹On track|Slipping|Off track›, last 30 days. ‹n› not marked." linked to `/log/history`; `too_few_marks`: "Too little was marked to judge (‹marked› of ‹due›)."; port unavailable: the line is absent.
4. **Groups.** Heading "‹group›: ‹present› of ‹expected› markers, newest ‹n› days ago". Tiles inside, then "Biological clocks", then "Not in a group".
5. **Not available yet.** One line: "Comparison with other people, population percentile and published evidence are not available yet."

**Tile.** Name; latest value, unit, date, state; "Before: ‹value› ‹unit›, ‹date›"; "Different laboratory" when it applies; one line each for laboratory range, optimal range and safety threshold ("inside", "above", "below" or "none stored"); "Monitored for: ‹purpose› (‹protocol›)" or "No reason recorded. This marker is not in any of your protocols."; signals. The whole tile links to the marker page.

**Empty.** "Nothing here yet. Add a lab report or describe your protocol to start." with those two actions. No groups stored: "No grouping is defined yet. All your markers are listed below."

### 6.2 `/dashboard/biomarkers/[code]`
Name and code; "‹n› results, from ‹first› to ‹last›. Latest: ‹value› ‹unit› on ‹date›."; chart; button "Show as table"; ranges with source; trend; why monitored; results not used, with the reason; sources.
- Chart: points, three separately labelled bands, spans as bars labelled "‹name› ‹amount› ‹unit›, v‹n›", a broken line at a change point.
- Table: date, value, unit, laboratory, method, state, active interventions.
- Trend: "No trend is calculated: no rule with a source is stored." / "A trend needs at least ‹n› results from the same laboratory. You have ‹k›." / "‹marker› changed by ‹slope› ‹unit› per 365 days over ‹n› results (R² ‹r›, standard error ‹se›). Rule: ‹source›."
- Critical value: "The latest value is ‹above|below› the safety threshold of ‹source›. Show this to your doctor." with a link to `/doctor`. Never a compound or a dose.
- Empty: "You have no result for this marker." with "Add a lab report". Unknown code: "This marker does not exist."

### 6.3 `/dashboard/clocks`
One card per reading: clock, constants version, laboratory, date, value, age used, inputs, uncertainty or "No uncertainty with a source is stored, so no comparison with your age is shown." Fixed sentence: "Different clocks measure different things. Do not compare them with each other." Empty: "No biological clock can be calculated. Missing: ‹inputs›."

### 6.4 `/doctor`
1. **Choose.** Checkboxes by section, defaults ticked; "Name to print (optional)"; "Note for the doctor (optional)".
2. **Preview.** Exactly the sheet. "Back", "Save this sheet".
3. **Your sheets.** Date, name, number of active links. Empty: "You have no saved sheet."

### 6.5 The sheet (`/doctor/sheets/[id]` and `/share`)
Title "Protocol sheet", name, date and time zone. Sections: Taking now (name, dose, schedule, route, since when, why); Therapies; Markers (latest, before, ranges, reason, signals); Food and exercise when selected; Note; Limits; Sources. A selected section without data says "Nothing recorded".
- Alerts: "Automatic alerts are not available yet. Signals calculated from the stored results are listed with each marker."
- Limits: "These data were recorded by the person. This sheet describes; it does not advise treatment."
- A later withdrawal: "Withdrawn by the owner after this sheet was made."
- Owner only: "Print or save as PDF"; "Create a link" with a choice of lifetime; the list of links (state, expiry, openings, failed attempts, "Revoke"); "Delete this sheet" after a confirmation.
- New link: link and password shown once, each with "Copy", and "You will not see these again. Send the link and the password in two different ways."

### 6.7 The block "What to do first"
Cards, one under the other; heading of the block "What to do first". Each card: icon, kind in words, sentence, origin in small text, one button.
| Kind (order) | Sentence | Origin | Button |
|---|---|---|---|
| Critical value | "‹marker› is ‹value› ‹unit›, ‹above|below› the safety threshold." | "Threshold: ‹source›" | "Prepare for my doctor" → `/doctor` |
| Overdue | the sentence of the plan (M05 design 6.6) | "Fixed rule, reviewed by AI" | "Plan the test" → `/planner` |
| To do now | the sentence of the plan | as above, or "You declared it" | "Plan the test" |
| Off track | "You took ‹percent›% of the marked intakes of ‹protocol› as planned in the last 30 days." | "Your own marks" | "Open the log" → `/log/history` |
| Trend, jump | the trend sentence of 6.2 | "Rule: ‹source›" | "See the marker" |
- Within a kind: more days overdue first; then the name of the marker.
- More than five: "Show ‹n› more".
- None: "Nothing is flagged today." then, when the plan has gaps, "Not everything could be checked: ‹n› items." — "See what" → `/planner`. Never "everything is fine".
- Public view: third person ("‹name› has never measured ‹marker›."), no buttons.

### 6.8 `/u/[name]`, tab "Dashboard"
The public page of a person (M05 design 6.10; whoever builds the first tab builds the page). Order: first block, headline, protocols, groups. Tiles link to `/u/[name]/biomarkers/[code]`. "‹name› chose to make these data public. They describe one person and are not advice."

### 6.9 Rules for every screen, so that nobody has to choose
- **Order.** Groups: the stored `order`, then "Biological clocks", then "Not in a group". Tiles in a group: those with a signal first, then by name in the language shown. Protocols: active, paused, draft; then title.
- **Numbers.** Shown with the decimals stored, never rounded or padded; decimal separator of the language; a space before the unit; `<` and `>` kept as reported. Percentages are whole numbers.
- **Dates.** "3 Dec 2026" in English, "3 dic 2026" in Italian; the relative form ("12 days ago") only beside the full date.
- **Chart.** Width of the column, height 240 px (200 px under 400 px). Time axis from the first to the last result, with 5% margin; one result: a single point and the sentence "One result. A second one is needed to compare." Value axis from the lowest to the highest of values and stored range limits, with 5% margin; it does not start at zero, and the text under it says so: "The vertical axis does not start at zero." More than 60 results: all points, no labels on them. Spans: at most 6 bars, active ones first; "‹n› more in the table".
- **Colour.** Never alone: each status has its word and its icon. Green, orange and red are used for the adherence band only; inside or outside a range is said with words and a symbol (▲ ▼ ●), because outside a laboratory range is not always bad.
- **Tile height** is free. Names are never cut; they wrap.
- **Print.** A4, black on white, 11 pt, page numbers, title and date on each page, no colour needed to read it, a marker never split over two pages.
- **Reload.** Data are read when the page opens. No polling.

### 6.10 Example of the first screen (invented, no clinical meaning)
```
What to do first
  ! Overdue      Substance A active for 94 days, Marker A overdue by 34.
                 Fixed rule, reviewed by AI                [Plan the test]
  o To do now    Do this test now: you have never measured Marker C.
                 Substance A active for 94 days.           [Plan the test]
You have results in 2 of 5 groups. Newest result: 12 days ago.
Why no biological age: two of the inputs are missing.
Protocol R — Active
  Taken as planned: 72% — Slipping, last 30 days. 4 not marked.
Kidney: 2 of 3 markers, newest 12 days ago
  Marker A   41 unit   3 Dec 2026     Before: 38 unit, 1 Sep 2026
             ▲ above the laboratory range · optimal range: none stored
             Monitored for: safety (Protocol R)
```

### 6.6 `/share`
No navigation, sign-in or install prompt. "A protocol sheet was shared with you." Password field (paste allowed, show/hide), "Open the sheet".
- 403: "This password is not correct."
- 404: "This link is not valid, or no longer valid. Ask the person who sent it for a new one."
- 429: "Too many wrong passwords. Try again after ‹time›."

## 7. Accessibility and language
WCAG 2.2 AA. The chart is a `figure` with the summary sentence as its name; nothing exists only in the chart or only as colour; targets use `min-h-11`; focus moves to the new link block after creation. Every route passes the mobile gate at 320, 375 and 768 px. English is complete. Italian is complete for the sheet and `/share` (Q2604). Other text falls back to English with `lang="en"`.

## 8. Demo data
Uses the three synthetic personas of x05 b3c. Task g1 adds only what this module needs.
| Persona | Shows |
|---|---|
| Self-tracker | adherence in the orange band; coverage headline; markers not in a group; two results shown as two facts; missing sex |
| Clinician-guided | active protocol with a dose change inside the timeline, markers for efficacy and safety, a safety marker to do now, an overdue one, one sheet with an active, an expired and a revoked link |
| Researcher | the longest series, a change of laboratory, a paused protocol, the PhenoAge inputs |

Version dates inside the past are set only by the demo loader. A band, threshold, trend, group or headline delta appears in the demo only when r1 has stored its cited row; otherwise the page shows its reason sentence and g3 lists the scenario as not shown.
