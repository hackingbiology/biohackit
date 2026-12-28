# [review] The subject context (age, sex, ancestry) is not connected to anything

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: the profile fields exist (`backend/accounts/models.py:69-74`) but no route writes
  them (`backend/accounts/urls.py:8-16`; `backend/accounts/views.py:86-88` is read-only). Ranges
  are selected for an empty subject: `backend/core/views.py:560-563`, `:578`;
  `backend/terminology/views.py:89`. PhenoAge takes the age as a query parameter
  (`backend/core/views.py:441-450`). The energy-expenditure read lists the profile fields as
  missing (`backend/protocols/nutrition.py:221-227`). One person has two public names with
  different rules, `User.username` and `Profile.display_name` (`backend/accounts/models.py:34`,
  `:68`), created by two code paths (`backend/accounts/serializers.py:53-57`,
  `backend/accounts/social.py:11-20`).
- Why it matters: stratified ranges, the sex/age percentile
  (`openspec/specs/dashboards-and-doctor-view/spec.md:77-83`), dose checks and cohort
  stratification all read the same subject facts
  (`openspec/specs/accounts-and-profiles/spec.md:37-43`).
- Suggested fix: a profile write route, one function `subject_of(user, on_date)` used by every
  range, clock and percentile computation, and one public name.

Source: docs/audit/2026-12-27/cross/architecture.md
