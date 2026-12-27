# M06 design — n-of-1 studies, statistics, scientific method (DRAFT)

> Static draft (2026-12-27): no code was run. Evidence is cited as repo-relative `path:line`.
> Companion files: `proposal.md`, `tasks.md`, `QUESTIONS.md`, `specs/*/spec.md`.
> "M06-Qnn" refers to `QUESTIONS.md` in this folder; "Qnnn" to `docs/QUESTIONS.md`.

## 1. Context and constraints

### 1.1 What exists and is reused

| Need | What exists | Where |
|---|---|---|
| Coded analyte | `Biomarker` with LOINC code, UCUM unit, Source | `backend/core/models.py:54-79` |
| Lab result with provenance | `LabResult`: laboratory, method, collection time, reported and normalised value | `backend/core/models.py:293-345` |
| Validation states | five states; aggregation uses `user_confirmed` and `source_verified` only | `backend/core/models.py:201-213`, Q63 at `docs/QUESTIONS.md:228-235` |
| Eligibility flag | `aggregation_eligible` = laboratory and method and an aggregation state | `backend/core/models.py:347-352` |
| Value in the analyte's unit | `comparison_value` (reported value, else stored normalised value, else none) | `backend/core/result_ranges.py:37-47` |
| Reference rows with a Source | `SourcedModel`, `ReferenceRange` (with `lab`, `method`), `SafetyThreshold`; nothing seeded | `backend/terminology/models.py:33-44`, `176-195` |
| Range choice without guessing | most specific applicable row, none on a tie | `backend/terminology/selectors.py:62-98`, `backend/core/result_ranges.py:84-105` |
| Versioned protocol | `Protocol`, immutable `ProtocolVersion` with snapshot, `ChangeEvent` | `backend/protocols/models.py:72-151`, `backend/protocols/services.py:46-47` |
| Protocol states | draft, active, paused, completed; leaving draft needs a level | `backend/protocols/models.py:50-54`, `backend/protocols/services.py:269-272` |
| Publication and forks | `Publication` pins one version; fork lineage | `backend/protocols/models.py:96-110`, `154-167`, `backend/protocols/publication.py:156-176` |
| Append-only rows | `ImmutableModel` (no update, no delete) | `backend/protocols/models.py:27-47` |
| Logged consent pattern | `ActivationAcknowledgment` | `backend/protocols/models.py:170-192` |
| Intake states | four names, set only by the owner | `backend/protocols/models.py:195-264`, `backend/protocols/intake.py:91-110` |
| Background jobs | jobs table and one worker thread | `docs/jobs.md`, `backend/jobs/registry.py:31-54` |
| Demo stubs | `demo_stub`, callable only in demo mode | `backend/demo/stubs.py:21-45` |
| Demo personas | three roles; 4, 6 and 8 sampled points per series | `backend/demo/personas.py:27-32` |
| Contract rules | OpenAPI 3.1 as JSON, mapping keys, accepted keywords | `docs/CONTRACTS.md:107-197` |
| Docs page pattern | Markdown source → exporter → JSON → page | `tools/docs/export_ai_surfaces.py`, `frontend/src/app/docs/ai-surfaces/page.tsx` |
| Deterministic numeric code with cited constants | PhenoAge engine and its research record | `backend/core/phenoage.py:1-11`, `docs/research/phenoage-coefficients.md` |

### 1.2 What does not exist

- No adherence figure, no wellness check, no planner, no calendar. The M05 change is a skeleton
  (`docs/drafts/2026-12-20/m05-daily-log-measurement-planning/proposal.md:30-36`). No production
  code creates intake events (`backend/protocols/intake.py:26`, called from tests only).
- No community integration: no forum client, no thread model (`backend/` has no such app).
- No cohort (`domain-model` names it, `openspec/specs/domain-model/spec.md:78-84`; nothing built).
- No reference range, safety threshold or variation value is stored on a fresh database
  (`backend/terminology/models.py:96-98`, `backend/terminology/seed/README.md`).
- No committed demo dataset (`docs/DEMO-DATA.md:8-15`). Demo protocols are drafts with no version
  (Q1445, `docs/QUESTIONS.md:675`). Demo lab results are loaded without laboratory, method or a
  confirmed state (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:197`),
  so none is aggregation-eligible.
- `core.Measurement` is used by no route (`backend/core/models.py:154-182`; only tests import it).
  Lab results are the only populated series.

### 1.3 Frozen rules that shape the design

- Deterministic code for every number; AI writes words only (`docs/ROADMAP.md:16-19`,
  `openspec/project.md:24`).
- No invented data; every reference row cites a source (`docs/ROADMAP.md:10-13`).
- The platform describes, never prescribes (`openspec/project.md:23`).
- Fails loudly and stops instead of guessing (`openspec/project.md:26`).
- One process, SQLite, no broker (`docs/ROADMAP.md:21`).
- Plain language, WCAG 2.2 AA, i18n-ready, every number explained in one sentence
  (`docs/ROADMAP.md:14-15`).
- A feature is done only when coherent demo data show it (`docs/ROADMAP.md:50-53`).
- Demo on the real backend; unfinished computations are listed stubs
  (`openspec/changes/x05-product-walkthrough/proposal.md:9`).

## 2. Decisions

Each decision is a default. Fabio may reverse it; the question that asks is named.

### D1 — Two apps and reference rows in `terminology`
- `backend/method/`: the engine (`method/engine/`, pure functions), declared parameters, the
  registries (threats, hierarchy, bar criteria, informativeness checks, outcomes), the number
  structure, the phrasing check, the personal series read and the public method API.
- `backend/studies/`: Study, registration versions, schedule, read-out, proposal, registry.
- `backend/terminology/models.py`: `BiologicalVariation` and `AnalyticalVariation`, next to the
  ranges, because they are sourced reference rows per analyte like them.
- Dependency direction: `method/engine` imports nothing of Django. `method` imports `terminology`
  and `core`. `studies` imports `method`, `core`, `protocols`. Nothing imports `studies`.
- Alternatives: (a) everything in `backend/core/`: rejected, `core` already mixes labs and domain
  stubs and the M02 contract test compares `backend/core/urls.py` with its contract in both
  directions (`openspec/changes/x05-product-walkthrough/tasks.md:43`), so a new route there would
  belong to the wrong contract; (b) one app for all three capabilities: rejected, the engine must be
  mutation-tested and strictly typed on its own (Q42, `docs/QUESTIONS.md:131`) and reused by M09
  and M12 without importing study models; (c) three apps: rejected, the method registries and the
  engine change together.

### D2 — Standard library only; formulas and constants only from a research record
- The engine uses `decimal`, `math`, `statistics` and `hashlib`. `backend/pyproject.toml` has no
  numeric package and none is added.
- Every formula and constant enters code only after task `s3` has recorded it, with its source, in
  `docs/research/nof1-statistics-methods.md`. This is the rule Fabio set for the biological-age
  clocks (`docs/QUESTIONS.md:220-225`).
- Each constant sits in `method/engine/constants.py` with the id of its source; a test fails when an
  id is not in the research record.
- Alternatives: SciPy or statsmodels as the engine: rejected as a default because a dependency
  needs approval (precedents Q74 and Q140, `docs/QUESTIONS.md:217`, `370`), both pull in a large numeric
  stack into a runtime meant to install on a desktop (`docs/ROADMAP.md:21`), and the method chosen
  in D7 needs only a normal quantile, which `statistics.NormalDist` provides. A statistics package
  as a development-only cross-check of the engine is asked in M06-Q06. Calling R: rejected, a second
  runtime.

### D3 — The plan is validated canonical JSON, frozen in immutable versions
- A plan is one JSON document validated by `studies/plan.py` in the style of the protocol facets
  (`backend/protocols/facets.py:228-236`): unknown keys refused, texts trimmed and bounded, days as
  whole numbers, amounts as plain decimal strings.
- A registration version stores the plan and `hashlib.sha256` of its canonical form (keys sorted,
  no spaces), the way `intervention_hash` does (`backend/demo/models.py:59-62`).
- Alternatives: normalised tables for endpoints and timepoints: rejected, a frozen version must be
  one hashable document, and the protocol versions already work this way (Q109,
  `backend/protocols/models.py:116-134`). The cost is that queries over plans need a derived key;
  see `comparability_key` in section 3.

### D4 — Pre-registration is a frozen version, a public proposal page and a thread link
- The act of pre-registration is the stored registration version (time, hash). The community
  proposal is that version's public page plus a thread on the forum.
- Until M12 posts threads, the system generates the proposal text, which holds the address of the
  proposal page; the owner posts it and records the thread address. The system checks only that the
  address is on the configured forum and shows it as "recorded by the author". It makes no outbound
  call.
- Alternatives: wait for M12: rejected, the roadmap builds M06 first (`docs/ROADMAP.md:33`, `39`);
  comments inside biohack.it: rejected, community attaches to the existing forum
  (`openspec/specs/community-and-social/spec.md:33-41`); an external registry: rejected, the
  resolved decision names the community thread (`openspec/specs/studies-nof1/spec.md:35`).
- Open point: whether a Study may start without a thread (M06-Q05). Default: no where a forum is
  configured; yes, with a label, where none is (a self-hosted instance).

### D5 — A baseline counts only if collected after registration
- Strict reading of "endpoints declared before T0" (`openspec/specs/studies-nof1/spec.md:10`).
  "Registration" here is the first registration version of the Study.
- Consequence: a person with a fresh result must draw again after registering. The alternative,
  an earlier baseline accepted with a label and a declared regression-to-the-mean threat, is
  M06-Q04.
- An endpoint added or changed by a later version, after data existed, is a different case: it is
  still computed, it is labelled "declared after data" in every read-out, it fails the check
  `registered_before_data` and it cannot meet the criterion "pre-registered endpoint". Hiding it
  would not stop anyone from looking at their own values; labelling it is the honest course.

### D6 — Pre/post design only
- The spec asks for "a pre/post statistical comparison" (`openspec/specs/studies-nof1/spec.md:10`).
- Each timepoint carries a `phase` (`baseline` or `intervention` today) and each endpoint names
  its two timepoints, so later designs can add phases and comparisons without a new plan shape.
- Wash-out, which the spec lists among the fields of a Study, is the number of days before the
  start during which the owner declares that the protocol does not change, so that an earlier
  intervention does not carry over into the baseline. A protocol change inside those days is
  listed as a deviation and named under the carry-over threat. Nothing is blocked.
- Alternatives: repeated crossover with a randomisation test, or a Bayesian model: out of scope
  (M06-Q20). They need more measurements than blood draws usually give, and priors would be numbers
  nobody has sourced.

### D7 — Lab endpoints: change judged against sourced analytical and biological variation
- Blood draws are sparse: often one result per timepoint. A dispersion cannot be estimated from one
  value, so the uncertainty must come from outside the person's data.
- Laboratory medicine has a standard construct for this (the reference change value): the change
  between two serial results is compared with what analytical variation and within-subject
  biological variation alone would produce at a chosen level. It is exactly the scenario "Change
  within known biological variability" (`openspec/specs/statistical-methodology/spec.md:36-38`).
- Inputs: the baseline and follow-up values (means when a timepoint has several usable results), a
  stored analytical variation row, a stored within-subject biological variation row, the level
  declared in the plan. Output: the observed change in the analyte's unit, an interval at that
  level, and whether zero lies inside it. One construct gives both the interval and the noise
  judgement, so the outcome shown can never contradict the interval shown.
- The exact formula (symmetric or logarithmic form, treatment of replicates) is fixed by the
  research record of task `s3`, with sources. Nothing is coded before.
- No variation value is written here or seeded. Without both rows the endpoint is
  "not determinable" and the measured values are still listed.
- Limits declared with every such result: the biological variation comes from a published
  population, not from this person; the population of the row is shown; pre-analytical conditions
  (fasting, time of day) are not modelled and are listed as a measurement-error threat.
- Alternatives: a fixed percentage as "meaningful change": rejected, an invented threshold; any
  difference counts: rejected, it is the failure the spec names; the person's own standard
  deviation: needs repeated measurements, see D8; a clinician's minimal important difference:
  supported as the optional `minimal_change` the owner declares, never proposed by the system.

### D8 — Repeated self-tracked series: specified now, built after M05
- For daily series (the wellness check of M05) the uncertainty can come from the person's own
  dispersion. Method `phase_difference`: difference of the means of the two periods, in native
  units, with an interval at the declared level; refused below the published minimum number of
  observations per period; serial dependence always listed as a threat.
- It needs quantiles of Student's distribution, which the standard library lacks. Task `j3` either
  implements them with reference values from a cited table, or uses an approved package (M06-Q06).
- It is not built in the first slice: the series do not exist yet.

### D9 — One primary endpoint; secondary endpoints by level adjustment or declared uncorrected
- Exactly one primary endpoint per plan. It is evaluated at the declared level.
- Secondary endpoints: the plan declares `level_adjustment` (each is evaluated at the level
  adjusted for their number; the form known as the Bonferroni correction, to be recorded with its
  source by task `s3`) or `none` (each is labelled exploratory).
- Why level adjustment and not a step-down procedure: the interval shown for an endpoint is then
  the interval its outcome was decided on. A step-down procedure decides on ordered probabilities
  and would leave an interval that does not match the outcome, which a lay reader cannot follow.
- Alternatives: several primary endpoints with correction; a false-discovery-rate procedure
  (M06-Q07).

### D10 — Closed outcome list, fixed observational templates, no recommendation
- Outcomes: `change_beyond_noise_as_expected`, `change_beyond_noise_against_expectation`,
  `change_beyond_noise` (direction `any`), `no_detectable_change`, `not_determinable`. No "success",
  no "failure", no "worked".
- For the expected direction `no_change`, `no_detectable_change` is the expected outcome and
  `change_beyond_noise_against_expectation` the other; the read-out says that "no detectable
  change" is not proof of no change.
- The API returns sentence keys with parameters; the pages render them from `i18n.ts`. No English
  sentence about a result is built on the server, so every language uses the same checked template.
- No sentence recommends anything (`openspec/project.md:23`).

### D11 — One structure for a number; measured values kept, computed statements withheld
- Every number is sent as `EvidenceNumber` (value, unit, uncertainty, provenance, evidence level)
  or `NotDeterminable` (what is missing).
- A measured value is always shown as reported; a missing attribute is said ("uncertainty: not
  stated"). A computed statement (effect, trend, percentile, index, aggregate) that lacks one of
  the three is replaced by `NotDeterminable`.
- This is a MODIFIED requirement, because the original scenario would hide every lab value whose
  laboratory states no uncertainty (`openspec/specs/scientific-method-and-evidence/spec.md:48-51`).
  M06-Q11 asks for confirmation and for the case of the calculated ratios, which are shown without
  uncertainty today (`frontend/src/components/CalculatedMarkers.tsx`).

### D12 — Evidence level in three closed schemes
- `validation_state` for a measured value (the five states of `backend/core/models.py:201-207`);
  `source_grade` for a reference value (free text naming the grading of the cited source, as for
  optimal ranges, Q49 at `docs/QUESTIONS.md:153`); `evidence_hierarchy` for a statement about change
  (`controlled_trial`, `observational`, `n_of_1`, `anecdote`,
  `openspec/specs/scientific-method-and-evidence/spec.md:19-20`).
- A study read-out is `n_of_1`, with the result of the informativeness checklist next to it.
- Never one merged score: three different questions (is the value right, is the reference sound,
  what does the design support).

### D13 — Parameters are rows with a decision reference
- `MethodParameter` rows (append-only): key, value, who decided, where it is recorded, from when.
- No row means "not set": the computation that needs it returns "not determinable" or
  "not evaluable", the form asks the owner to declare the value, the method page says "not set yet".
- The migration creates no row. A management command adds one after Fabio's answer.
- Alternative: constants in code: rejected, a threshold would then be invented by whoever wrote
  the line.

### D14 — The distributed-trial label comes only from an evaluation
- Six criteria (`openspec/specs/scientific-method-and-evidence/spec.md:27-28`), each `met`,
  `not_met` or `not_evaluable`, operationalised in section 4.6. Two need a number (adherence floor,
  minimum cohort size): both are parameters, both unset today, so no Study can be a distributed
  trial until Fabio sets them. That is the intended fail-closed behaviour.
- Evaluations are stored (append-only) with the parameter values used; the newest is the label.

### D15 — Read-outs are immutable revisions computed in the request
- The computation reads a few rows and does arithmetic; it runs in the request. A recomputation is
  a new revision with a reason.
- The jobs table is used for one thing only: re-evaluating the criteria of comparable Studies when
  one of them changes, so that no read writes (`backend/protocols/today.py:6` states the same rule
  for the Today read).

### D16 — Only aggregation-eligible results are used
- A read-out can be published, so it follows the rule for public statistics (Q63,
  `docs/QUESTIONS.md:235`). Results in a window that are not eligible are listed with the reason,
  so the owner can confirm them or add the laboratory and method.

### D17 — Laboratory or method change: flag, no raw comparison
- Per the spec (`openspec/specs/statistical-methodology/spec.md:31-34`). A lab-relative comparison
  needs a stored `ReferenceRange` of each laboratory for the analyte
  (`backend/terminology/models.py:176-180`). Results do not store the interval printed on the
  report (`backend/core/models.py:293-334`), and no range is seeded, so in practice the comparison
  will be "not determinable" until M02 stores printed intervals. M06-Q16 asks whether to add that.

### D18 — Explicit consent, twice
- Registering publishes the proposal; publishing the read-out is a second, separate act. Each is
  stored with the text shown. Nothing is pre-selected.
- The project posture is public by default (`openspec/project.md:19`), and consent must be
  explicit and revocable
  (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42`). The flow
  invites publication with the same wording for every outcome, and the registry shows which
  registered Studies have no published result. M06-Q19 asks whether the read-out should instead be
  public automatically at completion.

### D19 — Demo Studies are built by rules; read-outs are computed
- See section 10. One stub only: the thread link of a demo Study.

### D20 — Rounding by the precision of the inputs
- A computed value in the analyte's unit (a mean, a change, an interval bound) is returned as a
  decimal string rounded half-even to the largest number of decimal places among the results it was
  computed from. A computed percentage takes the decimal places of the variation rows it was
  computed from. No number of significant digits is chosen by us (M06-Q14).
- The outcome is decided on the rounded values that are shown (bounds inclusive), so a reader can
  always check the outcome against the interval on the page. At the edge this favours
  "no detectable change", the cautious side.

### D21 — Dates
- A result is placed by the UTC date of `collected_at`, the convention of the OMOP mapping
  (`docs/omop/measurement-mapping.md`, rules section). A get-based result has no collection time;
  its `entry_date` is used (`backend/core/models.py:457-477`). A result with neither is listed as
  undated and used nowhere. The person's own time zone is not stored, so it cannot be used
  (M06-Q24).
- The protocol version in effect on a date is the newest version created on or before it. The
  first version of a protocol imported as already running counts from the protocol's
  `in_effect_since` (`backend/protocols/models.py:85`, `backend/protocols/services.py:321-331`),
  not from the day it was typed in.
- A start date lies between the date of registration and today. A date in the future is the
  planned start, which only produces provisional schedule dates.

### D22 — Overlapping Studies are allowed and declared
- A second running Study of the same owner in the same period is listed in each read-out under the
  confounding threat. It is not blocked (M06-Q23).

## 3. Data model

Column sizes that are not scientific values follow existing columns and are named by reference.

### 3.1 `terminology` (reference rows, nothing seeded)

**`BiologicalVariation(SourcedModel)`**
- `biomarker` FK `core.Biomarker`, cascade.
- `cv_within_percent`, required; `cv_between_percent`, optional. Same column type as range bounds
  (`backend/terminology/models.py:103-104`); `require_exact` on save (`:47-57`).
- `population`, required text: who was measured, as the source says.
- `age_min_years`, `age_max_years`, `sex`: optional strata, same meaning as `StratifiedRange`
  (`backend/terminology/models.py:139-173`).
- `evidence_grade`, optional text: the grade the source gives (Q49 rule).
- `last_reviewed`, optional date.
- Constraints: both percentages greater than zero when set; age band ordered; one row per
  (biomarker, source, population, sex, age band).
- Selector `applicable_biological_variation(biomarker, subject)`: the most specific applicable row,
  none when several tie, as `displayable_optimal_range` does
  (`backend/terminology/selectors.py:82-89`).

**`AnalyticalVariation(SourcedModel)`**
- `biomarker` FK; `lab`, `method` (text, blank allowed, as on `ReferenceRange`,
  `backend/terminology/models.py:177-178`); `cv_percent`, required, greater than zero.
- `kind`: `laboratory_stated` or `general_specification`.
- Constraint: a `general_specification` row has blank `lab` and `method`; a `laboratory_stated` row
  has both set.
- Selector `applicable_analytical_variation(biomarker, laboratory, method)`: the row matching the
  result's laboratory and method (case-insensitive, trimmed, as `_norm`,
  `backend/terminology/selectors.py:25-26`); else the general row; none when several tie.

Both are loaded by `manage.py seed_reference` through two new row types,
`biological_variation` and `analytical_variation` (`backend/terminology/seed_loader.py:28-41`), with
the mandatory source block. No file is committed until M06-Q01 is answered.

### 3.2 `method`

**`MethodParameter(ImmutableModel)`**
- `key`, one of: `default_interval_level`, `trend_minimum_points`,
  `dispersion_minimum_observations`, `adherence_floor_percent`, `minimum_cohort_size`,
  `default_multiplicity`.
- `value` (text: a plain decimal string, a whole number or one of the listed words), `unit`
  (`percent`, `count` or blank), `decided_by` (a role or username, never an e-mail address),
  `decision_ref` (for example the question number), `effective_from` (date), `created_at`.
- Validation per key in `method/parameters.py`: a level is a percentage strictly between zero and
  one hundred; a count is a whole number of at least one; `trend_minimum_points` is greater than
  two, because "a trend is not computed from two measurements"
  (`openspec/specs/statistical-methodology/spec.md:54`); `default_multiplicity` is
  `level_adjustment` or `none`.
- `current(key)`: the newest row whose `effective_from` is not in the future, or nothing.

**`QualificationEvaluation(ImmutableModel)`** (kept in `studies`, described in 3.3).

Registries are code, not tables (`method/registry.py`): the four hierarchy levels, the eleven
threat ids with their applicability rules, the six bar criteria, the eight informativeness checks,
the five outcomes. They hold words and rules, no numeric value. Their plain-language sentences are
i18n keys.

### 3.3 `studies`

**`Study`**
- `owner` FK user, cascade. `title` (text, length as `Protocol.title`,
  `backend/protocols/models.py:76`).
- `state`: `draft`, `registered`, `running`, `completed`, `stopped`, `withdrawn`.
- `protocol` FK `protocols.Protocol`, restrict; must belong to the owner. Restrict, not protect, so
  that account erasure, which deletes the protocol and the Study together, still works (the choice
  made for `Publication.version`, `backend/protocols/models.py:162-164`).
- `draft_plan` JSON: the editable plan (also the working copy of an amendment).
- `planned_start_on`, `started_on`, `ended_on`: dates, nullable.
- `start_version` FK `protocols.ProtocolVersion`, nullable, restrict.
- `comparability_key`: SHA-256 text, blank until start, indexed.
- `stop_criterion_index` (nullable whole number), `stop_note`, `withdraw_reason` (text bounded like
  other notes, `backend/protocols/models.py:564`).
- `copied_from` FK `StudyRegistration`, nullable, set null.
- `readout_visibility`: `private`, `published`, `withdrawn`.
- Check constraints: `started_on` and `start_version` set exactly in `running`, `completed`,
  `stopped`; `ended_on` set exactly in `completed`, `stopped`; `withdraw_reason` non-blank exactly
  in `withdrawn`; `readout_visibility` other than `private` only in `completed`, `stopped`.

**`StudyRegistration(ImmutableModel)`**
- `study` FK cascade; `number` (unique per study, from one).
- `plan` JSON; `plan_sha256`.
- `protocol_snapshot` JSON (the tracked fields, `backend/protocols/services.py:31`, `46-47`);
  `protocol_sha256`; `protocol_version` FK nullable (null when the protocol was a draft).
- `registered_at`, `actor`, `reason` (blank only for number one), `after_data` (boolean).
- `forum_base` (the configured forum address at that time, blank when none).
- `proposal_text` (generated, frozen).

**`StudyProposalLink`**
- `registration` one-to-one, cascade; `thread_url`; `recorded_at`; `recorded_by`;
  `kind` (`author` or `demo`); `verified` (false; only M12 sets it).

**`StudyConsent(ImmutableModel)`**
- `study` FK cascade; `kind` (`proposal_publication`, `readout_publication`,
  `readout_withdrawal`); `statement` (the text shown); `statement_version`; `registration` FK
  nullable; `readout` FK nullable; `actor`; `given_at`.

**`StudyReadout(ImmutableModel)`**
- `study` FK cascade; `revision` (unique per study); `registration` FK restrict;
  `trigger` (`completed`, `stopped`, `recomputed`); `reason` (non-blank exactly for `recomputed`);
  `engine_version`; `inputs_sha256`; `result` JSON; `computed_at`; `actor`.

**`QualificationEvaluation(ImmutableModel)`**
- `study` FK cascade; `evaluated_at`; `criteria` JSON (six entries: id, status, reason key,
  parameter values used); `comparable_count`; `label` (`self_experiment`, `cohort_observation`,
  `distributed_trial`).
- A row is stored only when it differs from the newest one.

Erasure: every model cascades from the owner, so account erasure removes them with the user
(`backend/accounts/views.py:168-204`); the list of what is deleted there gains "studies,
registrations and read-outs". A Study that others copied keeps existing for them: `copied_from` is
set to null.

### 3.4 The plan document

```
{
  "question": text,
  "planned_change": text,
  "duration_days": whole number, one or more,
  "washout": {"days": whole number, zero or more, "note": text} or null,
  "timepoints": [
    {"label": "T0", "offset_days": 0, "window_before_days": n, "window_after_days": 0,
     "phase": "baseline", "preanalytical_note": text,
     "battery": [{"loinc_code": code}, ...]},
    {"label": "T1", "offset_days": n, "window_before_days": n, "window_after_days": n,
     "phase": "intervention", "preanalytical_note": text, "battery": [...]}
  ],
  "endpoints": [
    {"role": "primary" | "secondary",
     "variable": {"kind": "biomarker", "loinc_code": code},
     "timepoint": "T1", "reference_timepoint": "T0",
     "expected_direction": "increase" | "decrease" | "no_change" | "any",
     "chosen_on_unusual_value": true | false,
     "minimal_change": {"amount": decimal string, "unit": UCUM code, "rationale": text} or null}
  ],
  "analysis": {"method": "reference_change", "interval_level": decimal string (percent),
               "multiplicity": "level_adjustment" | "none"},
  "stop_criteria": [text, ...]
}
```

Rules checked by `studies/plan.py`:
- Shape on every save; completeness only at registration, with a list of what is missing in plain
  words, as `missing_in_draft` does for protocols (`backend/protocols/facets.py:239-257`).
- Lists hold at most `MAX_ITEMS` entries and texts at most `MAX_TEXT` characters
  (`backend/protocols/facets.py:13-14`); NUL refused; amounts match the plain-decimal pattern
  (`:35`).
- Labels are `T0`, `T1`, … in order of offset; offsets are distinct; every offset is at most the
  duration. No window width is pre-filled; the owner types each.
- Every LOINC code resolves to a stored `Biomarker`.
- Exactly one primary endpoint. An endpoint's timepoint is later than its reference timepoint. The
  battery of both contains the endpoint's variable.
- The unit of a minimal change equals the analyte's unit.
- `interval_level` is strictly between zero and one hundred. The form pre-selects the published
  `default_interval_level` when one exists and is empty otherwise.
- `variable.kind` has one value today. `wellness` is added with M05 (task `j3`), together with the
  method `phase_difference`.

`comparability_key` (set at start) is the SHA-256 of the canonical JSON of: the `interventions`
without the private keys (`backend/protocols/publication.py:18`) and the `cycles` of the start
version; the primary endpoint's variable; the offsets and windows of its two timepoints; the
analysis block.

## 4. The engine and the rules

### 4.1 Modules (`backend/method/engine/`, no Django import)

| Module | Holds |
|---|---|
| `types.py` | `Observation`, `Interval`, `Estimate`, `NotDeterminable`, the names of what can be missing |
| `rounding.py` | decimal places of the inputs; half-even rounding to them |
| `series.py` | ordering, change points of laboratory or method, pairs of consecutive usable results |
| `noise.py` | the change between two sets of results judged against two variation percentages at a level |
| `multiplicity.py` | the level adjusted for a number of comparisons |
| `normalise.py` | the lab-relative value of a result given its laboratory's range |
| `rtm.py` | the expected regression-to-the-mean component from sourced variation and a population centre |
| `minimums.py` | refusal below a minimum number of points or observations |
| `constants.py` | each constant with the id of its source in the research record |
| `version.py` | `ENGINE_VERSION` |

- `Estimate` is a frozen dataclass whose constructor refuses a missing unit, bound, level, method
  or count. There is no way to hold a bare effect.
- `NotDeterminable` carries a tuple of names from a closed list, for example
  `biological_variation`, `analytical_variation`, `baseline`, `follow_up`, `value_in_analyte_unit`,
  `laboratory_range`, `parameter:<key>`.
- Numeric policy: inputs and outputs are `Decimal`; differences and means use `Decimal` arithmetic;
  square roots use `Decimal.sqrt`; the normal quantile uses `statistics.NormalDist().inv_cdf` and is
  converted back to `Decimal` at once. Outputs are rounded by `rounding.py` before they leave the
  engine, so a difference in the last bits of a float on another platform cannot reach a stored
  read-out. Floats never reach JSON (the API sends decimal strings, `docs/CONTRACTS.md:87`).
- There is no imputation function anywhere in the package; a test asserts that no public name of
  the engine creates an observation.

### 4.2 The method `reference_change`

Described in words; the formula is fixed by task `s3`.

1. Baseline value: the mean of the usable results in the reference timepoint's window. Follow-up
   value: the same for the compared timepoint. Counts are kept.
2. If the two sets come from different laboratories or methods: go to 4.4.
3. Observed change: follow-up minus baseline, in the analyte's unit.
4. Combined variation from the analytical and the within-subject biological variation rows, scaled
   for the two counts.
5. Interval of the change at the level (the plan's level for the primary endpoint; the adjusted
   level for a corrected secondary endpoint).
6. Outcome: `no_detectable_change` when zero lies inside the interval as rounded for display
   (D20); otherwise one of the three `change_beyond_noise…` values by the sign of the change and
   the declared direction.
7. `minimal_change_reached`: when a minimal change was declared, whether the absolute observed
   change is at least that amount; nothing when none was declared.

Refusals, each a `NotDeterminable` naming what is missing: no usable baseline; no usable follow-up;
no value in the analyte's unit; no biological variation row; no analytical variation row (specific
or general); a baseline of zero where the method needs a relative change.

### 4.3 Threats to validity

Registry ids: `confounding`, `regression_to_the_mean`, `healthy_user_bias`, `survivor_dropout_bias`,
`selection_at_entry`, `measurement_error`, `multiple_testing` (the seven of
`openspec/specs/statistical-methodology/spec.md:9-10`), and for a comparison in one person
`no_control_condition`, `expectation_effect`, `carry_over`, `time_trend`.

Applicability in a study read-out:

| Threat | Applies when | Status |
|---|---|---|
| `no_control_condition` | always (pre/post) | declared |
| `time_trend` | always | declared |
| `expectation_effect` | always; the sentence is stronger for a self-reported variable | declared |
| `confounding` | always; lists protocol deviations and overlapping Studies when present | declared |
| `measurement_error` | always; names a general analytical specification, a laboratory change, entered pre-analytical notes | declared, or mitigated by "same laboratory and method" |
| `regression_to_the_mean` | `chosen_on_unusual_value`, or baseline outside the applicable stored range | declared, with the expected component or "not determinable" |
| `carry_over` | a wash-out was declared, or the protocol was already active before T0 | declared |
| `multiple_testing` | more than one endpoint | mitigated by level adjustment, or declared |
| `selection_at_entry`, `healthy_user_bias`, `survivor_dropout_bias` | aggregates only (M12); a single read-out says they apply to any group built from such Studies | declared on the method page |

### 4.4 Laboratory or method change

- `series.change_points` compares laboratory and method of consecutive usable results,
  case-insensitive and trimmed.
- When the two sides of a comparison differ: the engine looks for a `ReferenceRange` row of each
  laboratory for the analyte (`backend/core/result_ranges.py:88-105`). With both, it compares
  lab-relative values (definition fixed by task `s3`; M06-Q16) and says so; the threat stays listed.
  Without one, `NotDeterminable(laboratory_range)`, and the values are shown side by side.

### 4.5 Informativeness checklist

Eight checks, evaluated per read-out (ids): `registered_before_data`, `baseline_in_window`,
`follow_up_in_window`, `same_assay_or_lab_relative`, `confirmed_results_only`,
`adherence_recorded_and_above_floor`, `no_protocol_deviation`, `interval_computed`.
All eight are needed for "informative" (M06-Q15). Even then the read-out says that it shows a
change larger than noise, not its cause.

### 4.6 The six criteria, operationalised (M06-Q10)

| Criterion | `met` when | `not_evaluable` when |
|---|---|---|
| Pre-registered endpoint | the primary endpoint was registered before any result it uses was collected; no later version changed it after data; the current registration has a thread link and was not labelled as registered on this instance only | — |
| Shared protocol version | the protocol is published, or is a fork of a published version, and the interventions and cycles of the start version equal those of that published version | — |
| Declared timepoints | the primary endpoint's two timepoints each have a usable result inside the declared window | the Study has not ended |
| Adherence floor | adherence over the compared period is at or above the published floor | no floor published, or adherence not available (before M05) |
| Minimum cohort size | the number of Studies with the same `comparability_key` that meet the other five criteria is at or above the published minimum | no minimum published |
| Published analysis plan | the registered analysis block is complete and the proposal is public | — |

Label: all six `met` → `distributed_trial`; otherwise at least one other Study with the same key →
`cohort_observation`; otherwise `self_experiment`.

### 4.7 The phrasing check

- `method/phrasing.py`: `CAUSAL_EXPRESSIONS`, one list of expressions per supported language, and
  `check(text, language)`, which returns the matches.
- Used in three places: a test over every result template of `frontend/src/lib/i18n.ts` and every
  backend sentence key; the store-and-show path of any generated narration (M07 calls it before
  caching); the exporter of the method page, which publishes the list.
- It never touches text the user wrote.
- It is a word list, so it can miss a causal sentence that uses none of the listed expressions and
  can refuse an innocent one. The templates are the real guarantee; the check is the net under
  them. The lists are words, written and reviewed by people (M06-Q21).

## 5. API

Conventions follow the existing contracts: owner routes need a signed-in user and answer `404` for
another user's Study (`backend/protocols/views.py:116-117`); a write through the browser session
without a CSRF token is `403`; a refusal holds one message under one key (Q1723, Q1822); a state
conflict is `409` (as report delete, Q1702); `405` and `415` are not listed (Q1600, Q1602);
decimals are text; lists are paged like lab reports (`backend/core/views.py`, `LabReportPagination`).
Public routes read no credential and are rate limited with their own scope, like
`public_protocols` (`backend/biohackit/settings.py:255`).

### 5.1 Owner routes, `/api/studies/`

| Method and path | Purpose | Statuses |
|---|---|---|
| `GET /api/studies/` | own Studies, newest first, one page at a time | 200, 401, 404 |
| `POST /api/studies/` | new draft: `title`, `protocol`, optional `plan`, optional `copy_of` (a public registration) | 201, 400, 401, 403 |
| `GET /api/studies/{id}/` | one Study: state, plan or registered plan, links, what is missing to register | 200, 401, 404 |
| `PATCH /api/studies/{id}/` | edit a draft (`title`, `protocol`, `plan`, `planned_start_on`) | 200, 400, 401, 403, 404, 409 |
| `DELETE /api/studies/{id}/` | delete a draft | 204, 401, 403, 404, 409 |
| `POST /api/studies/{id}/register/` | freeze the plan; body `consent: true` | 201, 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/amend/` | new registration version; body `plan`, `reason`, `consent: true` | 201, 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/proposal-link/` | record the thread address of the current version | 200, 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/start/` | body `started_on` | 200, 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/stop/` | body `criterion_index` or null, `note`; computes the read-out | 200, 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/complete/` | computes the read-out | 200, 401, 403, 404, 409 |
| `POST /api/studies/{id}/withdraw/` | body `reason` | 200, 400, 401, 403, 404, 409 |
| `GET /api/studies/{id}/timepoints/` | schedule: due date, window, status, results found with eligibility | 200, 401, 404 |
| `GET /api/studies/{id}/readouts/` | revisions: number, time, trigger, reason | 200, 401, 404 |
| `GET /api/studies/{id}/readouts/{revision}/` | one revision | 200, 401, 404 |
| `POST /api/studies/{id}/readouts/` | recompute; body `reason` | 201, 200 (nothing changed), 400, 401, 403, 404, 409 |
| `POST /api/studies/{id}/publication/` | body `published`, `consent: true` | 200, 400, 401, 403, 404, 409 |
| `GET /api/studies/{id}/qualification/` | newest stored evaluation of the six criteria | 200, 401, 404 |
| `GET /api/studies/due/?from=&to=` | plan items of the owner's registered and running Studies in a range of at most `MAX_WINDOW_DAYS` days (`backend/core/cadence.py:19`) | 200, 400, 401 |

`409` cases: wrong state for the action; protocol not active at start; no thread link where a
forum is configured; completion before the declared duration has elapsed; recording a thread on an
instance with no forum; publishing with no read-out.

### 5.2 Public routes

| Method and path | Purpose | Statuses |
|---|---|---|
| `GET /api/public/studies/` | registry: every Study that is not a draft | 200, 404, 429 |
| `GET /api/public/studies/{id}/` | proposal, versions, state, label, comparable count, result status | 200, 404, 429 |
| `GET /api/public/studies/{id}/readout/` | the published read-out | 200, 404, 429 |
| `GET /api/method/` | parameters (set or not set), registries, engine version, methods and their sources | 200, 429 |

The public Study shows the owner's username, never an e-mail address (Q1095 answer,
`docs/QUESTIONS.md:657`), and the protocol only through its public view
(`backend/protocols/publication.py:156-176`); the registered protocol snapshot is never served
publicly.

### 5.3 Series routes

| Method and path | Purpose | Statuses |
|---|---|---|
| `GET /api/method/series/` | the analytes for which the owner has results: LOINC code, stored name, unit, number of results, first and last date | 200, 401 |
| `GET /api/method/series/{loinc_code}/` | the owner's dated results of one analyte, eligibility, change points, judgement of each consecutive usable pair, trend status | 200, 401, 404 |

The first route also feeds the analyte picker of the builder. No route lists every stored analyte
today, and the lab pages show LOINC codes without names (Q2247, `docs/QUESTIONS.md:905`); the study
routes send an analyte as its LOINC code, its stored name (`Biomarker.name`,
`backend/core/models.py:59`) and its unit, so that a plan and a read-out can be read by a person.

### 5.4 Contract notes (`openspec/contracts/m06/api.json`)

- Mapping. No repository file states a FHIR or OMOP mapping of a study, a registration, a
  schedule, a read-out, an effect, a criterion evaluation or a parameter. Default: each of
  `Study`, `StudyPlan`, `Endpoint`, `Timepoint`, `Registration`, `ProposalLink`, `Schedule`,
  `ScheduleItem`, `Readout`, `EndpointResult`, `Deviation`, `Threat`, `Qualification`, `Criterion`,
  `Method`, `Parameter`, `Series`, `SeriesPair`, `DueItem`, `Refusal`, `AuthError`, the page
  wrappers and the number structure (`EvidenceNumber`, `NotDeterminable`, `Interval`, `NotStated`,
  `Provenance`, `EvidenceLevel`) states `x-mapping: none`. M06-Q17 names candidate targets for
  Fabio to confirm; none is written from memory.
- One exception: `UsedResult`, the lab result as listed in a schedule, a read-out or a series
  (id, LOINC code, collection date, value, unit, laboratory, method, validation state). It states
  `x-fhir: Observation` and `x-omop: MEASUREMENT`, the targets the M02 contract states for
  `LabResult` (Q1695, `docs/QUESTIONS.md:744`), citing `docs/fhir/lab-report-mapping.md` and
  `docs/omop/measurement-mapping.md`; its description names the fields with no stated mapping
  (`validation_state`, `eligible`, `reason`).
- Coded fields: every `loinc_code` with `http://loinc.org`; the unit of every value in the
  analyte's unit and the unit of a minimal change with `http://unitsofmeasure.org`
  (`backend/core/fhir.py:19-20`). Nothing else: states, outcomes, threat ids, criterion ids and
  hierarchy levels are local lists written as `enum`, and a test compares each with the constants
  of the code.
- Keywords: only those the helper validates (`docs/CONTRACTS.md:154-167`). A number is
  `oneOf` `EvidenceNumber` and `NotDeterminable`; an uncertainty is `oneOf` `Interval` and
  `NotStated`; nullable fields use a type list. `StudyPlan` is described in full for responses.
- The number structure will be needed by later contracts. A contract can refer only to its own
  file (`docs/CONTRACTS.md:159`), so each later contract copies the six schemas, and one test
  compares the copies across all contract files.
- Limits the keywords cannot express (list and text bounds, the level bounds) go in descriptions.
- The test file compares the routes of `backend/studies/urls.py` and `backend/method/urls.py` with
  the contract in both directions, as the earlier contract tests do.

## 6. Pages and flows

All pages are client pages of the static export, like the existing ones
(`frontend/src/app/intakes/page.tsx`). Three dynamic routes are added to `DYNAMIC_ROUTES`
(`backend/biohackit/frontend_views.py:27-31`): `studies/[id]`, `studies/registry/[id]`,
`labs/series/[loinc]`.

| Route | Who | Content |
|---|---|---|
| `/studies` | signed in | own Studies by state; "New study"; links to the registry and the method page |
| `/studies/new` | signed in | the builder |
| `/studies/[id]` | owner | header with state; schedule; registration panel; actions; read-out |
| `/studies/registry` | anyone | the public registry |
| `/studies/registry/[id]` | anyone | proposal, versions, thread link, state, label and criteria, published read-out, "Run this study yourself" |
| `/labs/series/[loinc]` | owner | the analyte's results in time order with flags and judgements |
| `/docs/scientific-method` | anyone | the method page |
| `/demo/thread` | demo only | says that a real instance links to the forum thread here |

Navigation: "Studies" and "Scientific method" are added to `/more`
(`frontend/src/app/more/page.tsx`); the bottom bar keeps its four links
(`frontend/src/components/BottomNav.tsx:16-21`). Each result row of a lab report links to its
series page.

### 6.1 Builder (`/studies/new`, and editing a draft)

One page, one form, sections in order, each a `fieldset` with a legend:

1. **Question.** Title and research question.
2. **Protocol and planned change.** A select of the owner's protocols; a text for what will change
   at the start. A draft protocol can be chosen; the page says it must be active before the start.
3. **Timepoints.** T0 is fixed at day zero. "Add a timepoint": days from start, days before, days
   after, phase, analytes, a note on conditions such as fasting. Analytes are picked from the ones
   the owner already has results for (`GET /api/method/series/`) or typed as a LOINC code; the API
   refuses a code with no stored analyte and the page shows that refusal next to the field. One
   button adds the markers the chosen protocol already lists as efficacy, safety or baseline
   measures (`backend/protocols/facets.py:214-225`), where their code is a stored analyte: the
   platform may suggest what to measure (`openspec/project.md:23`). No number is pre-filled.
4. **Endpoints.** For each: analyte (from the batteries), timepoint, reference timepoint, expected
   direction, primary or secondary, "I chose this because an earlier value was unusually high or
   low" (yes or no), optional minimal change with its rationale.
5. **Analysis plan.** The method (one choice today), the level (pre-selected only when a default is
   published), the correction for secondary endpoints. One sentence explains each.
6. **Duration, wash-out, stop criteria.**
7. **Review.** What is still missing, in plain words. "Save draft" always works. "Register" opens
   the consent step.

Consent step: a summary of exactly what becomes public and what does not, the sentence that
registered endpoints cannot be edited, only amended with a reason, and one unticked checkbox.
After registration the page shows the proposal text with a "Copy" button, the address of the
proposal page, and the field for the thread address.

### 6.2 Study page (`/studies/[id]`)

- **State line** with the next possible action and why another is not available yet ("Start is
  possible once the proposal thread is recorded").
- **Schedule**: a table with one row per timepoint: label, due date, window, status, analytes with
  or without a result, results not used and why. Provisional dates are marked.
- **Registration**: versions with number, time, hash, reason, "made after data".
- **Actions**: start (date), amend (reopens the builder with the registered plan and a required
  reason), stop (criterion and note), complete, withdraw, recompute (reason), publish or unpublish.
- **Read-out**, once it exists. See 6.3.

### 6.3 Read-out

In this order, the same for every outcome:

1. A header: "Self-experiment" (or the label from the evaluation), the registration version
   followed, the revision, "stopped early" when it applies, and the link "What this can and cannot
   tell you" to the method page.
2. The primary endpoint, then the secondary ones, each as one card:
   - the declared endpoint in words;
   - the outcome as a text label with an icon, never colour alone;
   - the observed change with its unit and interval, as an `EvidenceNumber`, or the
     "not determinable" block with what is missing and what the owner can do about each item
     (confirm a result, add the laboratory and method);
   - one sentence per number;
   - a small interval figure (see section 7) with the same content in text;
   - the results used, in a table;
   - flags: declared after data, laboratory changed, general analytical specification used.
3. Adherence, deviations, timepoints without data.
4. Comparisons made and the correction.
5. Threats to validity, each with its sentence.
6. Evidence level and the informativeness checks, failed ones named.
7. Publication: the same invitation for every outcome.

### 6.4 Registry

- List: title, owner's username, state, registered date, result status (published, not published,
  withdrawn), label. Filters by state, by result status and by the outcome of the primary endpoint
  of a published read-out, so that null results can be found. No ranking by outcome.
- Entry: the proposal as registered; versions; thread link (marked "recorded by the author");
  comparable Studies (a count and links); the six criteria with their status; the published
  read-out, or the sentence that none has been published.

### 6.5 Series page

- A table: date, value as reported with its number structure, laboratory, method, validation
  state, used or not and why.
- Between consecutive usable rows: "indistinguishable from noise", "larger than expected
  variation" or "not determinable" with what is missing. A row marks each laboratory or method
  change.
- Trend: the sentence why none is shown (too few results, or the minimum is not published), or a
  note that trends arrive with the dashboards (M09).

## 7. Accessibility and i18n

Accessibility (WCAG 2.2 AA, `docs/ROADMAP.md:14-15`; the mobile gate, `docs/mobile-gate.md`):
- Every page has one `h1`, ordered headings, landmarks, and works at the three gated widths.
- Forms: visible labels, `fieldset` and `legend` per section, errors as text next to the field with
  `aria-invalid` and an error summary that receives focus, no meaning carried by a placeholder
  (the existing forms name the first field in error and focus it,
  `openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:31`).
- After an action the focus moves to the state line, which is a live region (as on the lab report
  page, Q89 at `docs/QUESTIONS.md:268`).
- Outcomes, statuses and flags are words with an icon; colour never carries meaning alone;
  contrast is checked by the gate.
- Tables have captions and header cells; wide tables scroll inside a focusable region
  (`frontend/src/app/docs/ai-surfaces/page.tsx:34-39`).
- The interval figure is an inline SVG with `role="img"` and a text alternative that states the
  change, the interval and whether zero is inside; the same numbers are in the card as text, so
  the figure can be ignored. No chart library is added.
- Controls are at least the gated target size; no drag, no hover-only content; the consent
  checkbox is a native input.
- Plain language: one sentence per number, stored as an i18n string per field; a test fails when a
  numeric field of the read-out has no sentence.
- Unit tests run axe on the builder, the consent step, the read-out and the registry entry
  (`axe-core` is already a development dependency, Q2197 at `docs/QUESTIONS.md:889`).

i18n (`frontend/src/lib/i18n.ts:6`):
- New string sets: `studiesStrings`, `studyBuilderStrings`, `readoutStrings`, `registryStrings`,
  `seriesStrings`, `methodStrings`, `numberStrings`. English first; Italian and Chinese fall back
  to English and the content carries `lang="en"`, as on the existing pages (Q86,
  `docs/QUESTIONS.md:260`).
- The API sends keys and parameters for every sentence about a result; no English sentence is
  composed on the server. Outcome, status, threat, criterion and check ids are stable keys.
- Decimal strings are shown as sent (Q2221, `docs/QUESTIONS.md:895`). A helper swaps the decimal
  mark for the locale by text replacement, never through a float.
- Dates are sent as ISO dates and shown with `Intl.DateTimeFormat`.
- The proposal text posted to the forum is generated in English and frozen with the version.
- The method page content comes from `docs/scientific-method.md` in English; its translation
  follows the same fallback.
- Causal-expression lists exist for the three supported languages; the Chinese and Italian lists
  need a native reviewer (M06-Q21).

## 8. Privacy and consent

- **What is personal here.** A research question can reveal a condition; a read-out holds health
  measurements. Both are special-category data when tied to a username
  (art. 9 is already the frame in `docs/QUESTIONS.md:631`).
- **Drafts** are private.
- **Registration** publishes the proposal. The consent step lists the items (question, planned
  change, endpoints, timepoints, batteries, analysis plan, stop criteria, username, protocol
  title). It states that measurements stay private. The consent is stored (`StudyConsent`).
- **Read-out** publication is a second explicit act with its own stored consent, reversible. On
  withdrawal the registry says "result withdrawn by the author", and the owner is told that copies
  made by others cannot be recalled, the notice account erasure already uses
  (`backend/accounts/views.py:162-165`).
- **Protocol content.** The public Study shows the protocol only through its public view, so items
  the owner withheld and genomic items stay out (`backend/protocols/publication.py:156-176`).
- **Thread link.** The system stores only the address. It makes no call to the forum and sends no
  user data to it.
- **Registry permanence versus erasure.** No study action deletes a registered Study, so that
  results cannot vanish quietly. Account erasure still deletes everything, which is the user's
  right (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:15-29`). The
  "keep de-identified data for research" choice is not available yet
  (`backend/accounts/views.py:151-159`); when M12 builds it, a published read-out is one of the
  things it may keep.
- **Minimisation.** Public pages show the username only. The public read-out lists the results it
  used (date, value, unit, laboratory, method), nothing else of the owner's record. The consent to
  publish a read-out names these five items. A registered Study shows the username also when the
  profile is not public (`backend/accounts/models.py:36`, `75`); the consent step says so.
- **Links.** The thread address is shown as a link that passes no referrer and is marked as not
  endorsed (`rel="nofollow noopener noreferrer"`). User text is never rendered as HTML.
- **No profiling, no advice.** A read-out describes an observed change and recommends nothing.
- **Rate limits** on public routes and on the recompute action.
- **Demo.** Demo Studies exist only in the demo database and carry the demo banner
  (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:84-89`).
- **Search engines.** Public registry pages follow the instance setting that already controls
  indexing (`backend/core/middleware.py:10-20`).

## 9. Interfaces to other modules

| Module | M06 needs | Until then | M06 gives |
|---|---|---|---|
| M05 daily log | `adherence(owner, protocol, from, to)` → a percentage with its count of due events, or nothing | read-out says adherence was not recorded; the adherence check and criterion are not passed | — |
| M05 planner | a consumer of `GET /api/studies/due/` or of `studies.schedule.plan_items(owner, from, to)` | the schedule is on the Study page only | plan items with a reason naming the Study |
| M05 wellness | a series provider for wellness items | `variable.kind` has one value | the provider interface `method.series.SeriesProvider` |
| M07 narration | — | — | `method.phrasing.check`; the template keys; the read-out document as the only input for a narration |
| M08 guardrails | — | stop criteria are text | the Study's batteries as measures a guardrail can reference |
| M09 dashboards | — | — | the engine (minimums, `Estimate`, `NotDeterminable`), the series read, the number component |
| M12 community and analytics | posting and verifying threads; cohorts | the owner records the link | registrations, comparable sets, the six-criteria evaluation, the engine for aggregates |
| M02 labs | printed reference interval per result (M06-Q16) | cross-laboratory comparisons are not determinable | — |

Each "needs" is one function behind one import, so that the M05 slice changes one file here.

## 10. Demo data

Rules (x05: `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:51-52`,
`98-107`):

- Demo Studies are built by `backend/demo/studies.py` from the personas already loaded, by fixed
  rules, with no value typed by hand. `load_demo` creates them in the same transaction and replaces
  only the demo users' own Studies on reload.
- A read-out of a demo Study is computed by the engine on the persona's values. It is never a
  recorded result. Whatever outcome comes out is shown.
- The only stub is the thread link: `demo_thread_link`, marked
  `DEMO-STUB(m06-nof1-statistics-method#i2)`, returns the address of `/demo/thread`.
- Texts of a demo Study (title, question, planned change, stop criterion, reasons) are fixed
  strings in `demo/studies.py`, filled with the names of the persona's substance and analyte. They
  are words; they hold no number.

Records, per persona (`backend/demo/personas.py:28-32`):

| Persona | Records | Shows |
|---|---|---|
| Researcher running an n-of-1 study | Study R1, completed: protocol = the persona's protocol; primary endpoint = the first lab series in file order that has a stored analyte; secondary endpoints = the following series; T0, T1, T2 = the first three dates of the series; registered the day before T0; read-out computed and published. Study R2, running: started on the last date of the series; T1 one series interval later | registration with hash; schedule; multiplicity; read-out with whatever outcomes arise; published result; a running Study with a future or missed timepoint |
| Self-tracker | the series page of each analyte (the persona's results carry two example laboratories, so one change point exists); Study S1, a draft with a missing item; Study S2, copied from R1 on a fork of the researcher's published protocol, running | change points; noise judgement; a draft; a copied design; two comparable Studies; the label "cohort observation" with unmet criteria |
| Person on a clinician-guided protocol | Study C1, stopped at its second timepoint on a declared criterion; registration version 2 made after the first result, with a reason; read-out not published | early stop; amendment after data; a registered Study with no published result in the registry |

What must be true before these records can exist:

1. A committed demo dataset (x05 b3a2; Q1395, Q1396).
2. Demo protocols that are active, hence a level per persona (Q1445, Q1446).
3. Demo results that carry a laboratory, a method and the state `user_confirmed`; otherwise none
   is usable and every demo read-out is "not determinable" (M06-Q18).
4. Variation rows for the analytes of the demo endpoints, from the source Fabio approves
   (M06-Q01); otherwise every demo read-out is "not determinable".
5. Adherence figures from the M05 slice; otherwise the demo read-outs say "not recorded".

The demo check lists, per feature of the walkthrough, the demo record that shows it, and fails on
a feature with none (`docs/ROADMAP.md:53`). The feature "a null result has the same standing" needs
at least one endpoint with the outcome `no_detectable_change`. The rules above do not force one.
If none arises, the check fails and names it; the dataset is not edited to produce one
(M06-Q18 offers the options).

## 11. Migration and rollout

- New apps `method` and `studies` in `INSTALLED_APPS`; first migrations create their tables and no
  row. A `terminology` migration adds the two variation tables and no row.
- Settings: `BIOHACKIT_COMMUNITY_FORUM_URL` (blank by default); throttle scopes `public_studies`,
  `study_readout`, `method_series`, with the same default rate text as the existing scopes
  (`backend/biohackit/settings.py:252-267`).
- `backend/biohackit/api_urls.py`: three includes. `GET /api/services/` gains
  `community_forum: configured | not_configured`. That route has no contract yet; it is described
  in `docs/services.md` and tested by `backend/tests/test_optional_services.py`, which task `c5`
  updates.
- `backend/accounts/views.py:175-180`: the erasure list gains one line.
- No existing table changes. No data migration. Rolling back removes the new tables only.
- Order (x05): contract first, then models and routes with contract tests, then pages, then the
  walkthrough (`openspec/changes/x05-product-walkthrough/tasks.md:46-52`). The engine comes before
  any page that would show its numbers, so that no number is ever a recorded stub.
- Guard tests that will fail until updated: dynamic routes
  (`backend/tests/test_frontend_export_serving.py`), mobile routes
  (`frontend/src/__tests__/mobile-routes.test.ts`), architecture rows
  (`backend/tests/test_architecture_doc.py`), AI surfaces map (`backend/tests/test_ai_surfaces_map.py`).

## 12. Tests and gates

- Every scenario of the three deltas gets a test tagged `scenario: <capability>::<slug>`
  (`tools/trace/matrix.py:12`); the base scenarios of the three capabilities are tagged where this
  change satisfies them (listed in `tasks.md`).
- Engine: unit tests with the worked examples of the research record; property-style checks
  (order of results does not matter; more replicates never widen the interval; an unset input is
  never replaced); the constant-source check.
- `tools/mutmut/targets.txt` gains each engine module with its test file; survivors need a written
  reason (Q42). `tools/mypy/strict_apps.txt` gains `backend/method` and `backend/studies`.
- Contract tests for every route and status; the test that the number-structure schemas are
  identical in every contract file.
- Portability: SQLite is the default database; JSON fields and constraints are ORM-portable
  (`docs/ROADMAP.md:20`).
- Frontend: Jest with axe on each page; the mobile gate on each route with a fixture
  (`frontend/e2e/routes.json`).
- Demo: `load_demo` tests on fixture personas; the stub inventory resolves `i2`.

## 13. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| No sourced variation data is approved | every lab read-out is "not determinable" | M06-Q01 first; the page explains what is missing; the measured values are still shown |
| Biological variation of a published population does not fit the person | interval too narrow or too wide | the population of the row is shown; the limit is stated with every result and on the method page |
| A general analytical specification hides a poor laboratory | a change is called real when it is noise | the assumption is declared in the result; a laboratory-stated row always wins |
| Intervals are read as proof of effect | causal misreading | templates, the phrasing check, the fixed sentence "a change, not its cause", the method link on every read-out |
| The thread link is not verified | a Study claims a proposal that does not exist | shown as "recorded by the author"; M12 verifies; only the configured forum is accepted |
| M05 arrives late or with another shape | no adherence, no planner overlay | three one-function interfaces; honest fallbacks; TG-j |
| No demo dataset, or demo results not usable | the module cannot be shown, so it is not done | listed as preconditions in section 10 and in the final task; M06-Q18 |
| Hand-written numeric code is wrong | wrong numbers shown | formulas only from the research record; worked examples as tests; mutation gate; strict typing |
| Floats differ between platforms | read-outs differ between instances | `Decimal` arithmetic; rounding before output; tests on rounded values |
| The word-list check misses or over-blocks | a causal sentence passes, or a correct one is refused | templates are the guarantee; lists are reviewed; refusals are logged for review |
| Public health data | harm to the owner | two explicit consents; private by default for measurements; unpublish; username only |
| Registered Studies cannot be deleted | conflict with the wish to remove | withdraw and unpublish exist; erasure deletes everything |
| Outcome hunting through many secondary endpoints | false findings | one primary endpoint; level adjustment or the label "exploratory"; the count is always shown |
| Endpoint changed after seeing data | redefined success | versions are immutable; "declared after data" label in every read-out |
| The registry is used for spam | noise, abuse | rate limits; sign-in needed to register; moderation policy belongs to M12 (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md`) |
| Scope growth (crossover, cohorts, trends) | delay | out of scope, each with its module |
| The read-out is taken as medical advice | regulatory exposure | no recommendation in any sentence; the demo and method pages say what the data is |

## 14. Alternatives not chosen, in one place

| Alternative | Why not now |
|---|---|
| A statistics package as the engine | approval, size, one process on a desktop; one method needs only the normal quantile (D2) |
| Recorded demo results for the read-out | a recorded statistic is an invented number; the engine is small enough to build first (D19) |
| Fixed "meaningful change" percentages | invented thresholds (D7) |
| The person's own dispersion for blood analytes | one draw per timepoint gives none (D7, D8) |
| Step-down or false-discovery corrections | the shown interval would not match the outcome (D9) |
| A single trust score per number | merges three different questions (D12) |
| Thresholds as code constants | nobody would have decided them (D13) |
| Normalised endpoint tables | a frozen version must be one hashable document (D3) |
| Deleting a registered Study | results could vanish; withdraw and erasure cover the needs (lifecycle requirement) |
| In-app comments on proposals | the community is the existing forum (D4) |
| Blocking protocol edits during a Study | the person's safety comes first; a deviation is recorded instead |
| Server-built English result sentences | cannot be translated or checked per language (D10) |
| Writing the six-criteria evaluation on every read | a read must not write (D15) |
