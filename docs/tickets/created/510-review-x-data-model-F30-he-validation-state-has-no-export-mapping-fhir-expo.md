# [review] The validation state has no export mapping: FHIR exports retracted results, OMOP drops them

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F30` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/fhir.py:45-55,70-74` (every result of the report, always `status: unknown`); `backend/core/views.py:390-395` (the OMOP view excludes retracted results only); `docs/fhir/lab-report-mapping.md:36,40,53` ("validation state [has] no mapping yet"); `openspec/changes/m02-blood-layer/specs/biomarkers-and-labs/spec.md:77-79`.
- Why it matters: a result the owner withdrew leaves the system through FHIR looking like any other observation, and a disputed one leaves through both exports unmarked. A receiver cannot tell entered from confirmed. The two exports of the same report disagree on which rows exist.
- Suggested fix: one documented table from the five states to export behaviour, applied by both exports. FHIR has `entered-in-error`, `preliminary` and `final` for `Observation.status` (standard, not in the repository); the choice per state is for the product owner.

Source: docs/audit/2026-12-27/cross/data-model.md
