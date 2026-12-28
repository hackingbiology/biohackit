# [review] The analyte registry is not linked to the LOINC table and has no supported loading path

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F27` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:58` (`loinc_code` is free text of 20 characters, unique, with no foreign key) versus `backend/terminology/models.py:206` (`LoincTerm.loinc_num`, 10 characters); `backend/terminology/seed_loader.py:29-40` (the seed format knows units, conversions and get-based mappings, not analytes); `backend/terminology/admin.py:6` (no admin page for `Biomarker`, `Unit` or `UnitConversion`); `docs/QUESTIONS.md:694` (Q1398: a migrated database holds no `Biomarker` and no `Unit`); `backend/core/models.py:62` (`role` is mandatory and global, and no production code reads it, while the purpose of a marker is stored per protocol measure, `backend/protocols/facets.py:12,217-223`).
- Why it matters: lab entry, CSV import, ranges and ratios all start from a `Biomarker` row, and the only way to create one is the shell. Nothing checks that its code exists in the imported LOINC release, is not deprecated there, or has a property that fits its unit. A typo in a code is stored as a coded analyte.
- Suggested fix: add a `biomarker` row type to the seed loader, with its source. Add an optional foreign key from `Biomarker` to `LoincTerm`, filled when a release is imported, and a check command that reports analytes with unknown or deprecated codes. Drop `role` or define who reads it.

Source: docs/audit/2026-12-27/cross/data-model.md
