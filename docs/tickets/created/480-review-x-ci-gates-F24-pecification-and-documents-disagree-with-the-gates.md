# [review] Specification and documents disagree with the gates

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F24` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- "Weakened gate rejected ... the merge is refused and a ticket is opened" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:17-19`). A `failed-gates` task opens no ticket (`orchestrator.py:460-462`). Tickets are filed at `:471` and `:506` only.
- "covered by at least one passing test" (`spec.md:4`): see F2.
- "Strict type checking on new backend apps" (`spec.md:150`): see F13.
- "Deterministic quality gates" (`gates.sh:2`; `spec.md:14-15`): see F5.
- `openspec/changes/m00c-autodev-v2/tasks.md:15` (pnpm audit gate, "PARTIAL") and `:18` (Playwright and axe) are open, while `gates.sh:59-60` and `:65-66` run both steps.
- `docs/TRACEABILITY.md:3` gives 47 of 334; the digest of the same tree gives 342 of 602 (`docs/digest/2026-12-27.md:3`).

**Why it matters**

- The specification is the reference of this project ("OpenSpec first", `docs/ROADMAP.md:7-9`). A reader of it expects controls that are not there.

**Suggested fix**

- Correct the four sentences when the matching finding is fixed, or now, to say what the gates do today. Tick or re-scope the two tasks.

Source: docs/audit/2026-12-27/cross/ci-gates.md
