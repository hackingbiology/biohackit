# [review] Laboratory and method are free text, and the interval printed on a report is not stored

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F28` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: a result's laboratory and method are text columns (`backend/core/models.py:300-301`;
  the report's laboratory `:232`); a reference range is tied to a laboratory and a method by text
  too (`backend/terminology/models.py:177-178`) and is matched by comparing normalised strings
  (`backend/core/result_ranges.py:88-96`, `backend/core/views.py:97-98`). A result has no field
  for the reference interval the laboratory printed (`backend/core/models.py:293-334`); the CSV
  format has no column for it (`backend/core/lab_import.py:34-36`) and the OMOP row leaves
  `range_low` and `range_high` empty (`backend/core/omop.py:28-29`, `:43-64`). Aggregation
  eligibility asks only that both texts are not blank (`backend/core/models.py:347-352`).
- Why it matters: analytics compare people "using the z-score relative to the originating
  laboratory's range" (`openspec/specs/analytics-and-open-data/spec.md:36-41`), and the calculated
  badge states whether results come from a single laboratory
  (`openspec/specs/community-and-social/spec.md:55-61`). Both need to know that two results come
  from the same laboratory and what that laboratory's interval was on the day.
- Suggested fix: a laboratory registry with aliases, the reported interval stored on the result
  as printed (low, high, unit, text), and the method as a coded value where a code exists.

Source: docs/audit/2026-12-27/cross/architecture.md
