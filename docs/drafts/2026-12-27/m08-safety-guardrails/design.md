# M08 Safety Guardrails — Design (DRAFT)

**Date:** 2026-12-27 · **Change id when approved:** `m08-safety-guardrails` · **Capability:** `safety-guardrails`
Paths are relative to the repository root. "Q" numbers are in `docs/QUESTIONS.md`; "M08-Q" numbers are in `QUESTIONS.md` of this folder.

## 1. Context and constraints

What the spec asks: six requirements in `openspec/specs/safety-guardrails/spec.md:9-61`, two added by s01 (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-29`), and promises made in other specs that point here:

| Spec | What it expects from this module |
|---|---|
| `openspec/specs/protocols/spec.md:17-20` | the builder proposes the safety biomarkers implied by the interventions, as an accept-all or reject-all block, never applied by itself |
| `openspec/specs/protocols/spec.md:40-43` | on a fork, inherited safety markers and the mandatory baseline travel with it |
| `openspec/specs/interventions-and-catalog/spec.md:38-43` | a substance stores its known interactions and safety markers |
| `openspec/changes/s01-spec-discovery/specs/interventions-and-catalog/spec.md:12`, `:40` | an absolute amount, and a sum across products, pass the dose sanity check; a per-weight value is never multiplied by a body weight |
| `openspec/specs/measurement-planning/spec.md:9-15`, `:32-38` | the panel includes the safety-rule markers of active substances; Overdue links to the safety rule |
| `openspec/specs/dashboards-and-doctor-view/spec.md:46-52` | the doctor sheet lists markers monitored with rationale and open alerts |
| `openspec/specs/community-and-social/spec.md:9-24` | a copy enters the safety gate |
| `openspec/specs/management-and-delegation/spec.md:49` | open: who acknowledges when a manager assigns a protocol |

Constraints that decide the design:

- **Describes, never prescribes** (`openspec/project.md:23`). The medical-device risk is handled by design: the platform records, organises, reminds and shows; it computes no personal dosage and gives no diagnosis; what to measure is shown as information tied to cited literature (`docs/hackingbiology-project-spec.md:266`).
- **Not optional** (`docs/foundation.md:24`; `docs/hackingbiology-project-spec.md:410`).
- **No invented data; AI writes words, never numbers** (`docs/ROADMAP.md:10-19`). LLMs only propose candidate sources; numbers come from the cited source and are checked by a person (`docs/ROADMAP.md:74`). Where sources disagree, show the range of the evidence (`docs/ROADMAP.md:75`).
- **Fails loudly, stops instead of guessing** (`openspec/project.md:26`).
- **One process, SQLite, no broker** (`docs/ROADMAP.md:20-21`); background work uses the jobs table, whose handlers must be safe to run twice (`backend/jobs/registry.py:7-9`).
- **Every feature shown by coherent demo data** (`docs/ROADMAP.md:50-53`); today no demo dataset is committed (`docs/DEMO-DATA.md:8-14`).

What exists to build on:

| Piece | Where | Note |
|---|---|---|
| One write path for protocol state | `backend/protocols/services.py:230-285` | the gate goes here, under the row lock taken in `backend/protocols/views.py:144-156` |
| Heightened acknowledgment | `backend/protocols/services.py:194-227`; `backend/protocols/models.py:170-192` | kept as it is |
| Already-running import | `backend/protocols/services.py:321-331` | activates through `edit` |
| Free-text intervention | `backend/protocols/facets.py:164-186` | `name`, `amount`, `unit`, `schedule` text, optional `route`, `basis`, `product_id` |
| Measures with a purpose | `backend/protocols/facets.py:12`, `:214-225` | LOINC code typed as entered |
| Fork | `backend/protocols/forking.py:40-59` | copies public interventions and measures |
| Label totals per day | `backend/protocols/ingredient_totals.py:41-112` | per substance and unit string |
| Name resolution | `backend/substances/synonyms.py:95-157` | exact match on a reviewed synonym; `resolve_name` queues a review item (`:156`) |
| Thresholds | `backend/terminology/models.py:96-136`, `:194-195` | `SafetyThreshold`: bounds in the analyte's unit, mandatory `Source`, no row |
| Value used for comparison | `backend/core/result_ranges.py:37-55` | reported value in the analyte's unit, else stored normalised value; inclusive bounds |
| Result states | `backend/core/models.py:201-213` | `entered`, `user_confirmed`, `source_verified`, `disputed`, `retracted` |
| Profile | `backend/accounts/models.py:64-77` | date of birth and sex; no body weight is stored |
| Jobs | `backend/jobs/registry.py:31-54` | `register`, `enqueue` |
| Demo stubs | `backend/demo/stubs.py:21-45` | `demo_stub(task_id, result)` |

Parallel drafts of the same day, read once near the end of this draft (they are unfinished and may change; task a1 compares again):

| Draft | What it says that touches this module | Effect here |
|---|---|---|
| `docs/drafts/2026-12-27/m05-daily-log-measurement-planning/proposal.md:53` | three optional typed keys on a protocol intervention: `cadence`, `substance_id`, `phase` | D2 and D13: this module reads `substance_id` and `cadence` when an item has them, and writes no key |
| same file, `:64`, `:86`, `:92`, `:152` | a `SafetyRule` model in the existing app `substances`, with monitoring fields, approved rows only; "M08 extends `SafetyRule`" | D1 and M08-Q31: one table, not two; the columns of § 3.1 are the M08 part |
| `docs/drafts/2026-12-27/m09-dashboards-doctor-view/design.md:510-511` | two ports that M08 must fill: `safety_markers(user)` and `open_alerts(user)`; the sheet is a snapshot stored for the owner | § 11: the selectors of § 4.3 and § 4.6 are those ports |
| `docs/drafts/2026-12-27/m07-evidence-layer-ai-narration/proposal.md:58`, `:82` | safety rules and critical-value alerts are left to M08, which reads the evidence module through its API | proposals may cite an evidence review; nothing else |

## 2. Decisions, with the alternatives considered

**D1. A new app `backend/safety/`.** It owns the knowledge tables, the checks, the records and `/api/safety/`. *Alternatives:* (a) put it in `protocols`, as M04 did for therapies, nutrition and exercise: rejected, the checks read labs, substances and protocols alike, and the refactoring review (roadmap 13b) judges modularity; (b) put the knowledge tables in `substances` (the catalog spec lists interactions and safety markers as substance metadata): rejected, the rows have their own review and revision rules; `substances` keeps identity only. The catalog requirement is met by a read of the safety rows per substance. One point is open: the parallel M05 draft creates `SafetyRule` inside `substances` and expects M08 to extend it. There must be one table. Whichever module is built first creates it; the columns are the union of M05's monitoring fields and the baseline, alert-bound, revision and citation columns of § 3.1; where it lives is M08-Q31 (default here: `safety`, with the other knowledge tables, so that one set of review rules covers them all). Dependencies run one way at import time: `protocols.services` calls `safety.gate`; `safety` models point to `protocols`, `substances`, `core` and `terminology` by string foreign keys. New app, so strict typing (Q41) and the dose and threshold arithmetic are mutation targets (Q42).

**D2. This module writes nothing into a stored item; it reads the catalog link when the item has one and resolves by name when it has none.** The resolved substance of each item is written into the check record. The parallel M05 draft adds an optional `substance_id` key that the owner's save sets; when it is there, it is the identity and no name is matched. *Alternative:* let the safety module write a `substance_id` into items when a name resolves or a synonym is reviewed later: rejected, because item equality carries meaning elsewhere: the OMOP start date follows runs of equal items (`backend/protocols/omop.py:43-70`), demo provenance vouches for an item by its hash (`backend/demo/models.py:14-17`, `:106-121`), and the frontend keys the acknowledgment on content (Q1999). A key that appears without an edit by the owner would break those. Name resolution stays needed for items saved before M05, for drafts typed without a link and for the stateless dose check.

**D3. Resolution rule.** Exact match after `normalise_name` on a reviewed synonym that points to one substance, or on the catalog name of exactly one substance. A substance without an external code still resolves for safety (the identity is certain; M03 queues such a name as `no_code`, `backend/substances/synonyms.py:151-155`). A read never queues; names that did not resolve are queued once, when the protocol leaves Draft. *Alternative:* use `resolve_name` unchanged: rejected, it writes a review item on every call and refuses the catalog name (Q118), which the demo loader stores as the item name (x05 spec, "Demo dataset is loaded into demo users"). M08-Q10.

**D4. Not resolved, or no reviewed row: "not checked", acknowledged, not blocked.** *Alternative:* block activation until staff review the name: rejected as default, a person documenting what they already take would be locked out for days and would leave the system, which is worse for harm reduction. The cost is honest wording: such an item is never shown as safe, and the user accepts a statement that names it. M08-Q9.

**D5. Knowledge rows are immutable revisions with a source, a locator and a verbatim quote.** A row has a stable `key` and a `revision`; one revision per key is live. *Alternative:* edit rows in place and keep a history table: rejected, a gate record and an alert must show the exact row they used, and pointing at an immutable row is simpler than rebuilding it from history. The quote makes the human check fast: the approver compares the number with the sentence next to it.

**D6. Proposals live in their own table; typed rows are written only by approval code.** This gives "no user-facing check uses a proposal" by construction, and follows "LLM never writes into constrained columns" (`openspec/specs/interventions-and-catalog/spec.md:22-28`). Approval needs the permission `safety.curate` and a second person. *Alternative:* a `status=proposed` column on the typed tables: rejected, every reader would have to remember the filter, and one forgotten filter would make a proposal live.

**D7. Reviewed seed files in the repository are the primary copy of the knowledge base.** `backend/safety/seed/*.json`, loaded by `manage.py seed_safety`, in the manner of `backend/terminology/seed_loader.py`. The hosted instance curates in the browser and exports approved rows to seed files; a desktop or self-hosted instance gets the same reviewed rows with the software. *Alternative:* database only: rejected, a fresh instance would have an empty knowledge base and silent guardrails. M08-Q28.

**D8. The gate applies to every move to Active.** The main spec says "copied/followed"; the default extends it to a protocol written from scratch, to a resume and to a substance added to an active protocol, because retyping a protocol instead of copying it would otherwise skip the gate. The already-running import is not blocked for baseline (it cannot be recorded after the fact) and records the gap. *Alternative:* forks only, as literally written. M08-Q6.

**D9. Required baseline.** Markers of live rules with `requires_baseline`, plus the protocol's `baseline` measures, plus those of the fork's public source version. The Safety Core panel of measurement planning (`docs/hackingbiology-project-spec.md:188`) is not required by default, because no cited list exists yet; a setting adds it once M05 defines it. M08-Q29.

**D10. What counts as recorded.** A `LabResult` or `Measurement` of the owner for that analyte, with a calendar date on or before the day the substance starts under this protocol (§ 4.2), not `disputed`, not `retracted`. The date is `collected_at`, else `reported_at`, else the get-based `entry_date` (`backend/core/models.py:477`). `entered` counts, as for the other personal views (Q79 point 3). No age limit unless the rule states one with a source. *Alternatives:* require `user_confirmed`; a platform-wide maximum age. M08-Q7, M08-Q8.

**D11. One gate record per pass, bound to a hash of the check shown.** The server computes the check, the client shows it and sends back its hash with `acknowledge: true`; a different hash is a `409`. Today the frontend alone keys the tick on content (Q1970, Q1999); this moves the guarantee to the server. *Alternative:* extend `ActivationAcknowledgment`: rejected, it is an immutable M03 model with tested behaviour; it keeps being written for the heightened statement, and the gate record points to it.

**D12. Dose check compares like with like; the lowest cited limit of a kind decides; all are shown.** *Alternatives when several rows apply:* (a) no result, as M02 does for several thresholds (Q82 point 4): rejected, a guardrail that goes silent when two agencies disagree fails in the dangerous direction; (b) a curator marks one row as preferred: possible later. M08-Q12.

**D13. Frequency.** The typed cadence exists (`backend/core/cadence.py:16-38`) but is not stored on an intervention; it is passed to the event generator (`backend/protocols/intake.py:26-33`), and the item's `schedule` is text. The check types a frequency only from a `Cadence` (the `cadence` key the M05 draft adds to an item, or the one sent to the stateless route), or from the four closed words the demo loader already maps to a FHIR Timing (`backend/demo/extract.py:78-83`). Anything else leaves per-day and per-week comparisons `not_checked`. M08-Q14.

**D14. Confirmation by level.** `outside_common_use` is shown only; `above_upper_limit` and `potentially_toxic` need a statement at the gate. A draft is never blocked. *Alternative:* confirm all three, or only the highest. M08-Q11.

**D15. Interaction confidence.** A closed field `evidence_level` with the levels the project already declares (controlled trial, observational, N-of-1, anecdote: `openspec/specs/scientific-method-and-evidence/spec.md:19-25`) or `not_determinable` (the same spec, `:45-51`), plus free text for the source's own severity and grading words (the pattern of Q49 for `evidence_grade`). No new scale is invented. M08-Q15.

**D16. Critical values.** Every live `SafetyThreshold` row of the analyte and the alert bounds of the user's live rules are evaluated; any crossing raises one alert that lists all. This differs from the display rule of Q82 point 4, which shows nothing when several rows exist; the display should follow (M08-Q13). Bounds stay inclusive: an alert needs a value strictly below a low bound or above a high bound (`backend/core/result_ranges.py:50-55`).

**D17. Alerts are stored records keyed by a fingerprint; findings are recomputed and reconciled.** The checks are pure functions; a reconcile step opens an alert for a new fingerprint and closes one whose fingerprint is no longer produced. Reconcile is idempotent, so it can run after a write and again from a job. *Alternative:* compute findings on every read and store nothing: rejected, acknowledgment, history and "new since last visit" need a record.

**D18. Escalation asks M09 for a private sheet.** M08 owns the trigger, the record and the fixed text; M09 owns the sheet. Until M09 has a generator, `safety.escalation.prepare_sheet` is the one `DEMO-STUB` of this change. M08-Q18.

**D19. No AI at run time; fixed templates.** Every message has a key, values and an English text held in `backend/safety/statements.py`; the frontend translates by key. The only AI surface is the offline proposal file.

**D20. No recorded safety result as a stub.** The x05 rule lets an unbuilt computation return a recorded demo result (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:62-63`). A recorded alert or dose level would carry a threshold or a limit nobody cited. So the checks are built for real in the slice; with an empty knowledge base they answer "not checked", which is also the true state of a new instance.

**D21. Acknowledgment by the person who takes the substances.** Delegation does not exist yet; the gate record has an `actor` and the default for M11 is that a manager cannot accept the statements for a managed user. M08-Q20.

**D22. Contract mappings: `x-mapping: none` for every schema.** The repository states no FHIR or OMOP mapping for a rule, a limit, an alert or an acknowledgment, and the contract rule is that none is guessed (Q1621). *Alternative:* write candidate FHIR mappings now: rejected, no FHIR page was fetched for this draft and FHIR is learn-from only until Q55. M08-Q24.

**D23. Demo records are produced by the real checks.** The loader loads the cited seed rows and the personas, activates through the gate and reconciles; a coverage command reports a feature that no record shows. *Alternative:* fixture alerts and limits marked as demo: rejected, the roadmap forbids invented data and the x05 answer to Q837 asks for values derived from real posts. M08-Q21.

## 3. Data model (`backend/safety/models.py`)

Decimal columns follow the existing guards: `require_exact` / `stored_exactly` so that nothing is stored rounded on SQLite (Q843; `backend/terminology/models.py:47-57`). Nothing is seeded by a migration.

### 3.1 Knowledge rows (abstract `KnowledgeRow`)

| Field | Type | Rule |
|---|---|---|
| `key` | CharField(100) | stable identity of the row across revisions and seed files |
| `revision` | PositiveIntegerField | unique with `key` |
| `status` | `live` \| `superseded` \| `withdrawn` | at most one `live` revision per `key` (partial unique constraint) |
| `source` | FK `terminology.Source`, PROTECT | mandatory |
| `source_locator` | CharField(300) | not blank: page, section or table in the source |
| `source_quote` | TextField | not blank when the row holds a number (checked per model) |
| `origin` | `curator` \| `community` \| `llm` | set by approval code or by the seed loader |
| `proposal` | FK `Proposal`, PROTECT, null | null for a row loaded from a seed file |
| `approved_by` | FK user, SET_NULL, null | the curator on this instance |
| `approved_by_name` | CharField(100) | not blank; kept when the account is erased, and the only approver field for seed rows |
| `approved_at` | DateTimeField | |
| `withdrawn_at`, `withdrawn_reason` | DateTimeField null, TextField | set together |
| `created_at` | DateTimeField | |

Content fields cannot change after creation; `save()` refuses it, as `ImmutableModel` does (`backend/protocols/models.py:27-47`). Only `status`, `withdrawn_at` and `withdrawn_reason` may change. A row stays live when its approver's account is erased: the opposite of the synonym rule (Q123), because a guardrail must not switch off silently (M08-Q5).

**`SafetyRule(KnowledgeRow)`** — in the project spec, translated from the Italian: if you take X, monitor Y with cadence Z; alert threshold W (`docs/hackingbiology-project-spec.md:156`).

| Field | Type | Rule |
|---|---|---|
| `substance` | FK `substances.Substance`, PROTECT | X |
| `biomarker` | FK `core.Biomarker`, PROTECT | Y, a coded analyte |
| `rationale` | TextField | why the marker is monitored, in plain words, from the source |
| `requires_baseline` | BooleanField | stated by the curator; no default in the form |
| `baseline_max_age_days` | PositiveIntegerField, null | only with a source that states it |
| monitoring fields (the interval per phase) | as the M05 change defines them | Z, as the source states it; read by M05, not used by any check of M08 (§ 11); this draft does not define them a second time |
| `alert_low`, `alert_high` | DecimalField(20, 6), null | W, absolute bounds in the analyte's unit; `low <= high` |
| `threshold_note` | TextField, blank | a relative threshold in the source's words; shown, never evaluated (M08-Q22) |

`source_quote` is required when any of the numeric fields is set.

**`DoseLimit(KnowledgeRow)`**

| Field | Type | Rule |
|---|---|---|
| `substance` | FK `substances.Substance`, PROTECT | |
| `kind` | `usual_therapeutic` \| `tolerable_upper_limit` \| `max_reported` | the three comparisons of the spec |
| `value` | DecimalField(30, 10) | greater than zero; `source_quote` always required |
| `unit` | FK `terminology.Unit`, PROTECT | the unit of the source |
| `basis` | `absolute` \| `per_body_weight` | |
| `period` | `administration` \| `day` \| `week` | as the source states it |
| `route` | CharField, blank, one of `ROUTES` (`backend/protocols/facets.py:20-29`) | blank covers any route |
| `sex` | CharField(1), null (`accounts.Sex`) | null covers all |
| `age_min_years`, `age_max_years` | PositiveSmallIntegerField, null | min below max; same meaning as `StratifiedRange` (`backend/terminology/models.py:139-158`) |
| `applies_to` | CharField(300) | the population or condition in the source's words; shown to the user |

**`Interaction(KnowledgeRow)`**

| Field | Type | Rule |
|---|---|---|
| `substance_a`, `substance_b` | FK `substances.Substance`, PROTECT | check constraint `substance_a_id < substance_b_id` (one row per unordered pair and key) |
| `effect` | TextField | what the source says may happen, in plain words |
| `source_severity` | CharField(100), blank | the source's own severity word, unchanged |
| `evidence_level` | `controlled_trial` \| `observational` \| `n_of_1` \| `anecdote` \| `not_determinable` | D15 |
| `grade_text` | CharField(200), blank | the source's own grading words |

**Analyte thresholds** stay in `terminology.SafetyThreshold` (M01). A threshold has no proposal state of its own: a proposal of kind `safety_threshold` creates the row on approval; a withdrawal deletes the row after its content is written to `CurationEvent`. Alerts keep a copy of the bounds they used.

### 3.2 Curation

**`Proposal`** — never read by a check.

| Field | Type | Rule |
|---|---|---|
| `kind` | `safety_rule` \| `dose_limit` \| `interaction` \| `safety_threshold` | |
| `payload` | JSONField | the proposed content, wide and unvalidated |
| `notes` | TextField, blank | |
| `claimed_sources` | JSONField (list of text) | citations as proposed; not trusted |
| `origin` | `curator` \| `community` \| `llm` | |
| `ai_model`, `ai_run`, `ai_generated_on` | CharField(200), CharField(200), DateField null | required together when `origin = llm`, else empty |
| `proposed_by` | FK user, SET_NULL, null | null for an imported batch |
| `status` | `open` \| `approved` \| `rejected` | |
| `decided_by`, `decided_by_name`, `decided_at`, `decision_reason` | | all set when not `open`; a reason is required to reject |
| `created_at` | DateTimeField | |

Check constraints: `status = open` exactly when `decided_at` is null; AI fields all or none.

**`CurationEvent`** (immutable, append-only): `at`, `actor` (SET_NULL), `actor_name`, `action` (`approved` \| `rejected` \| `withdrawn` \| `superseded` \| `seed_loaded`), `kind`, `row_key`, `row_revision`, `content` (JSON copy of the row). It is the audit trail of the knowledge base.

Permission: `safety.curate`, a model permission given by an administrator. Staff without it cannot approve (M08-Q5).

### 3.3 Records of a user

**`ActivationGateRecord`** (immutable; `ImmutableModel`)

| Field | Type | Rule |
|---|---|---|
| `protocol` | FK `protocols.Protocol`, CASCADE | |
| `version` | FK `protocols.ProtocolVersion`, CASCADE | the version this pass created |
| `actor` | FK user, SET_NULL, null | |
| `created_at` | DateTimeField | equal to the version's `created_at` |
| `path` | `activation` \| `resume` \| `edit` \| `already_running` | |
| `check` | JSONField | the full check content (§ 4.2) |
| `check_hash` | CharField(64) | SHA-256 of the canonical JSON, as `intervention_hash` does (`backend/demo/models.py:14-17`) |
| `statements` | JSONField | list of `{key, params, text_en}` accepted |
| `locale` | CharField(10) | the language the statements were shown in |
| `heightened` | FK `protocols.ActivationAcknowledgment`, CASCADE, null | the M03 row, when one was written |

**`SafetyAlert`**

| Field | Type | Rule |
|---|---|---|
| `owner` | FK user, CASCADE | |
| `kind` | `critical_value` \| `interaction` \| `dose` \| `baseline_missing` \| `not_checked` | |
| `attention` | `urgent` \| `important` \| `info` | fixed by `kind` in code; an ordering for the page, not a clinical grade |
| `fingerprint` | CharField(64) | unique with `owner`; § 4.6 |
| `status` | `open` \| `acknowledged` \| `closed` | only forward |
| `opened_at`, `acknowledged_at`, `acknowledged_by`, `closed_at` | | consistent with `status` (check constraints) |
| `closed_reason` | `result_retracted` \| `result_deleted` \| `newer_result_inside` \| `knowledge_withdrawn` \| `no_longer_active` \| `baseline_recorded` \| `now_checked` \| blank | blank unless closed |
| `message_key`, `message_params` | CharField(60), JSONField | § 9 |
| `evidence` | JSONField | ids and a copy of the rows, values, units and sources compared |
| `result` | FK `core.LabResult`, SET_NULL, null | for `critical_value` |
| `measurement` | FK `core.Measurement`, SET_NULL, null | for a self-tracked value |
| `protocol` | FK `protocols.Protocol`, SET_NULL, null | when the finding belongs to one protocol |

There is no delete route. Attention by kind: `critical_value` is `urgent`; `interaction`, `dose` and `baseline_missing` are `important`; `not_checked` is `info`.

**`Escalation`**: `owner` (CASCADE), `alert` (FK, CASCADE, null, unique when set), `trigger` (`automatic` \| `user`), `created_at`, `sheet_status` (`pending` \| `ready` \| `unavailable`), `sheet_ref` (CharField(200), blank; an opaque reference given by M09), `message_key`.

### 3.4 Indexes
`SafetyAlert(owner, status)`; `SafetyRule(substance, status)`; `DoseLimit(substance, status)`; `Interaction(substance_a, status)` and `(substance_b, status)`; `ActivationGateRecord(protocol)`.

## 4. Checks (pure functions unless stated)

### 4.1 Resolution (`safety/resolution.py`)
Input: a protocol snapshot. Output per item (`interventions[i]`): `resolved` with the substance and how (`item_link` when the item carries a `substance_id` that exists, else `synonym` or `catalog_name`), or `not_recognised`, or `ambiguous`; and, for an item with a `product_id` of the owner, one entry per declared ingredient (`product_ingredient`). Coverage per substance: `reviewed` when at least one live rule, limit or interaction names it, else `no_reviewed_row`. One query per table. A new read-only function in `backend/substances/synonyms.py` exposes the classification of `_classify` (`:95-117`) without the queue write.

### 4.2 Gate (`safety/gate.py`)
`build_check(owner, protocol, new_snapshot, path)` assembles: resolution, required baseline with the value used or the reason it is missing (`no_value`, `undated`, `after_start`, `disputed`, `retracted`, `too_old`), inherited markers, dose findings and sums, interaction warnings (including pairs with substances of the owner's other active protocols), items not checked, and the statements due. Statements:

| Key | Due when |
|---|---|
| `standard` | every activation and resume |
| `fork` | the protocol has a source; names the source protocol and version |
| `already_running` | the already-running path; names `in_effect_since` and each missing baseline marker |
| `heightened` | as today (`backend/protocols/services.py:194-227`), text unchanged (Q129) |
| `dose_confirmation` | one per item or sum at `above_upper_limit` or `potentially_toxic` |
| `not_checked` | one, naming every item not checked |

`can_activate` is false while a baseline marker is missing (except on the already-running path). The hash covers everything above and nothing else (no generation time). In `services.edit`, when the new state is `active` and either the old state is not `active` or the edit adds a substance or a finding:

1. build the check; if a blocker exists, answer `400` with `code: baseline_missing` and the missing markers;
2. if statements are due and `acknowledge` is not true, answer `400` with `code: acknowledgment_required` (the existing `acknowledge` message is kept in the body);
3. if the `check_hash` sent differs from the computed one, answer `409` with `code: check_changed`;
4. create the version as today, then the gate record, in the same transaction; queue the names that did not resolve; reconcile the owner's alerts.

For an edit of an active protocol only what the edit adds is due, as the heightened rule already does (`backend/protocols/services.py:209-215`).

Every refusal of steps 1 to 3 carries the current check in its body. This matters for two requests whose content the server has not seen before: a versioned edit of an active protocol, and `POST /api/protocols/` with `already_running` (no protocol exists yet, so the check has no protocol id and the whole request is rolled back, as today). In both, the first request is refused with the check, the page shows it, and the same body is sent again with `acknowledge: true` and the hash: the pattern the acknowledgment already follows (Q1970). For a draft the content is stored, so the page reads the check with `GET` before any request.

Dates: a baseline value must be dated on or before the day the substance starts under this protocol. That is the day of the request for an activation, a resume or an edit, and `in_effect_since` for the already-running path; so a value measured after the start is a monitoring value and not a baseline. The `baseline_missing` finding of an already-running protocol is closed when an older report is added later (the backfill the protocols spec invites, `openspec/specs/protocols/spec.md:27-30`).

### 4.3 Inherited markers (`safety/markers.py`)
For each active version of the owner: resolved substances → live rules → one marker per analyte, with every reason (substance, rule, source; or product and ingredient). A paused protocol's markers are returned with `state: paused`. For a draft the same function is called on the draft content. M05 calls this selector for the "safety-rule markers of active substances" term of the panel. `proposed_measures(protocol)` returns the markers whose LOINC code is not yet in the protocol's `measures`, for the accept-all or reject-all block.

### 4.4 Dose (`safety/dose.py`, `safety/frequency.py`)
Amount on each period, by Decimal arithmetic on what the user entered:

- per administration: the entered amount;
- per day: the amount times the administrations on a day it is taken;
- per week: the amount times the administrations per day times the highest number of administration days in any seven consecutive days (all seven for daily, the number of listed days for days-of-week, the rounded-up quotient of seven by the interval for an interval).

A row applies when its basis equals the item's, its route is blank or equal to the item's, its sex and age band cover the profile (an unknown sex or age matches only rows without that stratum, as `Subject` does, `backend/terminology/selectors.py:12-51`), and its period can be computed. Units: equal UCUM strings after a strip (the precedent of Q158), or one stored direct `UnitConversion` with no analyte (`backend/terminology/models.py:68-93`), never an inverse or a chain (Q81). Result: `level` (`none`, `outside_common_use`, `above_upper_limit`, `potentially_toxic`, `not_checked`), every comparison made (row, value, unit, period, `applies_to`, source, the amount compared, exceeded or not), and every reason a comparison was not made (`not_recognised`, `no_limit_row`, `unit_not_comparable`, `frequency_not_typed`, `per_body_weight`, `no_amount`). A level of `none` is reported only when at least one comparison was made; the message then says which limits were compared, never "safe".

Sums: label totals per day from `ingredient_totals` plus typed items of the same substance whose per-day amount is computable in the same unit; each contribution is named; the rest are listed as left out.

### 4.5 Interactions (`safety/interactions.py`)
Set of resolved substances of all active versions (plus the draft about to activate); one query for live rows whose two substances are both in the set; one finding per row, naming the items and protocols on each side. A regimen of more than a hundred items stays one query (`openspec/specs/pills-management/spec.md:40-46`).

### 4.6 Critical values and reconcile (`safety/critical.py`, `safety/alerts.py`)
`evaluate_result(result)`: comparison value from `comparison_value` (`backend/core/result_ranges.py:37-47`); thresholds = live `SafetyThreshold` rows of the analyte plus alert bounds of live rules of the owner's active substances; a crossing gives a finding; no comparison value gives a `not_checked` note on the result. Retracted results give nothing. A `Measurement` is evaluated the same way with its own value and unit.

`reconcile(owner)`: compute all findings (critical values of the owner's results that are not retracted, interactions, dose findings and missing baselines of active versions, items not checked), each with a fingerprint: SHA-256 of the kind, the subject ids (result id; or substance ids and the earliest version from which both are active without a break; or protocol and item content) and the knowledge row keys and revisions. Open an alert for a fingerprint with no record; close, with the reason, an open or acknowledged alert whose fingerprint is gone. A `dose` finding confirmed at the gate is created already `acknowledged`, with the gate time. Called in the transaction of: a protocol version or state change, a result stored, changed or re-validated, a report deleted, a product ingredient changed. Queued as a job (`safety.reevaluate_user`) for each user a knowledge change can affect (`safety.reevaluate_for_row`). Job payloads hold identifiers only (Q1527).

### 4.7 Escalation (`safety/escalation.py`)
On a new `critical_value` alert: create the escalation, enqueue `safety.prepare_sheet`. The handler calls `prepare_sheet(owner_id, escalation_id)`, the seam to M09, and stores the reference or `unavailable`. It is safe to run twice: an escalation that is `ready` is left alone.

## 5. API

Contract: `openspec/contracts/m08/api.json` (OpenAPI 3.1 as JSON, Q1570); tests `backend/tests/test_contract_m08.py` compare the contract with `backend/safety/urls.py` in both directions, as the M00 to M04 tests do (`docs/CONTRACTS.md`). All routes need a signed-in user; another user's record is `404`. Writes from a browser session need the CSRF token (`403` without it).

| # | Route | Purpose | Statuses |
|---|---|---|---|
| 1 | `GET /api/safety/protocols/{id}/check/` | the gate check for the next allowed move to `active` (`?target=active`), with `check_hash` | 200, 400 (no such move from this state), 401, 404 |
| 2 | `GET /api/safety/protocols/{id}/proposed-measures/` | safety markers not yet in `measures` | 200, 401, 404 |
| 3 | `POST /api/safety/dose-check/` | stateless check of one typed dose `{name, amount, unit, basis, route, frequency}`; writes nothing, queues nothing | 200, 400, 401, 429 |
| 4 | `GET /api/safety/markers/` | inherited markers (`?protocol=` for one protocol, drafts included) | 200, 401, 404 |
| 5 | `GET /api/safety/alerts/` | paged; `?status=current` (open and acknowledged, default), `closed`, `all`; `?report=` | 200, 400, 401, 404 (page) |
| 6 | `GET /api/safety/alerts/{id}/` | one alert with evidence and escalation | 200, 401, 404 |
| 7 | `POST /api/safety/alerts/{id}/acknowledge/` | no body | 200, 400 (closed), 401, 403, 404 |
| 8 | `POST /api/safety/escalations/` | `{alert}` or `{}` | 201, 200 (exists for that alert), 400, 401, 403, 404 |
| 9 | `GET /api/safety/escalations/{id}/` | state of the prepared sheet | 200, 401, 404 |
| 10 | `GET /api/safety/gate-records/` | the owner's log, paged | 200, 401, 404 (page) |
| 11 | `GET /api/safety/summary/` | counts, current alerts, markers and items not checked in one read; also what M09 embeds | 200, 401 |
| 12 | `GET /api/safety/kb/substances/{id}/` | live rules, limits and interactions of one substance, with sources | 200, 401, 404 |
| 13 | `GET /api/safety/curation/proposals/` | `?status=` | 200, 401, 403 |
| 14 | `POST /api/safety/curation/proposals/` | a curator's or a member's proposal | 201, 400, 401, 403 |
| 15 | `GET /api/safety/curation/proposals/{id}/` | | 200, 401, 403, 404 |
| 16 | `POST /api/safety/curation/proposals/{id}/approve/` | body: the typed content, source, locator, quote | 200, 400 (missing or invalid field; own proposal), 401, 403, 404, 409 (already decided) |
| 17 | `POST /api/safety/curation/proposals/{id}/reject/` | `{reason}` | 200, 400, 401, 403, 404, 409 |
| 18 | `POST /api/safety/curation/rows/{kind}/{id}/withdraw/` | `{reason}` | 200, 400, 401, 403, 404, 409 (already withdrawn) |

Changed routes of the M03 contract (`openspec/contracts/m03/api.json`): `PATCH /api/protocols/{id}/` and `POST /api/protocols/` accept `check_hash` (text) and `locale` (`en`, `it`, `zh`; anything else is a `400`); a `400` may carry `code` (`baseline_missing`, `acknowledgment_required`), `missing_markers` and `check`; a `409` with `code: check_changed` and `check` is added.

Throttles: scoped and configurable like the existing ones; `safety_dose_check` starts from the rate of the substance resolve route (Q125). The rates are code parameters, not measured.

Contract notes:

- **Mappings.** Every schema states `x-mapping: none`. The repository states a FHIR and an OMOP mapping only for a stored lab result and a tracked intervention (`docs/fhir/lab-report-mapping.md`, `docs/omop/measurement-mapping.md`, `docs/omop/drug-exposure-mapping.md`), none for a rule, a limit, an alert or an acknowledgment, and none is guessed (the rule of Q1621). Candidates to study are listed in M08-Q24; FHIR stays learn-from only until Q55.
- **Coded fields.** `loinc_code` carries `x-code-system: http://loinc.org` and unit fields `http://unitsofmeasure.org`, the two constants of `backend/core/fhir.py:19-20` (`docs/CONTRACTS.md`, notes on M01). A substance is an id of this instance with its name; its external codes are read through the M03 routes. `evidence_level`, `kind`, `status`, `attention` and `closed_reason` are local closed lists, not marked as coded.
- **Numbers** are exact decimal strings, as elsewhere in the API.
- **Messages** are `{key, params, text}`: `text` is the English sentence built by the server; pages translate by `key`.

## 6. Pages and flows

All pages are static (no route with a parameter; an id travels in the query string), use `frontend/src/lib/safety.ts`, and are added to the mobile gate routes (`frontend/e2e/routes.json`) and to `/more`.

- **`/safety`** — three headed lists: alerts (urgent first; each with its level in words and an icon, date and one sentence), inherited markers (analyte name, why, source, baseline state, paused or not), items not checked (item and reason); then the gate records (date, protocol, statements accepted). A button "Consult a physician" starts an escalation. Empty states say what the page would show and why it is empty; with an empty knowledge base the page says that no reviewed safety information is stored yet.
- **`/safety/alert?id=`** — the value and unit, each threshold or row with its source link, locator and quoted text in a `<details>`, one sentence per number saying what kind of number it is, "what this check is and is not", the escalation text and the state of the sheet (preparing, ready with a link, could not be prepared), and "I have seen this".
- **Protocol detail (`ProtocolDetail.tsx`)** — a "Safety" section: per item its resolution and dose level or "not checked"; inherited markers; interactions; for a draft, the proposed safety measures with "Add all" and "Add none".
- **State control (`ProtocolStateChange.tsx`, `ProtocolReasonAck.tsx`)** — choosing "active" loads the check and shows the gate: the baseline checklist (recorded with value and date, or missing with a link to `/labs/new` and the reason), warnings, then one checkbox per statement in a `fieldset`. The button sends `state`, `reason`, `acknowledge: true`, `check_hash` and `locale` only when every box is ticked. A `409` reloads the check, clears the ticks and says what changed. This replaces the present rule that the checkbox appears only after a `400` (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:151`): for a state move the statements are now known before the request. The versioned edit form (`ProtocolVersionedEdit.tsx`) keeps the two-step pattern: a refusal brings the check, the same panel shows it, and the edit is sent again with the hash.
- **Builder (`ProtocolForm.tsx`)** — on leaving the amount, unit or name field, one dose-check call; the note is a polite status linked to the field with `aria-describedby`.
- **Today (`frontend/src/app/today/`)** — a line at the top when an urgent alert is open, linking to it.
- **Lab report page (`ResultRanges.tsx`)** — after the ranges, a link to the alert of a result that has one (`GET /api/safety/alerts/?report=`); no change to the M02 routes.
- **`/safety/kb`** — pick a substance; its live rows in three tables turned into lists on a phone.
- **`/safety/curation`** — open proposals; a form per kind for approval; reject with a reason; withdraw with a reason and a confirm step.

Main flow, a beginner copies a protocol: fork (existing) → the draft opens with the Safety section → "active" shows the gate with two markers missing → the user enters them on `/labs/new` → back on the protocol the checklist is complete → the user ticks the statements → the protocol is active, the record is on `/safety`.

## 7. Migration and compatibility

- **New tables only**, in `backend/safety/migrations/0001`. No column is added to `protocols`, `substances`, `core` or `terminology`. Nothing is seeded.
- **Behaviour change.** Every activation now needs `acknowledge: true` and the `check_hash`, because the `standard` statement is always due. Twelve test files mention an active state or the already-running import today and must be read by the task that wires the gate (g2): `backend/tests/test_protocols.py`, `test_protocol_fork.py`, `test_protocol_posology.py`, `test_protocol_products.py`, `test_protocol_publication.py`, `test_protocols_omop.py`, `test_contract_m03_protocols.py`, `test_contract_m04.py`, `test_daily_intake_schedule.py`, `test_intake_events.py`, `test_intake_export.py`, `test_today_api.py`. Those that activate through the service or the API without the acknowledgment get a shared test helper that reads the check and accepts it; those that build an active row directly do not pass the gate and stay as they are. The M03 contract and `docs/api-protocols.md` change in the same task. The heightened statement text and the `ActivationAcknowledgment` rows do not change.
- **Protocols already active on the day of deploy** get no gate record and are not paused. A one-off job reconciles every user, so their missing baselines appear as open findings (M08-Q26). Their next resume or added substance passes the gate.
- **Pre-M08 acknowledgments** stay in `ActivationAcknowledgment`; the gate-record list also returns them, marked "before the safety gate".
- **Frontend.** The M03 requirement text about when the checkbox appears is superseded by "Safety pages for the owner" in this delta; the M03 tests of `ProtocolReasonAck` change in the same task.
- **Rollback.** The gate call sits behind one function; removing the call restores the M03 behaviour, and the new tables can stay unread.

## 8. Accessibility (WCAG 2.2 AA)

- Level and status are never colour alone: a word and an icon with a text alternative (1.4.1); contrast as the existing design tokens.
- A newly raised urgent alert in the current page uses `role="alert"` once; every other update is a polite status region; focus moves to the message after an action, as the M03 pages do (4.1.3, 2.4.3).
- The gate is a `fieldset` with a legend; each statement is the label of its checkbox; errors are linked with `aria-describedby` and the first invalid field is focused (3.3.1, 3.3.3).
- No time limit on reading or accepting a statement (2.2.1). Accepting is reversible only by pausing the protocol, so the gate is a confirm step in the sense of 3.3.4: the summary of what is accepted is shown before the button.
- Targets at least 24 by 24 CSS px, no horizontal scroll at 320 px, and no sticky element covering the focused control: checked by the mobile gate (`docs/mobile-gate.md`) (2.5.8, 1.4.10, 2.4.11).
- Help in the same place on every safety surface: a link "What this check is and is not" (3.2.6). The checklist carries the values already recorded, so nothing is typed twice (3.3.7).
- Tables of limits become definition lists on a phone; `<details>` for sources is reachable by keyboard.
- Plain language first: every number has one sentence saying what kind of number it is (`docs/ROADMAP.md:14-15`).

## 9. Internationalisation

- Message keys with values; English text in `backend/safety/statements.py`; translations in `frontend/src/lib/i18n.ts`. Statements a user accepts are translated to Italian and Chinese in this change and are not allowed to fall back to English; other text may fall back, as on the existing pages. The record keeps key, values, language and English text (M08-Q16; answers Q129's open point for these statements).
- Curated text (`rationale`, `effect`, `applies_to`, the quote) is shown in its own language inside an element with that `lang` (3.1.2).
- Numbers: the API's exact decimal string with its unit, without grouping and with a point as decimal separator in every language, because "100,000" and "100.000" read differently in English and Italian (M08-Q27). Dates use the locale.
- Analyte names come from the LOINC consumer names and linguistic variants already imported (it-IT, zh-CN; Q52), with the LOINC code beside them.

## 10. Privacy and consent

- Alerts, gate records, acknowledgments, dose findings and escalations are health data of one person. They are owner-only, are in no public view and no public protocol payload (`backend/protocols/publication.py:156-176` is unchanged), and are deleted with the account. Whether a de-identified form is ever open data is for M12 (M08-Q19).
- The doctor sheet is prepared privately. A public link exists only after the owner shares it (M09).
- The acknowledgment is a record of an informed choice. It is not a consent to data processing and is kept apart from the consent model of M12.
- The knowledge base holds no personal data except the public name of the curator who approved a row, kept after that account is erased; curators agree to this when they receive the permission (M08-Q5).
- Job payloads, logs and error texts hold identifiers, never a value or a substance name.
- The wording of statements and alerts needs the legal review the project spec asks for before public launch (`docs/hackingbiology-project-spec.md:266`); it is a process step and a question (M08-Q16), not code.

## 11. Seams with other modules

| Module | Seam | Default if the other side differs |
|---|---|---|
| M05 measurement planning | one `SafetyRule` table for both modules; M05 uses its monitoring fields (interval per phase) and owns scheduling, pooling, Overdue and the Safety Core list; M08 uses the baseline and alert fields and owns the review rules of the row | the M05 draft creates the table in `substances`; the place and the review columns are settled before either is built (M08-Q29, M08-Q31) |
| M05 daily log | the typed keys `substance_id` and `cadence` on an intervention feed `safety.resolution` and `safety.frequency` | an item without them is resolved by name, and only the four closed words type a frequency (M08-Q14) |
| M07 evidence and narration | a proposal may cite an evidence review; M07 or a later change produces proposal files; it may narrate an alert in words later | M08 imports a file and shows fixed templates |
| M09 dashboards and doctor view | M08 fills the ports `safety_markers(user)` (§ 4.3) and `open_alerts(user)` (§ 4.6) declared in the M09 draft; M09 stores the private sheet snapshot that `prepare_sheet` asks for | the stub answers in demo mode only; outside it the escalation says the sheet could not be prepared (M08-Q18) |
| M10 genomics | may add pharmacogenomic context to a finding | not read |
| M11 delegation | who may accept the statements | only the person who takes the substances (M08-Q20) |
| M12 community and open data | the informed-decision panel can call the same pure checks on a public version; the knowledge base is part of the open snapshot | not built here |

## 12. Test and demo data policy

- **Tests use synthetic knowledge.** Substances named "Test substance A", analytes with test-only codes (as the M02 tests do, Q79) and limits in a test-only unit. A test never pairs a real substance name with a made-up limit, so no test file can be read as a source.
- **The verbatim scenario "The extra zero"** has two tests: the mechanism on synthetic rows (an entered amount above a synthetic maximum is flagged and asks for confirmation), and a seed-dependent test that enters the three examples of `openspec/specs/safety-guardrails/spec.md:36-38` and is skipped, with the reason, until cited limit rows for those three substances exist.
- **Each scenario test is tagged** `# scenario: safety-guardrails::<slug>`, the slugs of `docs/TRACEABILITY.md:385-396` and those of the new scenarios.
- **Demo.** The loader runs the real code: it loads the cited seed rows, then the personas (x05), then activates what the persona file says is active through `protocols.services` (so through the gate), then reconciles. The mapping of features to personas is in `tasks.md` (group K). No persona value and no knowledge value is typed for the demo; a feature that nothing triggers is reported (M08-Q21).

## 13. Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| Empty or thin knowledge base | the gate passes with only statements; false reassurance | "not checked" everywhere, statement naming unchecked items, a coverage figure on `/safety/kb`, a launch criterion to decide (M08-Q30) |
| A wrong or misquoted number | harm and liability | quote and locator on every number, second curator, immutable revisions, withdrawal that closes alerts, AI origin visible |
| Medical-device qualification | alerts compare a person's value with a threshold | fixed wording, cited thresholds, no advice, legal review before public launch (M08-Q16) |
| Alert and acknowledgment fatigue | people stop reading | one statement per kind, lowest dose level not confirmed, no repeated alert for the same fingerprint |
| Free-text items | many items not recognised | resolution by catalog name, queue on leaving Draft, re-evaluation when a name is reviewed |
| Units and frequency | many "not checked" results; a migrated database has no `Unit` row (Q1395) | each reason shown; depends on the unit seed and on M05 typing the cadence |
| Parallel drafts of M05, M07, M09 | seams may not meet | § 11 states the defaults; first task of group A compares the drafts |
| Critical alert seen late | in-app only | Today line; channel question (M08-Q25) |
| SQLite, one writer | reconcile inside a write lengthens it | reconcile reads only the owner's rows; bulk work goes to jobs |
| No demo dataset yet | the walkthrough cannot show the features | group K is blocked on x05 b3a2 and on the first cited rows; said in `tasks.md` |
| The already-running path used to skip the baseline | a beginner declares a past start date | the statement names the declared date and each missing marker; the gap stays visible as an open finding |
