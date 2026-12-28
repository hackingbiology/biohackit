# [review] "Unknown" is NULL in some text columns and an empty string in others

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F41` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `LabReport.laboratory` is nullable while `import_name` beside it uses `""` (`backend/core/models.py:231-232`); `LabResult.laboratory`, `method`, `device` are nullable (`backend/core/models.py:300-302`) while `ReferenceRange.lab`, `method`, `population` use `""` and its `evidence_grade` is nullable (`backend/terminology/models.py:177-180`); `OptimalRange.population` is nullable (`backend/terminology/models.py:188-190`); `Profile.sex` uses `""` and `ethnicity` NULL (`backend/accounts/models.py:70-71`) while a range's `sex` is nullable (`backend/terminology/models.py:145`); `ProductIngredient.unit` is nullable (`backend/substances/models.py:294`) while `IntakeEvent.entered_unit` uses `""` (`backend/protocols/models.py:235`). The cost shows in `backend/core/models.py:113-121`, which has to test both forms, and in `backend/protocols/nutrition.py:221-227`.
- Why it matters: every query, export and constraint has to remember which convention a column follows, and nothing in the database stops the other form from being written (`LabReport.laboratory` is stored as typed; only `LabResult.save` trims to NULL). A filter that tests one form silently misses rows in the other. It also hides the one nullable column that should not be: a result's collection date (F13).
- Suggested fix: choose one convention per kind (free text: empty string; coded or dated values: NULL), convert in a migration, and add CHECKs where a blank must not appear.

Source: docs/audit/2026-12-27/cross/data-model.md
