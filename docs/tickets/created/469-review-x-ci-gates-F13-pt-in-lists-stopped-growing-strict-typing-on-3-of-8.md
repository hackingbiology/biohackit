# [review] Opt-in lists stopped growing: strict typing on 3 of 8 packages, mutation testing on one file

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- Typing:
  - `tools/mypy/strict_apps.txt:1-3` lists terminology, substances and jobs. Not listed: accounts, biohackit, core, demo, protocols (`backend/biohackit/settings.py:66-73`).
  - By line count of Python outside tests and migrations, the strict apps are 4,494 of 15,996 lines, 28 %.
  - The requirement is titled "Strict type checking on new backend apps" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:150-151`). A new app is strict only when someone adds it to the list.
  - The gate fails only when the list is empty or names a missing path (`tools/mypy/mypy_gate.py:39-45`). Removing an app passes. One test pins `backend/terminology` only (`backend/tests/test_mypy_gate.py:111-112`).
  - In the strict apps the DRF base classes are `Any` (`backend/terminology/views.py:7-13`, `:43`). Strict mode does not see through views and serializers.
- Mutation testing:
  - `tools/mutmut/targets.txt:2` names one module, `backend/terminology/services.py`. The task asked for "statistics/unit-conversion modules" (`openspec/changes/m00c-autodev-v2/tasks.md:10`).
  - Numeric code that is not a target: `backend/core/phenoage.py`, `calculated_markers.py`, `cadence.py`, `result_ranges.py`, `decimal_storage.py`, `plausibility.py`, and the posology code under `backend/protocols/`.
  - `backend/tests/test_mutmut_gate.py:160-161` asserts that the list is exactly that one file. Adding a target needs a change to the test.

**Why it matters**

- Roadmap criterion 4 asks for "deterministic code for every number, threshold, mapping and statistic" (`docs/ROADMAP.md:16-18`). Mutation testing protects it for one file.
- The lab layer, where the numbers are, has neither strict typing nor mutation testing.

**Suggested fix**

1. Invert the mypy list: every package under `backend/` is strict unless it is in a baseline file that may only shrink, with the same rule as the mobile allowlist.
2. List the numeric modules as mutation targets and replace the equality assertion with "contains at least".
3. Add the DRF stubs to the mypy environment after the licence check.

Source: docs/audit/2026-12-27/cross/ci-gates.md
