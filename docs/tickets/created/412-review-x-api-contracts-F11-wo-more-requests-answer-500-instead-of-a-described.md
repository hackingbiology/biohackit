# [review] Two more requests answer 500 instead of a described status

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low** (by reading; same family as the known defects of `docs/CONTRACTS.md:44-52`)
- Evidence:
  - `backend/accounts/views.py:187`: `choice not in ERASE_CHOICES` tests membership in a dict, so a
    `choice` that is a JSON list or object raises a type error. The known defect covers only a body
    that is not an object.
  - `backend/core/lab_import.py:73-77` and `:295-301` with `backend/core/models.py:272-273`: an
    uploaded file whose name is only spaces passes the name check, then `LabReport.save` raises a
    Django validation error that neither CSV view catches (`backend/core/lab_import.py:348-352`,
    `:371-384`).
- Suggested fix: validate `choice` as text before the lookup; refuse a blank file name in
  `upload_name` with the `file` key; add both to the tests that record a 500. More generally, a
  last-resort JSON 500 handler under `/api/` would keep the body shape stable while defects exist.

Source: docs/audit/2026-12-27/cross/api-contracts.md
