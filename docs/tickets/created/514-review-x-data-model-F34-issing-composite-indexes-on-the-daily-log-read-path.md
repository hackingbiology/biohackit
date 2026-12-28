# [review] Missing composite indexes on the daily-log read paths

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F34` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/protocols/daily_schedule.py:73` (`owner` and `due_date`) and `backend/protocols/models.py:237-243` (indexes: the foreign keys and the unique key that starts with `version`); `backend/protocols/therapy_schedule.py:49` and `backend/protocols/models.py:440-446`; `openspec/specs/pills-management/spec.md:40-46` (60 to 130 intakes a day); `backend/terminology/models.py:219-222` (an index on `Upper(loinc_num)` that the SQLite search's `iexact` cannot use, `backend/terminology/search_backends/sqlite.py:312,318`).
- Why it matters: the owner column was copied onto the event rows to make this query cheap, but only its single-column index exists. At the volume the spec names, a year of use is tens of thousands of rows per user, read on every opening of the daily log.
- Suggested fix: add `Index(fields=["owner", "due_date"])` to `IntakeEvent` and `TherapySessionEvent`.

Source: docs/audit/2026-12-27/cross/data-model.md
