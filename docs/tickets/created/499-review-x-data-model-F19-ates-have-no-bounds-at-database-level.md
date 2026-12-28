# [review] Dates have no bounds at database level

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low (the stored-but-unreadable case on PostgreSQL is a known defect)
- Evidence: `backend/core/models.py:303-304` (`collected_at`, `reported_at`: any timestamp, in any order); `docs/QUESTIONS.md:756,784` (Q1701, Q1751, with tests named `test_known_defect_...`); `backend/accounts/models.py:69`; `backend/protocols/models.py:85-86`.
- Why it matters: a result can be collected after it was reported, in the far future or at the edge of the calendar. The known defect shows that one such row can make a report unreadable on PostgreSQL. Q1701 asks whether a range should be enforced.
- Suggested fix: add CHECKs with technical bounds well inside what both engines and Python convert (a storage limit, not a clinical rule; the exact years are for the product owner to confirm), and `collected_at <= reported_at` when both are set. Check "not in the future" in the service with the user's date (F16).

Source: docs/audit/2026-12-27/cross/data-model.md
