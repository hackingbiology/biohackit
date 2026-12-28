# [review] No subject identifier for exports; export ids come from local keys

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F29` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `docs/omop/measurement-mapping.md:27` and `docs/omop/drug-exposure-mapping.md:30` (`person_id` NOT NULL in the DDL, left empty); `backend/core/omop.py:49` (`measurement_id` is the local primary key); `backend/core/fhir.py:22-28` (`urn:uuid` values are derived from a fixed namespace and the local key); `backend/protocols/intake_export.py:56-71` (the MedicationAdministration has no `subject`).
- Why it matters: no table holds an identifier that can stand for a person outside the instance. Using the account id would publish a sequential internal number. Because the FHIR ids are computed from the same namespace and the row number, two self-hosted instances produce the same id for their first report: merged datasets collide, which matters for a product whose data is meant to be cloned. In FHIR R4 `MedicationAdministration.subject` is required (standard, not in the repository), so that resource is not valid as built; it has no route yet.
- Suggested fix: add a random export identifier per user and a random public id per exported row, plus an instance identifier in the namespace. Emit a `Patient` resource and `subject` references; write the mapping for `person_id` in `docs/omop/`.

Source: docs/audit/2026-12-27/cross/data-model.md
