# [review] The "may only shrink" rules do nothing in CI on a push to main

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `ci.yml:160` and `:173` pass `origin/main` as the base.
- On a push event the checked-out commit is `origin/main`. The merge base is the commit itself, so the allowlist and the baseline are compared with themselves (`tools/mobile/mobile_gate.py:138-159`, `tools/portability/check.py:217-265`).
- The rule works for pull requests and in the local gates.

**Why it matters**

- A commit that reaches main outside the orchestrator can add an allowlist entry, and CI stays green.

**Suggested fix**

- On a push event pass `${{ github.event.before }}` as the base. Keep `origin/main` for pull requests.

Source: docs/audit/2026-12-27/cross/ci-gates.md
