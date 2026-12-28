# [review] Erasing a reviewer un-reviews every synonym they approved

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F21` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/substances/models.py:85-91,109-114` (`reviewer` is `SET_NULL`); `backend/substances/synonyms.py:30-33` (a synonym counts as reviewed only while the reviewer account exists); `docs/QUESTIONS.md:336` (Q123, a default: "Should an erased reviewer be kept as a label so the review stays valid?").
- Why it matters: name resolution for every user depends on reviewed synonyms. When a staff member leaves and their account is erased, every name they approved stops resolving and goes back to the queue, with no warning at the moment of erasure. One person's privacy right silently changes shared reference data.
- Suggested fix: keep the validity of a review independent of the account: store a non-personal reviewer label or role with `reviewed_at`, or have erasure of a staff account require handing the reviews to another reviewer first.

Source: docs/audit/2026-12-27/cross/data-model.md
