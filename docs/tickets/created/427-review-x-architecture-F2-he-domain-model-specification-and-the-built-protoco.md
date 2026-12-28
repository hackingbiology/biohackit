# [review] The domain-model specification and the built protocol model have diverged, and the deviation is not recorded

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - The spec asks for three independently versioned entities and a composite that references
    their versions: `openspec/specs/domain-model/spec.md:17-23`, `:30-36`. The code has one
    `Protocol` row with one version history over all facets:
    `backend/protocols/models.py:72-110`, `backend/protocols/services.py:31`, `:126-158`.
  - "Intervention carries a cycle schema" with patterns and on/off days per intervention
    (`openspec/specs/domain-model/spec.md:38-44`): the only model that has it is an unused stub
    (`backend/core/models.py:29-39`; referenced only by `backend/tests/test_domain.py:72`). The
    protocol's `cycles` are a protocol-level list of label and day counts, not tied to an
    intervention (`backend/protocols/facets.py:204-211`).
  - "Intervention subtypes" (`openspec/specs/domain-model/spec.md:46-52`): the enum exists on the
    stub only (`backend/core/models.py:20-26`); procedures and hormonal items have no model.
  - The role of an analyte is stored twice with the same three values: as a required column of
    the analyte itself (`backend/core/models.py:42-45`, `:62`) and per measure of a protocol
    (`backend/protocols/facets.py:12`, `:214-225`). The same analyte can be a safety marker in one
    protocol and an efficacy marker in another, which a single role on the analyte cannot
    express; the spec text itself puts the role on the biomarker
    (`openspec/specs/domain-model/spec.md:54-55`), so this needs the same explicit decision.
  - `SafetyRule`, `AdherenceLog`, `WellnessCheck`, `Cohort`, `Study` and `Goal`
    (`openspec/specs/domain-model/spec.md:70-84`) have no class in `backend/`. Most belong to
    later modules; they are listed because adherence already exists in four other forms (F4) and
    goals are stored as text (`backend/protocols/facets.py:231-232`), so the later modules will
    not find the entities the spec names.
  - No change delta modifies these requirements: no change folder has a `domain-model` delta, and
    the M03 delta touches only "Versioning and change tracking" and adds requirements
    (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:1-3`, `:31-33`). The
    roadmap rule is "any deviation updates the spec in the same commit" (`docs/ROADMAP.md:7-9`).
- Why it matters: `management-and-delegation` builds on a `TreatmentPlan` that a manager adjusts
  as `Physician-Assigned` (`openspec/specs/management-and-delegation/spec.md:25-31`); a study
  needs a testing protocol with a battery per timepoint
  (`openspec/specs/studies-nof1/spec.md:9-10`); goals map to hallmarks and feed the planner. The
  M05-M12 specifications will be written against a domain model that the code does not have.
- Suggested fix: one explicit decision, written as a MODIFIED domain-model requirement: either
  accept the fused protocol (then say what a "TreatmentPlan version" and a "Goal" mean in it), or
  split the facets. Delete `core.Intervention` or make it the real item model of F1.

Source: docs/audit/2026-12-27/cross/architecture.md
