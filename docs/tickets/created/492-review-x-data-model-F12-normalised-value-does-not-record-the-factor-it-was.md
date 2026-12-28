# [review] A normalised value does not record the factor it was computed with

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:315-328` (value, unit and the factor's `Source`, nothing else); `backend/core/models.py:354-359` (normalisation is never re-run: "kept as they were (audit)"); `backend/terminology/seed_loader.py:294-299` (a changed factor updates the conversion row in place); `backend/terminology/models.py:68-93` (no validity period, no history); `docs/ROADMAP.md:10-13` (provenance on every value, "unit-as-reported vs normalized").
- Why it matters: when a conversion factor is corrected, the results normalised earlier keep the old number, and no query can find them: the result stores neither the factor nor the conversion row, and the `Source` usually stays the same. Range status and OMOP export then mix values computed with two factors for the same analyte and unit. Two neighbouring cases have the same cause. When an analyte's unit is changed, the guard looks at range rows only (`backend/core/models.py:130-151`), so stored results stay normalised to the old unit. And the link to a stored unit and the normalised value are computed only when a result is saved (`backend/core/models.py:422-431`): results entered before a unit or a conversion was loaded stay unlinked and un-normalised after it arrives. A migrated database holds no unit today (`docs/QUESTIONS.md:694`), so this applies to every result entered before the reference data is seeded.
- Suggested fix: store the factor (or a foreign key to an immutable conversion row) on the result. Make conversions append-only with `valid_from` and `retired_at`. Add a command that recomputes and lists every result whose unit link or normalised value would change, without writing, and a second step that applies the list with a recorded reason.

Source: docs/audit/2026-12-27/cross/data-model.md
