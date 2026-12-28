# [review] A lab result cannot hold a comparator, the printed reference interval, a qualitative value or an uncertainty

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F28` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:305` and `backend/core/views.py:233-237` (the value is one decimal number); `docs/fhir/lab-report-mapping.md:51-53` (comparator and referenceRange "no source field"); `docs/omop/measurement-mapping.md:33,37-38` (`operator_concept_id`, `range_low`, `range_high` left empty); `openspec/specs/analytics-and-open-data/spec.md:36-41` (compare on the z-score "relative to the originating laboratory's range"); `openspec/specs/biomarkers-and-labs/spec.md:78-84,94-100` (clocks need an uncertainty); `backend/terminology/models.py:331-369` (LOINC answer lists are imported) and `backend/core/models.py:63` (every analyte must have a unit).
- Why it matters: results below a detection limit are printed with "<". Today they cannot be typed, or they are typed as the limit itself, which is a different and wrong number. The reference interval printed on the report is lost at import, yet the planned cross-lab comparison is defined on it. Ordinal and nominal results (positive, negative, a grade) have no column, although their answer lists are loaded. Adding these columns later means asking users to re-enter old reports.
- Suggested fix: add `comparator` (four symbols), the reference interval as reported (low, high, text), a coded or text value for non-numeric results, and an uncertainty; add the matching CSV columns; map them to `valueQuantity.comparator`, `referenceRange`, `operator_concept_id`, `range_low` and `range_high`.

Source: docs/audit/2026-12-27/cross/data-model.md
