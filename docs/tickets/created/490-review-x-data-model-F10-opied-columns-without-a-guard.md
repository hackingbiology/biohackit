# [review] Copied columns without a guard

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `IntakeEvent.owner` and `.protocol` repeat what `version` implies (`backend/protocols/models.py:207-215`, set once in `backend/protocols/intake.py:45-47`); `TherapySessionEvent.owner` repeats `therapy.owner` (`backend/protocols/models.py:420-425`, `backend/protocols/therapy.py:251`); `Therapy.owner` must equal `therapy_type.owner` (`backend/protocols/models.py:378-383`, checked in `backend/protocols/therapy.py:171`); `TherapyParameterValue.unit` must equal `parameter.unit` (`backend/protocols/models.py:402`, `backend/protocols/therapy.py:157`); a range's `unit` must equal the analyte's (`backend/terminology/models.py:105,128-129`, `backend/core/models.py:130-151`); `Publication.version` must be a version of `Publication.protocol` (`backend/protocols/models.py:159-164`, `backend/protocols/publication.py:97,112`); the live fields of `Protocol` repeat the latest snapshot (`backend/protocols/services.py:135-141`); `normalised_name` is derived from the name in three tables (`backend/substances/models.py:68-70,81,137,205`), so a change of the folding rule leaves stored rows that no longer match; candidate substances are kept as lists of ids inside JSON (`backend/substances/models.py:140,218`).
- Why it matters: each pair is kept equal by one service function. Where they diverge, owner filters, erasure (`RESTRICT` on `Therapy.therapy_type` and `Publication.version`) and public views give wrong or failing results. None of these can be a CHECK because they span tables.
- Suggested fix: drop the copy where a join is cheap (`TherapyParameterValue.unit`, a range's `unit`); for the others add a consistency command run in CI and after imports that reports any mismatch.

Source: docs/audit/2026-12-27/cross/data-model.md
