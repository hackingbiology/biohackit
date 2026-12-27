# M09 design — dashboards and doctor view (DRAFT)

> Static draft of 2026-12-27: the repository was read, nothing was run. Evidence is cited as
> repo-relative `path:line`. Decisions are defaults for Fabio to confirm or reverse; each open one
> has an entry in `QUESTIONS.md` (ids `M09-Q…`, to be renumbered when they are appended to
> `docs/QUESTIONS.md`). No scientific number is written here: where one is needed, this document
> names the stored, cited row that must hold it.

Contents: 1 context · 2 decisions · 3 data model · 4 services and ports · 5 API · 6 pages and flows ·
7 accessibility and i18n · 8 privacy and consent · 9 demo data · 10 migration · 11 risks.

## 1. Context and constraints

### 1.1 Rules that bind this design

| Rule | Source |
|---|---|
| OpenSpec first; a test per scenario | `docs/ROADMAP.md:7-9`, `:22` |
| No invented data; every seed row cites a source; the LLM writes words, never numbers | `docs/ROADMAP.md:10-13`, `:16-19`; `openspec/project.md:24` |
| Plain language, WCAG 2.2 AA, mobile first, i18n (EN first, IT and ZH next), every number explained in one sentence | `docs/ROADMAP.md:14-15` |
| One process, one data directory, SQLite, no broker, no Node.js server; static export served by Django | `docs/ROADMAP.md:20-21`; `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:3-4`, `:92-93` |
| No external service is required to run | same file, `:114-115` |
| ORM-portable code only | same file, `:63-64` |
| The platform describes, never prescribes | `openspec/project.md:23`; `openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-4` |
| Every displayed number carries value, uncertainty, provenance and evidence level, or is "not determinable" | `openspec/specs/scientific-method-and-evidence/spec.md:45-51` |
| Aggregates are phrased as observation, never as cause | same file, `:37-43` |
| A trend is not derived from insufficient data, never from two measurements | `openspec/specs/statistical-methodology/spec.md:48-54` |
| A laboratory or method change inside a series is flagged | same file, `:28-34` |
| Every page usable at 320, 375 and 768 CSS px, no axe violation, targets at least 24×24 CSS px | `openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:10-24`; `docs/mobile-gate.md` |
| API responses with user data are never cached by the service worker | `docs/pwa.md` (Q503, `docs/QUESTIONS.md:533`) |
| Every feature is shown by coherent demo data: three personas, one timeline | `docs/ROADMAP.md:50-53`; `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:98-107` |
| Unbuilt computations are `demo_stub` functions, callable only in demo mode, listed by the gates | same file, `:62-71`; `backend/demo/stubs.py:21-45` |
| One contract per module with FHIR/OMOP mapping or `x-mapping: none`; coded fields carry their system | same file, `:10-19`; `docs/CONTRACTS.md:118-148` |
| A module change cites its ecosystem scan; no dependency without a recorded licence | `openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:3-19` |
| No AI model is enabled before a governance record exists (no LingSante enablement) | `openspec/changes/ai02-lingsante-evaluation/specs/ai-uses-and-attribution/spec.md:21-35` |
| Nothing from LOINC is committed by this change (rule of this drafting run); the LOINC table is never a seed file; tests use synthetic codes | `backend/terminology/seed/README.md:71-75`; Q79, `docs/QUESTIONS.md:244` |

### 1.2 What the code already gives

| Need | Exists | Where |
|---|---|---|
| Lab results with provenance, as-reported and normalised value, validation state | yes | `backend/core/models.py:293-345` |
| States left out of computations (`retracted`, `disputed`) | yes | `backend/core/phenoage_binding.py:44-46` |
| States that count for public statistics (`user_confirmed`, `source_verified`) | yes | `backend/core/models.py:210-213`; rule at `docs/QUESTIONS.md:235` |
| Value of a result in the analyte's unit, without converting here | yes | `comparison_value`, `backend/core/result_ranges.py:37-47` |
| A result against reference range, optimal range and safety threshold, kept apart, each with its source | yes | `result_ranges`, `backend/core/result_ranges.py:150-163` |
| Range selection by subject (age in whole years, sex, ancestry) | yes, but every caller passes an unknown subject | `backend/terminology/selectors.py:12-18`; `backend/core/views.py:578` |
| Named groups of expected analytes with a cited source; completeness and freshness | yes, nothing seeded (Q84) | `backend/core/models.py:553-572`; `backend/core/completeness.py:65-72` |
| PhenoAge engine and binding to one report | yes; the LOINC map is empty, so every request is refused (Q79) | `backend/core/phenoage.py:130-142`; `backend/core/phenoage_binding.py:38-42`, `:95-116` |
| Protocols with immutable versions and a `state` in each snapshot | yes | `backend/protocols/models.py:72-134`; `backend/protocols/services.py:31`, `:46-47` |
| Start date of an intervention from the version history | yes, as a private helper of the OMOP mapper | `backend/protocols/omop.py:43-70` |
| Protocol `measures`: LOINC code and purpose `efficacy | safety | baseline` | yes | `backend/protocols/facets.py:12`, `:214-225` |
| Publication of a protocol with withheld items; genomic items never public | yes | `backend/protocols/publication.py:17-18`, `:156-176` |
| Anonymous, throttled, read-only view pattern | yes | `backend/protocols/views.py:246-258` |
| Therapies with typed parameters and a start date; intake events with four states | yes | `backend/protocols/models.py:374-413`, `:195-264` |
| Profile with date of birth, sex, ethnicity; public flags on user and profile | fields yes; no write path for the biological fields | `backend/accounts/models.py:36`, `:69-75`; `backend/accounts/views.py:86-88` |
| Demo mode, demo users, provenance per demo value, stub helper | yes | `backend/biohackit/settings.py:160`; `backend/demo/models.py:25-57`; `backend/demo/stubs.py:21-45` |
| Dynamic routes in the static export through a shell page | yes, by an explicit table with a guard test | `backend/biohackit/frontend_views.py:24-31` |

### 1.3 What is missing and shapes the design

1. **No read of one analyte across reports.** Every lab read is per report or per result
   (`backend/core/urls.py:7-16`).
2. **No sourced reference data is stored.** No group (Q84), no range ("no value is seeded",
   `backend/terminology/models.py:96-98`; Q6 for optimal ranges, `docs/QUESTIONS.md:89`),
   no safety threshold (Q126, `docs/QUESTIONS.md:342`), no ratio definition (Q83), no PhenoAge
   LOINC code (Q79). A dashboard built today on a real instance shows values and dates and says
   "not determinable" for almost everything else. The design must make that state readable, not
   hide it.
3. **No uncertainty for a computed clock.** The research file compares constants and finds a
   "1-2 year offset" between two published constant pairs (`docs/research/phenoage-coefficients.md`,
   sections 1.5 and 1.6); it states no test-retest or standard-error figure. The headline
   requirement asks for an uncertainty interval (`openspec/specs/dashboards-and-doctor-view/spec.md:24`).
4. **Modules M05–M08 and M12 are not built**; their drafts are being written in parallel under
   `docs/drafts/2026-12-27/`. Their interfaces are not fixed, so this design defines its own ports
   and must be reconciled with those changes when they are accepted.
5. **No consent record and no per-marker withholding exist.** In `backend/` the word "consent"
   appears only in the erasure notice (`backend/accounts/views.py:159`) and in two comments about
   genomics (`backend/protocols/facets.py:155`, `backend/protocols/publication.py:5`). The existing public
   profile read returns the full date of birth (`backend/accounts/serializers.py:21-30`,
   `backend/accounts/views.py:131-139`).
6. **No demo dataset is committed** (`docs/DEMO-DATA.md:8-15`), a demo protocol is a Draft without
   a version (Q1445, `docs/QUESTIONS.md:675`), and a demo persona has no birth date or sex
   (`backend/demo/load.py:208`).
7. **The frontend has no chart code and three runtime dependencies** (`next`, `react`,
   `react-dom`, `frontend/package.json`); the backend has no PDF library (`backend/pyproject.toml`).

## 2. Decisions, with the alternatives considered

### D1 — One new app, `backend/dashboards/`
- **Decision.** All M09 code lives in a new Django app. It imports from `core`, `protocols`,
  `terminology`, `accounts` and `demo`; none of them imports from it. Where one of them must call
  into it (the seed loader for two of its tables, the demo generator and loader for its records),
  the app registers a function when it is loaded, the pattern of `backend/jobs/registry.py:31-35`.
- **Why.** `backend/core/views.py` already has 620 lines and `core` mixes lab storage with
  computed views. Module 13b will judge maintainability and modularity (`docs/ROADMAP.md:55-58`);
  a read-only app with one direction of imports is easy to judge and to remove.
- **Alternatives.** (a) Add to `core`: fewer files, but the app that stores lab data would also
  own sharing links and public endpoints. (b) Split into `dashboards` and `sharing`: cleaner on
  paper, but the sheet and its link share one snapshot model, and two apps for one capability is
  more ceremony than the code needs.

### D2 — Views are computed on read; only snapshots are stored
- **Decision.** The dashboard, the series, the signals and the public dashboard are computed from
  stored rows at request time and are never stored, as completeness and calculated ratios already
  are ("computed in code and never stored", `backend/core/models.py:553-556`, `:507-510`). Each
  endpoint runs a constant number of queries for one user (asserted by a test, as M04 does for the
  intake schedule, `openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:21`).
- **Why.** One user's data is small; a stored copy would need invalidation whenever a result, a
  validation state, a protocol version or a rule changes. Scalability is explicitly not a criterion
  (`docs/ROADMAP.md:57`).
- **Alternatives.** (a) A materialised table refreshed by a job of the jobs table: adds staleness
  and a second source of truth. (b) A cache of responses: responses with user data are never cached (Q503).
- **Batched reads.** Two existing helpers run one query per call: the range lookup of one result
  (`backend/core/result_ranges.py:88-105`, `:136-147`) and the binding of one clock input
  (`backend/core/phenoage_binding.py:105-110`). Each gets a variant that takes rows already
  loaded, with no change of behaviour for the existing endpoints, so that a series does not run a
  query per point and the clocks view does not run nine per report.
- **Exception.** A doctor sheet is a stored snapshot (D10), because it is a document handed to a
  third party and must not change after the owner has reviewed it.

### D3 — Groups are the stored panels; one set serves "family" and "organ system"
- **Decision.** A dashboard group is a `core.OrganSystemPanel` row: a name, the expected analytes
  and a cited source. The main spec speaks of "biomarker family" for the public dashboard
  (`spec.md:9-10`) and of "organ-system grid" for the personal one (`spec.md:23-24`); the
  wireframe draws one grid whose tiles are named like families
  (`openspec/wireframes/wireframes.md:65-83`). This change uses one set of groups for both. Two
  fixed groups are added by code: "Biological clocks" (D7) and "Not in a group" for analytes with
  results that no panel lists, so that no result is hidden. No panel is seeded (Q84).
- **Why.** A second taxonomy would be a second unsourced list. Membership of an analyte in "kidney"
  is a scientific statement and needs a source.
- **Alternatives.** (a) A group list in code with LOINC codes: commits LOINC content and an
  unsourced grouping. (b) Groups derived at run time from the panels of the user-supplied LOINC
  release: sourced and nothing is committed, but the panel import is not built and LOINC panels are
  order sets, not organ systems; kept as option (b) of M09-Q1. (c) Two models, one per taxonomy:
  only if Fabio wants two different sets (M09-Q1).
- **Consequence.** Until a panel is stored, the dashboard shows one group, "Not in a group", and a
  sentence saying that no grouping is defined yet (the wording of Q2248, `docs/QUESTIONS.md:907`).

### D4 — The reason a marker is monitored is derived, never typed
- **Decision.** A tile lists reasons, each with its origin:
  1. `protocol_measure`: the analyte is in the `measures` facet of the latest version of one of the
     owner's active or paused protocols, with its purpose (`backend/protocols/facets.py:214-225`);
  2. `safety_rule`: a rule of M08 links an active substance to the analyte (port `safety_markers`);
  3. none: "No reason recorded. This marker is not in any of your protocols."
  The same tile shows efficacy and safety purposes together (`spec.md:16-21`).
- **Why.** The scenario asks "which active compound requires them" (`spec.md:12-14`). A compound
  requires a marker only through a sourced safety rule; a purpose in the owner's protocol is the
  owner's own declaration. Both are data. A sentence written by a model would be an unsourced
  clinical claim.
- **Alternatives.** (a) An AI-written rationale: rejected by the frozen rule and by the s01
  requirement "Platform describes and never prescribes". (b) The registry attribute
  `Biomarker.role` (`backend/core/models.py:62`): it holds one role per analyte for everyone, while
  the same analyte is an efficacy marker in one protocol and a safety marker in another, so it is
  not used as a reason.

### D5 — Every element has an explicit state; nothing is estimated
- **Decision.** Every derived element of a payload is an object with `status` (`ok`,
  `not_determinable`, `unavailable`) and, unless `ok`, a `reason` code from a closed list (section
  4.3). The frontend has one translated sentence per code. `unavailable` means "the module that
  supplies this is not present on this instance"; `not_determinable` means "the data or the cited
  reference needed is missing". Neither is ever rendered as zero, as a dash without words, or as a
  greyed number.
- **Why.** Principles "fails loudly" and "stops instead of guessing" (`openspec/project.md:26`);
  `openspec/specs/analytics-and-open-data/spec.md:80-85`.

### D6 — The headline delta needs a cited uncertainty; otherwise the coverage fallback
- **Decision.** The headline is `biological_age_delta` only when all of these hold: a reading of
  the instance's declared headline clock exists; the profile has a date of birth; and an
  uncertainty interval is available, either stated with an uploaded reading or stored as a
  `ClockUncertainty` row with a cited source for that clock and constants version (section 3.2).
  Otherwise the headline is `data_coverage` (groups with data out of groups defined, age of the
  newest result) with the reason the delta is not shown. The clock group still lists the reading.
- **Why.** The spec wants the delta "with its uncertainty interval, clock, and lab"
  (`spec.md:28-31`); the project spec calls it "la metrica più comunicativa e la più fragile"
  (`docs/hackingbiology-project-spec.md:202`); the cross-cutting rule forbids a derived number
  without its uncertainty (`openspec/specs/scientific-method-and-evidence/spec.md:45-51`). The
  constants question alone moves PhenoAge by one to two years
  (`docs/research/phenoage-coefficients.md`, section 1.6), so a bare delta would claim a precision
  the method does not have.
- **Alternatives.** (a) Show the delta with the words "uncertainty not available": contradicts the
  scenario and the cross-cutting rule. (b) Derive an interval from the analytical variation of the
  nine inputs: needs a cited variation figure per analyte and a propagation method; possible later,
  as a stored method with its source. (c) Never show a computed clock as headline: loses the one
  clock every user can get from routine bloods. Asked as M09-Q3.
- **Not a ranking.** The delta appears on the owner's dashboard, on the public dashboard of that
  owner and on a sheet. No list of people or protocols is ordered or filtered by it, and no public
  endpoint accepts it as a sort key (`spec.md:24`). A test asserts this on the route table.
- **Declared default clock.** A setting names the headline clock (default: computed PhenoAge,
  because it is the same method for every user). No per-user override in this change (M09-Q4).

### D7 — Clock readings are listed one by one
- **Decision.** `GET /api/dashboard/clocks/` lists every reading: computed PhenoAge for each report
  where the existing binding and engine give a result, and uploaded clocks through the port
  `uploaded_clock_readings` once `biomarkers-and-labs` stores them. Each reading carries method, constants
  version or provider, laboratory, date, value, inputs used and uncertainty (or the reason there is
  none). Readings of different clocks are never drawn on one axis, averaged or subtracted
  (`spec.md:41-44`).
- **Age rule.** Chronological age at a date is the number of completed years, by comparing month
  and day, from `Profile.date_of_birth`. This is the whole-year age the range selector already
  expects (`backend/terminology/selectors.py:16`; "Age band in whole years",
  `backend/terminology/models.py:140`). The same integer is passed to PhenoAge as `age_years`.
  Whether PhenoAge should use fractional years is asked as M09-Q4; no year-length constant is
  written by this change.

### D8 — Measured values and derived numbers follow different rules
- **Decision.** A *measured* value (a lab result) is shown with its unit, date, laboratory, method
  and validation state; when the laboratory reported no uncertainty the payload says
  `uncertainty: null` with `uncertainty_note: "not_reported"`, and the page says so in words. A
  *derived* number (delta, percentile, cohort difference, slope, literature effect) is shown only
  with an uncertainty, or it is `not_determinable`.
- **Why.** Applied literally to lab values, "a number without its confidence is not shown" would
  blank every result, since laboratories rarely print an uncertainty; the lab pages built in M02
  already show values this way. The line between measured and derived keeps the rule strict where
  the platform does arithmetic. Asked as M09-Q5.

### D9 — Trend thresholds are stored rows with a cited source
- **Decision.** A `TrendRule` row holds the minimum number of points, the slope and fit thresholds
  and the jump criterion, with a `Source` (section 3.1). None is seeded. Without a rule for the
  analyte (or a generic rule) the evaluation is `not_determinable / no_rule`: no fitted line is
  drawn and no alert is raised. The database refuses a rule with fewer than three points, because
  the spec forbids a trend from two measurements
  (`openspec/specs/statistical-methodology/spec.md:54`).
- **Why.** Q25's default was "declared in code with their rationale at implementation"
  (`docs/QUESTIONS.md:13`). A slope threshold is a statistical number; the frozen rule wants a
  source for it. Storing it as a sourced row is the pattern of ranges (M01) and intake constraints
  (M04, `openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/pills-management/spec.md:38-39`).
- **Alternatives.** (a) Constants in code copied from get-based: needs the file and commit read
  and cited first (scan topic c); possible as the first stored rule, not as code. (b) A reference
  change value per analyte from published biological-variation data: a different rule shape
  (`jump_basis`), also storable. (c) A descriptive line without thresholds: still needs a minimum
  number of points. Asked as M09-Q6.
- **Arithmetic.** Ordinary least squares on (days since the first point, value in the analyte's
  unit), in `Decimal` with a fixed context, as `backend/core/calculated_markers.py:25-27` does, so
  the result does not depend on the platform. The slope is expressed "per 365 days" (plain
  multiplication, stated in the label). The evaluation returns slope, coefficient of determination,
  standard error of the slope, the points used and the rule with its source. A confidence interval
  at a stated level is added when M06 fixes the convention; until then the standard error is the
  uncertainty shown.
- **Order of the evaluation.** Fewer than three comparable points: `insufficient_points`, whatever
  the rules say (the floor comes from the spec, not from a rule). No rule for the analyte and no
  generic rule: `no_rule`. Fewer points than the rule asks, or a shorter span: `insufficient_points`
  or `insufficient_span`, with the number the rule asks. Only then the fit and the jump test.
- **Only comparable points.** The evaluation uses the most recent run of points that share
  laboratory and method (compared trimmed and case-folded, as `backend/terminology/selectors.py:25-26`);
  an earlier change of laboratory or method is a flagged change point and the points before it are
  not fitted together with the points after it. Lab-relative normalisation is M12's work
  (`openspec/specs/analytics-and-open-data/spec.md:36-41`).
- **Stateless signals, stateful alerts.** M09 computes three *signals* on read: `sustained_trend`,
  `sudden_jump` and `critical_value` (the latest value is `below` or `above` the single stored
  `SafetyThreshold`, `backend/core/result_ranges.py:136-147`). They have no life cycle. Stateful
  alerts (acknowledge, escalate) belong to M08 and arrive through the port `open_alerts`
  (boundary to confirm: M09-Q24).

### D10 — The doctor sheet is an immutable snapshot of selected items
- **Decision.** "Prepare for my doctor" composes the sheet from current data, shows it to the
  owner, and on confirmation stores it as a `DoctorSheet` row (JSON payload, schema version,
  SHA-256 of the payload, the selection). A stored sheet never changes; a new state of the data
  needs a new sheet. A link points to exactly one sheet.
- **Why.** The owner must see exactly what a third party will see before sharing it ("only the
  items the owner selected", s01 delta `spec.md:57-60`). A live view would change after review
  (a later version, a withheld item, a new result) and its item keys are positional per protocol
  version (`backend/protocols/publication.py:21-25`). The anonymous endpoint then only reads one
  row, so it does no heavy work for an unauthenticated caller. The wireframe already prints a
  generation date (`openspec/wireframes/wireframes.md:153`).
- **Alternatives.** (a) Live link: always current, never reviewed, harder to secure. (b) Snapshot
  with a "follow the latest" switch: possible later; asked as M09-Q11.
- **Escalation.** M08's "consult a physician" (`openspec/specs/safety-guardrails/spec.md:47-53`)
  opens `/doctor` with `sheet.default_selection(user)`, everything relevant preselected. Nothing is
  stored or shared until the owner confirms, so "pre-generated" means a ready preview.
- **Stale marks.** When a sheet is opened, the server compares the result ids in the snapshot with
  their current validation state and marks values the owner has since retracted or disputed, or
  that no longer exist. The snapshot itself is not rewritten.

### D11 — PDF through the print layout; a PDF library only after approval
- **Decision.** The sheet page has a print stylesheet (A4 and Letter, no navigation, no reliance on
  colour, page header with generation date and page numbers where the browser supports them) and a
  "Print or save as PDF" button that opens the browser's print dialog. No dependency is added.
- **Why.** No dependency may be added without an approved scan (the pattern of Q74 and Q140,
  `docs/QUESTIONS.md:217`, `:370`). A browser prints selectable text from semantic HTML; whether the
  saved file is tagged for assistive technology depends on the browser and is checked in the
  walkthrough. It works on a desktop install without any service.
- **Alternatives.** (a) A Python PDF library: a real file the owner can attach to an e-mail in one
  step, identical for everyone; needs a licence check and a decision; task group TG-x. (b) A
  headless browser on the server: a second heavy runtime, against x04. Asked as M09-Q12.
- **Limit, stated plainly.** With the default, "the system generates the sheet as link + PDF"
  (`spec.md:49-52`) is met by a link and a printable page that the browser saves as PDF; the spec
  delta says so.

### D12 — Sharing link: secret in the fragment, hashes in the database
- **Decision.**
  - The link is `<origin>/share#<token>`. The token is a random URL-safe string from the standard
    library; only its SHA-256 is stored. A fragment is not sent to the server, so the token is in
    no access log and no `Referer` header. The page posts the token and the password in a JSON body
    to `POST /api/public/share/open/`.
  - The password is generated by the system from an alphabet without look-alike characters, shown
    once with the link, and stored only as a Django password hash (`django.contrib.auth.hashers`,
    already a dependency). Its length is a security setting, recorded with its reasoning in
    `sharing.py`; it is not a number of this specification.
  - Expiry is mandatory; the owner picks a lifetime from the options the instance allows. A link
    can be revoked at any time; a deleted sheet takes its links with it.
  - A wrong password increments a per-link counter; at the configured limit the link is locked for
    a configured time. The endpoint is also throttled per client by a scoped rate
    (`backend/biohackit/settings.py:252-267`). The owner sees the counter, the time of the last
    failure, the lock, the number of successful openings and the time of the last one.
  - No IP address, user agent or other trace of the recipient is stored.
  - Unknown, expired and revoked links get the same `404` body; a wrong password gets `403`; a
    locked or throttled request gets `429`. No response for an invalid link holds any shared data
    (s01 delta `spec.md:44-50`).
- **Why.** The recipient has no account, so the link is the credential. A temporary link with a
  password is the design of the source feature (`docs/getbased-reuse-analysis.md:83`); keeping the
  two secrets apart lets the owner send them by two channels.
- **Alternatives.** (a) Token in the path (`/share/<token>`): simpler to explain, but the token
  lands in server logs and in the service worker's page cache key, and needs a dynamic route.
  (b) Owner-chosen password: familiar, but weak and reused passwords make the attempt limit the
  only protection. (c) A signed, stateless token: cannot be revoked. (d) Storing the client address
  for the owner to see: personal data of the recipient with no need. Asked as M09-Q8, Q9, Q10, Q13.
- **Numbers.** Lifetime options, attempt limit and lock time are product settings. The requirements
  do not fix them (as the s01 text says, `spec.md:55`); their defaults wait for Q27 and Q31.

### D13 — Public dashboard: explicit choice, fail closed
- **Decision.** The public dashboard of a user exists only when `User.is_public` and
  `Profile.is_public` are true (`backend/accounts/views.py:136-138`) **and** the owner has stored
  the choice `public` in `OutcomePublication` (section 3.3). It shows: results in state
  `user_confirmed` or `source_verified` only; no marker the owner withholds; interventions and
  reasons only from published protocols, through `publication.public_data`
  (`backend/protocols/publication.py:156-176`); never the date of birth, the e-mail address, a
  retained original file or a genomic item. Every other case is the same `404`.
- **Why.** Health data are special-category data and publication needs explicit, granular,
  revocable consent (`docs/hackingbiology-project-spec.md:264`). The s01 requirement asks for one
  recorded consent at onboarding and per-item withholding; neither exists in code. Until the
  onboarding consent exists, the model defaults `is_public=True` (`backend/accounts/models.py:36`,
  `:75`) cannot stand for consent. The product posture "public by default"
  (`openspec/project.md:19`) is kept in the interface: the dashboard invites the owner to publish,
  with "public" as the proposed answer; it does not publish silently.
- **Alternatives.** (a) Public as soon as the flags are true: no recorded consent. (b) Treat
  publishing a protocol as consent for the values of its markers: the M03 publish form did not say
  that. (c) Wait for M12's consent model: the public dashboard would not exist until then.
  Asked as M09-Q14, Q15.
- **Reconciliation.** When the onboarding consent of `accounts-and-profiles` is built, it writes
  this same choice; `OutcomePublication` is then either kept as the dashboard-specific record or
  replaced by the general one in one migration.

### D14 — Charts are hand-written SVG; the table is always there
- **Decision.** One React component draws a time series as inline SVG: points, an optional line
  inside a comparable segment, the three ranges as three separately labelled bands, intervention
  spans as labelled bars below the plot, change-point markers. No chart library. Positions are
  computed from decimal strings converted to numbers for pixels only; every number a person reads
  comes from the API as text and is printed unchanged.
- **Why.** No dependency without a scan; full control of the markup for accessibility; works in
  the static export without a canvas; prints as vectors. The chart needs few mark types.
- **Alternatives.** (a) Chart.js as get-based uses it (`docs/getbased-reuse-analysis.md:24`):
  canvas output needs a separate accessible layer and a print path; to be evaluated in the scan.
  (b) Another SVG chart library: same decision after the scan. Asked as M09-Q18.

### D15 — Words are fixed templates; the API returns codes
- **Decision.** The API returns codes, numbers as text, names as stored data and sources; it
  returns no English sentence. Every sentence on a page is a translated template in
  `frontend/src/lib/i18n.ts` with values inserted by code. A test reads the enumerations of the
  contract and fails when a code has no English string.
- **Why.** i18n (existing endpoints that return English sentences had to be shown as English, see
  Q2223, `docs/QUESTIONS.md:899`); criterion 4 (deterministic numbers, labelled AI words): here
  there are no AI words at all, so nothing needs a label.
- **AI surfaces map.** New rows under "Deterministic, not AI" in `docs/ai-surfaces.md`: dashboard
  grouping and reasons, trend and jump signals, biological-age delta, doctor sheet composition.

### D16 — Results used, by audience

| Audience | Results listed | Results used for latest value, ranges, trend, signals |
|---|---|---|
| Owner (dashboard, biomarker page) | every result, each with its validation state | all except `retracted` and `disputed` (the rule of `backend/core/completeness.py:24-27`) |
| Doctor sheet | the same as "used" for the owner, each labelled with its state; the sheet states how many were left out | the same |
| Public dashboard | `user_confirmed` and `source_verified` only; the payload gives the count of results not shown because unconfirmed | the same subset |

A point is dated by `collected_at`, else `reported_at` (`backend/core/completeness.py:30`); a result
with neither is listed as undated and is not plotted or fitted. A result with no value in the
analyte's unit is listed with its as-reported value and unit and the reason
`no_value_in_analyte_unit` (`backend/core/result_ranges.py:26`), and is not plotted or fitted.

### D17 — Upstream modules are reached through ports
- **Decision.** `backend/dashboards/ports.py` declares one typed function per upstream need
  (section 4.2). The default implementation returns `unavailable / module_not_available`. In demo
  mode a port may be a `demo_stub` that returns the recorded result loaded with the demo dataset.
  When the owning module exists, a wiring task replaces the default with a call into that module.
- **Why.** x05 asks for real pages now and real logic later, with stubs listed by a gate
  (`openspec/changes/x05-product-walkthrough/proposal.md:9`). A port keeps the pages honest on a
  real instance (they say "not available yet") and keeps M09 free of guesses about interfaces that
  are still drafts.
- **Alternative.** Compute adherence, overdue and cohort numbers inside M09 from the raw tables:
  duplicates rules that M05 and M12 own and would diverge from them.

### D18 — Navigation
- **Decision.** `/dashboard` is linked from `/more` and from `/today`, as `/intakes` is
  (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:23`). The bottom bar keeps
  its four links (`frontend/src/components/BottomNav.tsx:16-21`); the sign-in landing page stays
  `/today` (`frontend/src/lib/safe-next.ts:12`).
- **Why.** The bar was set to these four links on 2026-12-23, closing a review ticket
  (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:30`), and fits 320 px with
  four links (`BottomNav.tsx:23`). Changing it is a product decision; the wireframes put the dashboard at the
  first level (`openspec/wireframes/navigation.md:13`), so the question is asked (M09-Q17).

### D19 — Addresses: codes and ids in the path, usernames in the query
- **Decision.** Owner pages keep the existing pattern of a parameter in the path, served by a
  shell page: `/dashboard/biomarkers/[code]`, `/dashboard/biomarkers/[code]/cohort` and
  `/doctor/sheets/[id]`. The public dashboard takes the username as a query parameter:
  `/u?name=<username>` and `/u/biomarker?name=<username>&code=<code>`. The API keeps the username
  in its path.
- **Why.** The static export answers `<route>.txt` with the payload of the shell page
  (`backend/biohackit/frontend_views.py:35-41`). A username may hold dots
  (`backend/accounts/usernames.py:12`), so a username that ends in `.txt` would be answered with
  that payload instead of the page, and a username `shell` is the placeholder itself. Ids are
  digits and LOINC codes are digits with a hyphen, so the pattern is safe for them; the biomarker
  page shows "not found" for a code of any other shape.
- **Alternatives.** (a) `/u/<username>` with new username rules (no name ending in `.txt` or
  `.html`, not `shell`): a change of `accounts-and-profiles` and a check of existing names.
  (b) Telling payload requests from page requests by a request header: depends on the framework's
  internals. Asked with the navigation in M09-Q17; the pretty address can come with the public
  profile page of M12.

## 3. Data model

New app `dashboards`, migrations `0001` to `0004` (one per task that adds tables: `a5`, `b2`,
`d1`, `e2`). Seven tables. Nothing is seeded. Every decimal
column goes through `require_exact` on save (`backend/terminology/models.py:47-57`), so SQLite never
stores a rounded value. No existing table is changed.

### 3.1 `TrendRule` (extends `terminology.SourcedModel`: `source` is mandatory)

| Field | Type | Rule |
|---|---|---|
| `biomarker` | FK `core.Biomarker`, null, CASCADE | null = generic rule, used only when the analyte has no rule of its own |
| `min_points` | positive small integer | CHECK `min_points >= 3` (two measurements never give a trend, `openspec/specs/statistical-methodology/spec.md:54`) |
| `min_span_days` | positive integer, null | optional least distance between first and last point used |
| `slope_basis` | text, blank or one of `analyte_unit_per_365_days`, `fraction_of_mean_per_365_days`, `fraction_of_reference_width_per_365_days` | closed list |
| `slope_threshold` | decimal(20,6), null | CHECK `> 0` |
| `min_r_squared` | decimal(4,3), null | CHECK between 0 and 1 |
| `jump_basis` | text, blank or one of `analyte_unit`, `fraction_of_previous_value`, `fraction_of_reference_width` | closed list |
| `jump_threshold` | decimal(20,6), null | CHECK `> 0` |
| `unit` | FK `terminology.Unit`, null | required with an analyte-unit basis; must equal the analyte's unit, as for ranges (`backend/terminology/models.py:128-129`) |

Constraints: one rule per analyte and one generic rule (`UniqueConstraint(fields=["biomarker"],
nulls_distinct=False)`, the pattern of `backend/terminology/models.py:83-89`); the three slope
fields are all set or all empty; the two jump fields likewise; at least one of the two groups is
set; a generic rule cannot use an analyte-unit basis. The three bases per group are the forms the
s01 sentence allows without fixing a number ("thresholds on slope and goodness of fit", a value
that "departs abruptly"); the lists are extended only together with a cited rule that needs another
form (M09-Q6). A basis "of reference width" needs the reference range that applies to the subject;
without one the evaluation is `not_determinable / no_range`.

### 3.2 `ClockUncertainty` (extends `SourcedModel`)

| Field | Type | Rule |
|---|---|---|
| `clock_key` | text(50) | for example the key of the computed clock |
| `constants_version` | text(64), blank | the engine's version string (`backend/core/phenoage.py:18`); blank = any |
| `half_width_years` | decimal(6,3) | CHECK `> 0` |
| `meaning` | text(300), not blank | what the cited source says the interval is, in its words |

Unique on (`clock_key`, `constants_version`). The headline prints the delta, "±", the half width
and the `meaning` with the source. An uploaded reading that states its own interval does not need a
row here.

### 3.3 Publication choice and withheld markers

| Model | Fields | Rules |
|---|---|---|
| `OutcomePublication` | `owner` (one-to-one, CASCADE), `state` (`public` or `private`), `statement_version`, `locale_shown`, `decided_at` | no row = undecided = not public |
| `OutcomePublicationEvent` | `owner` (FK, CASCADE), `state`, `statement_version`, `locale_shown`, `at` | append-only: update and delete refused, the pattern of `backend/protocols/models.py:27-47` |
| `WithheldMarker` | `owner` (FK, CASCADE), `biomarker` (FK, CASCADE), `created_at` | unique (`owner`, `biomarker`) |

The canonical English statement and its version are constants in `dashboards/visibility.py`; the
page shows the translation of that version and sends the version back. A `PUT` with an older
version is refused, so the stored version is always the text the owner saw.

### 3.4 `DoctorSheet`

| Field | Type | Rule |
|---|---|---|
| `owner` | FK user, CASCADE | |
| `created_at` | datetime | set by the server |
| `schema_version` | positive small integer | version of the payload shape (section 5.3) |
| `patient_label` | text(200), blank | optional name to print on the sheet; stored only here (M09-Q20) |
| `note` | text, blank | optional note to the doctor; bounded like `lineage_note` (`backend/protocols/services.py:79-84`) |
| `selection` | JSON list of item keys | validated against what the composition offers |
| `payload` | JSON | composed by the server from stored data; decimals as text |
| `payload_sha256` | text(64) | hash of the canonical JSON of `payload` |

`save()` refuses an update; the owner can delete a sheet. The number of stored sheets per owner and
the size of a payload are bounded by declared constants (abuse protection, not scientific limits,
as `backend/core/views.py:52-55` says of its own). Index on (`owner`, `created_at`).

### 3.5 `ShareLink`

| Field | Type | Rule |
|---|---|---|
| `sheet` | FK `DoctorSheet`, CASCADE | the owner is `sheet.owner`; no second owner column |
| `token_hash` | text(64), unique | SHA-256 of the token; the token itself is never stored |
| `password_hash` | text(256) | Django password hash |
| `created_at`, `expires_at` | datetime | CHECK `expires_at > created_at`; `expires_at` is never null |
| `revoked_at` | datetime, null | set once |
| `failed_attempts` | positive integer, default 0 | consecutive wrong passwords; reset by a correct one |
| `last_failed_at`, `locked_until` | datetime, null | |
| `open_count`, `last_opened_at` | positive integer default 0; datetime, null | |

Counters are changed with one `UPDATE … SET n = n + 1` (an `F()` expression), which is atomic on
SQLite and PostgreSQL. No column holds an address or a user agent.

### 3.6 What is not a table

Quick actions, reason codes, ports and the composed dashboard are code. Groups stay
`core.OrganSystemPanel`. A sharing link for a whole profile (M09-Q16) would add a nullable
`dashboard_snapshot` relation to `ShareLink`; it is not in these migrations.

### 3.7 How sourced rows get in

`TrendRule`, `ClockUncertainty` and `OrganSystemPanel` rows are entered with their source either in
the Django admin (not routed on staging, `backend/biohackit/settings.py:165-167`) or through
`manage.py seed_reference`, whose loader is extended with the models `organ_system_panel`,
`trend_rule` and `clock_uncertainty` (today it knows `unit`, `unit_conversion` and
`getbased_marker_mapping`, `backend/terminology/seed/README.md:20`). The panel model is in `core`,
which the loader already imports (`backend/terminology/seed_loader.py:18`); the two `dashboards`
models are registered by the app through a hook, so `terminology` does not import `dashboards`. No seed file is committed by
this change. `DoctorSheet`, `ShareLink` and the publication tables are not registered in the admin.

## 4. Services and ports

### 4.1 Modules of `backend/dashboards/`

| File | Holds | Pure? |
|---|---|---|
| `states.py` | status and reason enumerations; helpers that build `{status, reason}` | yes |
| `subject.py` | age in completed years at a date; `Subject` from a profile and a date | yes |
| `scope.py` | `Scope`: owner, public or sheet; the only place that decides whether a result, a marker or an intervention may appear | reads rows |
| `series.py` | one analyte across reports: points, comparison value, ranges per point, change points | reads rows |
| `spans.py` | intervention spans from protocol versions and therapies | reads rows |
| `trends.py` | least-squares evaluation, jump test, critical-value signal | yes |
| `groups.py` | groups, tiles, reasons, facts about unmeasured safety markers | reads rows |
| `clocks.py` | clock readings, headline choice, coverage fallback | reads rows |
| `actions.py` | quick-action catalogue and the rule that shows each | yes |
| `evidence.py` | the list of current interventions and, per intervention, the two columns from their ports | reads rows |
| `ports.py`, `demo_ports.py` | typed ports, defaults, demo stubs | — |
| `demo_section.py` | builder and loader of this module's demo records, registered with `demo` | writes through the services |
| `visibility.py` | publication choice, withheld markers, the consent statement | writes its own tables |
| `sheet.py` | composition, selection keys, canonical JSON and hash, stale marks | reads rows |
| `sharing.py` | token and password generation, open, count, lock | writes `ShareLink` |
| `views.py`, `sheet_views.py`, `public_views.py`, `urls.py`, `sheet_urls.py`, `public_urls.py` | HTTP | — |

Every service takes a `Scope`. No view filters rows itself. A test builds one user with a withheld
marker, an unconfirmed result, a retracted result, a private protocol and a genomic item, and
asserts for each scope and each endpoint that none of them appears where it must not.

### 4.2 Ports

| Port | Owner | Gives | Used by | Stub task |
|---|---|---|---|---|
| `adherence_summary(user, start, end)` | M05 | per intervention: counts by state and the adherence figure with the rule that produced it | sheet, tile | `w1` |
| `measurement_gaps(user, at)` | M05 | due and overdue analytes with the responsible intervention and the cadence rule | tile, sheet | `w2` |
| `safety_markers(user)` | M08 | links active substance → analyte with the rule and its source | tile reasons, sheet | `w3` |
| `open_alerts(user)` | M08 (and M07 for evidence changes) | stateful alerts with kind, subject and source | dashboard, sheet | `w4` |
| `literature_predictions(substance_id)` | M07 | per outcome mapped to an analyte: direction, effect in native units with uncertainty, confidence grade, counts of favourable, null and unfavourable studies, the review and its attribution | evidence view | `w5` |
| `cohort_reference(loinc_code, protocol_id, subject)` | M12 | cohort size, distribution summary, stratum, adherence weighting rule, threats to validity, or "not determinable" | tile, cohort view, evidence view | `w6` |
| `population_percentile(loinc_code, value, unit, subject, at)` | M12 | percentile, reference population and its published source, or "not determinable" | tile, biomarker page, sheet | `w7` |
| `uploaded_clock_readings(user)` | `biomarkers-and-labs` | uploaded clocks with provider, method, date, value, stated uncertainty | clocks, headline | `w8` |

Rules for every port: it returns either data that carries its sources or a `{status, reason}`
object, never a bare number; the default returns `unavailable / module_not_available`; a stub is
`demo_stub("m09-dashboards-doctor-view#w<n>", …)` and so raises outside demo mode
(`backend/demo/stubs.py:34-41`), which the caller turns into `unavailable`. The dashboard payload
lists the state of each port, so a page can say which parts are not available on this instance.

### 4.3 Reason codes (closed list, one translated sentence each)

| Area | Codes |
|---|---|
| data | `no_results`, `no_dated_result`, `no_value_in_analyte_unit`, `all_results_excluded` |
| ranges | `no_range`, `ambiguous_several_thresholds` (both already returned by `backend/core/result_ranges.py:71-72`, `:145`) |
| subject | `no_birth_date`, `no_sex` |
| groups | `no_groups_defined` |
| clocks | `no_clock_reading`, `analyte_not_mapped`, `missing_input`, `ambiguous_analyte`, `unit_not_convertible`, `crp_not_positive`, `mortality_score_out_of_range` (the engine's and the binding's own codes, `backend/core/phenoage.py:44-47`, `backend/core/phenoage_binding.py:21-23`), `inputs_undated`, `no_uncertainty_source` |
| trend | `no_rule`, `insufficient_points`, `insufficient_span` |
| ports | `module_not_available` |
| percentile | `no_reference_distribution`, `stratum_not_covered` |
| cohort | `no_cohort`, `cohort_too_small` |
| evidence | `intervention_not_resolved`, `no_literature`, `no_outcome_biomarker_link` |

### 4.4 Algorithms that need a stated rule

- **Series.** All `LabResult` rows of the owner for the analyte, ordered by date then id. For each:
  ids of result and report, date and which field gave it, as-reported value and unit, comparison
  value and unit, laboratory, method, validation state, `in_series` (D16) and, for in-series points
  with a comparison value, the three range statuses from `result_ranges` with the subject of that
  date. A **change point** is recorded between two consecutive in-series points whose laboratory or
  method differ (trimmed, case-folded; "not stated" is a value of its own). The series reads
  `LabResult` only: `core.Measurement` (`backend/core/models.py:154-182`) has no writer in any built
  page; a module that stores wearable or wellness values there adds its source to the series in its
  own change.
- **Intervention spans.** For every protocol of the owner that has at least one version, walk the
  versions in order. An item (identified by equality of its stored fields, as
  `backend/protocols/omop.py:49`) is *active* in a version whose snapshot holds it while the
  snapshot state is `active`. A span starts by the rule of `_start_date`
  (`backend/protocols/omop.py:43-70`: `in_effect_since` for an item of version 1 when set and not
  later than that version, otherwise the creation date of the first version of the run) and ends on
  the creation date of the first later version in which the item is not active; it is open when no
  such version exists. A span carries the protocol id and title, the first and last version number
  of the run, and the item's stored name, amount, unit, schedule and route. A per-weight item keeps
  `absolute_dose: null`. Each configured therapy gives one open span from its `start_date`
  (`backend/protocols/models.py:385`). The helper `_start_date` is made importable (renamed without
  the underscore) rather than copied. A Draft has no version and so gives no span. A span that
  starts before the protocol's `tracked_since` (`backend/protocols/models.py:85-86`) is marked as
  declared by the owner, not tracked, and the chart says from which date changes are recorded.
  Every later version is dated by the moment it was stored (`backend/protocols/services.py:133`,
  `:142`): a change the owner made before they started tracking cannot be placed on the chart
  today (section 9.1, M09-Q23 item 5).
- **Interventions active on a date** (table alternative): the spans that contain the date.
  This derives on read what M03 TG-f part 2b will later store
  (`openspec/changes/m03-interventions-protocols/tasks.md:29`); when that binding exists, the
  series reads it instead.
- **Tile.** Latest in-series point; its three range statuses; age in days of the latest point
  (computed from the server clock at request time and returned as `age_days`, as
  `backend/core/completeness.py:60` does); reasons (D4); signals (D9); percentile and cohort
  reference from their ports.
- **Unmeasured safety marker** (efficacy and safety in one tile). For an analyte with a safety
  reason: `never_measured` when it has no in-series point; otherwise the fact
  `last_measured_days_ago` together with the start date of the span that gives the reason. These
  are facts, with no judgement. The judgement "overdue" comes only from `measurement_gaps` (M05),
  with its cadence rule.
- **Headline.** Section 2, D6. Reasons for the fallback, first match wins: `no_clock_reading`
  (with the engine's or the binding's own reason when one was returned), `no_birth_date`,
  `no_uncertainty_source`.
- **Laboratory of a computed clock.** The distinct laboratories of its inputs: one is named,
  several are listed, none is `not stated`.

## 5. API

Three includes are added to `backend/biohackit/api_urls.py:13-22`: `dashboard/`, `doctor-sheets/`
and `public/`, whose own routes start with `dashboards/` and `share/` (after the existing
`public/protocols/`, line 20, which keeps its own include).
Owner routes use the project's default authentication and permission
(`backend/biohackit/settings.py:243-247`); they have no user id in the path, so another user's
data cannot be addressed. Public routes set `authentication_classes = []` and a scoped throttle, as
`backend/protocols/views.py:246-252` does. New throttle scopes: `dashboard`, `doctor_sheets`,
`share_create`, `share_open`, `public_dashboards`; each rate is an environment setting with a
default next to the existing ones (`backend/biohackit/settings.py:252-267`).

### 5.1 Owner endpoints

| # | Method and path | Success | Other statuses | Body |
|---|---|---|---|---|
| 1 | `GET /api/dashboard/` | 200 | 401, 429 | `Dashboard` |
| 2 | `GET /api/dashboard/biomarkers/{loinc_code}/` | 200 | 401, 404 (code not in the analyte registry), 429 | `BiomarkerSeries` |
| 3 | `GET /api/dashboard/biomarkers/{loinc_code}/cohort/` | 200 | 401, 404, 429 | `CohortView` |
| 4 | `GET /api/dashboard/clocks/` | 200 | 401, 429 | `ClockGroup` |
| 5 | `GET /api/dashboard/evidence/` | 200 | 401, 429 | `EvidenceList` |
| 6 | `GET /api/dashboard/visibility/` | 200 | 401 | `Visibility` |
| 7 | `PUT /api/dashboard/visibility/` | 200 | 400 (unknown state, stale statement version, `acknowledge` missing for `public`, unknown analyte), 401, 403 (session request without CSRF token) | `Visibility` |
| 8 | `POST /api/doctor-sheets/preview/` | 200 | 400 (unknown selection key), 401, 403, 429 | `SheetPayload` |
| 9 | `GET /api/doctor-sheets/` | 200 | 401 | list of `SheetSummary` |
| 10 | `POST /api/doctor-sheets/` | 201 | 400, 401, 403, 409 (the owner already holds the allowed number of sheets), 429 | `Sheet` |
| 11 | `GET /api/doctor-sheets/{id}/` | 200 | 401, 404 (missing or another user's) | `Sheet` with stale marks and its links |
| 12 | `DELETE /api/doctor-sheets/{id}/` | 204 | 401, 403, 404 | — |
| 13 | `GET /api/doctor-sheets/{id}/links/` | 200 | 401, 404 | list of `ShareLink` |
| 14 | `POST /api/doctor-sheets/{id}/links/` | 201 | 400 (lifetime not among the allowed options), 401, 403, 404, 429 | `ShareLinkCreated`: the link fields plus `token` and `password`, returned this once |
| 15 | `POST /api/doctor-sheets/links/{id}/revoke/` | 200 | 401, 403, 404 | `ShareLink` |

Notes.
- An analyte the registry knows but the owner has no result for is a `200` with no points and
  `status: not_determinable, reason: no_results`: the page can then say so and offer "add a result".
- `POST /api/doctor-sheets/` takes only `selection`, `patient_label` and `note`. The server composes
  the payload again; a payload sent by the client is refused as an unknown field, the rule of
  `backend/protocols/facets.py:79-81`.
- A `400` holds one message under one key, the shape the M03 and M04 contracts record (Q1798,
  Q1822, `docs/QUESTIONS.md:804`, `:816`).

### 5.2 Public endpoints

| # | Method and path | Success | Other statuses | Body |
|---|---|---|---|---|
| 16 | `POST /api/public/share/open/` | 200 | 400 (body is not an object with two texts), 403 (wrong password), 404 (unknown, expired, revoked or deleted: one body), 429 (locked or throttled, with `Retry-After`) | `SharedSheet` |
| 17 | `GET /api/public/dashboards/{username}/` | 200 | 404 (no such user, not public, not published: one body), 429 | `PublicDashboard` |
| 18 | `GET /api/public/dashboards/{username}/biomarkers/{loinc_code}/` | 200 | 404 (as above, and for a withheld or unknown analyte: one body), 429 | `PublicBiomarkerSeries` |

Every public response carries `Cache-Control: no-store`; the answers of the share route also carry
`X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer`. No public response sets a cookie. A
non-object JSON body gets a `400`, not a `500` (the defect class recorded for other routes in
Q1601, `docs/QUESTIONS.md:726`, is tested here from the start).

### 5.3 Schemas and their mapping

Contract: `openspec/contracts/m09/api.json`, OpenAPI 3.1 as JSON (Q1570). Every schema sits in
`components.schemas` (no inline object, Q1575). A mapping is stated only where a repository file
states it; nothing is guessed (the rule of Q1595, Q1621, Q1696).

| Schema | Mapping | Source of the mapping |
|---|---|---|
| `SeriesPoint` (one lab result in a series) | `x-fhir: Observation`; `x-omop: MEASUREMENT` | `docs/fhir/lab-report-mapping.md` (Observation.code, valueQuantity, effectiveDateTime, issued, method, performer); `docs/omop/measurement-mapping.md` (measurement_source_value, value_source_value, unit_source_value, value_as_number, measurement_date) |
| `InterventionSpan` (name, unit, route, start date) | `x-omop: DRUG_EXPOSURE` | `docs/omop/drug-exposure-mapping.md` (drug_source_value, dose_unit_source_value, route_source_value, drug_exposure_start_date). The span end is a display value and is mapped to no column: that file says "End date: not stored" and "It is not derived from cycles or from the schedule" |
| `RangeBand`, `RangeStatus` | `x-mapping: none` | Q1621: the FHIR export does not emit `Observation.referenceRange` (`docs/fhir/lab-report-mapping.md:52`) |
| `ClockReading`, `Headline` | `x-mapping: none` | Q1696: no mapping of a PhenoAge result is stated |
| `Dashboard`, `Group`, `Tile`, `Reason`, `Signal`, `TrendEvaluation`, `QuickAction`, `PortState` | `x-mapping: none` | view models |
| `Percentile`, `CohortView`, `LiteratureVsObserved`, `EvidenceList` | `x-mapping: none` | their sources are M12 and M07, which will state their own mappings |
| `Visibility`, `Sheet`, `SheetSummary`, `SheetPayload`, `SharedSheet`, `ShareLink`, `ShareLinkCreated` | `x-mapping: none` | no repository file maps a handover document; a FHIR document form is scan topic (f) and M09-Q22 |
| `PublicDashboard`, `PublicBiomarkerSeries` | `x-mapping: none` for the wrapper; their points are `SeriesPoint` | — |
| error bodies | `x-mapping: none` | — |

Coded fields (`x-coded: true`): every `loinc_code`, also as a path parameter, with
`http://loinc.org`; every `unit` that is the analyte's stored UCUM code (comparison unit, range
unit, rule unit) with `http://unitsofmeasure.org`; the two URIs are the constants of
`backend/core/fhir.py:19-20`. `reported_unit` is not marked: it is the text the laboratory wrote
(Q1697, `docs/QUESTIONS.md:748`). `status`, `reason`, `validation_state`, `purpose`, signal kinds,
quick-action keys and port names are local enumerations with no code system.

Conventions: every decimal is text; every date-time is ISO 8601 with offset; `age_days` and counts
are integers; a field that may be absent is declared nullable, never omitted; statuses listed are
those the contract tests receive (Q1600); `405` and `415` are not listed. The test file compares
the routes of the three URL files with the contract paths in both directions, as
`backend/tests/test_contract_m00.py` does.

Shape of the two central bodies (placeholders, not values):

```json
{
  "generated_at": "<date-time>",
  "headline": {
    "kind": "data_coverage",
    "reason": "no_uncertainty_source",
    "groups_defined": 0, "groups_with_data": 0, "newest_result_age_days": null
  },
  "quick_actions": [{"key": "add_lab_report", "href": "/labs/new"}],
  "groups": [{
    "kind": "panel", "id": 1, "name": "<stored name>", "source": {"name": "…", "version": "…", "url": "…"},
    "completeness": {"expected_count": 0, "present_count": 0, "age_days": null, "sparse": false},
    "tiles": [{
      "loinc_code": "<code>", "name": "<stored analyte name>",
      "reasons": [{"origin": "protocol_measure", "purpose": "safety", "protocol_id": 1, "protocol_title": "…", "version": 2}],
      "latest": {"result_id": 1, "value": "<decimal text>", "unit": "<UCUM>", "date": "<date-time>",
                 "validation_state": "user_confirmed", "uncertainty": null, "uncertainty_note": "not_reported"},
      "ranges": {"reference": "no_range", "optimal": "no_range", "safety": "no_range"},
      "trend": {"status": "not_determinable", "reason": "no_rule"},
      "signals": [],
      "unmeasured": null,
      "percentile": {"status": "unavailable", "reason": "module_not_available"},
      "cohort": {"status": "unavailable", "reason": "module_not_available"}
    }]
  }],
  "ports": {"adherence_summary": "unavailable", "open_alerts": "unavailable"},
  "publication": {"state": "undecided", "withheld_count": 0}
}
```

```json
{
  "loinc_code": "<code>", "name": "<stored analyte name>", "unit": "<UCUM>",
  "points": [{
    "result_id": 1, "report_id": 1, "date": "<date-time>", "date_from": "collected_at",
    "reported_value": "<decimal text>", "reported_unit": "<text>",
    "value": "<decimal text>", "converted": false,
    "laboratory": null, "method": null, "validation_state": "entered", "in_series": true,
    "ranges": {"reference": {"status": "no_range"}, "optimal": {"status": "no_range"}, "safety": {"status": "no_range"}},
    "active_interventions": [0]
  }],
  "change_points": [{"after_result_id": 1, "before_result_id": 2, "changed": ["laboratory"]}],
  "bands": {"reference": null, "optimal": null, "safety": null},
  "spans": [{"index": 0, "kind": "protocol_intervention", "protocol_id": 1, "protocol_title": "…",
             "first_version": 1, "last_version": 2, "name": "…", "amount": "<decimal text>", "unit": "…",
             "schedule": "…", "start": "<date>", "end": null}],
  "trend": {"status": "not_determinable", "reason": "insufficient_points", "points_available": 2, "points_required": 3},
  "signals": [],
  "percentile": {"status": "unavailable", "reason": "module_not_available"},
  "excluded": {"retracted": 0, "disputed": 0, "undated": 0, "not_comparable": 0}
}
```

In this example `points_required` is the floor of three, which comes from the spec
(`openspec/specs/statistical-methodology/spec.md:54`), not from a rule. `bands` holds the range rows that apply to the subject today, each with bounds, unit and source
(the shape `_bounds` already returns, `backend/core/result_ranges.py:62-68`), so that the chart
draws what the latest point is compared with; the status of each point is still computed with the
subject of its own date.

### 5.4 The sheet payload (`SheetPayload`, schema version 1)

| Section | Holds | Selection key |
|---|---|---|
| `header` | generation time, username, optional `patient_label`, instance address, a demo flag | always present |
| `person` | age in completed years and sex | `profile:age_sex` |
| `taking` | per intervention of the active and paused protocols: protocol title, version, level and state; name, amount, unit, basis (a per-weight item has no absolute dose), schedule, route, formulation, provenance tag and its source; start date and whether it is declared or tracked; the cycles of the protocol | `taking:<protocol id>:<version>:<index>` |
| `therapies` | per configured therapy: type, parameters with values and units, cadence, start date | `therapy:<id>` |
| `nutrition`, `exercise` | the declared pattern, window and split; the declared activity profile | `section:nutrition`, `section:exercise` |
| `markers` | per analyte: name, code, reasons, every result that counts with its provenance and state, the three range answers with their sources for the latest result, the trend evaluation, the percentile answer | `marker:<loinc_code>` |
| `signals` | the stateless signals of the selected markers (trend, jump, critical value) with the rule or threshold and its source | follows the selected markers |
| `alerts` | the open alerts of M08 and the due or overdue measurements of M05, or the statement that the module is not available | `section:alerts` |
| `adherence` | the adherence summary of M05 per selected intervention, or "not available" | `section:adherence` |
| `note` | the owner's note to the doctor | always present when typed |
| `limits` | a fixed statement code: the data are self-reported, the platform describes and does not prescribe | always present |
| `sources` | every source cited on the sheet, with licence text and version | always present |

A selection key that the composition does not offer is a `400`. The default selection, used by the
builder and by M08's escalation, is every intervention of the active protocols, every therapy,
every marker that has a reason or a result, `profile:age_sex`, `section:alerts` and
`section:adherence`. The canonical JSON for the hash has sorted keys and no insignificant white
space, the convention of `backend/demo/models.py:14-17`.

## 6. Pages and flows

All pages are client components in the static export (`frontend/next.config.ts:40-46`). Signed-in
pages sit under a layout with `RequireSignIn` (`frontend/src/components/RequireSignIn.tsx:24`).
Three routes have a parameter in the path and are added to `DYNAMIC_ROUTES`
(`backend/biohackit/frontend_views.py:27-31`), to `frontend/e2e/routes.json` with a fixture, and
get `generateStaticParams` returning the `shell` placeholder, as
`frontend/src/app/protocols/[id]/page.tsx` does.

| Route | Who | Calls | Shows |
|---|---|---|---|
| `/dashboard` | owner | 1 | headline; quick actions; groups as a grid of tiles (one column at 320 px), each group headed by its completeness and freshness in the sentence the completeness page already uses (`frontend/src/components/LabCompleteness.tsx:35-43`); the state of the publication choice with a link to change it; a line per port that is not available |
| `/dashboard/biomarkers/[code]` | owner | 2 | name and code; chart; "Show as table" (always available, open by default when the chart cannot be drawn); the three ranges with their sources in a `details` element; trend and signals in words; reasons; percentile; link to the cohort view; excluded results with the reason |
| `/dashboard/biomarkers/[code]/cohort` | owner | 3 | cohort size, distribution, stratum, adherence weighting, threats to validity, or one sentence saying what is missing |
| `/dashboard/clocks` | owner | 4 | one card per reading: clock, method or provider, laboratory, date, value, uncertainty or the reason there is none, inputs used; a fixed sentence that clocks of different providers are not comparable |
| `/dashboard/evidence` | owner | 5 | per current intervention: two columns, "What published studies report" and "What people on this protocol show", each with its source, counts and limits, or the reason it is empty |
| `/dashboard/visibility` | owner | 6, 7 | the statement; the choice public or private; the list of markers with a "withhold" switch each; what a visitor sees (link to the public page) |
| `/doctor` | owner | 8, 9, 10 | step 1 choose what goes on the sheet (everything relevant preselected); step 2 preview exactly as the doctor will see it; step 3 store; then the list of stored sheets |
| `/doctor/sheets/[id]` | owner | 11–15 | the stored sheet in print layout; "Print or save as PDF"; its links with state, expiry, failed attempts and openings; "Create a link"; "Revoke"; "Delete this sheet" |
| `/share` | anyone with a link | 16 | reads the token from the URL fragment; asks for the password; shows the sheet in the same component as the owner's view; "Print or save as PDF"; no navigation bar, no sign-in prompt |
| `/u?name=<username>` | anyone | 17 | public headline, groups and tiles; published protocols; the declared limits of the data |
| `/u/biomarker?name=<username>&code=<code>` | anyone | 18 | public chart and table of one analyte |

### 6.1 Layout sketches (low fidelity, one column at 320 px; `‹…›` marks a value from the API)

```
/dashboard                                   /dashboard/biomarkers/‹code›
┌──────────────────────────────────┐         ┌──────────────────────────────────┐
│ Your dashboard                   │         │ ‹analyte name›  (‹code›)         │
│ ┌──────────────────────────────┐ │         │ ‹n› measurements, ‹first›–‹last› │
│ │ HEADLINE                     │ │         │ Latest: ‹value› ‹unit›, ‹date›   │
│ │ ‹delta› ± ‹half width› years │ │         │ ┌──────────────────────────────┐ │
│ │ ‹clock› · ‹laboratory›       │ │         │ │ chart: points, three labelled│ │
│ │  — or —                      │ │         │ │ bands, change-point marks    │ │
│ │ Data in ‹k› of ‹m› groups;   │ │         │ │ ── span bars: ‹name› v‹n› ── │ │
│ │ newest result ‹age› ago.     │ │         │ └──────────────────────────────┘ │
│ │ Why no age difference: ‹…›   │ │         │ [Show as table]                  │
│ └──────────────────────────────┘ │         │ date | value | lab | state |     │
│ QUICK ACTIONS                    │         │      active interventions        │
│  Add a lab report                │         │ Ranges ▸ reference · optimal ·   │
│   Type in or import results      │         │          safety (each: source)   │
│  Prepare for my doctor           │         │ Trend: ‹sentence or reason›      │
│   A sheet you can share          │         │ Why monitored: ‹reasons›         │
│ ‹GROUP NAME›  ‹p›/‹e›, ‹age› ago │         │ Compared with others ▸           │
│ ┌──────────────────────────────┐ │         │ Not used: ‹n› withdrawn, ‹…›     │
│ │ ‹analyte›   ‹value› ‹unit›   │ │         │ Sources ▸                        │
│ │ ‹date› · ‹state›             │ │         └──────────────────────────────────┘
│ │ reference: inside            │ │
│ │ optimal: no range stored     │ │         /share#‹token›
│ │ safety: no threshold stored  │ │         ┌──────────────────────────────────┐
│ │ Monitored for: safety        │ │         │ A protocol sheet was shared      │
│ │  (‹protocol› v‹n›)           │ │         │ with you.                        │
│ │ Trend: no rule stored        │ │         │ Password [______________] [Show] │
│ └──────────────────────────────┘ │         │ [Open the sheet]                 │
│ Not available on this instance:  │         │ ──────────────────────────────── │
│  cohort comparison, adherence    │         │ Protocol sheet — ‹name›          │
│ Your results are not public yet  │         │ generated ‹date›                 │
│  [Share my results] [Keep private]│        │ TAKING · THERAPIES · MARKERS ·   │
└──────────────────────────────────┘         │ SIGNALS AND ALERTS · LIMITS ·    │
                                             │ SOURCES   [Print or save as PDF] │
                                             └──────────────────────────────────┘
```

The sketches fix order and content, not the visual design. Every word in them is a translated
template; every `‹…›` is printed as the API returned it.

Flows.

1. **First visit, nothing stored.** `/dashboard` shows the coverage headline with zero groups, the
   sentence that no grouping is defined yet, and quick actions that lead to "Add a lab report",
   "Import a CSV" and "Describe your protocol". Nothing is an error.
2. **Reading a marker.** Dashboard → tile → biomarker page. The chart and the table say the same.
   A change of laboratory is a marked break. With no trend rule the page says "No trend is
   calculated for this marker: no rule with a source is stored."
3. **Prepare for my doctor.** `/doctor` → select → preview → store → `/doctor/sheets/<id>` →
   "Create a link" → the page shows the link and the password once, with "Copy" buttons and the
   advice to send them by two different channels → the list shows the link as active.
4. **The doctor opens the link.** `/share#…` → password → sheet. A wrong password says so and
   nothing else. An expired, revoked or unknown link says "This link is not valid, or no longer
   valid. Ask the person who sent it for a new one." After the limit, the page says when to try
   again.
5. **Publishing.** `/dashboard` shows "Your results are not public yet" with "Share my results
   (recommended)" and "Keep them private". Either choice is stored with its time. Afterwards the
   owner can withhold single markers and can switch back at any time.
6. **A visitor.** `/u?name=<username>` shows only public, confirmed, non-withheld data. A private or
   unknown user is the same "Nothing is published at this address."

Offline, a page shows the error-and-retry state the other pages use; no dashboard, sheet or public
answer is cached (Q503).

Quick actions (keys; each has a translated title and subtitle): `add_lab_report`, `import_csv`,
`describe_protocol`, `mark_today`, `confirm_results` (shown when results are still `entered`),
`complete_profile` (shown when birth date or sex is missing; hidden until a profile form exists),
`prepare_for_doctor`, `choose_publication` (shown while undecided). The rule that shows each is a
pure function of counts already in the payload.

The root layout renders the bottom bar, the install prompt and the service-worker registration on
every page (`frontend/src/app/layout.tsx:34-38`). `/share` and `/u` are read by people who do not
use the app, so the bottom bar and the install prompt are not rendered on those two path prefixes
(a path test in the two components), and the print stylesheet hides them on every page. The
layout of `/share` asks search engines not to index the page (`robots` metadata), in addition to
the header on the API answer.

## 7. Accessibility and i18n

### 7.1 WCAG 2.2 AA, by success criterion

| Criterion | How it is met here | Checked by |
|---|---|---|
| 1.1.1 Non-text content | the chart is a `figure` whose SVG has `role="img"`, a name and a summary sentence built from the data ("{n} measurements from {first} to {last}. Latest: {value} {unit} on {date}."); the table gives every value | component test; axe |
| 1.3.1 Info and relationships | tiles are sections with headings; data tables have `th` with scope and a caption; the sheet is headings and tables, not positioned boxes | axe; component test |
| 1.4.1 Use of colour | range status, validation state, signal, link state and port state are a word plus a shape; the three range bands differ by pattern and by a text label; spans carry their text | component test asserts the words |
| 1.4.3, 1.4.11 Contrast | text and the graphical marks meet the ratios in the light and the dark theme; marks use `currentColor` and theme variables | axe; manual check in the walkthrough |
| 1.4.4, 1.4.10 Resize, reflow | no horizontal scroll at 320 px; the grid is one column; the series table becomes labelled rows under 768 px, or sits in a named scroll region that takes focus | mobile gate (`docs/mobile-gate.md`) for every new route |
| 1.4.12, 1.4.13 Text spacing, hover content | no fixed heights; nothing is available only in a tooltip, point details are in the table | review |
| 2.1.1 Keyboard | every control is a native element; chart points are not tab stops because the table carries the detail | component test |
| 2.4.3, 2.4.7 Focus order, focus visible | after "Create a link" focus moves to the new link block; after a retry to the page heading, as `frontend/src/components/LabCompleteness.tsx:98-101` does | component test |
| 2.4.11 Focus not obscured | signed-in pages keep the bottom padding the other pages use (`pb-20`, `LabCompleteness.tsx:116`); `/share` and `/u` have no fixed bar | mobile gate |
| 2.5.8 Target size | controls use the existing `min-h-11` buttons and links | mobile gate, check `target-size` |
| 3.1.1, 3.1.2 Language | text that falls back to English is marked `lang="en"`; an analyte name in another language than the page carries its own `lang` | component test |
| 3.2.2 On input | a "withhold" switch saves on an explicit "Save" and does not navigate | component test |
| 3.3.1, 3.3.3 Errors | the password form names what went wrong in words and keeps the typed value | component test |
| 3.3.7 Redundant entry | the password is asked once per page view; printing does not ask again | component test |
| 3.3.8 Accessible authentication | the password field accepts paste and password managers and has a show/hide control; no puzzle | component test |
| 4.1.2, 4.1.3 Name, role, value; status messages | disclosures are `details`; loading and "saved" use `role="status"`, failures `role="alert"`, as `LabCompleteness.tsx:119-139` | axe; component test |

Print: the sheet prints as real text without the app's navigation, with table headers repeated on
each page, the generation date, the page origin and the time zone in the footer, and without any
meaning carried by colour. No animation is used.

Plain language: every kind of number on a tile has a one-sentence "What is this?" template
(`docs/ROADMAP.md:14-15`); every reason code has one sentence; sentences are short and name what
the person can do next.

### 7.2 i18n

- **Locales.** `en`, `it`, `zh` (`frontend/src/lib/i18n.ts:6`). New string tables
  `DashboardStrings`, `DoctorStrings`, `ShareStrings`, `PublicDashboardStrings`. English is
  complete. Italian and Chinese fall back to English and are marked `lang="en"`, the default taken
  for the other pages (Q86, `docs/QUESTIONS.md:260`; Q2473, `docs/QUESTIONS.md:915`). Translating
  the doctor-facing pages first is asked as M09-Q19.
- **No sentence from the API** (D15). A test fails when a code of the contract has no English string.
- **Names are data.** An analyte is shown with its stored `name` (`backend/core/models.py:59-60`)
  and its LOINC code. Where the instance has imported linguistic variants (it-IT and zh-CN,
  `docs/QUESTIONS.md:560`) the payload also carries the localised name. A "Sources" disclosure on
  each page lists the `Source` of the analytes, groups, ranges and rules shown, with licence text
  and version, which is where the LOINC notice travels with exported names
  (`docs/QUESTIONS.md:558`). Tests and fixtures use placeholder codes and names only.
- **Templates with named placeholders**, as `complHeading` does
  (`frontend/src/components/LabCompleteness.tsx:38-42`); plurals through `Intl.PluralRules`; no
  sentence is glued from fragments.
- **Dates** through `Intl.DateTimeFormat` with the page locale. Relative ages follow the rule of
  Q2245 (`docs/QUESTIONS.md:901`) with the page locale; the existing helper is fixed to English
  (`LabCompleteness.tsx:30`), so the new helper takes the locale as an argument.
- **Numbers** are printed as the decimal text the API returns, with a decimal point, in every
  locale. Re-formatting with a decimal comma would need a parse step; it is not done in this change
  (M09-Q19).
- **Time zone.** Dates are shown in the viewer's zone, as on the lab pages (Q87,
  `docs/QUESTIONS.md:262`); the sheet prints the zone it was rendered in.
- **Demo banner** on every new page in demo mode, `/share` and `/u` included
  (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:84-89`).

## 8. Privacy and consent

### 8.1 Where data can leave the owner's account

| Surface | Who reads it | What | The owner's control |
|---|---|---|---|
| Owner pages and API | the signed-in owner | everything of their own | — |
| Public dashboard | anyone | confirmed results of non-withheld markers; items of published protocols | publication choice (logged, revocable); withhold per marker; confirm or retract a result; unpublish a protocol |
| Sharing link | anyone holding link and password | exactly the snapshot of the items selected for that sheet | selection before storing; expiry; revoke; delete the sheet |
| Printed or saved PDF | whoever the owner or the recipient gives it to | the same snapshot | outside the platform once printed; the page says so |

### 8.2 Three explicit acts, each recorded with its time

1. **Publication choice**: `OutcomePublication` and its append-only events (state, statement
   version, locale shown, time). Switching to private takes effect on the next request.
2. **Storing a sheet**: the selection is stored with the sheet; nothing leaves the account yet.
3. **Creating a link**: stored with creation and expiry time; shown in the owner's list until the
   sheet is deleted.

A sharing link may carry items the owner withholds from the public dashboard: sharing with one's
physician what one does not publish is the purpose of a password and an expiry. This is a separate
consent for a named sheet, not a change of the public state (M09-Q13). "Withheld" in the s01
scenario "Link shows only selected items" is read as "not selected for this sheet".

### 8.3 Never in a public or shared payload

The e-mail address; the date of birth (a sheet may print the age in completed years and the sex
only if the owner selects that item); retained original files; results that are `retracted` or
`disputed` when the payload is composed (a value withdrawn after a sheet was stored stays in the
snapshot and is marked when the sheet is opened, D10); any item marked `genomic`; `product_id` and `units_per_day` of an intervention (the
private keys of `backend/protocols/publication.py:18`); demo provenance pseudonyms outside demo
mode; ids of other users.

Note for Fabio, outside this capability: the existing public profile read returns the date of
birth, ethnicity and height of any public profile (`backend/accounts/serializers.py:21-30`,
`backend/accounts/views.py:131-139`). The public dashboard does not reuse that serializer. See
M09-Q15.

### 8.4 Erasure and retention

- Every new table cascades from the user, so "delete everything" removes sheets, links, the
  publication choice and withheld markers. The erasure notice names them
  (`backend/accounts/views.py:175-180` gets "doctor sheets and sharing links").
- A sheet is a copy: deleting or retracting a result later does not rewrite a stored sheet. The
  page says so, marks changed values when the sheet is opened (D10), and offers "Delete this sheet".
- Links are not part of any public snapshot, so the notice about clones
  (`backend/accounts/views.py:162-165`) concerns the public dashboard only.
- Sheets are kept until the owner deletes them; an automatic expiry of sheets is asked in M09-Q11.

### 8.5 Threats to a sharing link and what answers each

| Threat | Answer |
|---|---|
| Guessing a token | random token from the standard library's secure generator; only its hash is stored; unknown tokens get the same `404` as expired ones; scoped throttle |
| Guessing the password | generated password; per-link counter and lock; scoped throttle; the owner sees failures |
| Link and password forwarded together | expiry; revoke; number and time of openings shown to the owner; advice to use two channels |
| Token in logs, `Referer` or a cache key | the token is in the URL fragment and in a POST body, never in a request URL; `Referrer-Policy: no-referrer`; API responses are never cached (Q503) |
| Indexing | `X-Robots-Tag: noindex` on the share responses; the shell page holds no data |
| Cross-site request with the owner's session | the public endpoints read no session and set no cookie; owner endpoints keep CSRF for session requests |
| Framing | the existing `XFrameOptionsMiddleware` (`backend/biohackit/settings.py:86`) |
| Staff reading sheets in the admin | the tables are not registered in the admin |
| Recipient tracked | no address or user agent is stored; only counts and times |

### 8.6 Describing, not prescribing

A signal says what the stored data show and which stored, cited rule was applied ("{marker} has
risen across your last {n} measurements"; "the latest value is above the safety threshold of
{source}"). It never names a compound to take or a dose, and its only call to action is "show this
to your physician", which leads to the sheet. This is the design answer to the medical-device risk
the project spec names (`docs/hackingbiology-project-spec.md:266`); the legal opinion it asks for
before public launch is not replaced by this change.

### 8.7 Demo mode

Everything shown is demo data under the banner. The demo link's token and password are public by
design, like the demo password (`backend/accounts/views.py:35-55`). The nightly reset
(x05 a4c, `openspec/changes/x05-product-walkthrough/tasks.md:18`) removes links and sheets a
visitor created.

## 9. Demo data

Personas: `self-tracker` (ST), `clinician-guided-protocol` (CG), `n-of-1-researcher` (NR), with 4, 6
and 8 sampled points per series (`backend/demo/personas.py:28-32`). Dates are spread over the
corpus window (`backend/demo/personas.py:64-76`). Every record below is written by
`build_personas` into the single dataset file and loaded by `load_demo`; nothing is typed by hand
(`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:227-228`).

### 9.1 Preconditions this module does not own

| Precondition | State | Reference |
|---|---|---|
| A committed dataset with lab series | none: the pipeline gave 0 records | `docs/DEMO-DATA.md:8-15`; Q1395, Q1396 (`docs/QUESTIONS.md:688`, `:690`); x05 b3a2 |
| `Biomarker` and `Unit` rows for the series on staging | missing | Q1398 (`docs/QUESTIONS.md:694`); x05 b3b |
| Demo protocols that are not Drafts, with at least one version | a demo protocol stays a Draft; no level is chosen | Q1445, Q1446 (`docs/QUESTIONS.md:675`, `:677`) |
| Intake events for the personas | not generated | Q1447 (`docs/QUESTIONS.md:679`); M05 slice |
| Protocol versions dated inside the persona's timeline | not possible: a version is stamped with the time it is stored (`backend/protocols/services.py:133`), so a second version made by `load_demo` is dated on the load day, after every lab point | M09-Q23 item 5; the same gap meets a real user who imports a regimen that already changed (`openspec/wireframes/navigation.md:35`) |
| Birth date and sex of a persona | not in the dataset (`backend/demo/load.py:208`) | x05 a3b2 (`tasks.md:12`); M09-Q23 |
| Sourced reference rows on the demo database (groups, ranges, thresholds, a trend rule, a clock uncertainty) | none stored anywhere | M09-Q1, Q2, Q3, Q6 |
| PhenoAge LOINC map | empty | Q79 |
| Recorded results of M05, M07, M08 and M12 for the ports | their slices do not exist yet | TG-w |

### 9.2 Records this module adds to the dataset

| Record | Persona | Built how |
|---|---|---|
| Publication choice | ST `public` with one withheld marker; NR `public`; CG undecided | fixed per persona role in `build_personas` |
| Validation states | ST: every result `user_confirmed`; NR: a declared share left `entered`; CG: every result `user_confirmed` | by position in the series, so the file stays reproducible |
| Protocol history | CG: one protocol, active, with a second version that changes one dose and a `measures` list; NR: one protocol, active | from the persona's therapies; needs Q1445 and M09-Q23 |
| Doctor sheet | CG: one sheet whose selection leaves out one intervention and one marker | composed by `load_demo` through `dashboards.sheet`, on the date of CG's last lab point |
| Sharing links | CG: one active (for "opens the link" and "wrong password"), one active (for the lock step), one revoked, one expired | token and password derived from the seed; expiry stored as an offset in days and turned into a date at load time, so the file does not depend on the day it is built |
| Demo link on `/demo` | — | `/demo` lists "Open the example doctor link" with its password |

All of these are marked demo through the demo user they belong to (`is_demo`,
`backend/accounts/models.py:37`); `load_demo` still refuses a database with a real user
(`backend/demo/load.py:188-189`).

### 9.3 Which records show which scenario

| Scenario | Persona | Demo records | Still needed |
|---|---|---|---|
| group shows its rationale | CG | a stored group holding an analyte of CG's series; CG's protocol version lists it in `measures` | M09-Q1; Q1445; for "which compound requires it": `w3` |
| efficacy and safety in one tile | CG | one `measures` item with purpose `efficacy` that has a series; one with purpose `safety` with no result after the span starts | same, and M09-Q23 item 3 (who gives a demo marker its purpose) |
| headline then grid | NR | one report date with the nine inputs; NR's birth date; a `ClockUncertainty` row | Q79; Q1396; M09-Q3; M09-Q23 |
| graceful fallback when the clock is missing | ST | ST's series, without the nine inputs | dataset only |
| multiple clocks shown honestly | NR | computed PhenoAge and one uploaded clock | `w8` (two readings of the same clock do not show this scenario) |
| handover artifact | CG | CG's stored sheet | Q1445 |
| prediction beside reality | NR | recorded literature and cohort results for one of NR's substances | `w5`, `w6` |
| inline reference on the tile; dedicated view shows the distribution honestly | NR; ST for "cohort too small" | recorded cohort results | `w6`; the minimum cohort size is M12's to declare |
| percentile shown per marker; insufficient reference data | NR with sex and birth date; ST without sex | recorded percentile; the state `no_sex` | `w7`; M09-Q23 |
| each action explains itself | any | none beyond a signed-in persona | none |
| sustained trend; sudden jump | NR | a series of 8 points and a stored rule | M09-Q6; M09-Q23 (sampled values are independent draws, `backend/demo/personas.py:56-62`, so nothing guarantees a trend) |
| too few points | any | a series with fewer than three points, or ST's 4-point series with a rule that asks for more | a real two-point series in the corpus, or M09-Q6 |
| chart shows when an intervention was active; accessible alternative | CG | CG's two protocol versions inside the lab timeline | Q1445; M09-Q23 items 1 and 5 (without dated earlier changes the demo shows one span per intervention from `in_effect_since`, and the dose change only on the load day) |
| recipient opens the link; wrong password; repeated wrong passwords are throttled; link expired or revoked; link shows only selected items | CG | CG's sheet and four links | Q1445; Q27 and Q31 for the settings |
| nothing is public before the owner chooses; a withheld marker is absent; unconfirmed results are not public | CG; ST; NR | the publication choices and validation states of 9.2 | dataset only |

Until a row of the last column is resolved, the page shows the corresponding "not determinable" or
"not available yet" sentence. That state is itself reviewable in the walkthrough, but it does not
count as the feature being shown (`docs/ROADMAP.md:51`); task g3 reports each such scenario by name.

### 9.4 Coherence rules checked by the final task

1. Every M09 record names a persona id of the dataset and only analytes, protocols and versions
   that exist for that persona.
2. Every date lies inside that persona's timeline; a sheet is not older than the newest result it
   holds; a link is not older than its sheet.
3. A marker in CG's sheet has a series in CG's lab data; an intervention in the sheet is in CG's
   protocol version.
4. What the public dashboard of ST shows is a subset of what ST's own dashboard shows.
5. A recorded port result names the module task that produced it; a port without one is reported
   as "not demonstrated".

## 10. Migration

1. Add `dashboards` to `INSTALLED_APPS` (`backend/biohackit/settings.py:66-74`) with migrations
   `0001` to `0004`: seven tables, no data. ORM only, no `RunSQL`, no PostgreSQL-only field (the
   portability gate, `docs/portability-gate.md`).
2. Add the three URL includes, the five throttle scopes and the settings: headline clock, allowed
   link lifetimes, attempt limit, lock time, sheets per owner. Each has an environment variable;
   the defaults of the three sharing settings wait for Q27 and Q31.
3. `backend/protocols/omop.py`: `_start_date` becomes the public `start_date` (one caller in the
   same file); `backend/core/result_ranges.py` and `backend/core/phenoage_binding.py`: batched
   variants (D2). No behaviour changes.
4. `backend/terminology/seed_loader.py`: the panel model and a registration hook for the two
   `dashboards` models; no seed file.
5. `backend/accounts/views.py`: one more line in the erasure notice.
6. `backend/biohackit/frontend_views.py:27-31`: three entries; the guard test
   (`backend/tests/test_frontend_export_serving.py`) already fails when a `[param]` page has none.
7. `backend/demo/`: a registry of persona sections in the generator and the loader, a table for
   recorded port results; `backend/dashboards/demo_section.py` registers the records of section
   9.2; `tools/demo/check_dataset.py` learns the new keys.
8. Docs: `docs/api-dashboard.md`, `docs/contracts/m09.md`, a row in `docs/CONTRACTS.md:14-22`,
   rows in `docs/ai-surfaces.md`, `frontend/src/content/user-guide.json` (two entries leave
   "later"), `docs/CHANGELOG.md`.

Existing rows and existing endpoints are not changed, so there is nothing to convert. Removing the
app and its tables undoes the change. When the onboarding consent of `accounts-and-profiles` is
built, one migration either copies `OutcomePublication` into it or makes it write this table (D13).

Order: tasks TG-a to TG-f need only M02–M04 and can be built before M05–M08. Each wiring task of
TG-w waits for its module.

## 11. Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| The dashboard of a real instance is mostly "not determinable" | no group, range, threshold or rule is stored | the sentences say what is missing and why; the questions ask who supplies each source; research programme R1 for optimal ranges (`docs/ROADMAP.md:70-81`) |
| A demo shows what a real instance cannot | stubs return recorded results only in demo mode | the stub inventory gate; the dashboard lists unavailable ports; the walkthrough marks stubbed steps |
| The ports differ from what M05–M08 and M12 finally offer | their changes are being drafted in parallel | task s3 reconciles the port signatures when those changes are accepted; ports are small and typed |
| The headline is read as a verdict or used to compare people | the most communicative and most fragile number | shown only with an interval, clock and laboratory; neutral presentation; no ordering by it anywhere |
| A signal is read as medical advice | medical-device qualification | descriptive wording, cited rules, no dose or compound advice; legal opinion before public launch stays open |
| A link reaches the wrong person | health data | password, expiry, revoke, counters, no data in any refusal |
| A sheet is out of date or holds a value the owner later withdrew | the doctor acts on it | generation date printed; stale marks on opening; a new sheet for new data |
| Data becomes public by mistake | irreversible once copied | no row means not public; one `Scope` class; one test over every endpoint and scope; uniform `404` |
| Hand-written charts take longer or look poor | product quality | few mark types; the table is always there; the scan may replace the component without changing the API |
| Print output differs between browsers | the PDF is a browser product | plain layout; a Playwright print check in Chromium; the server-side PDF task remains possible |
| Long histories on SQLite | every read computes | constant number of queries; paging with the bounds M04 uses (100 per page, at most 500, `openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:22`) if a series ever needs it |
| Spans are wrong for changes made before tracking | versions are dated when stored, not when the change happened | the period before `tracked_since` is marked as declared, not tracked; a dated import of earlier changes is asked in M09-Q23 item 5 |
| A changed username breaks a public address | links rot | stated on the settings page; no redirect table in this change |
| An Italian or Chinese physician gets an English sheet | fallback to English | M09-Q19 |
| LOINC names shown without their notice | licence | the "Sources" disclosure on every page that shows names; fixtures with placeholder codes |
| The demo cannot show a scenario | the dataset is empty today | section 9.3 names what is needed; g3 reports each gap; nothing is invented to fill it |
| Dates shift across midnight between zones | a result seems a day early or late | the zone is stated on the sheet; stored values keep their offset |
