# [review] Ownership is the signed-in user everywhere; there is no actor/subject model

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - 56 inline owner filters in 20 files (pattern `owner=request.user` and equivalents, for example
    `backend/core/views.py:352`, `backend/protocols/views.py:117`,
    `backend/protocols/therapy_views.py:154`); no permission class or shared queryset helper exists
    for owned data.
  - Services compare actor and owner and refuse a difference:
    `backend/protocols/intake.py:99-100`, `backend/protocols/therapy.py:171-172`, `:270-271`. The
    export rule treats a state set by anyone but the owner as not exportable:
    `backend/protocols/intake_export.py:29-35`.
  - Actor foreign keys cascade: `backend/protocols/models.py:123-125` (version actor), `:145-147`
    (change-event actor), `:223-229` and `:431-437` (`state_set_by`), `:293-295` (`created_by`).
    Other actor fields use `SET_NULL` (`backend/protocols/models.py:179-184`,
    `backend/substances/models.py:85-91`). With a manager as actor, erasing the manager's account
    would delete versions, events and marks of the managed person.
  - No actor at all on a lab report, on a validation-state change, on an exercise mark or on a
    nutrition day: `backend/core/models.py:226-249`, `:354-359`,
    `backend/protocols/models.py:648-663`, `:552-565`.
  - The owner field has two names: `user` (`backend/core/models.py:158`) and `owner`
    (`backend/core/models.py:229`).
  - There is no inventory of what a person owns. Erasure relies on cascades
    (`backend/accounts/views.py:202-203`), and the notice shown before erasure is a fixed list of
    four kinds of data (`backend/accounts/views.py:175-180`) that does not name protocols,
    intakes, therapies, nutrition, exercise or products. The full personal export
    (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:3-13`) has no code
    yet and will need the same inventory.
- Why it matters: M11 lets a manager "administer, measure, monitor" for others, with every action
  attributed (`openspec/specs/management-and-delegation/spec.md:25-39`); agent tokens are
  per-profile and read-only (`openspec/specs/agent-access/spec.md:9-15`); the doctor sheet is
  read without an account (`openspec/specs/dashboards-and-doctor-view/spec.md:46-52`). Each of
  these is a second principal on the same data, and today the rule "who may see or change this"
  is written 56 times.
- Suggested fix: one function that resolves a request to (actor, subject, scope), one queryset
  helper per owned model that takes the subject, and one permission layer. Actor columns never
  cascade (keep the actor as a protected reference or a stored label). Add an actor to lab
  reports and to validation-state changes. A base class or registry for person-owned models, used
  by erasure, export, the snapshot and a test that fails when a new model is not declared. Do
  this before the M11 contract is written.

Source: docs/audit/2026-12-27/cross/architecture.md
