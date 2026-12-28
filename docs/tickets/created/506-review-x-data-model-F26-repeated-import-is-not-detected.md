# [review] A repeated import is not detected

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F26` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/core/models.py:241` and `backend/core/lab_import.py:330-339` (the SHA-256 of a CSV is stored, with no uniqueness and no lookup); `backend/core/getbased_import.py:520-534` (a get-based import keeps neither the file nor a digest).
- Why it matters: confirming the same file twice stores every result twice. Both copies can be eligible for aggregation, and the completeness and ratio code then sees two candidates. For get-based archives, which people export repeatedly, every import duplicates the whole history.
- Suggested fix: a partial unique constraint on `(owner, original_sha256)` where the digest is set, with a clear message; for get-based, store a digest of the parsed content and skip or warn on values already present for the same analyte and date.

Source: docs/audit/2026-12-27/cross/data-model.md
