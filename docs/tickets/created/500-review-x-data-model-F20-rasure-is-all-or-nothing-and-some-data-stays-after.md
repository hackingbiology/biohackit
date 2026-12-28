# [review] Erasure is all-or-nothing, and some data stays after it

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F20` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/views.py:351-357` (a typed report cannot be deleted); `backend/protocols/urls.py:7-36` (no delete route for protocols, therapies, therapy types, plan or profile); `docs/QUESTIONS.md:482` (Q204); `backend/accounts/views.py:175-180` (the notice lists four kinds of data; the cascade removes many more); what stays: `backend/substances/models.py:132-136` (review items keep the submitted text and have no link to the sender), `backend/jobs/models.py:29,39` (payload and error text), `backend/accounts/models.py:52-53` with `backend/accounts/admin.py:8-23` (the admin log keeps `str(user)`, which is the e-mail address), `backend/biohackit/settings.py:28,42-46` (the default mail backend writes each message to a file that nothing deletes), `backend/protocols/forking.py:49-59` (forks keep the copied content).
- Why it matters: a person who typed one wrong or unwanted lab report can retract its results but not remove it; the only deletion is the whole account. With "public by default" this becomes the only way to take something back. After erasure, free text the person typed, their address in log and mail files, and copies in forks remain, and the erasure notice does not say so. The list of what is deleted is kept by hand and already behind the model. In the other direction, erasure removes two things the specs want kept: the lineage of forks (`SET_NULL`, Q136 at `docs/QUESTIONS.md:362` asks for a tombstone; `openspec/specs/protocols/spec.md:45-48`) and the logged risk acknowledgments, which go with the protocol (`backend/protocols/models.py:173-178`).
- Suggested fix: add owner deletion for typed reports, protocols that were never published, therapies and products (or retraction followed by purge). Add a test that walks every model with a path to `User` and fails unless it is deleted or named in the notice as kept. Decide and document retention for review items, job rows, mail files and acknowledgments; make `User.__str__` return the id.

Source: docs/audit/2026-12-27/cross/data-model.md
