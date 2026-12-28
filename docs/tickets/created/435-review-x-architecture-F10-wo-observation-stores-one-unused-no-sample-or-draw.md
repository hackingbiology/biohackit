# [review] Two observation stores, one unused; no sample or draw entity; some sample dates live in a provider side table

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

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

Source: docs/audit/2026-12-27/cross/architecture.md
