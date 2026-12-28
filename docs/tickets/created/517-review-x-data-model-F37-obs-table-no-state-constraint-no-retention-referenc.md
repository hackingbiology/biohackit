# [review] Jobs table: no state constraint, no retention, references without foreign keys

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F37` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/jobs/models.py:28-39` (`status` and `kind` are free text at database level; `payload` holds identifiers as JSON; `last_error` keeps exception text); `backend/jobs/registry.py:6-9` ("identifiers, not the data itself"); no code deletes a job row.
- Why it matters: the table is not used yet, which is the cheap moment to settle it. Payload ids outlive the rows they name, error text can carry user data, and finished rows accumulate for ever in the one data file.
- Suggested fix: a CHECK on `status`; a retention rule for finished jobs; a documented rule that handlers tolerate a missing target; erasure removes or blanks jobs that name the erased user.

Source: docs/audit/2026-12-27/cross/data-model.md
