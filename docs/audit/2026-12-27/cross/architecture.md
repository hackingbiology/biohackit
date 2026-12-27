# Cross-cutting review: architecture (2026-12-27)

Status: complete for the scope below (see "Not checked" at the end for the limits).

Scope: the whole system as built: layering, app boundaries, data model coherence across
`backend/*/models.py`, API design consistency (URLs, status codes, error shapes, pagination,
versioning; compared with `openspec/contracts`), frontend data layer. Guiding question: what
will not hold when M05-M12 are added?

Method: static reading only. No test, build, linter, type checker, server or git command was
run, so every statement about behaviour is "by reading" unless a repository document already
records it as observed. Evidence is given as repo-relative `path:line`. Security details with a
plausible exploit path are not in this file (they are in the private audit folder, items S1-S7).

Severity scale used here:

- critical: blocks several upcoming modules, and the cost of fixing it grows with every stored row.
- high: blocks at least one upcoming module, or forces a rewrite of code that is already shipped.
- medium: does not block, but every new module pays for it or adds to the drift.
- low: hygiene.

## Summary

### Overall judgement

The parts that exist are individually careful: pure deterministic modules
(`backend/core/cadence.py`, `backend/protocols/allocation.py`, the FHIR and OMOP mappers), many
database constraints, immutability guards on versions (`backend/protocols/models.py:15-47`), a
contained SQLite/PostgreSQL adapter (`backend/terminology/search_backends/__init__.py:14-22`), a
well-reasoned jobs worker (`backend/jobs/worker.py`), explicit size caps, and contract tests that
compare the routes of an app with its contract.

What is missing is the architecture between the parts. The system is five modules built one task
at a time, each with its own conventions, and the joins that M05-M12 depend on do not exist in
the data model:

- The load-bearing relation of `openspec/specs/domain-model/spec.md:7-13`
  (`Substance -> SafetyRule -> Biomarker -> Measurement -> Dashboard`) can be followed for one
  link only (`Biomarker -> LabResult`). A protocol intervention is free text with no link to a
  `Substance` (F1); no `SafetyRule` exists; the `Measurement` model is unused (F10).
- A protocol cannot produce a due intake: the generator and the allocator have no caller outside
  tests (F3). The intake part of the daily log reads rows that nothing creates.
- Reference data cannot be populated: no shipped code path creates a `core.Biomarker` row, and no
  seed file is committed (F7). On a fresh instance every lab entry is refused.
- Ownership, actor and visibility are each modelled as "the signed-in user owns it and only they
  see it" (F8, F9), while M09, M11 and M12 are about other people reading and acting.

The roadmap places the architectural re-analysis after full functionality
(`docs/ROADMAP.md:55-58`). Findings F1-F9 are not refactorings of that kind: they are decisions
that the M05-M12 specifications and contracts (x05 TG-c and TG-d, `docs/ROADMAP.md:47-48`) have
to assume. Taking them now is cheap: the only deployment described in the repository is a
staging site with demo data (`docker-compose.staging.yml:1-2`), and no demo dataset is committed
yet (`docs/DEMO-DATA.md:8-13`). Taking them after M12 means migrating immutable JSON snapshots
and positional keys in every module.

### What will not hold, by upcoming module

| Module (docs/ROADMAP.md:25-41) | Blocking findings |
|---|---|
| M05 daily log, adherence, measurement planning | F1, F3, F4, F6, F7, F10, F21 (alerts), F26 |
| M06 n-of-1 studies, statistics | F1, F4, F6, F10, F21 (forum proposal is an outbound integration) |
| M07 evidence layer, AI narration | F1, F18, F21 |
| M08 safety guardrails | F1, F7, F9 (consent records), F11, F21 (alerts) |
| M09 dashboards, doctor view | F9, F10, F11, F23 (public pages from a static export), F28 |
| M10 genomics | F9 (consent, public raw files), F21, F30 (file imports) |
| M11 inventory, delegation, agent access | F1 (product link), F8, F19, F21 (alerts), F29 |
| M12 community, analytics, open data | F5, F9, F13 (pagination), F17, F18, F19, F28, F29 |

### Suggested order of decisions (before the M05 specification is written)

1. Intervention and measure identity and coding (F1), together with the reconciliation of the
   domain-model spec (F2) and the question whether therapies, nutrition and exercise are protocol
   items (F5).
2. One schedule model and one occurrence/adherence model (F3, F4), with effective dating (F6).
3. Reference-data packs and the analyte registry (F7); one observation model (F10).
4. Actor/subject and visibility/consent as shared services (F8, F9).
5. The API conventions page, the error envelope and a version prefix (F12, F13), then
   contract-first for the new modules (F14).

## Findings

Index (ids are stable; the list is not strictly ordered by severity after F24):

| Id | Severity | Subject |
|---|---|---|
| F1 | critical | Interventions and measures: free text, identity by position |
| F2 | high | Domain-model spec and built protocol model diverged, unrecorded |
| F3 | high | No path from a protocol to due intakes; three scheduling representations |
| F4 | high | Four adherence stores, different rules and verbs |
| F5 | high | Therapies, nutrition and exercise outside the protocol |
| F6 | high | Protocol history has no effective dating; no binding of measurements |
| F7 | high | Reference data cannot be populated; registries not connected |
| F8 | high | Ownership is the signed-in user; no actor/subject model |
| F9 | high | No shared visibility and consent model |
| F10 | medium | Two observation stores; no sample entity; no duplicate detection |
| F11 | medium | Subject context (age, sex, ancestry) not connected |
| F12 | medium | Error bodies: many shapes, no codes |
| F13 | medium | API conventions drift; no version prefix |
| F14 | medium | Contracts: descriptive, duplicated, requests unchecked |
| F15 | medium | Backend layering inconsistent |
| F16 | medium | App boundaries do not match capabilities |
| F17 | medium | Exact decimals and constraints depend on the database |
| F18 | medium | Provenance and units modelled in several ways |
| F19 | medium | Identifiers are local sequence numbers, also inside JSON |
| F20 | medium | Immutable snapshots without a schema version |
| F21 | medium | Background work, alerts and integrations have no shared shape |
| F22 | medium | Internationalisation blocked by server-written sentences |
| F23 | medium | Frontend has no data layer |
| F24 | medium | Specification source of truth fragmented |
| F25 | low | Two runtime topologies; packaging tied to the repository layout |
| F26 | low | No time zone per user |
| F27 | medium | Two sign-in stacks and two account-creation paths |
| F28 | medium | Laboratory and method are free text; reported interval not stored |
| F29 | medium | Ending, removing and tracking rows differ per entity |
| F30 | medium | Imports have no common pipeline |
| F31 | low | No logging configuration |

### x-architecture-F1 - Protocol interventions and measures are free text in JSON, identified by position

- Severity: critical
- Evidence:
  - The four facets are JSON columns: `backend/protocols/models.py:91-94`. The module states
    "Names and units are kept as entered (no catalog or UCUM lookup until M03 TG-a/TG-b)":
    `backend/protocols/facets.py:2-3`. An intervention is `name`, `amount`, `unit`, `schedule` as
    text: `backend/protocols/facets.py:164-173`. A measure's `loinc_code` is only checked as text:
    `backend/protocols/facets.py:222`. Goals are plain strings: `backend/protocols/facets.py:231-232`.
  - TG-a and TG-b are done, but no task links an intervention to a `Substance`:
    `docs/QUESTIONS.md:318` (Q114, "until TG-a/TG-b link Substance rows"),
    `openspec/changes/m03-interventions-protocols/tasks.md:8-12`. A committed extraction attaches
    nothing: `backend/substances/extraction.py:149-161`.
  - The contract records the same: "Kept as entered, not a UCUM code":
    `openspec/contracts/m03/api.json:2101`, `:2169`.
  - Identity is the list position, in five places: intake events
    (`backend/protocols/models.py:216-217`), withheld items
    (`backend/protocols/publication.py:21-25`, carry-over check `:28-44`), change events ("lists
    compare by position", `backend/protocols/diffing.py:17-31`), label totals
    (`backend/protocols/ingredient_totals.py:34`), demo provenance, which needs a content hash to
    stay correct (`backend/demo/models.py:49-50`, `:87-96`).
  - Where position is not enough, identity is equality of all stored fields: the exposure start
    date walks back through versions with `item not in prior.snapshot[...]`
    (`backend/protocols/omop.py:43-70`), so a change of dose, formulation or schedule text restarts
    the exposure.
  - The only link to the catalog is an optional `product_id` number inside the JSON
    (`backend/protocols/facets.py:128-138`), which is owner-private and removed from the public
    view and from a fork (`backend/protocols/publication.py:18`, `:136-139`;
    `backend/protocols/forking.py:26-37`), and which no page can set
    (`frontend/src/lib/protocol-form.ts:25-26`).
  - The open questions already ask for this: `docs/QUESTIONS.md:411` (Q160, "Should interventions
    get a stored id instead?"), `:415` (Q162), `:681` (Q1448).
- Why it matters: every later module joins on "which substance, how much, in which unit, since
  when". The measurement planner derives the panel from the safety rules of active substances
  (`openspec/specs/measurement-planning/spec.md:9-15`) and words an overdue item against the
  responsible intervention and its duration (`:32-38`). Safety guardrails compare an entered dose
  with limits and warn on interactions (`openspec/specs/safety-guardrails/spec.md:32-45`).
  Inventory projects consumption per product. Cohorts and the calculated badge need to know that
  two people take the same thing (`openspec/specs/community-and-social/spec.md:26-31`, `:55-61`).
  None of this can be computed from text and a list index. The typing rule of
  `openspec/specs/data-standards-and-typing/spec.md:17-23` ("untyped/unresolved entries are marked
  ambiguous, never left as silent free text") is not met at the protocol boundary. Because versions
  are immutable and change events store positional paths such as `interventions[2].amount`
  forever, each new version adds history that will have to be migrated.
- Suggested fix: decide before M05. Give every intervention and measure a stable item id that is
  minted once and kept across versions and forks (a fork keeps the id of the item it copied).
  Add to an intervention a nullable `substance` reference (null means "ambiguous", with the
  review-queue entry the catalog already has), the amount as an exact decimal, a validated UCUM
  unit plus the unit as entered, and the name as entered. Validate `measures[].loinc_code` against
  the analyte registry and mark an unknown code as ambiguous. Re-key intake events, withheld
  items, demo provenance and the diff on the item id. Whether items stay in JSON or become rows
  matters less than the id and the references.

### x-architecture-F2 - The domain-model specification and the built protocol model have diverged, and the deviation is not recorded

- Severity: high
- Evidence:
  - The spec asks for three independently versioned entities and a composite that references
    their versions: `openspec/specs/domain-model/spec.md:17-23`, `:30-36`. The code has one
    `Protocol` row with one version history over all facets:
    `backend/protocols/models.py:72-110`, `backend/protocols/services.py:31`, `:126-158`.
  - "Intervention carries a cycle schema" with patterns and on/off days per intervention
    (`openspec/specs/domain-model/spec.md:38-44`): the only model that has it is an unused stub
    (`backend/core/models.py:29-39`; referenced only by `backend/tests/test_domain.py:72`). The
    protocol's `cycles` are a protocol-level list of label and day counts, not tied to an
    intervention (`backend/protocols/facets.py:204-211`).
  - "Intervention subtypes" (`openspec/specs/domain-model/spec.md:46-52`): the enum exists on the
    stub only (`backend/core/models.py:20-26`); procedures and hormonal items have no model.
  - The role of an analyte is stored twice with the same three values: as a required column of
    the analyte itself (`backend/core/models.py:42-45`, `:62`) and per measure of a protocol
    (`backend/protocols/facets.py:12`, `:214-225`). The same analyte can be a safety marker in one
    protocol and an efficacy marker in another, which a single role on the analyte cannot
    express; the spec text itself puts the role on the biomarker
    (`openspec/specs/domain-model/spec.md:54-55`), so this needs the same explicit decision.
  - `SafetyRule`, `AdherenceLog`, `WellnessCheck`, `Cohort`, `Study` and `Goal`
    (`openspec/specs/domain-model/spec.md:70-84`) have no class in `backend/`. Most belong to
    later modules; they are listed because adherence already exists in four other forms (F4) and
    goals are stored as text (`backend/protocols/facets.py:231-232`), so the later modules will
    not find the entities the spec names.
  - No change delta modifies these requirements: no change folder has a `domain-model` delta, and
    the M03 delta touches only "Versioning and change tracking" and adds requirements
    (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:1-3`, `:31-33`). The
    roadmap rule is "any deviation updates the spec in the same commit" (`docs/ROADMAP.md:7-9`).
- Why it matters: `management-and-delegation` builds on a `TreatmentPlan` that a manager adjusts
  as `Physician-Assigned` (`openspec/specs/management-and-delegation/spec.md:25-31`); a study
  needs a testing protocol with a battery per timepoint
  (`openspec/specs/studies-nof1/spec.md:9-10`); goals map to hallmarks and feed the planner. The
  M05-M12 specifications will be written against a domain model that the code does not have.
- Suggested fix: one explicit decision, written as a MODIFIED domain-model requirement: either
  accept the fused protocol (then say what a "TreatmentPlan version" and a "Goal" mean in it), or
  split the facets. Delete `core.Intervention` or make it the real item model of F1.

### x-architecture-F3 - A protocol cannot produce due intakes: three scheduling representations, none connected

- Severity: high
- Evidence:
  - `generate_intake_events` takes the cadence as an argument
    (`backend/protocols/intake.py:26-33`); no stored intervention has a cadence. Its only callers
    are tests (for example `backend/tests/test_intake_events.py:42`,
    `backend/tests/test_today_api.py:79`). No URL, job, signal or loader creates an `IntakeEvent`.
  - `allocate` (`backend/protocols/allocation.py:288`) is called only by
    `backend/tests/test_intake_allocation.py`. It needs a `substance_id` per intake
    (`backend/protocols/allocation.py:36-39`) and slots with meal flags, which a snapshot does not
    have: `docs/QUESTIONS.md:415` (Q162, "`allocate` is not called by the read path").
    `IntakeConstraint` rows point at substances (`backend/protocols/models.py:279-288`) that no
    intake can be matched to.
  - Three unconnected representations of "when": the free-text `schedule` of an intervention,
    used as the slot label (`backend/protocols/facets.py:172`,
    `backend/protocols/daily_schedule.py:44`); the protocol-level `cycles`
    (`backend/protocols/facets.py:204-211`); the typed `Cadence` with three modes
    (`backend/core/cadence.py:15-18`), which cannot express a day-of-cycle pattern such as the
    pulsed example of `openspec/specs/domain-model/spec.md:41-44`. A fourth, `cycle_schema`, is on
    the unused stub (`backend/core/models.py:30-35`).
  - Because a cycle cannot say which item it belongs to, the public view shows cycles and goals
    (`backend/protocols/publication.py:166-167`) but a fork does not copy them
    (`backend/protocols/forking.py:48-58`; `docs/QUESTIONS.md:364`, Q137: "cycles may point at
    withheld items").
  - The delta requirement "Intake cadence is typed" says the system SHALL store the cadence of
    each intake (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/pills-management/spec.md:3-4`);
    the task is ticked with the value type only
    (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:8-9`).
  - The demo loader cannot show it either: `docs/QUESTIONS.md:679` (Q1447), `:675` (Q1445: demo
    protocols stay drafts, which have no version).
- Why it matters: the daily log, adherence percentages, reminders, restock projection and the
  definition of done ("a feature with no demo data that shows it is not done",
  `docs/ROADMAP.md:50-53`) all start from due intakes.
- Suggested fix: store one typed schedule per intervention item (cadence, cycle, slot or meal
  relation, start and end), remove the other representations, and decide in F4 whether due
  events are computed on read or stored.

### x-architecture-F4 - Four adherence stores with different shapes, rules and verbs

- Severity: high
- Evidence:
  - Intakes: rows are created pending, `state` null, with `state_set_by` and an entered amount
    (`backend/protocols/models.py:204-264`); marked with `POST .../state/`
    (`backend/protocols/daily_log_urls.py:9`); a state cannot be cleared
    (`backend/protocols/intake.py:101-102`).
  - Therapy sessions: rows are created pending, but only when the user asks for a date window
    (`backend/protocols/therapy_views.py:161-166`; `docs/QUESTIONS.md:509`, Q377 (b): "a therapy
    whose sessions were not created shows nothing"); marked with `POST`
    (`backend/protocols/urls.py:11-14`); no clear (`frontend/src/lib/therapies.ts:174`).
  - Exercise sessions: computed on read from the current profile; a row exists only once marked;
    no `state_set_by`; a note; `PUT` and `DELETE` on a composite key
    (`backend/protocols/models.py:648-684`, `backend/protocols/exercise.py:99-112`, `:141-160`,
    `backend/protocols/urls.py:24-27`).
  - Nutrition: one row per marked day, two other state names, no actor; `PUT` and `DELETE` by date
    (`backend/protocols/models.py:542-582`, `backend/protocols/urls.py:17-20`).
  - The Today list has to carry the difference to the client: `id` for two kinds and `key` for the
    third, a `mark_url` per item, and the client picks the verb by kind
    (`backend/protocols/today.py:33`, `:47`, `:61`; `frontend/src/lib/today.ts:72-74`).
  - The plan behind each store is versioned differently: protocol versions
    (`backend/protocols/services.py:126-158`); a therapy has no update, end or delete
    (`backend/protocols/models.py:374-389`, `backend/protocols/therapy_views.py:131-133`,
    `docs/QUESTIONS.md:482`, Q204); the nutrition plan and the exercise profile are overwritten in
    place with no history (`backend/protocols/nutrition.py:114-124`,
    `backend/protocols/exercise.py:80-83`). Because exercise sessions are derived from the current
    profile, changing the cadence changes which unmarked past sessions were "due".
  - Every mark is an unconditional overwrite stamped with the server's arrival time, and the body
    accepts no client time or expected previous state (`backend/protocols/intake.py:104-109`,
    `backend/protocols/daily_log_views.py:70-72`). The mobile spec queues marks made offline and
    requires a conflict with a state stored in the meantime to be shown, never overwritten
    (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:51-60`).
- Why it matters: M05 must "compute daily and cumulative adherence"
  (`openspec/specs/daily-log-and-adherence/spec.md:17-23`) and analytics weight contributions by
  it (`openspec/specs/analytics-and-open-data/spec.md:29-34`). A percentage needs one rule for
  the denominator. Today the denominator is "rows the user generated" for therapies, "whatever the
  current cadence says" for exercise, and undefined for intakes. Past adherence is not
  reproducible when a plan changes.
- Suggested fix: one occurrence model for everything that can be due: source item id and plan
  version, due date, index, state, actor, time, note, entered amount. One rule for
  materialisation (computing due occurrences from an effective-dated plan and storing only the
  marks is the simpler one). One REST shape for marking and clearing, with the time of the
  user's action and a precondition (the state the client last saw) so that an offline queue can
  detect a conflict. Plans of every kind get effective dating (F6).

### x-architecture-F5 - Therapies, nutrition and exercise live outside the protocol

- Severity: high
- Evidence: `Therapy` has an owner and a type and no protocol
  (`backend/protocols/models.py:374-389`); a therapy type is "visible to its owner only"
  (`backend/protocols/models.py:328-330`, `docs/QUESTIONS.md:479`, Q201). `NutritionPlan` and
  `ExerciseProfile` are one row per user (`backend/protocols/models.py:481-483`, `:611-613`).
  Publication and fork know two facets only (`backend/protocols/publication.py:17`). Their routes
  sit under `/api/protocols/` although no protocol is addressed (`backend/protocols/urls.py:7-27`).
- Why it matters: the product statement is that every intervention, including procedures, is in
  the public one-click-copyable catalog (`openspec/project.md:29`), and the domain model lists
  exercise, device/therapy, procedure and nutrition as intervention subtypes
  (`openspec/specs/domain-model/spec.md:46-52`). As built, a published or forked protocol can
  never contain a sauna, a fasting pattern or a training plan; they are not versioned with it,
  not in its diff, not in a cohort definition, and not in the doctor sheet's "everything taken".
- Suggested fix: decide with F1 and F2: either these become typed items of the protocol (the
  typed-parameter design of `TherapyParameter` fits an item subtype well), or the spec is changed
  to say they are personal settings outside protocols, and the copy and cohort requirements are
  narrowed accordingly.

### x-architecture-F6 - Protocol history records when an edit was typed, not when it took effect; measurements are not bound to versions

- Severity: high
- Evidence: a version's only time is the moment of the request
  (`backend/protocols/services.py:133`, `:138-145`). `in_effect_since` exists once per protocol and
  can change only in Draft (`backend/protocols/services.py:32`, `:255-258`). The API tells the user
  "You can add past measurements and earlier changes as history"
  (`backend/protocols/views.py:22-25`), but no request field carries a past date for a change
  (`backend/protocols/services.py:95-116`). The binding of measurements to the version in effect is
  an open task (`openspec/changes/m03-interventions-protocols/tasks.md:29`; requirement
  `openspec/specs/protocols/spec.md:63-66`). `tracked_since` and the session and adherence windows
  use the server's date (`backend/protocols/services.py:314`,
  `backend/protocols/therapy.py:207-208`, `backend/protocols/nutrition.py:132-135`).
- Why it matters: "active for N days", pre/post comparison, overdue accrual that pauses with the
  protocol (`openspec/specs/measurement-planning/spec.md:40-42`), the OMOP exposure start date,
  the "since when" of the doctor sheet (`openspec/specs/dashboards-and-doctor-view/spec.md:46-47`)
  and the intervention timeline over each biomarker chart, a span "from its start to its end,
  labelled with its protocol version"
  (`openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:25-30`), all need
  valid time. A user who imports a running regimen and later remembers a dose change of
  three months ago cannot record it truthfully.
- Suggested fix: add an `effective_from` date to a version, separate from the recording time;
  allow a back-dated version with a mandatory reason and a visible flag; define one function
  "version in effect for this owner on this date" and use it for exports, planning and binding.

### x-architecture-F7 - Reference data cannot be populated through any shipped path, and catalog, terminology and protocol builder are not connected

- Severity: high
- Evidence:
  - No code outside tests creates a `core.Biomarker` row (a hand-made Django fixture or a shell
    session would work; the repository provides neither). The seed format knows three models,
    none of them the analyte: `backend/terminology/seed/README.md:20`. The admin registers only the
    three range models (`backend/terminology/admin.py:6`), `backend/core/` has no `admin.py`, and
    no API route writes an analyte (`backend/terminology/urls.py:6-9`). Lab entry needs the row:
    `backend/core/views.py:228-232`.
  - "No data file is committed yet": `backend/terminology/seed/README.md:4`; the seeding task is
    open: `openspec/changes/m01-terminology-reference-data/tasks.md:26`. A migrated database has no
    analyte, no unit and no substance: `docs/QUESTIONS.md:694` (Q1398), `:692` (Q1397, "no bulk
    command exists").
  - The LOINC import fills `LoincTerm` only (`backend/terminology/models.py:198-231`); the search
    endpoint returns those terms (`backend/terminology/views.py:49-67`), but a term that is found
    cannot be used until a `Biomarker` with a unit and a source exists. Nothing links the two
    tables: the analyte repeats the code and the names as its own text columns
    (`backend/core/models.py:58-61`, `backend/terminology/models.py:206`). No page calls the two
    terminology endpoints at all (no match for `/api/terminology` under `frontend/src/lib`,
    `frontend/src/app`, `frontend/src/components`); the lab form asks the user to type a LOINC
    code (`frontend/src/app/labs/new/page.tsx:27-45`).
  - Substances are written by staff through the API only (`backend/substances/views.py:36-42`,
    `:77-78`), nothing is seeded (`openspec/changes/m03-interventions-protocols/proposal.md:32`),
    and staging hides the admin (`backend/biohackit/urls.py:21-22`).
  - Some reference data is not data at all but an empty constant in code: the table that binds
    the PhenoAge inputs to LOINC codes is `{}`, so the endpoint can only answer
    `analyte_not_mapped` (`backend/core/phenoage_binding.py:41-42`, `:102`).
- Why it matters: the demo run that accepted "0 lab records and 0 therapy records" names the
  missing unit rows as its first cause (`docs/DEMO-DATA.md:8-13`; `docs/QUESTIONS.md:688`, Q1395),
  so M02-M04 cannot be shown, and every module after them reads the same registries (panels,
  safety thresholds, percentile sources, evidence links). The open-data snapshot must also carry
  reference data for a clone to work (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: treat reference data as a versioned product of its own. One sourced "reference
  pack" format (the existing loader is a good base) that covers analytes, units, conversions,
  ranges, panels, ratio definitions, get-based mappings, substances, codes and synonyms; applied
  idempotently by `biohackit serve`; exported with the open-data snapshot. Decide the relation
  `LoincTerm -> Biomarker` (a rule with a cited unit source, or curated rows). No value is to be
  invented for this: a pack row without a source is refused, as today.

### x-architecture-F8 - Ownership is the signed-in user everywhere; there is no actor/subject model

- Severity: high
- Evidence:
  - 56 inline owner filters in 20 files (pattern `owner=request.user` and equivalents, for example
    `backend/core/views.py:352`, `backend/protocols/views.py:117`,
    `backend/protocols/therapy_views.py:154`); no permission class or shared queryset helper exists
    for owned data.
  - Services compare actor and owner and refuse a difference:
    `backend/protocols/intake.py:99-100`, `backend/protocols/therapy.py:171-172`, `:270-271`. The
    export rule treats a state set by anyone but the owner as not exportable:
    `backend/protocols/intake_export.py:29-35`.
  - Actor foreign keys cascade: `backend/protocols/models.py:123-125` (version actor), `:145-147`
    (change-event actor), `:223-229` and `:431-437` (`state_set_by`), `:293-295` (`created_by`).
    Other actor fields use `SET_NULL` (`backend/protocols/models.py:179-184`,
    `backend/substances/models.py:85-91`). With a manager as actor, erasing the manager's account
    would delete versions, events and marks of the managed person.
  - No actor at all on a lab report, on a validation-state change, on an exercise mark or on a
    nutrition day: `backend/core/models.py:226-249`, `:354-359`,
    `backend/protocols/models.py:648-663`, `:552-565`.
  - The owner field has two names: `user` (`backend/core/models.py:158`) and `owner`
    (`backend/core/models.py:229`).
  - There is no inventory of what a person owns. Erasure relies on cascades
    (`backend/accounts/views.py:202-203`), and the notice shown before erasure is a fixed list of
    four kinds of data (`backend/accounts/views.py:175-180`) that does not name protocols,
    intakes, therapies, nutrition, exercise or products. The full personal export
    (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:3-13`) has no code
    yet and will need the same inventory.
- Why it matters: M11 lets a manager "administer, measure, monitor" for others, with every action
  attributed (`openspec/specs/management-and-delegation/spec.md:25-39`); agent tokens are
  per-profile and read-only (`openspec/specs/agent-access/spec.md:9-15`); the doctor sheet is
  read without an account (`openspec/specs/dashboards-and-doctor-view/spec.md:46-52`). Each of
  these is a second principal on the same data, and today the rule "who may see or change this"
  is written 56 times.
- Suggested fix: one function that resolves a request to (actor, subject, scope), one queryset
  helper per owned model that takes the subject, and one permission layer. Actor columns never
  cascade (keep the actor as a protected reference or a stored label). Add an actor to lab
  reports and to validation-state changes. A base class or registry for person-owned models, used
  by erasure, export, the snapshot and a test that fails when a new model is not declared. Do
  this before the M11 contract is written.

### x-architecture-F9 - No shared visibility and consent model; lab data has no visibility at all

- Severity: high
- Evidence:
  - Four unrelated mechanisms: two `is_public` flags for one person
    (`backend/accounts/models.py:36`, `:75`), both required by the public profile view
    (`backend/accounts/views.py:136-138`) and neither changeable through the API
    (`backend/accounts/urls.py:8-16`); a `Publication` with positional withheld keys
    (`backend/protocols/models.py:154-167`); a `genomic` flag inside items that is never public
    (`backend/protocols/facets.py:153-161`); an English acknowledgment sentence stored per
    activation (`backend/protocols/services.py:40-43`, `:275-284`).
  - `LabReport` and `LabResult` have no visibility field (`backend/core/models.py:226-249`,
    `:293-334`) and every lab route is owner-only (`backend/core/views.py:352`, `:365`, `:375`,
    `:389`, `:413`). Retained originals are private by construction
    (`backend/core/models.py:216-218`, `backend/biohackit/settings.py:289-291`), while the spec
    makes them public raw by default (`openspec/specs/biomarkers-and-labs/spec.md:118-124`).
  - No page reads public data: the two public protocol routes and the public profile route have no
    caller in `frontend/src`.
- Why it matters: "public by default, per-item withhold" is the product posture
  (`openspec/project.md:19-21`). The public dashboard, the genomics consent gate, agent access
  ("withheld items are never returned", `openspec/specs/agent-access/spec.md:24-30`) and the two
  open-data products with "one boundary"
  (`openspec/specs/analytics-and-open-data/spec.md:25-27`) all need one answer to "is this item
  public?". Adding that per module will give five answers. The discovery change adds a recorded,
  revocable consent to the public-by-default posture and an expiring, password-protected sharing
  link (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-43`,
  `openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:37-46`); both
  are further readers of the same rule.
- Suggested fix: one visibility service used by every public read, by the snapshot export and by
  the agent gateway; visibility stored per item by item id (F1), never by position; one consent
  record type (statement id, version, language shown, time, actor) used by activation,
  publication of raw files and genomics.

### x-architecture-F10 - Two observation stores, one unused; no sample or draw entity; some sample dates live in a provider side table

- Severity: medium
- Evidence:
  - `Measurement` (`backend/core/models.py:154-182`) is referenced only by tests; `LabResult` is
    "separate from `Measurement`" (`backend/core/models.py:293-296`; `docs/QUESTIONS.md:189`, Q61;
    `:195`, Q64). The two differ in names for the same things: `user` and `owner`,
    `is_aggregation_eligible` and `aggregation_eligible` (`backend/core/models.py:166`, `:334`).
  - A `LabReport` is an import batch, not a draw (`backend/core/models.py:226-227`). A get-based
    import can put many dates in one report and leaves `collected_at` empty; the date is kept in
    `LabResultGetbasedProvenance.entry_date` (`backend/core/models.py:457-462`, `:477`;
    `backend/core/getbased_import.py:516-523`).
  - Computations are keyed on the report: ratios (`backend/core/calculated_markers.py:2-8`),
    PhenoAge (`backend/core/phenoage_binding.py:95-107`, `backend/core/views.py:453-462`).
    Freshness reads `collected_at` or `reported_at` only (`backend/core/completeness.py:30`).
  - Nothing recognises the same measurement twice: the hash of an imported file is stored and
    never compared (`backend/core/lab_import.py:337`, `backend/core/models.py:241`), and a result
    has no uniqueness rule (`backend/core/models.py:293-334`), so a value typed by hand and
    imported again counts as two results.
- Why it matters: the planner pools analytes into one draw
  (`openspec/specs/measurement-planning/spec.md:24-30`), a study has a battery per timepoint, the
  dashboard is a time series per analyte, and the wellness check is a daily series with no LOINC
  code (`openspec/specs/daily-log-and-adherence/spec.md:25-31`); VO2max is already blocked on the
  registry shape (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:43`).
- Suggested fix: one observation model with a source kind (laboratory, self-tracked, device,
  uploaded clock), an effective time with a stated precision (instant or date) on the observation
  itself, an optional sample/draw grouping, and the report as the import document. Remove
  `Measurement` or make it that model. Show a possible duplicate in the import review instead of
  storing it silently.

### x-architecture-F11 - The subject context (age, sex, ancestry) is not connected to anything

- Severity: medium
- Evidence: the profile fields exist (`backend/accounts/models.py:69-74`) but no route writes
  them (`backend/accounts/urls.py:8-16`; `backend/accounts/views.py:86-88` is read-only). Ranges
  are selected for an empty subject: `backend/core/views.py:560-563`, `:578`;
  `backend/terminology/views.py:89`. PhenoAge takes the age as a query parameter
  (`backend/core/views.py:441-450`). The energy-expenditure read lists the profile fields as
  missing (`backend/protocols/nutrition.py:221-227`). One person has two public names with
  different rules, `User.username` and `Profile.display_name` (`backend/accounts/models.py:34`,
  `:68`), created by two code paths (`backend/accounts/serializers.py:53-57`,
  `backend/accounts/social.py:11-20`).
- Why it matters: stratified ranges, the sex/age percentile
  (`openspec/specs/dashboards-and-doctor-view/spec.md:77-83`), dose checks and cohort
  stratification all read the same subject facts
  (`openspec/specs/accounts-and-profiles/spec.md:37-43`).
- Suggested fix: a profile write route, one function `subject_of(user, on_date)` used by every
  range, clock and percentile computation, and one public name.

### x-architecture-F12 - Error bodies have many shapes and no machine-readable code; the web app matches English sentences

- Severity: medium
- Evidence:
  - Shapes in the contracts: messages per field as lists (`openspec/contracts/m00/api.json:370-378`);
    one text under one key (`openspec/contracts/m04/api.json:1191-1204`,
    `openspec/contracts/m03/api.json:2707-2710`); a nested index map
    (`openspec/contracts/m02/api.json:618-646`); `code` plus `detail` on one route
    (`openspec/contracts/m00/api.json:587-598`); a refusal inside a `200`
    (`openspec/contracts/m02/api.json:1408-1436`, `backend/core/views.py:463-469`). The M03
    contract alone defines 14 refusal schemas.
  - Four ways for a service to report an error: DRF exceptions raised from service code
    (`backend/protocols/services.py:12-15`, `backend/protocols/facets.py:9`), `ValueError` mapped by
    a view helper (`backend/protocols/therapy_views.py:32-36`), a domain error with a dict
    (`backend/substances/services.py:23-28`), Django `ValidationError` from `save()`
    (`backend/core/views.py:262-275`). No project-wide exception handler exists
    (`backend/biohackit/settings.py:242-268`).
  - The client recognises refusals by their English text: `frontend/src/lib/therapies.ts:68-96`,
    `frontend/src/lib/nutrition.ts:82-95`, `frontend/src/lib/exercise.ts:62-72`,
    `frontend/src/app/intakes/IntakeRow.tsx:19-20`. Five copies of `refusalOf` exist
    (`frontend/src/lib/intakes.ts:105`, `frontend/src/lib/protocols.ts:109`,
    `frontend/src/lib/therapies.ts:98`, `frontend/src/lib/exercise.ts:75`,
    `frontend/src/lib/nutrition.ts:98`).
  - Unmatched API paths and unhandled errors answer with HTML pages
    (`docs/QUESTIONS.md:758`, Q1702; `docs/CONTRACTS.md:44-52`). Twelve tests pin a known `500`
    (`backend/tests/test_contract_m00.py:386`, `:404`; `backend/tests/test_contract_m01.py:516`;
    `backend/tests/test_contract_m02.py:2248`, `:2272`, `:2293`, `:2331`, `:2354`, `:2369`;
    `backend/tests/test_contract_m03.py:1052`, `:1692`;
    `backend/tests/test_contract_m03_protocols.py:1365`): the same input classes recur in each
    module because each view parses its body by hand.
- Why it matters: every new module adds a shape; a change of wording on the server silently
  breaks a message on the client; Italian and Chinese cannot be served from sentences (F22); an
  external agent or researcher client (M11, M12) cannot act on an error.
- Suggested fix: one envelope for every non-2xx answer (for example `code`, `detail`, and a list
  of `{path, code, params}`), produced by one exception handler; domain exceptions with stable
  codes in services; one body-parsing helper that refuses non-object bodies and text that cannot
  be stored; JSON answers for 404 and 500 under `/api/`.

### x-architecture-F13 - API conventions drift from module to module; there is no version prefix

- Severity: medium
- Evidence:
  - Namespaces do not follow the resources: therapies, nutrition and exercise under
    `/api/protocols/` (`backend/protocols/urls.py:7-27`); the daily log is served by the protocols
    app (`backend/biohackit/api_urls.py:19`); labs by an app named `core` (`:17`); account data
    under both `/api/auth/me/` and `/api/me/username` (`backend/accounts/urls.py:11-13`).
  - Three routes have no trailing slash, all others have one (`backend/accounts/urls.py:13-15`).
  - Lists: bare arrays without pagination (`backend/protocols/views.py:128-130`, `:161-166`,
    `:261-264`; `backend/substances/views.py:82-84`, `:155-156`, `:175-176`;
    `backend/protocols/therapy_views.py:88-92`, `:105-106`;
    `backend/substances/product_views.py:63-67`); DRF pages with three different size rules
    (`backend/core/views.py:278-279`, `backend/terminology/views.py:43-46`,
    `backend/protocols/therapy_views.py:136-139`); a hand-built page envelope
    (`backend/protocols/daily_log_views.py:107-118`); date-range envelopes
    (`backend/protocols/exercise_views.py:54-56`, `backend/protocols/nutrition_views.py:82-84`).
    The version list returns every snapshot of a protocol in one answer.
  - Marking a state: `POST .../state/` (`backend/protocols/daily_log_urls.py:9`), `PUT` on the
    resource (`backend/protocols/urls.py:24-27`), `PATCH .../validation/`
    (`backend/core/urls.py:16`).
  - Date-times: `...+00:00` where code calls `.isoformat()` (`backend/protocols/views.py:92`,
    `backend/protocols/therapy_views.py:75`) and `...Z` where a datetime is handed to the DRF
    encoder (`backend/core/views.py:175-176`, `:206`). `format` is not validated by the contract
    check (`docs/CONTRACTS.md:162-163`), so the tests cannot see it.
  - Numbers: decimals as text almost everywhere, floats in the PhenoAge answer
    (`backend/core/views.py:472-474`, `openspec/contracts/m02/api.json:1452-1453`).
  - Three vocabularies for "where is the value against a range": `below/within/above`
    (`backend/terminology/services.py:51-53`), `below/inside/above`
    (`backend/core/result_ranges.py:50-55`) and `within/outside/not_checked`
    (`backend/core/plausibility.py:14`).
  - Status codes: a bad date in a path is `400`, a bad kind in the same path is `404`
    (`backend/protocols/nutrition_views.py:52-56`, `backend/protocols/exercise_views.py:25-29`);
    `409` is used twice (`backend/core/views.py:353-357`, `backend/accounts/views.py:197-201`)
    while other conflicts are `400` (`docs/QUESTIONS.md:763`, Q1722); a `POST` that creates
    session rows answers `200` with a bare list where other creations answer `201`
    (`backend/protocols/therapy_views.py:161-166`).
  - No version in the path (`backend/biohackit/urls.py:18`); each contract says `"version": "1"`
    (`openspec/contracts/m00/api.json:5`).
- Why it matters: until now the only client is the web app built from the same commit. M11 (agent
  gateway) and M12 (researcher API, clones) add clients that cannot be redeployed with the server.
  The unpaginated public list is the entry point of discovery in M12.
- Suggested fix: write one normative "API conventions" page in OpenSpec (naming, slashes, verbs
  for state changes, one page envelope, one date-time and number format, status codes) and check
  it in the contract tool; move routes under `/api/v1/` now, while one client exists; give every
  list a page envelope by default.

### x-architecture-F14 - Contracts describe the code after the fact, are duplicated per module, and their request schemas are unchecked and already wrong

- Severity: medium
- Evidence:
  - "Written by hand from ... the responses the tests ... receive":
    `openspec/contracts/m00/api.json:6`. The helper validates response bodies only
    (`docs/CONTRACTS.md:91-92`).
  - Request schema against code: `ProtocolCreate` declares untyped items and
    `"additionalProperties": true` (`openspec/contracts/m03/api.json:2589-2594`, `:2614`) while its
    own description says "Unknown keys are a 400" (`:2555`), which is what the code does
    (`backend/protocols/services.py:305-307`). Seventeen request schemas of M03 carry
    `additionalProperties: true`.
  - One shipped route has no contract: `GET /api/services/`
    (`backend/biohackit/api_urls.py:16`, used by `frontend/src/lib/services.ts:35`). The check
    that a new route must be described walks one app's URL module
    (`backend/tests/test_contract_m00.py:120`), not the whole URL tree, so a route mounted in the
    project file is not seen.
  - A `$ref` must stay inside one file (`docs/CONTRACTS.md:159`), so `Error` and `AuthError` are
    defined five times (`openspec/contracts/m00/api.json:339`, `:348`;
    `openspec/contracts/m01/api.json:137`, `:146`; `openspec/contracts/m02/api.json:529`, `:538`;
    `openspec/contracts/m03/api.json:1340`, `:1349`; `openspec/contracts/m04/api.json:1140`,
    `:1153`) and
    `Source` twice with different required fields (`openspec/contracts/m01/api.json:190`,
    `openspec/contracts/m02/api.json:653`). The code has three shapes for the same source
    (`backend/core/views.py:86-94`, `backend/core/calculated_markers.py:37-38`,
    `backend/terminology/serializers.py:23-26`).
  - The API is described by hand in four places: `docs/api-*.md`, `openspec/contracts/*/api.json`,
    `docs/contracts/m0*.md`, and the TypeScript types (`frontend/src/lib/protocols.ts:6-7`), whose
    `Intervention` already lacks `product_id`, `units_per_day` and `genomic`
    (`frontend/src/lib/protocols.ts:17-30`). In the lab types `laboratory`, `method` and `device`
    are `string` (`frontend/src/lib/labs.ts:357-359`) where the contract says they may be null
    (`openspec/contracts/m02/api.json:785-790`).
- Why it matters: from M05 on the contract is meant to come first and backends "follow,
  implementing reviewed contracts" (`docs/ROADMAP.md:47-48`). A contract that cannot state shared
  types, is not checked on requests and is not the source of the client types cannot play that
  role.
- Suggested fix: a shared components file (allow references to it in the checker, or bundle
  before checking); request-body validation in the test helper; TypeScript types generated from
  the contracts by a small script in `tools/`; `docs/api-*.md` generated or retired.

### x-architecture-F15 - Layering inside the backend is inconsistent

- Severity: medium
- Evidence:
  - Write rules live in a view module and are imported under private names by another module:
    `backend/core/lab_import.py:25-32`.
  - View modules import each other's private helpers: `backend/protocols/daily_log_views.py:17`,
    `backend/protocols/exercise_views.py:20-22`, `backend/protocols/nutrition_views.py:22`; service
    modules do the same, also across apps: `backend/protocols/exercise.py:22-24`,
    `backend/core/result_ranges.py:16-22`, `backend/core/completeness.py:16`. `_body` exists four times
    (`backend/protocols/views.py:110`, `backend/protocols/therapy_views.py:26`,
    `backend/substances/views.py:71`, `backend/substances/product_views.py:41`).
  - Service code depends on the HTTP framework, so a non-HTTP caller has to catch DRF errors:
    `backend/protocols/services.py:12-15`, `backend/demo/load.py:27-29`.
  - Derived columns and validation run inside `save()` (`backend/core/models.py:90-106`,
    `:173-182`, `:336-345`), so a bulk load (a snapshot import, a pack loader) bypasses them or has
    to save row by row.
  - Three serialisation styles: DRF serializers (`backend/accounts/serializers.py`,
    `backend/terminology/serializers.py`), dict builders in views
    (`backend/protocols/views.py:57-84`), dict builders in services
    (`backend/protocols/exercise.py:91-96`, `backend/protocols/nutrition.py:192-198`).
  - Strict typing covers three apps (`tools/mypy/strict_apps.txt:1-3`), not `protocols`, `core`
    or `accounts`, and the protocol facets are `dict[str, Any]` throughout.
- Why it matters: M05-M12 add callers that are not views (jobs, exports, the agent gateway,
  loaders). Without a stable service boundary each will re-implement or import view internals.
- Suggested fix: one layout per app (models, domain services with domain exceptions, read
  selectors, an `api` package), a small shared API toolkit (body, dates, pagination, error
  handler, owner base view), typed item classes for the protocol facets, and an import rule
  checked by a gate (the repository already writes such gates in the standard library).

### x-architecture-F16 - App boundaries do not match capabilities

- Severity: medium
- Evidence:
  - `core` is both the shared kernel and the labs module: it is mounted as `/api/labs/`
    (`backend/biohackit/api_urls.py:17`) and still described as "Base domain stubs"
    (`backend/core/models.py:2`); it also holds the cadence type, the decimal helper and the
    middleware.
  - `core` and `terminology` depend on each other: `backend/core/models.py:16-17` imports
    terminology; `backend/terminology/models.py:11-12` imports `accounts` and `core`;
    `backend/terminology/models.py:79`, `:101` point at `core.Biomarker`; their migrations
    interleave (`backend/core/migrations/0003_coded_biomarker_fields.py`,
    `backend/terminology/migrations/0001_initial.py`,
    `backend/terminology/migrations/0002_range_models.py`,
    `backend/core/migrations/0006_lab_report_lab_result.py`).
  - `protocols` holds 16 models and about 25 modules: protocols, intakes, constraints, therapies,
    nutrition, exercise, the daily log and two exporters (`backend/protocols/models.py`).
  - Two models are dead (`backend/core/models.py:29-39`, `:154-182`).
  - `demo` is always installed (`backend/biohackit/settings.py:72`) and runs a query on every
    protocol save of a real instance (`backend/demo/models.py:110-121`).
  - `docs/architecture.md` lists a TimescaleDB table that is now an empty migration
    (`docs/architecture.md:17`, `backend/core/migrations/0002_measurement_hypertable.py:2-6`) and
    does not list `protocols`, `demo`, `jobs` or the single-process runtime.
- Why it matters: about ten capabilities follow. Without a target map each will land in
  `protocols` or `core`, and moving a model later means moving its table and its migration
  history.
- Suggested fix: agree the target app map now (for example reference data, labs, catalog,
  protocols, daily log, planning, studies, safety, evidence, dashboards, genomics, inventory,
  delegation, open data) and move `Biomarker` next to the ranges. Generate the architecture page
  from `INSTALLED_APPS` and the URL table.

### x-architecture-F17 - Exact decimals are a per-call convention, and guarantees differ between the two supported databases

- Severity: medium
- Evidence:
  - On SQLite a decimal column holds 15 significant digits, so each write path must call
    `stored_exactly` itself (`backend/core/decimal_storage.py:4-6`, `:22-26`). It is called in
    seven places (`backend/core/models.py:413`, `:441`; `backend/terminology/models.py:51`;
    `backend/terminology/seed_loader.py:105`; `backend/protocols/intake.py:86`;
    `backend/protocols/therapy.py:93`; `backend/substances/products.py:44`) and not in
    `Measurement.save` (`backend/core/models.py:173-182`).
  - The same request is accepted on PostgreSQL and refused on SQLite, and the tests encode both
    (`backend/tests/test_contract_m02.py:2293-2310`).
  - A database check compares decimals after arithmetic:
    `backend/protocols/models.py:516-538`. By reading: on SQLite the columns are binary floating
    point (the repository says so at `backend/core/decimal_storage.py:4-6`, and the installed
    Django backend casts decimal expressions to `NUMERIC` and converts results from floats), so
    three shares that add up to exactly 100 in decimal arithmetic can fail the check.
    Arithmetic illustration (not a recommended split): `100 - 33.3 - 33.4` is
    `33.300000000000004` in IEEE-754 doubles, not `33.3`. The service has already accepted the
    values with exact decimals (`backend/protocols/nutrition.py:83-95`), the failure would be an
    `IntegrityError`, and the view maps only `ValueError` to a `400`
    (`backend/protocols/therapy_views.py:32-36`). The test values happen to compare equal
    (`backend/tests/test_nutrition_plan.py:99-101`). Not executed.
  - One uniqueness rule exists on PostgreSQL only. The constraint of the conversion table uses
    `nulls_distinct=False` (`backend/terminology/models.py:84-88`); by reading the installed
    Django, a constraint with that option is created only on a database that supports it, and
    SQLite does not. On the default database nothing therefore prevents two conversion rows for
    the same units and analyte, and the lookup takes the first one it finds
    (`backend/terminology/services.py:41-45`). The seed loader avoids duplicates in code
    (`backend/terminology/seed_loader.py:294`); the database does not. Not executed.
- Why it matters: M05-M12 add many numeric columns (wellness values, stock, statistics,
  percentiles). A value stored on a PostgreSQL instance with more than 15 digits cannot be loaded
  by a default clone, which the snapshot requirement promises
  (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: one decimal field type that enforces exactness itself (or stores text on
  SQLite), a gate that fails on a bare `DecimalField`, no arithmetic on decimals inside database
  checks, and the digit limit stated in the contracts.

### x-architecture-F18 - Provenance and units are modelled in several incompatible ways

- Severity: medium
- Evidence:
  - Provenance: a `Source` row with licence, URL and date (`backend/terminology/models.py:15-44`);
    a text plus a fetch date (`backend/substances/models.py:23-24`, `:50-51`); a text only
    (`backend/substances/models.py:84`, `:269`, `:295`); free text where blank means "not enforced"
    (`backend/protocols/models.py:291-292`); a text key inside JSON
    (`backend/protocols/facets.py:103-115`); a 200-character label
    (`backend/core/models.py:163`).
  - Units: a foreign key (`backend/core/models.py:63`); a code string plus an optional resolved
    key (`backend/core/models.py:306-314`); unvalidated strings of three different lengths
    (`backend/core/models.py:162`, `backend/protocols/models.py:234-235`, `:358-359`,
    `backend/substances/models.py:294`); free text (`backend/protocols/facets.py:171`).
  - Curated rows are corrected in place, with no history and no actor
    (`backend/substances/services.py:127-141`, `:162-184`); the reference tables carry no
    timestamps (`backend/terminology/models.py:15-21`).
- Why it matters: the roadmap asks for provenance on every value (`docs/ROADMAP.md:10-13`), and
  the research export admits only coded, provenanced values
  (`openspec/specs/analytics-and-open-data/spec.md:43-49`). With six shapes there is no single
  predicate "is this value coded and sourced?", and safety rules, interactions and evidence
  claims (M07, M08) will each need a citation type.
- Suggested fix: one citation model (the existing `Source`, moved to the shared reference app)
  for every sourced row; one UCUM value type (validated code, the text as entered kept beside
  it).

### x-architecture-F19 - Identifiers are local sequence numbers, also inside JSON

- Severity: medium
- Evidence: the row number is the public address of a protocol
  (`backend/protocols/public_urls.py:8`) and part of the default public name of a profile
  (`backend/accounts/serializers.py:55`). The API shows internal user ids as `actor`
  (`backend/protocols/views.py:93`, `:102`). Row ids are stored inside
  JSON, where no tool can remap them: `backend/protocols/facets.py:128-138`,
  `backend/substances/models.py:140`, `:218`. Fork lineage is two nullable keys that are cleared
  when the source is deleted (`backend/protocols/models.py:97-110`), so a group of forks loses its
  common origin when the original author erases the account. A synonym resolves only while its
  reviewer's account exists (`backend/substances/synonyms.py:32-33`; `docs/QUESTIONS.md:336`,
  Q123), so reviewed reference data stops resolving in a clone that does not contain that user.
- Why it matters: the snapshot must seed an independent instance, cohorts form around "the same
  protocol" across people, and agents and researchers need stable references.
- Suggested fix: an immutable public id on every user-facing entity, a lineage id copied onto
  forks, no row id inside JSON, a review that survives without the reviewer's row (date plus a
  stored label).

### x-architecture-F20 - Immutable snapshots carry no schema version and depend on mutable rows

- Severity: medium
- Evidence: a snapshot is the tracked fields as they are (`backend/protocols/services.py:46-47`,
  `:138-145`), read by direct key access (`backend/protocols/diffing.py:34-56`,
  `backend/protocols/daily_schedule.py:36-44`); nothing marks its shape, and the model refuses
  updates (`backend/protocols/models.py:15-47`). A version references a product whose label can
  be edited and whose ingredients can be changed or removed later
  (`backend/substances/product_views.py:78-104`), and the totals are computed "as it stands now"
  (`backend/protocols/views.py:177-187`); an intervention whose product is not found is skipped
  without a note (`backend/protocols/ingredient_totals.py:57-59`).
  Publication events are appended to an existing version (`backend/protocols/publication.py:59-74`).
- Why it matters: F1 changes the item shape. Old snapshots then need either a rewrite, which the
  immutability rule forbids, or readers that know the old shape.
- Suggested fix: a `schema_version` in every snapshot and one reader that upgrades old shapes in
  memory; copy the label facts a version relied on into the snapshot.

### x-architecture-F21 - Background work, alerts and outbound integrations have no shared shape yet

- Severity: medium
- Evidence: no job handler is registered
  (`openspec/changes/x04-self-contained-runtime/tasks.md:24`); the job row has a kind, a payload
  and an error text, and no owner, result, progress or de-duplication key
  (`backend/jobs/models.py:28-39`, `backend/jobs/registry.py:45-54`); one worker thread runs jobs
  one after another (`backend/jobs/worker.py:217-226`); on the default database there is one
  writer at a time with a 20-second wait (`backend/biohackit/dboptions.py:56-64`). The queued,
  resumable extraction of the catalog spec is open
  (`openspec/changes/m03-interventions-protocols/tasks.md:31-32`,
  `openspec/specs/interventions-and-catalog/spec.md:45-51`). AI and OCR are constants
  (`backend/core/services_status.py:37-42`); the only forum integration is inbound sign-in.
  There is no alert entity: a reminder is an English sentence computed inside two list answers
  (`backend/protocols/daily_schedule.py:62-68`, `:85`;
  `backend/protocols/therapy_schedule.py:67-73`, `:86`), with no state of its own (seen,
  dismissed), while later modules specify alerts on overdue measurements, critical values,
  interactions, evidence changes, stock and expiry
  (`openspec/specs/measurement-planning/spec.md:32-38`,
  `openspec/specs/safety-guardrails/spec.md:40-53`, `openspec/specs/evidence-layer/spec.md:46-51`,
  `openspec/specs/procurement-and-inventory/spec.md:9-21`).
- Why it matters: PDF and photo import, evidence ingestion, narration generated once and cached,
  gVCF handling, snapshot builds and the forum thread of a study proposal
  (`openspec/specs/studies-nof1/spec.md:37-40`) are all asynchronous, owned by a user, must be
  erased with the account and must show partial progress. A long write transaction in a handler
  blocks every API write of the single process.
- Suggested fix: add owner, de-duplication key, result reference and progress to the job row; a
  read route for job status; a written rule for short write transactions; one small adapter
  interface per optional service with a defined "not configured" behaviour, as x04 asks; one
  alert entity (subject, code, parameters, source object, severity, created, acknowledged)
  written by deterministic rules and rendered by the client.

### x-architecture-F22 - Internationalisation is blocked by server-written English sentences

- Severity: medium
- Evidence: user-facing sentences are built on the server and sent as data: reminders
  (`backend/protocols/daily_schedule.py:62-68`, `backend/protocols/therapy_schedule.py:67-73`),
  draft hints (`backend/protocols/facets.py:239-257`), notes (`backend/protocols/views.py:22-25`,
  `backend/protocols/ingredient_totals.py:17-20`), erase choices
  (`backend/accounts/views.py:142-165`). The logged acknowledgment is an English sentence
  (`backend/protocols/services.py:40-43`), whatever language the user read. On the client all
  strings are one file of 2,493 lines in which most namespaces map Italian and Chinese to the
  English object (`frontend/src/lib/i18n.ts:1115-1116`, `:1889-1890`), and three places fix the
  locale to English (`frontend/src/app/today/page.tsx:76`, `:122`;
  `frontend/src/components/BottomNav.tsx:25`). Nothing formats a date or a number for the reader:
  no call to `Intl.DateTimeFormat` or `Intl.NumberFormat` exists under `frontend/src`, and a
  version time is printed as the raw API text (`frontend/src/components/ProtocolDetail.tsx:104`).
- Why it matters: the roadmap criterion is "i18n-ready (EN first, IT/ZH next)"
  (`docs/ROADMAP.md:14-15`). A consent record should show what the person actually read.
- Suggested fix: the API returns codes and parameters; texts live in the client catalogue; a
  consent record stores statement id, version and language; one string file per namespace and
  language.

### x-architecture-F23 - The frontend has no data layer: twelve modules each talk to the network in their own way

- Severity: medium
- Evidence:
  - The base URL constant is declared twelve times under `frontend/src/lib/`
    (`frontend/src/lib/api.ts:6`, `frontend/src/lib/labs.ts:11`, `frontend/src/lib/today.ts:11`,
    `frontend/src/lib/allauth.ts:9`, `frontend/src/lib/intakes.ts:14`,
    `frontend/src/lib/demo.ts:8`, `frontend/src/lib/protocols.ts:12`,
    `frontend/src/lib/nutrition.ts:13`, `frontend/src/lib/products.ts:14`,
    `frontend/src/lib/username.ts:11`, `frontend/src/lib/therapies.ts:15`,
    `frontend/src/lib/services.ts:9`), with fifteen direct `fetch` calls: ten inside ten separate
    helper functions and five inline.
  - The one shared client, `apiFetch`, is used only by three functions that no page imports
    (`frontend/src/lib/api.ts:20-46`, `frontend/src/lib/auth.ts:19-47`); the comment above them
    describes route handlers that a static export cannot have (`frontend/src/lib/auth.ts:15-17`).
  - Feature modules import helpers from each other (`frontend/src/lib/intakes.ts:11-12`,
    `frontend/src/lib/therapies.ts:11-13`, `frontend/src/lib/exercise.ts:10-11`,
    `frontend/src/lib/substances.ts:9`), and two functions named
    `isObject` have different types (`frontend/src/lib/protocols.ts:137-138`,
    `frontend/src/lib/nutrition.ts:60-61`).
  - Response checking ranges from field-by-field guards (`frontend/src/lib/intakes.ts:54-94`) to
    a cast after "is it an array or an object" (`frontend/src/lib/protocols.ts:119-135`).
  - No session context and no cache: the one reusable loading hook lives in a protocol component
    file (`frontend/src/components/ProtocolBits.tsx:30-52`), the guard asks for the session and
    the username on every route change (`frontend/src/components/RequireSignIn.tsx:35-57`),
    each page fetches in an effect (`frontend/src/app/today/page.tsx:82-98`), and about thirty
    places in pages and components handle the signed-out case themselves (32 lines match
    `status === 401`, `status === 403` or `signedOut`).
  - Every dynamic route needs an entry in a backend table and is served as one pre-rendered shell
    (`backend/biohackit/frontend_views.py:27-31`, `frontend/src/app/protocols/[id]/page.tsx:8-10`),
    so a public page has no per-entity title or preview.
- Why it matters: dashboards read many resources at once; delegation needs an "acting for"
  context on every call; public protocol, profile and doctor-sheet pages are shared as links on
  the forum, and the discovery change requires public profile and protocol pages "that search
  engines can index" (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:51-56`),
  which a shell that fetches its content in the browser does not give by itself.
- Suggested fix: one client module (base URL, credentials, CSRF, the error envelope of F12, a
  typed result) and generated types (F14); a session provider; a small shared read cache. This
  can stay inside the three runtime dependencies the project keeps
  (`frontend/package.json:14-18`). For public pages decide whether Django renders the head of the
  shell per entity.

### x-architecture-F24 - The specification source of truth is fragmented

- Severity: medium
- Evidence: `openspec/README.md:11` names `specs/<capability>/spec.md` as the source of truth, but
  requirements that are implemented exist only in change folders: "Intake cadence is typed", "A
  protocol version is immutable", "Substance codes are stored as cited code strings" and
  "Adherence states have one stored name each" are found under `openspec/changes/` and not under
  `openspec/specs/`. Thirteen change folders with 32 delta files have not been merged into the
  main specs; one change is archived (`openspec/changes/archive/`). Several capabilities have
  deltas from two or three changes (for example `biomarkers-and-labs` from m02, s01 and x01), and
  eight exist only as deltas (for example `self-contained-runtime`,
  `terminology-reference-data`). Unmerged deltas contradict each other: the only architecture
  spec still requires PostgreSQL with a TimescaleDB hypertable and "No session cookies for the
  API" (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:30-31`, `:62-63`,
  `:75-76`), while x04 dropped TimescaleDB (`docs/ROADMAP.md:21`) and every page authenticates
  with the session cookie (`frontend/src/lib/protocols.ts:8`).
- Why it matters: the M05-M13 specifications will be written on top; a reader, or an agent, has
  to assemble the effective requirements of a capability from several folders, and the
  cross-cutting domain model has silently gone stale (F2).
- Suggested fix: merge the deltas of finished task groups into the main specs before x05 TG-c
  starts, and keep architecture decisions (F1-F9) as requirements of a cross-cutting capability.

### x-architecture-F25 - Two runtime topologies remain in the repository; packaging assumes the repository layout

- Severity: low
- Evidence: the local stack still starts a TimescaleDB image, a development server and a Node
  server (`docker-compose.yml:3`, `:25`), and the frontend keeps a server configuration with
  rewrites (`frontend/next.config.ts:10-36`), against the single-process principle
  (`docs/ROADMAP.md:20-21`). `CORS_ALLOWED_ORIGINS` is read (`backend/biohackit/settings.py:25`)
  and set in both compose files, but no CORS middleware is installed
  (`backend/biohackit/settings.py:76-88`). The PostgreSQL driver and a second WSGI server are
  mandatory dependencies of a runtime that defaults to SQLite and waitress
  (`backend/pyproject.toml:14-18`). The demo loader imports a script from `tools/`
  (`backend/demo/load.py:83`), which the image does not contain (`.dockerignore:3-5`). The backend
  packages have generic top-level names (`core`, `jobs`, `demo`, `tests`) and no build
  configuration, which the planned single package has to solve
  (`openspec/changes/x04-self-contained-runtime/tasks.md`, task e1).
- Why it matters: two stacks double the surface to keep working, and the configuration that is
  read but has no effect misleads whoever deploys.
- Suggested fix: remove or clearly label the legacy stack; move the dataset check into the
  backend package; put the apps under one package name before the wheel is built, keeping the
  app labels.

### x-architecture-F26 - No time zone per user; "today" is whatever date the client sends

- Severity: low
- Evidence: the server runs in UTC (`backend/biohackit/settings.py:280`); the client sends its
  local date (`frontend/src/lib/today.ts:29-33`); server checks use the UTC date with a one-day
  allowance (`backend/protocols/nutrition.py:44-47`, `:132-135`;
  `backend/protocols/therapy.py:207-208`); the cadence module has "no time zone"
  (`backend/core/cadence.py:6`).
- Why it matters: daily adherence, "overdue by N days", study timepoints and any server-side
  reminder need a defined day per user.
- Suggested fix: store an IANA time zone on the profile and compute the user's day on the server.

### x-architecture-F27 - Two sign-in stacks and two account-creation paths

- Severity: medium
- Evidence: the API accepts two credential types (`backend/biohackit/settings.py:243-246`);
  accounts are created by a DRF serializer and by the allauth flows, with different profile
  naming (`backend/accounts/serializers.py:53-57`, `backend/accounts/social.py:11-20`). The web app
  uses the browser session only; the token helpers are imported by tests alone
  (`frontend/src/lib/auth.ts:19-47`). The written requirement says the opposite, tokens and no
  session cookies (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:62-63`).
- Why it matters: every account policy has to be kept identical in two stacks, and M11 adds a
  third credential type (agent tokens).
- Suggested fix: one stack for people; a separate, scoped and revocable credential type for
  agents. The security-relevant consequences are described in the private audit folder (S1).

### x-architecture-F28 - Laboratory and method are free text, and the interval printed on a report is not stored

- Severity: medium
- Evidence: a result's laboratory and method are text columns (`backend/core/models.py:300-301`;
  the report's laboratory `:232`); a reference range is tied to a laboratory and a method by text
  too (`backend/terminology/models.py:177-178`) and is matched by comparing normalised strings
  (`backend/core/result_ranges.py:88-96`, `backend/core/views.py:97-98`). A result has no field
  for the reference interval the laboratory printed (`backend/core/models.py:293-334`); the CSV
  format has no column for it (`backend/core/lab_import.py:34-36`) and the OMOP row leaves
  `range_low` and `range_high` empty (`backend/core/omop.py:28-29`, `:43-64`). Aggregation
  eligibility asks only that both texts are not blank (`backend/core/models.py:347-352`).
- Why it matters: analytics compare people "using the z-score relative to the originating
  laboratory's range" (`openspec/specs/analytics-and-open-data/spec.md:36-41`), and the calculated
  badge states whether results come from a single laboratory
  (`openspec/specs/community-and-social/spec.md:55-61`). Both need to know that two results come
  from the same laboratory and what that laboratory's interval was on the day.
- Suggested fix: a laboratory registry with aliases, the reported interval stored on the result
  as printed (low, high, unit, text), and the method as a coded value where a code exists.

### x-architecture-F29 - Ending, removing and tracking a row work differently for every entity

- Severity: medium
- Evidence:
  - No route removes or ends a protocol, not even a draft (`backend/protocols/urls.py:28-36`); a
    therapy and a therapy type have no update, end or delete (`backend/protocols/urls.py:7-9`,
    `backend/protocols/therapy_views.py:131-133`); a product cannot be removed
    (`backend/substances/product_views.py:74-82`); a typed lab report cannot be removed, an
    imported one can (`backend/core/views.py:353-357`).
  - Two of these have a cap, so the cap is final: 50 therapies and 100 therapy types per user
    (`backend/protocols/therapy.py:48-49`, `:129`, `:177`). By reading, a user who reaches it can
    neither add nor remove one.
  - Change tracking: a lab result has no timestamp of its own (`backend/core/models.py:293-334`);
    most rows have a creation time only (`backend/protocols/models.py:95`,
    `backend/substances/models.py:25`); nothing records that a row was withdrawn. The only removal
    list in the code is for demo data (`backend/demo/load.py:89`).
- Why it matters: inventory lots end, studies stop, a manager is revoked, an item is withheld
  after it was public. The open-data snapshot must leave out what was withdrawn and a clone
  should be able to learn it (`openspec/specs/analytics-and-open-data/spec.md:25-27`). Each of
  M05-M12 will otherwise invent its own rule.
- Suggested fix: one lifecycle convention in a shared base model: creation and update times on
  every row, an end date for plans, deletion for rows that were never active or public, and a
  tombstone (id and time) for anything that was public.

### x-architecture-F30 - Imports have no common pipeline: each format is its own pair of stateless endpoints

- Severity: medium
- Evidence:
  - Two formats, four routes, two implementations (`backend/core/urls.py:17-20`). A preview is the
    full write path inside a transaction that is rolled back (`backend/core/lab_import.py:342-358`);
    a confirm uploads and parses the same file again (`backend/core/lab_import.py:361-401`,
    `backend/core/getbased_views.py:2-5`). Nothing is staged between the two steps, so a row
    cannot be corrected in the review; the file has to be edited and sent again.
  - The row vocabulary differs per format: `recognised | not_recognised | inferred`
    (`frontend/src/lib/labs.ts:13`) and `matched | not_recognised | not_imported`
    (`frontend/src/lib/labs.ts:148`).
  - Where an import came from is recorded in three fields of which one has a single allowed
    value and stays empty for a CSV import (`backend/core/models.py:185-198`, `:243-249`); the
    retained file is always named `.csv` (`backend/core/models.py:221-223`); its size is a 32-bit
    column (`backend/core/models.py:242`); format-specific provenance is a dedicated table per
    format (`backend/core/models.py:457-504`).
  - A file is read into memory and parsed inside the request (`backend/core/getbased_views.py:47`,
    `backend/core/lab_import.py:333-335`).
- Why it matters: the specifications add PDF and photo import with a learned template per
  laboratory (`openspec/specs/biomarkers-and-labs/spec.md:47-52`), wearable export files
  (`openspec/changes/s01-spec-discovery/specs/biomarkers-and-labs/spec.md:3-9`), raw files of
  six consumer DNA providers (`openspec/changes/s01-spec-discovery/specs/genomics/spec.md:3-4`)
  and the gVCF (`openspec/specs/genomics/spec.md:9-15`). As built, each of them is two more
  routes, one more review page, one more provenance table, and the large ones cannot be parsed
  inside a request at all.
- Suggested fix: one import batch entity (owner, format, parser version, file reference and
  hash, state: staged, confirmed, rolled back) with staged rows in one shape (status, reason
  code, proposed observation, provenance); parsers as plug-ins that fill staged rows, as jobs for
  large files (F21); one review API to list, correct, confirm and roll back.

### x-architecture-F31 - No logging configuration: with debug off, an unhandled request error is written nowhere

- Severity: low
- Evidence: `backend/biohackit/settings.py` defines neither `LOGGING` nor `ADMINS`; `DEBUG`
  defaults to false (`backend/biohackit/settings.py:23`, `:35`) and staging sets it to false
  (`docker-compose.staging.yml:18`). By reading the installed Django defaults
  (`backend/.venv/lib/python3.12/site-packages/django/utils/log.py:18-66`): with debug off the
  console handler is filtered
  out and errors of the `django` loggers go only to the handler that e-mails `ADMINS`. The job
  worker logs through its own logger (`backend/jobs/worker.py:29`, `:137`), which has no handler
  configured; Python then prints errors to standard error, unformatted and without a time. Not
  executed.
- Why it matters: "fails loudly" is a product principle (`openspec/project.md:26`). The twelve
  known `500` answers of F12, and any new one, leave no trace for the operator of a staging site
  or of a desktop install; the same holds for a failing background job once jobs exist.
- Suggested fix: one logging configuration (console in every mode, a rotating file in the data
  directory, a request id in each line), set by `biohackit serve` and by the settings module.

## Not checked

- Nothing was executed. No test, build, migration, linter, type checker or server was run and no
  git command was used, so there is no statement here about test results, about history, or about
  what staging currently serves. The SQLite behaviour described in F17 and the items of the
  private file are derived by reading and are not confirmed by a run.
- Statements about how Django and Django REST framework behave (decimal storage and constraint
  creation on SQLite, date-time rendering) come from reading the installed copies under
  `backend/.venv` (Django 5.2.20, djangorestframework 3.18.3), not from running them.
- Files read only in part or only searched: `backend/core/getbased_import.py`,
  `backend/core/phenoage.py`, `backend/core/plausibility.py`, `backend/core/redaction.py`,
  `backend/terminology/loinc_importer.py`,
  `backend/terminology/seed_loader.py`, `backend/terminology/search_backends/`,
  `backend/substances/products.py`, `backend/substances/validator.py`,
  the `backend/demo` extraction pipeline, and most frontend pages and components (most files
  under `frontend/src/lib` were read; pages and components were sampled).
- The contracts were read by structure and by selected schemas, not line by line; route-by-route
  agreement between contracts and code relies on the repository's own contract tests, which were
  not run.
- The detailed specifications of M05-M13 do not exist yet (x05 TG-c is open), so "will not hold"
  is judged against the main specs in `openspec/specs/`, the discovery deltas of
  `openspec/changes/s01-spec-discovery/` (read by requirement title, four of them in full) and
  the roadmap, not against detailed designs.
- Not reviewed: `tools/` (autodev, gates, crawler) apart from three small files, the CI workflow
  beyond its first jobs, the end-to-end and accessibility tests, the service worker in detail,
  the static site under `docs/`, licences and dependencies.
- Performance and scalability were not assessed; the roadmap excludes them as criteria
  (`docs/ROADMAP.md:57`).
- This is not a security review. Observations with a plausible exploit path that came up while
  reading the architecture are in the private audit folder only.
- Line numbers refer to the working tree as read on 2026-12-27.
