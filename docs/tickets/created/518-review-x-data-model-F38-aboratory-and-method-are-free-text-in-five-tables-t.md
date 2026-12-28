# [review] Laboratory and method are free text in five tables; there is no laboratory record

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F38` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:232` (`LabReport.laboratory`), `:300-302` (`LabResult.laboratory`, `method`, `device`), `:164-165` (`Measurement`); `backend/terminology/models.py:177-178` (`ReferenceRange.lab`, `method`); `backend/core/result_ranges.py:84-105` and `backend/core/views.py:97-98` (a range applies when the two strings are equal after case folding); `backend/core/fhir.py:75-80` (one Organization per report and spelling); `openspec/specs/biomarkers-and-labs/spec.md:9-15`; `openspec/specs/analytics-and-open-data/spec.md:36-41`.
- Why it matters: laboratory and method decide whether a result may be aggregated, which reference range applies and, later, how results are compared across labs. They are typed by hand each time. Two spellings of one laboratory are two laboratories: the lab-specific range does not apply, results cannot be grouped by lab or assay, and the FHIR export creates a new Organization for the same laboratory in every report. The planned z-score "relative to the originating laboratory's range" needs a laboratory identity that no table holds.
- Suggested fix: add a `Laboratory` table (name, country, optional identifier, source) and a method list per analyte, both with the text as entered kept beside the link; let the entry form propose existing rows; key lab-specific ranges by the foreign key.

Source: docs/audit/2026-12-27/cross/data-model.md
