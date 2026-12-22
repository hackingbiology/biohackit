# [M03] TG-l part 3b: staff review queue and synonym approval page

Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: a static `/substances/review` page where a staff reviewer resolves or rejects queued names (explicit choice, confirm step) and approves unreviewed synonyms, on the existing staff endpoints only; a non-staff user sees a plain "reviewers only" sentence. Also clears the stale acknowledgment in the versioned-edit form after an edit.

Spec: M03 "Substance review pages for staff" (openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md).

Acceptance: the three scenarios are covered by tests in frontend/src/__tests__/substance-review.test.tsx; no backend change; mobile gate route added; gates green.
