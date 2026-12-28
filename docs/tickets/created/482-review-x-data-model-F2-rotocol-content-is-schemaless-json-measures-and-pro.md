# [review] Protocol content is schemaless JSON; measures and products have no referential integrity

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/protocols/models.py:91-94` (four `JSONField`s) and `:121` (`snapshot`); `backend/protocols/facets.py:214-225` (`loinc_code` of a measure is any text up to 500 characters, never compared with `Biomarker` or `LoincTerm`); `backend/protocols/facets.py:128-150` (`product_id` is an integer inside JSON); `backend/protocols/facets.py:204-211` (a cycle is `label`, `on_days`, `off_days`, not tied to an intervention); `backend/core/models.py:29-39` (`Intervention.cycle_schema`, unused); `backend/protocols/facets.py:172` (`schedule` is free text); `openspec/specs/domain-model/spec.md:17-23,38-52`; `docs/QUESTIONS.md:308` (Q109, a default).
- Why it matters: the shape of the product's main record is known only to Python validators, so the database cannot check, index or join it. A measure can name a LOINC code that does not exist in the registry. A cycle cannot say which intervention it belongs to, and the spec's example (a pulsed schedule that must not be flattened to free text) cannot be stored: the typed `Cadence` is stored for therapies and exercise, but a protocol intervention has only the free-text `schedule`, and the intake generator has to be given its cadence by the caller (`backend/protocols/intake.py:26-33`). The spec also asks for three independently versioned facets; the implementation versions one fused snapshot (a documented default, Q109, still open).
- Suggested fix: move interventions and measures to relational rows per version (see F1), with `measure.biomarker` as a foreign key; give each intervention an optional typed cadence and cycle (reuse `core.cadence`); keep goals as JSON. If the fused snapshot stays, record that decision in the domain-model spec so code and spec agree.

Source: docs/audit/2026-12-27/cross/data-model.md
