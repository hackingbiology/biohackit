# [review] Eight unit columns, four length limits, one foreign key

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: 64 characters in `Measurement.unit_ucum`, `LabResult.reported_unit`, `LabResult.normalised_unit` (`backend/core/models.py:162,306,318-320`); 100 in `IntakeEvent.entered_unit`, `TherapyParameter.unit`, `TherapyParameterValue.unit` (`backend/protocols/models.py:235,359,402`); 50 in `ProductIngredient.unit` (`backend/substances/models.py:294`); up to 500 in an intervention's `unit` (`backend/protocols/facets.py:14,171`). Only the lab result has a link to `terminology.Unit` (`backend/core/models.py:307-314`). `docs/QUESTIONS.md:407,485` (Q158, Q207: stored as typed, not validated); `docs/omop/measurement-mapping.md:20` (`*_source_value` is `varchar(50)`).
- Why it matters: a dose in "mg", "MG" and "milligram" is three different strings. Intake quantity is exported only on exact string equality (`backend/protocols/intake_export.py:38-42`), and label totals are added only for identical unit strings. `Unit.ucum_code` itself is never checked for UCUM syntax, yet the FHIR export states the UCUM system for it (`backend/core/fhir.py:37-39`).
- Suggested fix: one convention for every unit column: the text as entered (one length) plus an optional foreign key to `Unit`, filled when the text is a stored code. Validate `Unit.ucum_code` when the UCUM task lands.

Source: docs/audit/2026-12-27/cross/data-model.md
