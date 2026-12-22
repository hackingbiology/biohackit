# [M03] TG-l part 3a: substance catalog page for signed-in users
Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: a static `/substances` page where a signed-in user browses the substance catalog and looks up a name with the existing resolve endpoint; also fixes the review findings on the protocol state and versioned-edit forms (stale acknowledgment, raw `acknowledge:` alert, spec wording).

Spec refs: openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md "Substance catalog page for signed-in users"; specs/protocols/spec.md "Protocol state and versioned edit actions for the owner".

Acceptance: `python3 tools/trace/matrix.py --json` lists the three new scenarios as covered; frontend tests, lint, typecheck and build pass; mobile gate covers `/substances`; no backend change.
