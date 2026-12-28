# [review] An imported result does not point to its place in the original file

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F39` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/core/lab_import.py:253-284` (the row number is known while the file is read and is returned in the preview only); `backend/core/models.py:293-334` (no field for it); `backend/core/models.py:457-477` (get-based results keep the archive's own file and snapshot fields); `docs/QUESTIONS.md:238` (Q75: `source_verified` "needs an attached original and a deterministic or second-person check").
- Why it matters: the original file is retained so that a value can be checked against it, but nothing says which line produced which result. The planned `source_verified` state and any dispute need that link; for PDF and photo imports it will be a page and a region.
- Suggested fix: store a locator on the result (row number now; page and region later) and the digest of the file it refers to.

Source: docs/audit/2026-12-27/cross/data-model.md
