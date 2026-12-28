# [review] aggregation_eligible ignores unit and date, and nothing ties the flag to its inputs

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:334,347-352` (eligible = laboratory and method and a confirmed state); `backend/core/models.py:354-359` (only the model keeps it in step); `backend/core/models.py:306-314` (`reported_unit_ref` is null when the unit is not a stored UCUM unit) and `:303` (`collected_at` nullable); `backend/core/lab_import.py:274-278` (a confirmed CSV row is stored `user_confirmed`); `openspec/specs/analytics-and-open-data/spec.md:43-44` ("only measurements carrying LOINC + UCUM + declared provenance"); `openspec/specs/data-standards-and-typing/spec.md:25-31`; `openspec/changes/m01-terminology-reference-data/specs/terminology-reference-data/spec.md:20-22` (an unknown unit is "never silently stored as free text").
- Why it matters: the flag is the stored contract for future aggregation and open data. A result whose unit string matches no stored unit, that has no normalised value and no collection date, is eligible as long as it has a laboratory, a method and a confirmed state. The research export requires UCUM coding. Also, the flag is a stored copy of a rule: a queryset `update()` of the state or of the laboratory leaves it stale, and the database does not object.
- Suggested fix: decide what the flag means. Either extend the rule (recognised unit, a collection date) or rename it to what it covers (provenance complete) and apply the other filters in the export query. Add a CHECK that states the implication, for example: eligible is false, or laboratory and method are non-empty and the state is one of the two confirmed states.

Source: docs/audit/2026-12-27/cross/data-model.md
