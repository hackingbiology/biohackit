# [M04] TG-g part 2b: generate and mark therapy sessions on /therapies
Labels: autodev, feature
Milestone: unknown
Parent: unknown

Goal: on the static /therapies page a signed-in user creates the pending sessions of a therapy for a chosen date window and marks each stored session done, partial, skipped or missed. Also fixes the therapy form's missing-unit message (WCAG 3.3.1, review ticket 1798057023).

Spec refs: m04-pills-therapeutics-nutrition-exercise TG-g; scenarios therapeutics-management::session-logged, ::session-scheduled-and-reminded, ::value-stored-with-its-unit.

Acceptance: frontend tests, lint, typecheck, build and the mobile gate pass; no backend change; no default dates.
