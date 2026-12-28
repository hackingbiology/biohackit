# [review] Therapies, nutrition and exercise live outside the protocol

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence: `Therapy` has an owner and a type and no protocol
  (`backend/protocols/models.py:374-389`); a therapy type is "visible to its owner only"
  (`backend/protocols/models.py:328-330`, `docs/QUESTIONS.md:479`, Q201). `NutritionPlan` and
  `ExerciseProfile` are one row per user (`backend/protocols/models.py:481-483`, `:611-613`).
  Publication and fork know two facets only (`backend/protocols/publication.py:17`). Their routes
  sit under `/api/protocols/` although no protocol is addressed (`backend/protocols/urls.py:7-27`).
- Why it matters: the product statement is that every intervention, including procedures, is in
  the public one-click-copyable catalog (`openspec/project.md:29`), and the domain model lists
  exercise, device/therapy, procedure and nutrition as intervention subtypes
  (`openspec/specs/domain-model/spec.md:46-52`). As built, a published or forked protocol can
  never contain a sauna, a fasting pattern or a training plan; they are not versioned with it,
  not in its diff, not in a cohort definition, and not in the doctor sheet's "everything taken".
- Suggested fix: decide with F1 and F2: either these become typed items of the protocol (the
  typed-parameter design of `TherapyParameter` fits an item subtype well), or the spec is changed
  to say they are personal settings outside protocols, and the copy and cohort requirements are
  narrowed accordingly.

Source: docs/audit/2026-12-27/cross/architecture.md
