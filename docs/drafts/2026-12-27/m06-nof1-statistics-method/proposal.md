# M06 — n-of-1 studies, statistics, scientific method — OpenSpec change proposal (DRAFT)

> **Status: DRAFT for Fabio's review (2026-12-27).** Written by a static drafting lane: no code was
> run, no test, no build, no git command, no network call. Evidence is cited as repo-relative
> `path:line`. Nothing here is approved or implemented.
> Target location once accepted: `openspec/changes/m06-nof1-statistics-method/`
> (x05 task c06, `openspec/changes/x05-product-walkthrough/tasks.md:31`).
> Companion files in this directory: `design.md`, `tasks.md`, `QUESTIONS.md`,
> `specs/studies-nof1/spec.md`, `specs/statistical-methodology/spec.md`,
> `specs/scientific-method-and-evidence/spec.md`.
> Supersedes the skeleton `docs/drafts/2026-12-20/m06-nof1-statistics-method/proposal.md`.

**Author:** drafting agent · **Date:** 2026-12-27 · **Module issue:** unknown (a GitHub ticket must be
opened before work starts; this lane may not call the network).
**Roadmap row:** 6, "n-of-1 studies + statistics + scientific method", status `todo`
(`docs/ROADMAP.md:33`).
**Capabilities in scope:** `studies-nof1`, `statistical-methodology`,
`scientific-method-and-evidence`.

## Why

The three capabilities are specified and nothing of them is built.

- `openspec/specs/studies-nof1/spec.md:9-45` asks for a Study with endpoints declared before T0,
  timepoints that drive the planner, a pre/post read-out and pre-registration as a community
  proposal. No model, endpoint or page exists (`backend/biohackit/api_urls.py:13-22` mounts no
  study route; `frontend/src/app` has no study page).
- `openspec/specs/statistical-methodology/spec.md:9-61` asks for named threats to validity,
  regression to the mean and multiplicity, separation of biological change from analytical noise,
  declared missing data, mandatory uncertainty and declared under-powered comparisons. No
  statistics module exists (`docs/QUESTIONS.md:131`, Q42); the mutation gate targets one file,
  `backend/terminology/services.py` (`tools/mutmut/targets.txt:2`).
- `openspec/specs/scientific-method-and-evidence/spec.md:11-63` asks for a public statement of
  nature and limits, an evidence hierarchy, the bar for a distributed trial, observational
  phrasing, four attributes on every number and first-class negative results. The pages built so
  far show numbers without that structure (for example the report page,
  `frontend/src/components/LabReportView.tsx`, and the ratio list,
  `frontend/src/components/CalculatedMarkers.tsx`).
- Coverage today: 0 of 5, 0 of 8 and 0 of 7 scenarios have a test (`docs/TRACEABILITY.md:29-31`).

The project's own critique names statistical methodology as "the single biggest credibility gain
available to us" (`docs/proposal-critique.html:131`). The roadmap makes it criterion 4: deterministic
code for every number, threshold, mapping and statistic (`docs/ROADMAP.md:16-19`). Later modules
need this module before they can show a number honestly: trend alerts
(`openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:10-23`), cohort
aggregates (`openspec/specs/analytics-and-open-data/spec.md:29-41`) and AI narration, which must not
phrase a result as a cause (`openspec/specs/scientific-method-and-evidence/spec.md:37-43`).

## What Changes

**`studies-nof1` — a Study a person can register, run and read out.**
- A Study with six states (draft, registered, running, completed, stopped, withdrawn). A draft is
  private. From registration on, a Study is never deleted by a study action; it stays in a public
  registry, also when stopped, withdrawn or without a published result.
- A plan (question, planned change, one primary endpoint and any secondary ones, timepoints with
  declared windows and batteries, duration, wash-out, stop criteria, analysis plan) frozen at
  registration in numbered, hashed, immutable versions. A later change is a new version with a
  reason; a version made after data existed is labelled so in every read-out.
- Registration publishes a proposal page built from the frozen plan and a proposal text for the
  community forum. Until `community-and-social` (M12) posts threads itself, the owner posts the text
  and records the thread address. Starting waits for that link on an instance that has a forum.
- The Study pins the protocol content it tests; later protocol versions inside the study period are
  listed as deviations, never blocked.
- A schedule of timepoints with derived statuses, readable on the Study page and by one date-range
  read that the M05 planner consumes (the requirement "Timepoints drive the planner" is MODIFIED to
  say this; its text and scenario are kept).
- A read-out at completion or stop, per endpoint: the results used, the observed change in native
  units with an uncertainty interval, one outcome from a closed list (including "no detectable
  change" and "not determinable"), what is missing, adherence, deviations, threats to validity and
  the evidence level. No recommendation. Read-outs are immutable revisions.
- Explicit, logged consent for publishing the proposal and, separately, the read-out.
- A registered design can be copied by another user, which is how comparable Studies arise.

**`statistical-methodology` — one deterministic engine and the rules around it.**
- A pure, versioned engine (standard library only, no AI). An estimate exists only together with
  its unit, interval, level, method and counts; otherwise the engine returns "not determinable" with
  the list of what is missing.
- The change between two results is judged against sourced analytical variation and within-subject
  biological variation. Both are reference rows with a Source; **none is seeded and no value is
  written in this change**. Without them a comparison is "not determinable".
- Declared parameters (levels, minimum counts, the adherence floor, the minimum cohort size) are
  dated rows with a decision reference, never constants in code. An unset parameter blocks; it never
  defaults.
- A registry of threats to validity attached to every result; multiplicity declared inside a Study;
  regression to the mean declared for an extreme baseline; no comparison of raw values across
  laboratories or methods; no imputation function; a trend refused below the published minimum.
- A personal analyte series read with change points and the same noise judgement.

**`scientific-method-and-evidence` — the public method page and the rules every number obeys.**
- One public page (nature and limits, evidence hierarchy, when an N-of-1 is informative, the six
  criteria of a distributed trial with their current parameters or "not set yet", the phrasing rule,
  how to read a number, negative results, threats, methods and their sources), linked from every
  result.
- One structure for a number (value, uncertainty, provenance, evidence level) shared by the API,
  the pages and the exports, with a precise rule for measured versus computed values
  (MODIFIED requirement, flagged for confirmation).
- Evidence level in one of three closed schemes; an informativeness checklist per read-out; the
  distributed-trial label produced only by evaluating the six criteria.
- Result sentences from fixed observational templates, plus a check that refuses causal wording in
  any generated text, including later AI narration.

Details, alternatives and data model: `design.md`. Work breakdown: `tasks.md`.

## Ecosystem scan

Required before the change is accepted (x01 rule, `docs/ecosystem/README.md:7-15`; x05 TG-c,
`openspec/changes/x05-product-walkthrough/tasks.md:29`). The scan will live in
[docs/ecosystem/m06-nof1-statistics-method.md](../../../ecosystem/m06-nof1-statistics-method.md)
and is task `s2`. This lane could not fetch anything, so no licence, date or version is stated here.
Candidates to scan, with the reason each is named:

- **Products already in the landscape data:** Open Humans, Bearable, Outliyr, Trialist and the
  product listed as "Protocol" (`analysis/competitors.csv:11,27,31,53,54`); MyAgingTests, whose
  N-of-1 design the project spec calls well designed (`docs/hackingbiology-project-spec.md:467`).
  Decision expected: learn-from only.
- **A source of biological variation data** (within-subject and between-subject variation per
  analyte). Candidate named from the drafting model's knowledge, not from a repository file: the
  biological variation database of the European Federation of Clinical Chemistry and Laboratory
  Medicine. Its terms of use are unknown until fetched (M06-Q01).
- **Reporting guidelines for single-person trials** to align the plan fields. Candidates named from
  knowledge, to be verified at fetch: the CONSORT extension for N-of-1 trials and the SPIRIT
  extension for N-of-1 protocols.
- **Statistics libraries**, as a possible engine or a test cross-check: SciPy, statsmodels. Default
  in this change: none is added (`design.md`, D2; M06-Q06).
- **Pre-registration registries** as design references: learn-from only.
- **FHIR R4 and OMOP CDM** targets for a study, a participant and an effect (M06-Q17).

## Impact

- **New backend apps:** `backend/method/` (engine, parameters, registries, number structure,
  phrasing check, series read, method API) and `backend/studies/` (Study, registration, schedule,
  read-out, proposal, registry). Both added to `tools/mypy/strict_apps.txt`; the engine modules
  added to `tools/mutmut/targets.txt` (Q42, `docs/QUESTIONS.md:131`).
- **`backend/terminology/`:** two reference models (biological variation, analytical variation),
  their selector, admin and seed row types (`backend/terminology/seed/README.md`). Nothing seeded.
- **Routes:** `/api/studies/…`, `/api/public/studies/…`, `/api/method/…`
  (`backend/biohackit/api_urls.py`); contract `openspec/contracts/m06/api.json` with tests
  (`docs/CONTRACTS.md`).
- **Settings:** two apps, throttle scopes, one optional setting for the community forum address;
  `GET /api/services/` reports whether a forum is configured (`backend/core/services_status.py`).
- **Pages:** `/studies`, `/studies/new`, `/studies/[id]`, `/studies/registry`,
  `/studies/registry/[id]`, `/labs/series/[loinc]`, `/docs/scientific-method`, and `/demo/thread`
  in demo mode only; links on `/more`; three new entries in `DYNAMIC_ROUTES`
  (`backend/biohackit/frontend_views.py:27-31`); routes in `frontend/e2e/routes.json`; strings in
  `frontend/src/lib/i18n.ts`.
- **Existing pages touched:** the lab report page shows each result through the shared number
  structure (`frontend/src/components/LabReportView.tsx`); account erasure lists studies among what
  is deleted (`backend/accounts/views.py:168-204`).
- **Docs:** `docs/scientific-method.md` with its exporter, `docs/research/nof1-statistics-methods.md`,
  `docs/api-studies.md`, `docs/api-method.md`, `docs/contracts/m06.md`, rows in
  `docs/ai-surfaces.md` and `docs/architecture.md`, `docs/evidence-confidence-audit.md`,
  `docs/review/walkthrough-m06.md`.
- **Demo:** `backend/demo/studies.py` and `load_demo` build the demo Studies from the three
  personas by fixed rules; read-outs are computed by the engine, never recorded.
- **Other modules:** M05 supplies adherence, the planner and the wellness series (three narrow
  interfaces, `design.md` section 9); M07 must pass narration through the phrasing check; M09 reuses
  the engine for trends; M12 reuses it for cohorts and replaces the manual thread link.
- **Dependencies:** none added.

## Out of scope

- Crossover, withdrawal-and-reintroduction and randomised designs, blinding, and Bayesian analysis
  (the plan keeps phases so they can be added; M06-Q20).
- Pooled analysis across Studies and any cohort statistic (M12). This change only counts comparable
  Studies and evaluates the six criteria per Study.
- Posting to, reading from or verifying a forum thread, and single sign-on with the forum (M12).
- Adherence computation, the wellness check, the planner, the calendar and reminders (M05). Until
  they exist the read-out says that adherence was not recorded, and the schedule is shown on the
  Study page only.
- Endpoints on self-tracked or wellness series and the method based on the person's own dispersion:
  specified here, built after M05 (task group TG-j).
- Trend estimation, jump alerts, charts and dashboards (M09). This change supplies the refusal rule
  and the result types.
- AI narration of a read-out (M07). This change writes result sentences from fixed templates.
- Alerts on a stop criterion or a safety threshold (M08). Stop criteria are the owner's own text.
- A retrospective before/after comparison of past data that was never registered (M06-Q20).
- Estimated cost of a Study. The project spec lists it (`docs/hackingbiology-project-spec.md:160`),
  but no economic figure appears in specs or artifacts (`openspec/project.md:30`); cost tracking
  belongs to `procurement-and-inventory`.
- Retrofitting the number structure to every existing surface. This change does it for the lab
  report page and lists the others in an audit with one ticket each (task `h6`).
- FHIR or OMOP export of a Study. No mapping is stated in the repository; the contract says
  `x-mapping: none` until Fabio names one (M06-Q17).

## Scientific-data policy

No reference range, variation value, confidence level, threshold, minimum count, effect size or
formula constant is written in this change. Where one is needed, the text says where it must come
from (a stored row with a Source, a published parameter with a decision reference, or the research
document of task `s3`) and a question with a recommended default is recorded in `QUESTIONS.md`. The
numbers that do appear are quoted from repository files with their path, or are structural (one
primary endpoint, six states, six criteria). The precedent is the PhenoAge work: "no numbers enter
the code without that comparison" (`docs/QUESTIONS.md:220-227`) and its record
`docs/research/phenoage-coefficients.md`. This change seeds nothing.

## Dependencies and order

- Needs from earlier modules, all present: coded analytes and lab results with validation states
  (`backend/core/models.py:54-79`, `201-213`, `293-359`), sourced ranges
  (`backend/terminology/models.py:96-195`), versioned protocols with publication and forks
  (`backend/protocols/models.py:72-167`), the jobs table (`docs/jobs.md`), demo stubs
  (`backend/demo/stubs.py:21-45`).
- Needs from M05, not yet specified beyond a skeleton
  (`docs/drafts/2026-12-20/m05-daily-log-measurement-planning/proposal.md:30-36`): adherence over a
  period, the planner that shows study timepoints, the wellness series. Each has an honest fallback
  here, and task group TG-j connects them.
- Needs from the demo pipeline: a committed demo dataset, which does not exist yet
  (`docs/DEMO-DATA.md:8-15`; Q1395, Q1396 at `docs/QUESTIONS.md:688-690`), active demo protocols
  (Q1445, Q1446 at `docs/QUESTIONS.md:675-677`) and demo results that carry a laboratory, a method
  and a confirmed state (M06-Q18). Until then no demo read-out can be computed, and the module is
  not done (`docs/ROADMAP.md:50-53`).

## Decisions taken (defaults; Fabio may reverse)

Full reasoning and alternatives: `design.md` section 2.

| # | Decision | Default | Question |
|---|---|---|---|
| D1 | Code units | two apps (`method`, `studies`), reference rows in `terminology` | — |
| D2 | Statistics library | none; standard library only; formulas and constants only from the research document | M06-Q06 |
| D3 | Plan storage | validated canonical JSON, frozen in immutable hashed versions | — |
| D4 | Pre-registration | frozen version + public proposal page + thread link recorded by the owner until M12 | M06-Q05 |
| D5 | Baseline | counts only if collected after registration | M06-Q04 |
| D6 | Design | pre/post only | M06-Q20 |
| D7 | Read-out method for lab analytes | change judged against sourced analytical and biological variation; none stored → not determinable | M06-Q01, M06-Q02 |
| D8 | Method for repeated self-tracked series | specified, built after M05 | M06-Q06 |
| D9 | Multiplicity | exactly one primary endpoint; secondary endpoints by level adjustment, or declared uncorrected | M06-Q07 |
| D10 | Outcome wording | closed list; fixed observational templates; no recommendation | M06-Q21 |
| D11 | Number structure | one structure; measured values always shown, computed statements withheld when incomplete | M06-Q11 |
| D12 | Evidence level | three closed schemes, never merged | M06-Q12 |
| D13 | Parameters | dated rows with a decision reference; unset blocks | M06-Q03, Q08, Q09, Q13 |
| D14 | Distributed-trial label | only from the evaluation of six criteria | M06-Q10 |
| D15 | Read-outs | immutable revisions, computed in the request; the jobs table only re-evaluates the criteria of comparable Studies | — |
| D16 | Results used | aggregation-eligible only (Q63) | — |
| D17 | Laboratory or method change | flagged; raw comparison refused | M06-Q16 |
| D18 | Publication | explicit consent for the proposal and, separately, for the read-out; nothing pre-selected | M06-Q19 |
| D19 | Demo | Studies built by fixed rules from persona data; read-outs computed; one stub (thread link) | M06-Q18 |
| D20 | Rounding | precision of the inputs, half-even, decimal strings | M06-Q14 |
| D21 | Dates | UTC date of collection; the first version of an imported protocol counts from its in-effect date | M06-Q24 |
| D22 | Overlapping Studies | allowed, declared under the confounding threat | M06-Q23 |

## Questions for Fabio

`QUESTIONS.md` in this folder holds M06-Q01 to M06-Q24, each with options and a recommended
default. Numbering is local to this draft; global Q numbers are assigned when the questions are
appended to `docs/QUESTIONS.md`. The ones that block a computed read-out are M06-Q01 (source of
variation data), M06-Q03 (levels) and M06-Q18 (demo data).
