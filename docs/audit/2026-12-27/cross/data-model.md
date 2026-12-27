# Cross-cutting review: data model (2026-12-27)

Status: complete for the code present on 2026-12-27 (findings F1 to F41). See "Not checked" for limits.

Scope: every Django model and migration under `backend/` (apps `accounts`, `core`, `terminology`,
`substances`, `protocols`, `jobs`, `demo`; 7 model files, 48 migrations), with the services that
write them. Topics: database-level constraints, nullability, indexes, cascade and erasure
behaviour, decimal and unit storage, provenance fields, SQLite/PostgreSQL portability, mapping to
FHIR and OMOP.

Method: static reading only (read-only shell equivalents of Read, Grep and Glob). No test, build,
migration, server, database or git command of the project was run. Finding F6 rests on IEEE-754
arithmetic, F11 on decimal rounding, and F33 on how SQLite itself treats `LIKE`, `REGEXP`,
`INSERT OR IGNORE` and column lengths. Those facts were confirmed with standalone calculations
(plain Python floats and decimals, and throwaway SQLite tables holding only the expression in
question; no project code, file or database involved).
Statements about Django are taken from the installed Django 5.2.20 source; statements about FHIR R4
and OMOP CDM that are not quoted from a repository file are marked "(standard, not in the
repository)".

Security: items with a plausible abuse path are not written here. They are in the private audit
folder, file `x-data-model.security.md` (S1 to S8). Where a public finding has a private part, it says so.

Severity scale: high = wrong or lost data in normal use, or a frozen criterion of `docs/ROADMAP.md`
not met by the stored data; medium = an integrity rule enforced only in Python, a defect on a
plausible path, or a design gap that gets more expensive with every stored row; low = hardening,
consistency, documentation.

## Summary

| Id | Severity | Title |
|---|---|---|
| F1 | high | Protocol interventions are not linked to the substance catalog and carry no code |
| F2 | medium | Protocol content is schemaless JSON; measures and products have no referential integrity |
| F3 | medium | Interventions have no stable identity |
| F4 | medium | A protocol version has no effective date |
| F5 | medium | `uniq_conversion` is never created on SQLite |
| F6 | medium | The macro-split CHECK compares floats on SQLite and rejects valid plans |
| F7 | medium | Safety thresholds and ranges have no uniqueness; a duplicate switches the comparison off |
| F8 | medium | `aggregation_eligible` ignores unit and date, and nothing ties the flag to its inputs |
| F9 | low | Rules and uniqueness enforced only in Python |
| F10 | low | Copied columns without a guard |
| F11 | medium | The normalised value is not checked against its column; it can be stored rounded |
| F12 | medium | A normalised value does not record the factor it was computed with |
| F13 | medium | No date-only collection time; get-based dates live in a side table |
| F14 | low | Eight unit columns, four length limits, one foreign key |
| F15 | low | Decimal output details |
| F16 | low | No user time zone; the server's UTC date is used as "today" |
| F17 | medium | Actor foreign keys cascade: erasing an actor deletes other users' history or blocks the erasure |
| F18 | medium | Profile has one visibility flag; two public identifiers and two public flags |
| F19 | low | Dates have no bounds at database level |
| F20 | medium | Erasure is all-or-nothing, and some data stays after it |
| F21 | medium | Erasing a reviewer un-reviews every synonym they approved |
| F22 | low | Cascade rules on curated reference data are inconsistent |
| F23 | low | Retained files: default folder outside the data directory, orphan files, backup of a WAL database |
| F24 | medium | Provenance is modelled in three ways; edits of reference data and of validation states leave no trace |
| F25 | medium | Nutrition plan, exercise profile and products are overwritten while other records refer to them |
| F26 | low | A repeated import is not detected |
| F27 | medium | The analyte registry is not linked to the LOINC table and has no supported loading path |
| F28 | medium | A lab result cannot hold a comparator, the printed reference interval, a qualitative value or an uncertainty |
| F29 | medium | No subject identifier for exports; export ids come from local keys |
| F30 | medium | The validation state has no export mapping: FHIR exports retracted results, OMOP drops them |
| F31 | low | FHIR export can pair a LOINC code with a unit of another property |
| F32 | low | Internal value lists do not follow FHIR value sets; no place for OMOP concept ids |
| F33 | low | CHECK constraints and lookups that behave differently on the two engines |
| F34 | low | Missing composite indexes on the daily-log read paths |
| F35 | low | Unused stub tables, demo code in the write path, stale documents |
| F36 | low | E-mail uniqueness is case-sensitive; social handles are not unique per platform |
| F37 | low | Jobs table: no state constraint, no retention, references without foreign keys |
| F38 | medium | Laboratory and method are free text in five tables; there is no laboratory record |
| F39 | low | An imported result does not point to its place in the original file |
| F40 | low | The user table stores first and last name from third-party sign-in, and nothing uses them |
| F41 | low | "Unknown" is NULL in some text columns and an empty string in others |

1 high, 21 medium, 19 low. F38 to F41 were added on a second pass and are numbered after the others so that earlier ids stay stable.

## What is sound

- Reference rows cannot lose their source: `SourcedModel` makes `source` NOT NULL and every foreign key to `Source` and `Unit` is `PROTECT` (`backend/terminology/models.py:33-44`).
- Decimals are handled with care: amounts are strings in JSON, no stored value is accepted as a JSON float, and most write paths refuse a value SQLite would round (`backend/core/decimal_storage.py:22-26`, `backend/core/models.py:377-420`).
- The M04 models carry real CHECK constraints (state, actor and time together; known names; amount needs a unit), with tests that the database itself refuses bad rows (`backend/protocols/models.py:239-264`, `backend/tests/test_intake_events.py:120-130`).
- Versions and change events are insert-only at ORM level, including a forced INSERT (`backend/protocols/models.py:27-47`).
- Owner erasure is tested for labs, retained files, publications, forks, intake events, therapies, nutrition and exercise (`backend/tests/test_account_erasure.py:112-146`, `backend/tests/test_protocol_fork.py:213-225`).
- PostgreSQL-only code is confined to the search adapter and guarded by a gate (`docs/portability-gate.md:3-7`).

## Findings

### A. Coding and identity of what people take

### x-data-model-F1 — Protocol interventions are not linked to the substance catalog and carry no code

- Severity: high
- Evidence: `backend/protocols/facets.py:2-3` ("Names and units are kept as entered (no catalog or UCUM lookup until M03 TG-a/TG-b)") and `:164-173` (an intervention is `name`, `amount`, `unit`, `schedule` as text); `backend/protocols/services.py:169-179` (the only reference checked at write is `product_id`); `backend/demo/load.py:327-344` (the loader resolves a therapy to exactly one catalog substance, then stores only its name string); `backend/protocols/omop.py:91-92` and `backend/protocols/intake_export.py:64` (exports can only write the name as text); `docs/omop/drug-exposure-mapping.md:14,58`; `backend/protocols/models.py:279-288` (`IntakeConstraint` is keyed by `Substance`, which an intervention never names); `openspec/specs/interventions-and-catalog/spec.md:9-20`; `openspec/specs/data-standards-and-typing/spec.md:17-23`; `docs/ROADMAP.md:10-13`.
- Why it matters: the substance catalog exists (`Substance`, `SubstanceCode`, synonyms, review queue), but the record of what a person takes never points to it. The main spec says every substance SHALL resolve to external identifiers and that an unresolved entry is marked ambiguous, "never left as silent free text". Today every stored intervention is exactly that. Consequences: no RxNorm, ATC, PubChem or UNII code can reach a FHIR or OMOP export; two users' "rapamycin" and "sirolimus" cannot be recognised as the same exposure; spacing rules and future safety rules, which are keyed by substance, cannot be applied to a protocol. Frozen criterion 2 (standards-coded database) is not met by the central record, and every protocol stored from now on will need a later resolution pass.
- Relation to the drafts of the same day (as read during this review; they may change): the M05 draft adds an optional `substance_id` key set by the owner and forbids linking by name (`docs/drafts/2026-12-27/m05-daily-log-measurement-planning/proposal.md:53,147`, `specs/measurement-planning/spec.md:160`), while the M08 draft resolves by name when the key is missing (`docs/drafts/2026-12-27/m08-safety-guardrails/design.md:62-64`). The two rules disagree, and an optional key leaves every unlinked item as free text with no "ambiguous" mark.
- Suggested fix: store a substance reference with each intervention at write time, through the existing resolver (`substances.synonyms.resolve_name`): the catalog id when resolved, otherwise the review item id and an `ambiguous` mark, always next to the name as entered. Prefer a relational child table per version (`version`, position, stable id, `substance` FK with `PROTECT` and null allowed, name as entered, amount as `DecimalField`, unit as entered plus optional `Unit` FK, route) and derive the JSON snapshot from it. Add a migration that tries to resolve existing names and queues the rest. Then write the codes into `medicationCodeableConcept.coding` and `drug_source_value`. Settle one resolution rule for M05 and M08 before either is built.

### x-data-model-F2 — Protocol content is schemaless JSON; measures and products have no referential integrity

- Severity: medium
- Evidence: `backend/protocols/models.py:91-94` (four `JSONField`s) and `:121` (`snapshot`); `backend/protocols/facets.py:214-225` (`loinc_code` of a measure is any text up to 500 characters, never compared with `Biomarker` or `LoincTerm`); `backend/protocols/facets.py:128-150` (`product_id` is an integer inside JSON); `backend/protocols/facets.py:204-211` (a cycle is `label`, `on_days`, `off_days`, not tied to an intervention); `backend/core/models.py:29-39` (`Intervention.cycle_schema`, unused); `backend/protocols/facets.py:172` (`schedule` is free text); `openspec/specs/domain-model/spec.md:17-23,38-52`; `docs/QUESTIONS.md:308` (Q109, a default).
- Why it matters: the shape of the product's main record is known only to Python validators, so the database cannot check, index or join it. A measure can name a LOINC code that does not exist in the registry. A cycle cannot say which intervention it belongs to, and the spec's example (a pulsed schedule that must not be flattened to free text) cannot be stored: the typed `Cadence` is stored for therapies and exercise, but a protocol intervention has only the free-text `schedule`, and the intake generator has to be given its cadence by the caller (`backend/protocols/intake.py:26-33`). The spec also asks for three independently versioned facets; the implementation versions one fused snapshot (a documented default, Q109, still open).
- Suggested fix: move interventions and measures to relational rows per version (see F1), with `measure.biomarker` as a foreign key; give each intervention an optional typed cadence and cycle (reuse `core.cadence`); keep goals as JSON. If the fused snapshot stays, record that decision in the domain-model spec so code and spec agree.

### x-data-model-F3 — Interventions have no stable identity

- Severity: medium
- Evidence: `backend/protocols/models.py:216-217` (`intervention_key` is the position in the snapshot, as text); `backend/protocols/intake_export.py:25-26` and `backend/protocols/daily_schedule.py:36`; `backend/protocols/publication.py:28-44` (withheld items are positional keys, carried over only when the item is unchanged at the same position); `backend/demo/models.py:31-33,49-50` (position plus a content hash); `backend/protocols/omop.py:43-66` (an exposure continues only while the whole item is equal); `docs/QUESTIONS.md:411` (Q160: "Should interventions get a stored id instead?").
- Why it matters: four mechanisms work around the missing id, each with its own rule. Any edit of any key (adding a route, linking a product, fixing a typo in the schedule) makes the item "new": the OMOP start date moves to the edit, intake events of the earlier version cannot be joined to the later one, and adherence for one substance is split across versions. Two identical items in one protocol cannot be told apart. The daily schedule lists every stored event of the day (`backend/protocols/daily_schedule.py:73`); nothing marks the pending events of a superseded version. The change log has the same weakness: lists are compared by position (`backend/protocols/diffing.py:17-30`, used at `backend/protocols/services.py:130`), so inserting or removing one item in the middle is recorded as a change of every item after it, and the stored events no longer say what the person actually changed.
- Suggested fix: give each intervention a UUID when it is created, keep it across versions and copy an "origin id" into forks. Key `IntakeEvent`, withheld items and demo provenance by it. Define exposure continuity on that id plus the dose fields only.

### x-data-model-F4 — A protocol version has no effective date

- Severity: medium
- Evidence: `backend/protocols/models.py:116-126` (`ProtocolVersion` has `created_at` only); `backend/protocols/services.py:133,142` (`created_at` is the server time of the save); `backend/protocols/omop.py:65-70` (that timestamp becomes `drug_exposure_start_date`); `docs/omop/drug-exposure-mapping.md:16`; `openspec/specs/protocols/spec.md:25-30,63-66`.
- Why it matters: the model stores when a change was recorded, not when it took effect. A dose changed on Friday and typed in on Monday is dated Monday. The spec invites backfilling "prior changes as history" for someone already on a protocol; that cannot be represented, because every version is dated now. "Measurements bind to the version in effect" then binds results to the wrong version whenever recording is late, which is the normal case. Only version 1 has an escape (`in_effect_since`). The M05 draft of the same day turns this into a requirement ("Each later version SHALL be in effect from the day it was created", `docs/drafts/2026-12-27/m05-daily-log-measurement-planning/specs/measurement-planning/spec.md:148`), so the daily log, the planner and the binding of measurements would all inherit it.
- Suggested fix: add `effective_from` (date) to `ProtocolVersion`, default the creation date, settable to an earlier date with the mandatory reason, never later than `created_at`. Use it for exposure dates and for binding measurements. Mark backfilled versions with the existing `history` value.

### B. Integrity at database level

### x-data-model-F5 — `uniq_conversion` is never created on SQLite

- Severity: medium (the consequence, a silently wrong factor, is severe; today the only writer is the seed loader, which upserts)
- Evidence: `backend/terminology/models.py:82-89` (`UniqueConstraint(..., name="uniq_conversion", nulls_distinct=False)`); `backend/terminology/migrations/0001_initial.py:111-118`; `backend/terminology/services.py:41-45` (`.first()` on the conversion queryset); `backend/terminology/seed/README.md:60` (the upsert relies on this natural key); `docs/portability-gate.md:5-7` (the gate does not look for `nulls_distinct`); `.github/workflows/ci.yml:47-52` (PostgreSQL 16 in CI).
- Why it matters: Django creates a `nulls_distinct` constraint only where the database supports it (PostgreSQL 15 and later). Elsewhere it prints system-check warning `models.W047` ("A constraint won't be created") and skips it (`_unique_supported` in the installed `django/db/backends/base/schema.py`). SQLite is the default database, so there `terminology_unitconversion` has no uniqueness at all, neither for analyte-specific rows nor for generic ones. The two CI jobs therefore test two different schemas. If a second row for the same unit pair is ever created (shell, a future admin page, a second loader), `normalize_value` takes the lowest id without any error, and every normalised value, range status and OMOP `value_as_number` computed from it is wrong. This breaks "fails loudly".
- Relation to the drafts of the same day: the M07 draft already forbids the pattern for this reason (`docs/drafts/2026-12-27/m07-evidence-layer-ai-narration/design.md:177`), while the M09 draft plans a new constraint that copies it (`docs/drafts/2026-12-27/m09-dashboards-doctor-view/design.md:401-402`).
- Suggested fix: replace it with two partial unique constraints that both engines support: `(from_unit, to_unit, biomarker)` where `biomarker` is not null, and `(from_unit, to_unit)` where it is null. Add a migration step that fails, naming the ids, if duplicates exist. Make `normalize_value` raise when more than one row matches. Extend `tools/portability/check.py` to refuse `nulls_distinct`, and fail CI on any `models.W04x` warning. Correct the M09 draft before it is built.

### x-data-model-F6 — The macro-split CHECK compares floats on SQLite and rejects valid plans

- Severity: medium
- Evidence: `backend/protocols/models.py:516-538` (`nutrition_plan_macros_sum_to_100`: `carbohydrate_percent = 100 - F("protein_percent") - F("fat_percent")`); `backend/protocols/migrations/0009_nutrition_plan_adherence.py:154-184`; `backend/protocols/nutrition.py:83-95,112-124` (exact `Decimal` sum, then `update_or_create`); `backend/protocols/therapy_views.py:32-36` (`_or_400` turns only `ValueError` into a 400); `backend/core/decimal_storage.py:4-6`; `backend/tests/test_nutrition_plan.py:95-112` (the only fractional split tested is 33.34 / 33.33 / 33.33).
- Why it matters: on SQLite the three percentages are stored as floating-point numbers, so the CHECK is evaluated in binary arithmetic. A split that adds up to exactly 100 in decimal can fail the equality. Arithmetic example (not a dietary value): carbohydrate 33.3, protein 33.3, fat 33.4 passes the Python check and is then refused by the database, because in doubles `100 - 33.3 - 33.4` is `33.300000000000004`. The tested split happens to be exact, which is why the suite is green. The `IntegrityError` is not caught, so the user gets a server error for a valid declaration; the same request succeeds on PostgreSQL.
- Suggested fix: do not test decimal equality inside a CHECK on SQLite. Either store the shares as integer hundredths and check `c + p + f = 10000` (exact on both engines), or relax the CHECK to a tolerance far below the two-decimal resolution and keep exactness in Python. Add a parametrised test with one-decimal splits on both databases.

### x-data-model-F7 — Safety thresholds and ranges have no uniqueness; a duplicate switches the comparison off

- Severity: medium
- Evidence: `backend/terminology/models.py:194-195` (`SafetyThreshold`: no constraint beyond the bounds) and `:139-191` (stratified ranges: no uniqueness over the strata); `backend/core/result_ranges.py:136-147` (two thresholds give `no_range` with reason `ambiguous_several_thresholds`); `backend/terminology/selectors.py:62-68` (a tie at the top returns `None`); `backend/terminology/admin.py:6` (staff add rows through the admin).
- Why it matters: "we never guess" is the right rule on read, but the write side allows the ambiguity to be created. A second safety threshold row for an analyte, or a second reference range with the same strata, makes the comparison disappear for every result of that analyte. For a safety threshold this means the unsafe value is shown with no flag, and nobody is told at the moment the duplicate row is saved.
- Suggested fix: add `UniqueConstraint(fields=["biomarker"])` to `SafetyThreshold` (or model the several thresholds that are intended, each with a named level). For reference ranges add a functional unique constraint over the strata, laboratory and method, with a fixed stand-in for NULL (expression indexes work on both engines), or store "all" as a non-null value. For optimal ranges several rows per analyte are intended (different populations or endpoints, Q49 at `docs/QUESTIONS.md:153`), so they need a stored selection rule or a "preferred" mark rather than uniqueness. Fail at write, not at read.

### x-data-model-F8 — `aggregation_eligible` ignores unit and date, and nothing ties the flag to its inputs

- Severity: medium
- Evidence: `backend/core/models.py:334,347-352` (eligible = laboratory and method and a confirmed state); `backend/core/models.py:354-359` (only the model keeps it in step); `backend/core/models.py:306-314` (`reported_unit_ref` is null when the unit is not a stored UCUM unit) and `:303` (`collected_at` nullable); `backend/core/lab_import.py:274-278` (a confirmed CSV row is stored `user_confirmed`); `openspec/specs/analytics-and-open-data/spec.md:43-44` ("only measurements carrying LOINC + UCUM + declared provenance"); `openspec/specs/data-standards-and-typing/spec.md:25-31`; `openspec/changes/m01-terminology-reference-data/specs/terminology-reference-data/spec.md:20-22` (an unknown unit is "never silently stored as free text").
- Why it matters: the flag is the stored contract for future aggregation and open data. A result whose unit string matches no stored unit, that has no normalised value and no collection date, is eligible as long as it has a laboratory, a method and a confirmed state. The research export requires UCUM coding. Also, the flag is a stored copy of a rule: a queryset `update()` of the state or of the laboratory leaves it stale, and the database does not object.
- Suggested fix: decide what the flag means. Either extend the rule (recognised unit, a collection date) or rename it to what it covers (provenance complete) and apply the other filters in the export query. Add a CHECK that states the implication, for example: eligible is false, or laboratory and method are non-empty and the state is one of the two confirmed states.

### x-data-model-F9 — Rules and uniqueness enforced only in Python

- Severity: low
- Evidence and why it matters: the later modules back their rules with CHECK constraints; the earlier ones rely on `save()` or on the view. Any path that skips them (`update()`, `bulk_create`, a data migration, the shell, a second client of the database) can store rows the application then misreads. One such path is already in use: staging was moved with `dumpdata`/`loaddata` (`openspec/changes/x04-self-contained-runtime/proposal.md:24`), and `loaddata` writes rows without calling any model `save()`.

| Table | Rule held only in Python | Evidence |
|---|---|---|
| `LabReport` | `origin` is `manual` or `import`; an import has a name | `backend/core/models.py:230,269-274` |
| `LabReport` | `original_file`, `original_sha256`, `original_size` are set together | `backend/core/models.py:235-242` |
| `LabResult` | `reported_unit` is not blank | `backend/core/models.py:306`, `backend/core/views.py:245-247` |
| `LabResult` | `validation_state` is one of the five names | `backend/core/models.py:329-333` |
| `LabResult` | `normalised_value` and `normalised_unit` are set together | `backend/core/models.py:315-320` |
| `Biomarker` | `category` and `category_source` are set together; `role` is a known name | `backend/core/models.py:62,66-75,99-103` |
| `GetbasedMarkerMapping` | `kind` is one of the two names (the four constraints pass for any other text) | `backend/core/models.py:592,602-637,642` |
| `Protocol` | `state`, `origin`, `level`, `history` are known names; `title` is not blank; `in_effect_since` is not after `tracked_since` | `backend/protocols/models.py:76-89`, `backend/protocols/omop.py:67` |
| `IntakeEvent`, `TherapySessionEvent` | `state` is one of the four names; an amount only with `done` or `partial`; `occurrence_index` starts at 1 | `backend/protocols/models.py:219-222,428-430`, `backend/protocols/intake.py:70-71` |
| `IntakeConstraint` | the two substances differ; one rule per pair | `backend/protocols/models.py:300-325` |
| `UnitConversion` | `factor` is greater than zero (checked by the seed loader only); the two units differ | `backend/terminology/models.py:71-77`, `backend/terminology/seed_loader.py:95` |
| `SubstanceCode`, review and extraction rows | `system`, `reason`, `status`, `decision` are known names; a resolved review item has a substance and a date; a decision has its date | `backend/substances/models.py:48,139-155,207,219-232` |
| `Substance` | a name appears once; a code of one system belongs to one substance; code strings have no format check (Q116) | `backend/substances/models.py:20,58-60`, `backend/substances/services.py:96-105,120`, `docs/QUESTIONS.md:322` |
| `Profile`, stratified ranges | `sex` is a known letter; height is positive | `backend/accounts/models.py:70-74`, `backend/terminology/models.py:145,168-171` |
| `ProtocolVersion`, `ChangeEvent`, `ActivationAcknowledgment` | rows are never changed or deleted: the guard sits on the default manager and on `save()`/`delete()`; the base manager, cascades and any other client of the database bypass it | `backend/protocols/models.py:15-47` |

- Suggested fix: add the CHECK and unique constraints in one migration per app, each preceded by a query that lists offending rows. For value lists, generate the constraint from the `TextChoices` class, as `backend/protocols/models.py:502-505` already does.

### x-data-model-F10 — Copied columns without a guard

- Severity: low
- Evidence: `IntakeEvent.owner` and `.protocol` repeat what `version` implies (`backend/protocols/models.py:207-215`, set once in `backend/protocols/intake.py:45-47`); `TherapySessionEvent.owner` repeats `therapy.owner` (`backend/protocols/models.py:420-425`, `backend/protocols/therapy.py:251`); `Therapy.owner` must equal `therapy_type.owner` (`backend/protocols/models.py:378-383`, checked in `backend/protocols/therapy.py:171`); `TherapyParameterValue.unit` must equal `parameter.unit` (`backend/protocols/models.py:402`, `backend/protocols/therapy.py:157`); a range's `unit` must equal the analyte's (`backend/terminology/models.py:105,128-129`, `backend/core/models.py:130-151`); `Publication.version` must be a version of `Publication.protocol` (`backend/protocols/models.py:159-164`, `backend/protocols/publication.py:97,112`); the live fields of `Protocol` repeat the latest snapshot (`backend/protocols/services.py:135-141`); `normalised_name` is derived from the name in three tables (`backend/substances/models.py:68-70,81,137,205`), so a change of the folding rule leaves stored rows that no longer match; candidate substances are kept as lists of ids inside JSON (`backend/substances/models.py:140,218`).
- Why it matters: each pair is kept equal by one service function. Where they diverge, owner filters, erasure (`RESTRICT` on `Therapy.therapy_type` and `Publication.version`) and public views give wrong or failing results. None of these can be a CHECK because they span tables.
- Suggested fix: drop the copy where a join is cheap (`TherapyParameterValue.unit`, a range's `unit`); for the others add a consistency command run in CI and after imports that reports any mismatch.

### C. Decimals, units and dates

### x-data-model-F11 — The normalised value is not checked against its column; it can be stored rounded

- Severity: medium
- Evidence: `backend/core/models.py:422-445` (`_normalise` stores the product after `stored_exactly` only); `backend/core/decimal_storage.py:22-26` (the guard counts significant digits on SQLite and is always true on PostgreSQL); `backend/core/models.py:315-317` (`max_digits=30, decimal_places=12`); `backend/terminology/services.py:48` (the product is computed in the ambient 28-digit context, while `backend/core/views.py:538-546` widens it for the same call); `backend/tests/test_exact_decimals.py:108-125` (only the significant-digit case is tested); `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:107-112` ("SHALL never store a decimal rounded").
- Why it matters: a reported value may have 6 decimals and a factor 12, so a product can have up to 18. Nothing checks the 12-decimal limit of the column. Synthetic example with the factor of the repository's own test (`1.000000000001`, `backend/tests/test_exact_decimals.py:113`) and a value of 1.5 in a fictitious unit: the exact product has 13 decimals. PostgreSQL rounds it to 12 on insert without an error; on SQLite the value is stored and Django's converter rounds it to 12 on every read (applying the converter's rule, as written in the Django source, to this number with the standard `decimal` module gives 1.500000000002 for an exact product of 1.5000000000015). The two engines also round ties differently. The amounts are tiny, but the requirement is absolute, the stored number is no longer what "reported x factor" gives, and the in-memory object returned by `save()` differs from what is read back. The integer side of the column is not checked either; that failure mode has an abuse path and is described in the private note (S1).
- Suggested fix: in `_normalise`, compute in a local context wide enough for both operands, then keep the normalised pair only if the product fits the column exactly (decimals, integer digits, and the SQLite digit rule); otherwise leave it empty, as the spec says. Make `stored_exactly` take the field so every caller checks scale and precision. Add tests with a 12-decimal factor on both engines.

### x-data-model-F12 — A normalised value does not record the factor it was computed with

- Severity: medium
- Evidence: `backend/core/models.py:315-328` (value, unit and the factor's `Source`, nothing else); `backend/core/models.py:354-359` (normalisation is never re-run: "kept as they were (audit)"); `backend/terminology/seed_loader.py:294-299` (a changed factor updates the conversion row in place); `backend/terminology/models.py:68-93` (no validity period, no history); `docs/ROADMAP.md:10-13` (provenance on every value, "unit-as-reported vs normalized").
- Why it matters: when a conversion factor is corrected, the results normalised earlier keep the old number, and no query can find them: the result stores neither the factor nor the conversion row, and the `Source` usually stays the same. Range status and OMOP export then mix values computed with two factors for the same analyte and unit. Two neighbouring cases have the same cause. When an analyte's unit is changed, the guard looks at range rows only (`backend/core/models.py:130-151`), so stored results stay normalised to the old unit. And the link to a stored unit and the normalised value are computed only when a result is saved (`backend/core/models.py:422-431`): results entered before a unit or a conversion was loaded stay unlinked and un-normalised after it arrives. A migrated database holds no unit today (`docs/QUESTIONS.md:694`), so this applies to every result entered before the reference data is seeded.
- Suggested fix: store the factor (or a foreign key to an immutable conversion row) on the result. Make conversions append-only with `valid_from` and `retired_at`. Add a command that recomputes and lists every result whose unit link or normalised value would change, without writing, and a second step that applies the list with a recorded reason.

### x-data-model-F13 — No date-only collection time; get-based dates live in a side table

- Severity: medium
- Evidence: `backend/core/models.py:303` (`collected_at` is a nullable `DateTimeField`); `backend/core/views.py:72-83` (a typed value must be a full date and time with a UTC offset, or absent); `backend/demo/load.py:267,273` (the demo loader turns a date into midnight UTC to fit the column); `backend/core/models.py:457-477` and `backend/core/getbased_import.py:520-550` (a get-based import stores every entry of a profile, of any date, in one `LabReport`, leaves `collected_at` empty and keeps the date in `LabResultGetbasedProvenance.entry_date`; Q101, `docs/QUESTIONS.md:292`); `backend/core/calculated_markers.py:60-74` (ratio inputs are bound per report, one result per analyte); `backend/core/completeness.py:30`; `backend/core/views.py:301-308`; `backend/core/omop.py:50-55`; `docs/omop/measurement-mapping.md:17`; `backend/core/fhir.py:56-57`.
- Why it matters: a lab report normally gives a collection date, often without a time and practically never with a UTC offset. The model offers two bad choices: invent a time and an offset (the demo loader does), or store no date. For get-based imports the date is known but sits where no other code looks: the FHIR Observation has no effective date, the OMOP row has an empty `measurement_date` (NOT NULL in the DDL), freshness is unknown, the report sorts last, and one "report" can span years. The ratio code then refuses an analyte that appears on two dates, and, worse, can compute a ratio from a numerator of one date and a denominator of another when each appears once, with both dates shown as null. No ratio definition or mapping is seeded yet, so this is latent, but the stored rows already have this shape.
- Suggested fix: store the collection moment with its precision: a `collected_on` date plus an optional time and offset, or `collected_at` plus a precision field (day, minute). Fill it from `entry_date` for existing get-based rows. Split a get-based import into one report per sampling date, or bind ratio inputs by date. Emit a date-only `effectiveDateTime` (FHIR allows it; standard, not in the repository) and `measurement_date`.

### x-data-model-F14 — Eight unit columns, four length limits, one foreign key

- Severity: low
- Evidence: 64 characters in `Measurement.unit_ucum`, `LabResult.reported_unit`, `LabResult.normalised_unit` (`backend/core/models.py:162,306,318-320`); 100 in `IntakeEvent.entered_unit`, `TherapyParameter.unit`, `TherapyParameterValue.unit` (`backend/protocols/models.py:235,359,402`); 50 in `ProductIngredient.unit` (`backend/substances/models.py:294`); up to 500 in an intervention's `unit` (`backend/protocols/facets.py:14,171`). Only the lab result has a link to `terminology.Unit` (`backend/core/models.py:307-314`). `docs/QUESTIONS.md:407,485` (Q158, Q207: stored as typed, not validated); `docs/omop/measurement-mapping.md:20` (`*_source_value` is `varchar(50)`).
- Why it matters: a dose in "mg", "MG" and "milligram" is three different strings. Intake quantity is exported only on exact string equality (`backend/protocols/intake_export.py:38-42`), and label totals are added only for identical unit strings. `Unit.ucum_code` itself is never checked for UCUM syntax, yet the FHIR export states the UCUM system for it (`backend/core/fhir.py:37-39`).
- Suggested fix: one convention for every unit column: the text as entered (one length) plus an optional foreign key to `Unit`, filled when the text is a stored code. Validate `Unit.ucum_code` when the UCUM task lands.

### x-data-model-F15 — Decimal output details

- Severity: low
- Evidence: `backend/protocols/therapy.py:200` (`v.value.normalize()` in the ambient 28-digit context on a 30-digit column; the risk is named in `backend/core/models.py:391-392`); `backend/protocols/ingredient_totals.py:24-25,54,105-106` (the final sum is normalised after the widened context has ended); `docs/QUESTIONS.md:752` (Q1699, known: the OMOP view writes `value_as_number` as a JSON float).
- Why it matters: values with more than 28 significant digits are rounded in the response while the database holds them exactly. Reachable only with extreme inputs, but the code base elsewhere treats this as a defect.
- Suggested fix: strip trailing zeros on the digit tuple, as `LabResult` and `core/fhir.py:107-120` do, in one shared helper; render OMOP numbers as exact text or JSON numbers through the FHIR renderer.

### x-data-model-F16 — No user time zone; the server's UTC date is used as "today"

- Severity: low
- Evidence: `backend/accounts/models.py:64-80` (no time-zone field); `backend/protocols/services.py:314,324` (`tracked_since` and "not in the future" use the server date); `backend/substances/services.py:53-54`; `backend/protocols/nutrition.py:44-47,133` (a one-day allowance added as a workaround); `backend/protocols/models.py:485-487` (eating window as local wall-clock time with no zone); `backend/biohackit/settings.py:280`.
- Why it matters: for a user east of UTC, today's date is "in the future" during their morning, so importing a protocol in effect since today or a label fetched today is refused, while adherence is accepted because of the workaround. Due dates, adherence days and windows have no defined zone, which also blocks reminders and daylight-saving handling. The M05 draft of the same day raises the question without answering it (`docs/drafts/2026-12-27/m05-daily-log-measurement-planning/QUESTIONS.md:47`).
- Suggested fix: add an IANA time zone to `Profile` and one helper for "the user's today"; use it in every date check.

### D. Cascade, erasure and visibility

### x-data-model-F17 — Actor foreign keys cascade: erasing an actor deletes other users' history or blocks the erasure

- Severity: medium (latent while the owner is the only actor; it becomes high with delegation)
- Evidence: `backend/protocols/models.py:123-125` (`ProtocolVersion.actor`), `:145-147` (`ChangeEvent.actor`), `:223-229` and `:431-437` (`state_set_by`), `:293-295` (`IntakeConstraint.created_by`), all `on_delete=CASCADE`; `backend/protocols/models.py:162-164` (`Publication.version` is `RESTRICT`); `backend/protocols/services.py:134` (the next version number is `count() + 1`); `backend/protocols/intake_export.py:29-35` (the code already expects a state set by someone else); `openspec/specs/management-and-delegation/spec.md:33-39` ("the history records the manager as actor"); `docs/QUESTIONS.md:258` (Q85, point 4).
- Why it matters: the planned managing user (mentor, doctor, clinic) and staff acting on a curated protocol are actors who are not the owner. When such an actor erases their account, Django cascades through every version they wrote on other people's protocols, with its change events, intake events and acknowledgments. If a publication pins one of those versions, the erasure fails with `RestrictedError` instead. If a middle version is deleted, `count() + 1` collides with an existing number and every later edit of that protocol fails. The same holds for an intake or session whose state the actor set. `ActivationAcknowledgment.actor` and the substance models already use `SET_NULL`, so the pattern exists. A related ownership point: a curated protocol belongs to the staff account that created it (`backend/protocols/services.py:298-299,314`, `backend/protocols/models.py:73-75`), so erasing that person's account deletes team content and the lineage of every fork of it.
- Suggested fix: make actor fields `SET_NULL` and keep a non-personal label beside them (role, "erased account"). Relax the two "state, actor and time together" CHECKs to allow a missing actor when the state is set. Number versions from the highest stored number. Give curated protocols an organisation owner that is not a person. Add an erasure test where the actor is not the owner.

### x-data-model-F18 — Profile has one visibility flag; two public identifiers and two public flags

- Severity: medium
- Evidence: `backend/accounts/models.py:64-80` (full `date_of_birth`, `sex`, `ethnicity`, `height_cm`, one `is_public`); `backend/accounts/models.py:36,75` (`User.is_public` and `Profile.is_public`, both default true); `backend/accounts/models.py:34,68` (`username` and `display_name`, both public); `backend/accounts/serializers.py:15-30` (the profile representation holds all these fields); `docs/api-accounts.md:52-54` (the public route returns the same fields); `openspec/specs/accounts-and-profiles/spec.md:27-33,37-43`.
- Why it matters: the spec makes the profile public by default "while allowing per-item withholding" and asks for a date of birth "for age". The model can only publish or hide the whole profile, and the public representation carries the full date of birth. A user who wants a public protocol but a private birth date has no option. Two identifiers and two flags for one concept will drift. Abuse details are in the private note (S2, S3).
- Suggested fix: add per-field visibility to `Profile`; publish an age band or year instead of the date; keep one public identifier and one flag.

### x-data-model-F19 — Dates have no bounds at database level

- Severity: low (the stored-but-unreadable case on PostgreSQL is a known defect)
- Evidence: `backend/core/models.py:303-304` (`collected_at`, `reported_at`: any timestamp, in any order); `docs/QUESTIONS.md:756,784` (Q1701, Q1751, with tests named `test_known_defect_...`); `backend/accounts/models.py:69`; `backend/protocols/models.py:85-86`.
- Why it matters: a result can be collected after it was reported, in the far future or at the edge of the calendar. The known defect shows that one such row can make a report unreadable on PostgreSQL. Q1701 asks whether a range should be enforced.
- Suggested fix: add CHECKs with technical bounds well inside what both engines and Python convert (a storage limit, not a clinical rule; the exact years are for the product owner to confirm), and `collected_at <= reported_at` when both are set. Check "not in the future" in the service with the user's date (F16).

### x-data-model-F20 — Erasure is all-or-nothing, and some data stays after it

- Severity: medium
- Evidence: `backend/core/views.py:351-357` (a typed report cannot be deleted); `backend/protocols/urls.py:7-36` (no delete route for protocols, therapies, therapy types, plan or profile); `docs/QUESTIONS.md:482` (Q204); `backend/accounts/views.py:175-180` (the notice lists four kinds of data; the cascade removes many more); what stays: `backend/substances/models.py:132-136` (review items keep the submitted text and have no link to the sender), `backend/jobs/models.py:29,39` (payload and error text), `backend/accounts/models.py:52-53` with `backend/accounts/admin.py:8-23` (the admin log keeps `str(user)`, which is the e-mail address), `backend/biohackit/settings.py:28,42-46` (the default mail backend writes each message to a file that nothing deletes), `backend/protocols/forking.py:49-59` (forks keep the copied content).
- Why it matters: a person who typed one wrong or unwanted lab report can retract its results but not remove it; the only deletion is the whole account. With "public by default" this becomes the only way to take something back. After erasure, free text the person typed, their address in log and mail files, and copies in forks remain, and the erasure notice does not say so. The list of what is deleted is kept by hand and already behind the model. In the other direction, erasure removes two things the specs want kept: the lineage of forks (`SET_NULL`, Q136 at `docs/QUESTIONS.md:362` asks for a tombstone; `openspec/specs/protocols/spec.md:45-48`) and the logged risk acknowledgments, which go with the protocol (`backend/protocols/models.py:173-178`).
- Suggested fix: add owner deletion for typed reports, protocols that were never published, therapies and products (or retraction followed by purge). Add a test that walks every model with a path to `User` and fails unless it is deleted or named in the notice as kept. Decide and document retention for review items, job rows, mail files and acknowledgments; make `User.__str__` return the id.

### x-data-model-F21 — Erasing a reviewer un-reviews every synonym they approved

- Severity: medium
- Evidence: `backend/substances/models.py:85-91,109-114` (`reviewer` is `SET_NULL`); `backend/substances/synonyms.py:30-33` (a synonym counts as reviewed only while the reviewer account exists); `docs/QUESTIONS.md:336` (Q123, a default: "Should an erased reviewer be kept as a label so the review stays valid?").
- Why it matters: name resolution for every user depends on reviewed synonyms. When a staff member leaves and their account is erased, every name they approved stops resolving and goes back to the queue, with no warning at the moment of erasure. One person's privacy right silently changes shared reference data.
- Suggested fix: keep the validity of a review independent of the account: store a non-personal reviewer label or role with `reviewed_at`, or have erasure of a staff account require handing the reviews to another reviewer first.

### x-data-model-F22 — Cascade rules on curated reference data are inconsistent

- Severity: low
- Evidence: deleting a `Biomarker` cascades to its reference ranges, optimal ranges, safety thresholds and analyte-specific conversions (`backend/terminology/models.py:78-80,100-102`), while results, ratio definitions and mappings protect it (`backend/core/models.py:159,299,513-516,593-595`); deleting a `Substance` cascades to users' spacing rules (`backend/protocols/models.py:279-288`), protects product ingredients (`backend/substances/models.py:290`) and nulls extraction rows (`backend/substances/models.py:208-224`).
- Why it matters: an analyte with no result yet can be removed together with its cited thresholds; a substance can be removed together with users' rules. Curated rows with a source should not disappear as a side effect.
- Suggested fix: use `PROTECT` for every reference from curated data to `Biomarker` and from user rules to `Substance`; delete explicitly.

### x-data-model-F23 — Retained files: default folder outside the data directory, orphan files, backup of a WAL database

- Severity: low
- Evidence: `backend/biohackit/settings.py:291` (default `backend/private_media`) versus `backend/biohackit/cli.py:95` (the data directory, set only by `biohackit serve`); `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:52-61` (one data directory, one setting; backup is a copy of it); `backend/core/models.py:277-285` (the file is deleted after commit; a failure or a stop in between leaves it with no row); `backend/core/lab_import.py:330-339,370-384`; `backend/biohackit/dboptions.py:60` (WAL mode); `docs/STAGING.md:56-57` (backup while stopped).
- Why it matters: on an installation that relies on the defaults (no `PRIVATE_MEDIA_ROOT` in the environment; the Docker image sets it), a management command run without the CLI resolves uploads to a different folder than the server, so a deletion through it removes the row and leaves the file. Health files without a row are invisible to erasure. A copy of a WAL-mode database taken while the process runs can be inconsistent; the desktop audience will copy the folder while the app is open.
- Suggested fix: derive `PRIVATE_MEDIA_ROOT` from the data directory in `settings.py`, as the database and mail folder already are. Add a command that lists files with no row and rows with no file. Add `biohackit backup`, using SQLite's online backup, and say so in the user guide.

### E. Provenance

### x-data-model-F24 — Provenance is modelled in three ways; edits of reference data and of validation states leave no trace

- Severity: medium
- Evidence: a `Source` row with licence, version, URL and date for analytes, units and ranges (`backend/terminology/models.py:15-30`); free text plus a date for substance class, codes, synonyms and labels (`backend/substances/models.py:23-24,50-51,84,269-270,295`); free text only for spacing rules, dose provenance and `Measurement.source` (`backend/protocols/models.py:291-292`, `backend/protocols/facets.py:94-116`, `backend/core/models.py:163`). `LabResult` has no creation time, and a change of validation state records neither who nor when (`backend/core/models.py:293-334,354-359`). `LabReport` has an owner but no actor (`backend/core/models.py:229-233`). Units, conversions, ranges, substances and codes can be edited in place with no history (`backend/terminology/admin.py:6`, `backend/substances/services.py:127-187`). `Source` has no field for a citation identifier, and `OptimalRange` has a review date but no reviewer (`backend/terminology/models.py:183-191`), while `docs/ROADMAP.md:74` requires a human check before a number is shown. An intake or session mark can be overwritten any number of times and only the last state and time are kept (`backend/protocols/intake.py:104-109`, `backend/protocols/therapy.py:274-277`).
- Why it matters: frozen criterion 2 asks for provenance on every value. A substance code cannot state the release or licence of the terminology it came from. Nobody can tell who changed a safety threshold or a conversion factor, or when a result was confirmed or retracted. The planned `source_verified` state and manager-entered measurements need an actor that the tables cannot hold.
- Suggested fix: use `Source` everywhere (add kind, citation identifier and publication date; keep a per-row fetch date). Add an append-only event table for validation-state changes (state, actor, time, reason) and `created_at` on `LabResult`; add `created_by` to `LabReport`. Record edits of reference tables in an audit table. Add reviewer and approval state to `OptimalRange` before the R1 programme loads data.

### x-data-model-F25 — Nutrition plan, exercise profile and products are overwritten while other records refer to them

- Severity: medium
- Evidence: `backend/protocols/nutrition.py:98-125` ("replacing the previous one as a whole") and `backend/protocols/models.py:474-498,552-565` (an adherence day names no plan); `backend/protocols/exercise.py:63-84` and `backend/protocols/models.py:603-623,648-663`; `backend/substances/products.py:71-84,123-136` (a product's label and ingredient amounts can be changed) while immutable versions point to it by `product_id` (`backend/protocols/facets.py:128-150`); `openspec/project.md:28` ("every change is versioned and tracked").
- Why it matters: "followed" on a given day means "followed the plan as it was that day". After the plan is edited, that plan no longer exists anywhere, so adherence cannot be interpreted and cannot qualify an N-of-1 result. In the same way a past protocol version cannot be read as it was once its product's composition has been edited.
- Suggested fix: keep plan and profile as append-only rows with `valid_from`, and link each adherence or session row to the row in force. Version products, or copy the label composition into the protocol version when it is created.

### x-data-model-F26 — A repeated import is not detected

- Severity: low
- Evidence: `backend/core/models.py:241` and `backend/core/lab_import.py:330-339` (the SHA-256 of a CSV is stored, with no uniqueness and no lookup); `backend/core/getbased_import.py:520-534` (a get-based import keeps neither the file nor a digest).
- Why it matters: confirming the same file twice stores every result twice. Both copies can be eligible for aggregation, and the completeness and ratio code then sees two candidates. For get-based archives, which people export repeatedly, every import duplicates the whole history.
- Suggested fix: a partial unique constraint on `(owner, original_sha256)` where the digest is set, with a clear message; for get-based, store a digest of the parsed content and skip or warn on values already present for the same analyte and date.

### x-data-model-F27 — The analyte registry is not linked to the LOINC table and has no supported loading path

- Severity: medium
- Evidence: `backend/core/models.py:58` (`loinc_code` is free text of 20 characters, unique, with no foreign key) versus `backend/terminology/models.py:206` (`LoincTerm.loinc_num`, 10 characters); `backend/terminology/seed_loader.py:29-40` (the seed format knows units, conversions and get-based mappings, not analytes); `backend/terminology/admin.py:6` (no admin page for `Biomarker`, `Unit` or `UnitConversion`); `docs/QUESTIONS.md:694` (Q1398: a migrated database holds no `Biomarker` and no `Unit`); `backend/core/models.py:62` (`role` is mandatory and global, and no production code reads it, while the purpose of a marker is stored per protocol measure, `backend/protocols/facets.py:12,217-223`).
- Why it matters: lab entry, CSV import, ranges and ratios all start from a `Biomarker` row, and the only way to create one is the shell. Nothing checks that its code exists in the imported LOINC release, is not deprecated there, or has a property that fits its unit. A typo in a code is stored as a coded analyte.
- Suggested fix: add a `biomarker` row type to the seed loader, with its source. Add an optional foreign key from `Biomarker` to `LoincTerm`, filled when a release is imported, and a check command that reports analytes with unknown or deprecated codes. Drop `role` or define who reads it.

### F. Mapping to FHIR and OMOP

### x-data-model-F28 — A lab result cannot hold a comparator, the printed reference interval, a qualitative value or an uncertainty

- Severity: medium
- Evidence: `backend/core/models.py:305` and `backend/core/views.py:233-237` (the value is one decimal number); `docs/fhir/lab-report-mapping.md:51-53` (comparator and referenceRange "no source field"); `docs/omop/measurement-mapping.md:33,37-38` (`operator_concept_id`, `range_low`, `range_high` left empty); `openspec/specs/analytics-and-open-data/spec.md:36-41` (compare on the z-score "relative to the originating laboratory's range"); `openspec/specs/biomarkers-and-labs/spec.md:78-84,94-100` (clocks need an uncertainty); `backend/terminology/models.py:331-369` (LOINC answer lists are imported) and `backend/core/models.py:63` (every analyte must have a unit).
- Why it matters: results below a detection limit are printed with "<". Today they cannot be typed, or they are typed as the limit itself, which is a different and wrong number. The reference interval printed on the report is lost at import, yet the planned cross-lab comparison is defined on it. Ordinal and nominal results (positive, negative, a grade) have no column, although their answer lists are loaded. Adding these columns later means asking users to re-enter old reports.
- Suggested fix: add `comparator` (four symbols), the reference interval as reported (low, high, text), a coded or text value for non-numeric results, and an uncertainty; add the matching CSV columns; map them to `valueQuantity.comparator`, `referenceRange`, `operator_concept_id`, `range_low` and `range_high`.

### x-data-model-F29 — No subject identifier for exports; export ids come from local keys

- Severity: medium
- Evidence: `docs/omop/measurement-mapping.md:27` and `docs/omop/drug-exposure-mapping.md:30` (`person_id` NOT NULL in the DDL, left empty); `backend/core/omop.py:49` (`measurement_id` is the local primary key); `backend/core/fhir.py:22-28` (`urn:uuid` values are derived from a fixed namespace and the local key); `backend/protocols/intake_export.py:56-71` (the MedicationAdministration has no `subject`).
- Why it matters: no table holds an identifier that can stand for a person outside the instance. Using the account id would publish a sequential internal number. Because the FHIR ids are computed from the same namespace and the row number, two self-hosted instances produce the same id for their first report: merged datasets collide, which matters for a product whose data is meant to be cloned. In FHIR R4 `MedicationAdministration.subject` is required (standard, not in the repository), so that resource is not valid as built; it has no route yet.
- Suggested fix: add a random export identifier per user and a random public id per exported row, plus an instance identifier in the namespace. Emit a `Patient` resource and `subject` references; write the mapping for `person_id` in `docs/omop/`.

### x-data-model-F30 — The validation state has no export mapping: FHIR exports retracted results, OMOP drops them

- Severity: medium
- Evidence: `backend/core/fhir.py:45-55,70-74` (every result of the report, always `status: unknown`); `backend/core/views.py:390-395` (the OMOP view excludes retracted results only); `docs/fhir/lab-report-mapping.md:36,40,53` ("validation state [has] no mapping yet"); `openspec/changes/m02-blood-layer/specs/biomarkers-and-labs/spec.md:77-79`.
- Why it matters: a result the owner withdrew leaves the system through FHIR looking like any other observation, and a disputed one leaves through both exports unmarked. A receiver cannot tell entered from confirmed. The two exports of the same report disagree on which rows exist.
- Suggested fix: one documented table from the five states to export behaviour, applied by both exports. FHIR has `entered-in-error`, `preliminary` and `final` for `Observation.status` (standard, not in the repository); the choice per state is for the product owner.

### x-data-model-F31 — FHIR export can pair a LOINC code with a unit of another property

- Severity: low
- Evidence: `backend/core/fhir.py:35-55` (the analyte's code with the value and unit as reported); `backend/terminology/models.py:68-80` (analyte-specific conversions exist for units that differ by more than a scale) and `:208` (`LoincTerm.property` is stored but unused); `backend/core/omop.py:56-63` (OMOP writes the normalised value with the normalised unit, which is consistent).
- Why it matters: a LOINC code fixes the kind of quantity. If a result is reported in a unit of another kind and normalised through an analyte-specific factor, the Observation carries the registry's code with the reported unit, which a strict receiver reads as a miscoded result.
- Suggested fix: when the reported unit differs from the analyte's unit, export the normalised quantity as `valueQuantity` and keep the reported pair in a note or extension; or keep sibling codes per property once F27 links analytes to `LoincTerm`.

### x-data-model-F32 — Internal value lists do not follow FHIR value sets; no place for OMOP concept ids

- Severity: low
- Evidence: `openspec/project.md:74` ("HL7 FHIR internal vocabulary, OMOP export"); `backend/protocols/models.py:50-54,195-201` (protocol and intake states); `backend/protocols/facets.py:19-29` (routes: "Plain labels, not SNOMED/EDQM/FHIR codes"); `backend/core/models.py:201-207`; `backend/accounts/models.py:56-61`; `backend/terminology/models.py:198-204` (docstrings describe an OMOP CONCEPT mapping, but no table has a concept id column); `docs/omop/measurement-mapping.md:15-16`.
- Why it matters: every export needs a translation table that does not exist yet (intake state, protocol state, sex, route, validation state), and the stated internal vocabulary is not what the code uses. Ethnicity on the profile and ancestry on a range are free text matched by spelling (Q50, `docs/QUESTIONS.md:157`). Therapy sessions, exercise sessions and nutrition days have no export mapping at all (`docs/omop/drug-exposure-mapping.md:55`; no schema in `openspec/contracts/m04/api.json` carries an `x-fhir` or `x-omop` mark, and 43 are marked `"x-mapping": "none"`), so a large part of what the daily log records cannot leave the system in a standard form. OMOP rows cannot be loaded until concept ids come from somewhere, and no structure is ready to receive an operator-supplied vocabulary, as exists for LOINC.
- Suggested fix: write the translation tables in `docs/fhir/` and test them; add a crosswalk table (vocabulary, code, concept id, source) loaded by the operator; or change the sentence in `project.md` to what is intended.

### G. Portability, indexes and leftovers

### x-data-model-F33 — CHECK constraints and lookups that behave differently on the two engines

- Severity: low
- Evidence and why it matters:
  - `backend/core/models.py:632-636`: a CHECK built on `startswith`. SQLite's `LIKE` ignores ASCII case, PostgreSQL's does not, and the Python rule at `:657` is case-sensitive, so the same row is accepted by one engine and refused by the other.
  - `backend/core/models.py:619-631`: a CHECK built on `regex`. SQLite has no `regexp` function of its own; Django registers one on its own connections. A client without one (confirmed with Python's plain `sqlite3` module; some shells and tools ship their own) can read the table but cannot insert or update any of its rows, `PRAGMA integrity_check` stops with "unknown function", and the table cannot be created from a text dump. Where a function exists it is a different dialect each time: Python's accepts a trailing newline before `$`, PostgreSQL's does not.
  - SQLite does not enforce `max_length`. Lengths are checked in services only, so a row accepted on SQLite can be refused when data is moved to PostgreSQL with `dumpdata`/`loaddata`, the path the project used for staging (`openspec/changes/x04-self-contained-runtime/proposal.md:24`).
  - `backend/protocols/intake.py:42-55`: `bulk_create(ignore_conflicts=True)` is `INSERT OR IGNORE` on SQLite, which also skips rows that break a NOT NULL or CHECK constraint; PostgreSQL ignores only uniqueness conflicts.
  - Decimals are floats on SQLite (F6): any future SQL `Sum` or `Avg` over a decimal column will differ between engines.
  - The move in the other direction is also unsafe: PostgreSQL keeps a decimal of more than 15 significant digits that the SQLite write paths refuse (`backend/core/decimal_storage.py:22-26`, `backend/tests/test_contract_m02.py:2293-2310`), so data taken from a PostgreSQL instance is either refused by the SQLite write rules or, when loaded with `loaddata` (which bypasses every model `save()`), stored rounded with no error. The clonable-snapshot requirement promises that such a load works (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: avoid `LIKE` and `REGEXP` in constraints (compare a stored boolean or a length plus a character class check in Python and a simpler CHECK); add a command that validates every row against field limits before a move between engines; replace `ignore_conflicts` with an explicit "missing rows" query, as `backend/protocols/therapy.py:236-256` already does; compute decimal aggregates in Python.

### x-data-model-F34 — Missing composite indexes on the daily-log read paths

- Severity: low
- Evidence: `backend/protocols/daily_schedule.py:73` (`owner` and `due_date`) and `backend/protocols/models.py:237-243` (indexes: the foreign keys and the unique key that starts with `version`); `backend/protocols/therapy_schedule.py:49` and `backend/protocols/models.py:440-446`; `openspec/specs/pills-management/spec.md:40-46` (60 to 130 intakes a day); `backend/terminology/models.py:219-222` (an index on `Upper(loinc_num)` that the SQLite search's `iexact` cannot use, `backend/terminology/search_backends/sqlite.py:312,318`).
- Why it matters: the owner column was copied onto the event rows to make this query cheap, but only its single-column index exists. At the volume the spec names, a year of use is tens of thousands of rows per user, read on every opening of the daily log.
- Suggested fix: add `Index(fields=["owner", "due_date"])` to `IntakeEvent` and `TherapySessionEvent`.

### x-data-model-F35 — Unused stub tables, demo code in the write path, stale documents

- Severity: low
- Evidence: `backend/core/models.py:29-39` (`Intervention`) and `:154-182` (`Measurement`): no production code writes or reads them, yet the erasure notice names "measurements" (`backend/accounts/views.py:175-180`); `backend/demo/models.py:110-121` with `backend/biohackit/settings.py:72` (a demo receiver runs a query on every `Protocol` save in every installation); `docs/architecture.md:17`, `.env.example:15` and `docker-compose.yml:3` (still describe a TimescaleDB table); `backend/core/migrations/0002_measurement_hypertable.py:1-15` (an applied migration rewritten to do nothing).
- Why it matters: two tables carry rules (`Measurement.save` rejects what `LabResult` accepts) that readers take for the model. Every erasure, export and open-data rule has to account for them.
- Suggested fix: decide per table: build it (Q64, `docs/QUESTIONS.md:195`, keeps `Measurement` for self-tracked values) or remove it with a migration; connect the demo receiver only in demo mode; correct the three documents.

### x-data-model-F36 — E-mail uniqueness is case-sensitive; social handles are not unique per platform

- Severity: low
- Evidence: `backend/accounts/models.py:35` (unique, case-sensitive) and `:13` (only the domain is lower-cased); `backend/accounts/serializers.py:38-41` (a case-insensitive test that is not atomic with the insert); `backend/accounts/models.py:45-50` (the username has a case-insensitive constraint); `backend/accounts/models.py:83-96` (no uniqueness on `SocialHandle`) with `backend/accounts/social.py:32-36` (`update_or_create` by profile and platform) and `backend/accounts/admin.py:23`.
- Why it matters: two accounts can exist for one mailbox written in two cases. A second forum handle on one profile, added by staff or by a race, makes `update_or_create` raise on that user's next sign-in.
- Suggested fix: store addresses lower-cased and add `UniqueConstraint(Lower("email"))`; add `UniqueConstraint(fields=["profile", "platform"])`, leaving `other` out if several are wanted.

### x-data-model-F37 — Jobs table: no state constraint, no retention, references without foreign keys

- Severity: low
- Evidence: `backend/jobs/models.py:28-39` (`status` and `kind` are free text at database level; `payload` holds identifiers as JSON; `last_error` keeps exception text); `backend/jobs/registry.py:6-9` ("identifiers, not the data itself"); no code deletes a job row.
- Why it matters: the table is not used yet, which is the cheap moment to settle it. Payload ids outlive the rows they name, error text can carry user data, and finished rows accumulate for ever in the one data file.
- Suggested fix: a CHECK on `status`; a retention rule for finished jobs; a documented rule that handlers tolerate a missing target; erasure removes or blanks jobs that name the erased user.

### H. Second-pass additions

### x-data-model-F38 — Laboratory and method are free text in five tables; there is no laboratory record

- Severity: medium
- Evidence: `backend/core/models.py:232` (`LabReport.laboratory`), `:300-302` (`LabResult.laboratory`, `method`, `device`), `:164-165` (`Measurement`); `backend/terminology/models.py:177-178` (`ReferenceRange.lab`, `method`); `backend/core/result_ranges.py:84-105` and `backend/core/views.py:97-98` (a range applies when the two strings are equal after case folding); `backend/core/fhir.py:75-80` (one Organization per report and spelling); `openspec/specs/biomarkers-and-labs/spec.md:9-15`; `openspec/specs/analytics-and-open-data/spec.md:36-41`.
- Why it matters: laboratory and method decide whether a result may be aggregated, which reference range applies and, later, how results are compared across labs. They are typed by hand each time. Two spellings of one laboratory are two laboratories: the lab-specific range does not apply, results cannot be grouped by lab or assay, and the FHIR export creates a new Organization for the same laboratory in every report. The planned z-score "relative to the originating laboratory's range" needs a laboratory identity that no table holds.
- Suggested fix: add a `Laboratory` table (name, country, optional identifier, source) and a method list per analyte, both with the text as entered kept beside the link; let the entry form propose existing rows; key lab-specific ranges by the foreign key.

### x-data-model-F39 — An imported result does not point to its place in the original file

- Severity: low
- Evidence: `backend/core/lab_import.py:253-284` (the row number is known while the file is read and is returned in the preview only); `backend/core/models.py:293-334` (no field for it); `backend/core/models.py:457-477` (get-based results keep the archive's own file and snapshot fields); `docs/QUESTIONS.md:238` (Q75: `source_verified` "needs an attached original and a deterministic or second-person check").
- Why it matters: the original file is retained so that a value can be checked against it, but nothing says which line produced which result. The planned `source_verified` state and any dispute need that link; for PDF and photo imports it will be a page and a region.
- Suggested fix: store a locator on the result (row number now; page and region later) and the digest of the file it refers to.

### x-data-model-F40 — The user table stores first and last name from third-party sign-in, and nothing uses them

- Severity: low
- Evidence: `backend/accounts/models.py:29` (the model extends `AbstractUser`) and `backend/accounts/migrations/0001_initial.py:46-56` (`first_name`, `last_name` columns); `backend/accounts/adapters.py:14-20` (the social adapter overrides only `is_open_for_signup`); the installed allauth 65.21.1 default (`socialaccount/adapter.py`, `populate_user`) writes the provider's name into those two columns; `backend/accounts/providers/discourse_connect/provider.py:64-79` (the forum provider passes `name`, and keeps `name` and `email` in `extra_data` as well); `backend/accounts/serializers.py:60-65` (no representation returns the names).
- Why it matters: the product shows a chosen username and a public slug, never a real name. Yet a person who signs in with a third-party account gets their real name stored in the user row, and again in the provider payload kept by allauth. This is personal data held for no purpose, next to health data, in the one file that users are told to back up by copying.
- Suggested fix: override `populate_user` so no name is stored; blank the existing values in a migration; keep in `extra_data` only what the code reads (the forum username and base URL).

### x-data-model-F41 — "Unknown" is NULL in some text columns and an empty string in others

- Severity: low
- Evidence: `LabReport.laboratory` is nullable while `import_name` beside it uses `""` (`backend/core/models.py:231-232`); `LabResult.laboratory`, `method`, `device` are nullable (`backend/core/models.py:300-302`) while `ReferenceRange.lab`, `method`, `population` use `""` and its `evidence_grade` is nullable (`backend/terminology/models.py:177-180`); `OptimalRange.population` is nullable (`backend/terminology/models.py:188-190`); `Profile.sex` uses `""` and `ethnicity` NULL (`backend/accounts/models.py:70-71`) while a range's `sex` is nullable (`backend/terminology/models.py:145`); `ProductIngredient.unit` is nullable (`backend/substances/models.py:294`) while `IntakeEvent.entered_unit` uses `""` (`backend/protocols/models.py:235`). The cost shows in `backend/core/models.py:113-121`, which has to test both forms, and in `backend/protocols/nutrition.py:221-227`.
- Why it matters: every query, export and constraint has to remember which convention a column follows, and nothing in the database stops the other form from being written (`LabReport.laboratory` is stored as typed; only `LabResult.save` trims to NULL). A filter that tests one form silently misses rows in the other. It also hides the one nullable column that should not be: a result's collection date (F13).
- Suggested fix: choose one convention per kind (free text: empty string; coded or dated values: NULL), convert in a migration, and add CHECKs where a blank must not appear.

## Rules worth applying to the tables still to be built

These follow from the findings above and cost nothing if applied before a table exists.

1. No `nulls_distinct` in a unique constraint; write two partial constraints (F5).
2. No arithmetic or equality on decimals inside a CHECK; store scaled integers when the database must check a sum (F6).
3. A wide decimal is checked against its own column (integer digits, decimals, and the SQLite digit rule) before it is stored, including derived values (F11).
4. A value list has a CHECK generated from its `TextChoices`; fields that are set together have a CHECK that says so (F9).
5. A reference to a person used as provenance (`actor`, `*_by`) is `SET_NULL` with a non-personal label; only the owner's own data cascades (F17, F21).
6. Curated reference rows are protected, never cascaded; they carry a `Source` row, not free text (F22, F24).
7. Anything another record refers to over time is append-only with a validity start, not overwritten (F12, F25).
8. An item that other rows point to has its own stable id; positions and content equality are not keys (F3).
9. A date that came without a time is stored as a date, with its precision; nothing invents a time or a zone (F13, F16).
10. A unit is the text as entered plus an optional link to `Unit`; one length everywhere (F14).
11. Every table with a path to `User` is either deleted on erasure or named in the notice as kept, and a test enforces it (F20).
12. A read path that filters by owner and date gets a composite index (F34).

## Not checked

- No project code was executed. No migration was applied on either engine, and `manage.py check`, `makemigrations --check` and the test suite were not run. The absence of `uniq_conversion` on SQLite (F5), the PostgreSQL rounding in F11, the cascade outcomes in F17 and the PostgreSQL side of F33 are derived from the Django 5.2.20 source and from documented database behaviour, not observed in the application. Only the arithmetic of F6, the SQLite read-back rule of F11 and the SQLite engine facts of F33 were confirmed, by standalone calculations outside the project.
- Git history was not consulted (no git command). Whether the rewritten historical migrations (`core/0002`, `terminology/0005` and `0007`) match what existing databases applied was not verified.
- Third-party tables (allauth accounts, e-mail addresses, social accounts, authenticators; Django sessions and admin log) were looked at only for what happens on user deletion.
- FHIR R4 and OMOP CDM v5.4 were not fetched (no network). The mapping was compared with `docs/fhir/` and `docs/omop/`; cardinalities not quoted there are stated from general knowledge and marked.
- The API contracts (`docs/contracts`, `openspec/contracts`) and the frontend types were not compared with the models.
- The LOINC importer's parsing code and the vendor files under `data/vendor` were not read in full; the demo pipeline (`backend/demo/extract.py`, `personas.py`, `patterns.py`) was read only where it touches models. No demo dataset is committed, so none was checked.
- Query plans and volumes were not measured; F34 comes from reading the queries.
- Modules without models yet (studies, safety rules, wellness check, measurement planning, genomics, inventory, delegation, consent records, community, open-data snapshot) are outside this review. Their absence is not listed as a finding, except where an existing table already blocks them (F4, F13, F17, F28, F29).
- Consent: no table records a consent or a notice version apart from `ActivationAcknowledgment`. This was noted, not analysed.
- The drafts under `docs/drafts/2026-12-27/` were being written during this review and were not reviewed. They are cited in F1, F4, F5 and F16 only where they touch an existing table, as they read at that moment.
- File permissions, Docker volumes and the backup procedure were not tested.
- Security aspects are in the private note; authentication and authorisation were not reviewed here.
