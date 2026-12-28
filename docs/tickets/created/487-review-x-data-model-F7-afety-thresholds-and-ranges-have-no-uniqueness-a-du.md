# [review] Safety thresholds and ranges have no uniqueness; a duplicate switches the comparison off

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/terminology/models.py:194-195` (`SafetyThreshold`: no constraint beyond the bounds) and `:139-191` (stratified ranges: no uniqueness over the strata); `backend/core/result_ranges.py:136-147` (two thresholds give `no_range` with reason `ambiguous_several_thresholds`); `backend/terminology/selectors.py:62-68` (a tie at the top returns `None`); `backend/terminology/admin.py:6` (staff add rows through the admin).
- Why it matters: "we never guess" is the right rule on read, but the write side allows the ambiguity to be created. A second safety threshold row for an analyte, or a second reference range with the same strata, makes the comparison disappear for every result of that analyte. For a safety threshold this means the unsafe value is shown with no flag, and nobody is told at the moment the duplicate row is saved.
- Suggested fix: add `UniqueConstraint(fields=["biomarker"])` to `SafetyThreshold` (or model the several thresholds that are intended, each with a named level). For reference ranges add a functional unique constraint over the strata, laboratory and method, with a fixed stand-in for NULL (expression indexes work on both engines), or store "all" as a non-null value. For optimal ranges several rows per analyte are intended (different populations or endpoints, Q49 at `docs/QUESTIONS.md:153`), so they need a stored selection rule or a "preferred" mark rather than uniqueness. Fail at write, not at read.

Source: docs/audit/2026-12-27/cross/data-model.md
