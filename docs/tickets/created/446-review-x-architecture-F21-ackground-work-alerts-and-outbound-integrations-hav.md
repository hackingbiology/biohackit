# [review] Background work, alerts and outbound integrations have no shared shape yet

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F21` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: no job handler is registered
  (`openspec/changes/x04-self-contained-runtime/tasks.md:24`); the job row has a kind, a payload
  and an error text, and no owner, result, progress or de-duplication key
  (`backend/jobs/models.py:28-39`, `backend/jobs/registry.py:45-54`); one worker thread runs jobs
  one after another (`backend/jobs/worker.py:217-226`); on the default database there is one
  writer at a time with a 20-second wait (`backend/biohackit/dboptions.py:56-64`). The queued,
  resumable extraction of the catalog spec is open
  (`openspec/changes/m03-interventions-protocols/tasks.md:31-32`,
  `openspec/specs/interventions-and-catalog/spec.md:45-51`). AI and OCR are constants
  (`backend/core/services_status.py:37-42`); the only forum integration is inbound sign-in.
  There is no alert entity: a reminder is an English sentence computed inside two list answers
  (`backend/protocols/daily_schedule.py:62-68`, `:85`;
  `backend/protocols/therapy_schedule.py:67-73`, `:86`), with no state of its own (seen,
  dismissed), while later modules specify alerts on overdue measurements, critical values,
  interactions, evidence changes, stock and expiry
  (`openspec/specs/measurement-planning/spec.md:32-38`,
  `openspec/specs/safety-guardrails/spec.md:40-53`, `openspec/specs/evidence-layer/spec.md:46-51`,
  `openspec/specs/procurement-and-inventory/spec.md:9-21`).
- Why it matters: PDF and photo import, evidence ingestion, narration generated once and cached,
  gVCF handling, snapshot builds and the forum thread of a study proposal
  (`openspec/specs/studies-nof1/spec.md:37-40`) are all asynchronous, owned by a user, must be
  erased with the account and must show partial progress. A long write transaction in a handler
  blocks every API write of the single process.
- Suggested fix: add owner, de-duplication key, result reference and progress to the job row; a
  read route for job status; a written rule for short write transactions; one small adapter
  interface per optional service with a defined "not configured" behaviour, as x04 asks; one
  alert entity (subject, code, parameters, source object, severity, created, acknowledged)
  written by deterministic rules and rendered by the client.

Source: docs/audit/2026-12-27/cross/architecture.md
