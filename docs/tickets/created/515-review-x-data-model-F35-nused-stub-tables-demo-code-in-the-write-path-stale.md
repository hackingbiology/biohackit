# [review] Unused stub tables, demo code in the write path, stale documents

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F35` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/core/models.py:29-39` (`Intervention`) and `:154-182` (`Measurement`): no production code writes or reads them, yet the erasure notice names "measurements" (`backend/accounts/views.py:175-180`); `backend/demo/models.py:110-121` with `backend/biohackit/settings.py:72` (a demo receiver runs a query on every `Protocol` save in every installation); `docs/architecture.md:17`, `.env.example:15` and `docker-compose.yml:3` (still describe a TimescaleDB table); `backend/core/migrations/0002_measurement_hypertable.py:1-15` (an applied migration rewritten to do nothing).
- Why it matters: two tables carry rules (`Measurement.save` rejects what `LabResult` accepts) that readers take for the model. Every erasure, export and open-data rule has to account for them.
- Suggested fix: decide per table: build it (Q64, `docs/QUESTIONS.md:195`, keeps `Measurement` for self-tracked values) or remove it with a migration; connect the demo receiver only in demo mode; correct the three documents.

Source: docs/audit/2026-12-27/cross/data-model.md
