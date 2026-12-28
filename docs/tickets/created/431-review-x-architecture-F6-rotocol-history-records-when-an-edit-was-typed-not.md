# [review] Protocol history records when an edit was typed, not when it took effect; measurements are not bound to versions

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence: a version's only time is the moment of the request
  (`backend/protocols/services.py:133`, `:138-145`). `in_effect_since` exists once per protocol and
  can change only in Draft (`backend/protocols/services.py:32`, `:255-258`). The API tells the user
  "You can add past measurements and earlier changes as history"
  (`backend/protocols/views.py:22-25`), but no request field carries a past date for a change
  (`backend/protocols/services.py:95-116`). The binding of measurements to the version in effect is
  an open task (`openspec/changes/m03-interventions-protocols/tasks.md:29`; requirement
  `openspec/specs/protocols/spec.md:63-66`). `tracked_since` and the session and adherence windows
  use the server's date (`backend/protocols/services.py:314`,
  `backend/protocols/therapy.py:207-208`, `backend/protocols/nutrition.py:132-135`).
- Why it matters: "active for N days", pre/post comparison, overdue accrual that pauses with the
  protocol (`openspec/specs/measurement-planning/spec.md:40-42`), the OMOP exposure start date,
  the "since when" of the doctor sheet (`openspec/specs/dashboards-and-doctor-view/spec.md:46-47`)
  and the intervention timeline over each biomarker chart, a span "from its start to its end,
  labelled with its protocol version"
  (`openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:25-30`), all need
  valid time. A user who imports a running regimen and later remembers a dose change of
  three months ago cannot record it truthfully.
- Suggested fix: add an `effective_from` date to a version, separate from the recording time;
  allow a back-dated version with a mandatory reason and a visible flag; define one function
  "version in effect for this owner on this date" and use it for exports, planning and binding.

Source: docs/audit/2026-12-27/cross/architecture.md
