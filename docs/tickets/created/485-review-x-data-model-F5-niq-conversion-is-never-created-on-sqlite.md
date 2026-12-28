# [review] uniq_conversion is never created on SQLite

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium (the consequence, a silently wrong factor, is severe; today the only writer is the seed loader, which upserts)
- Evidence: `backend/terminology/models.py:82-89` (`UniqueConstraint(..., name="uniq_conversion", nulls_distinct=False)`); `backend/terminology/migrations/0001_initial.py:111-118`; `backend/terminology/services.py:41-45` (`.first()` on the conversion queryset); `backend/terminology/seed/README.md:60` (the upsert relies on this natural key); `docs/portability-gate.md:5-7` (the gate does not look for `nulls_distinct`); `.github/workflows/ci.yml:47-52` (PostgreSQL 16 in CI).
- Why it matters: Django creates a `nulls_distinct` constraint only where the database supports it (PostgreSQL 15 and later). Elsewhere it prints system-check warning `models.W047` ("A constraint won't be created") and skips it (`_unique_supported` in the installed `django/db/backends/base/schema.py`). SQLite is the default database, so there `terminology_unitconversion` has no uniqueness at all, neither for analyte-specific rows nor for generic ones. The two CI jobs therefore test two different schemas. If a second row for the same unit pair is ever created (shell, a future admin page, a second loader), `normalize_value` takes the lowest id without any error, and every normalised value, range status and OMOP `value_as_number` computed from it is wrong. This breaks "fails loudly".
- Relation to the drafts of the same day: the M07 draft already forbids the pattern for this reason (`docs/drafts/2026-12-27/m07-evidence-layer-ai-narration/design.md:177`), while the M09 draft plans a new constraint that copies it (`docs/drafts/2026-12-27/m09-dashboards-doctor-view/design.md:401-402`).
- Suggested fix: replace it with two partial unique constraints that both engines support: `(from_unit, to_unit, biomarker)` where `biomarker` is not null, and `(from_unit, to_unit)` where it is null. Add a migration step that fails, naming the ids, if duplicates exist. Make `normalize_value` raise when more than one row matches. Extend `tools/portability/check.py` to refuse `nulls_distinct`, and fail CI on any `models.W04x` warning. Correct the M09 draft before it is built.

Source: docs/audit/2026-12-27/cross/data-model.md
