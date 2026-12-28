# [review] Actor foreign keys cascade: erasing an actor deletes other users' history or blocks the erasure

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium (latent while the owner is the only actor; it becomes high with delegation)
- Evidence: `backend/protocols/models.py:123-125` (`ProtocolVersion.actor`), `:145-147` (`ChangeEvent.actor`), `:223-229` and `:431-437` (`state_set_by`), `:293-295` (`IntakeConstraint.created_by`), all `on_delete=CASCADE`; `backend/protocols/models.py:162-164` (`Publication.version` is `RESTRICT`); `backend/protocols/services.py:134` (the next version number is `count() + 1`); `backend/protocols/intake_export.py:29-35` (the code already expects a state set by someone else); `openspec/specs/management-and-delegation/spec.md:33-39` ("the history records the manager as actor"); `docs/QUESTIONS.md:258` (Q85, point 4).
- Why it matters: the planned managing user (mentor, doctor, clinic) and staff acting on a curated protocol are actors who are not the owner. When such an actor erases their account, Django cascades through every version they wrote on other people's protocols, with its change events, intake events and acknowledgments. If a publication pins one of those versions, the erasure fails with `RestrictedError` instead. If a middle version is deleted, `count() + 1` collides with an existing number and every later edit of that protocol fails. The same holds for an intake or session whose state the actor set. `ActivationAcknowledgment.actor` and the substance models already use `SET_NULL`, so the pattern exists. A related ownership point: a curated protocol belongs to the staff account that created it (`backend/protocols/services.py:298-299,314`, `backend/protocols/models.py:73-75`), so erasing that person's account deletes team content and the lineage of every fork of it.
- Suggested fix: make actor fields `SET_NULL` and keep a non-personal label beside them (role, "erased account"). Relax the two "state, actor and time together" CHECKs to allow a missing actor when the state is set. Number versions from the highest stored number. Give curated protocols an organisation owner that is not a person. Add an erasure test where the actor is not the owner.

Source: docs/audit/2026-12-27/cross/data-model.md
