# [review] Static analysis is narrow and warnings are not gated

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- Semgrep: `p/django` on `backend` and `p/typescript` on `frontend/src` (`tools/semgrep/semgrep_gate.py:22-25`). Not scanned: `tools/`, `frontend/public/` (the hand-written service worker), `frontend/e2e/`, configuration files. Only ERROR fails (`:117`). WARNING findings are printed in the middle of the output, which nobody sees (F1).
- ruff selects E, F, I, N, W and UP (`backend/pyproject.toml:54-55`). The code carries suppressions for rule families that are not selected: `# noqa: BLE001` (`backend/jobs/worker.py:136`, `:180`), `# noqa: S603` (`backend/tests/test_jobs_race.py:76`), `# noqa: S310` (`backend/tests/test_cli_serve.py:135`, `:137`). The authors assumed checks that do not run. The implementer rule "no broad excepts" (`tools/autodev2/prompts/implementer.md:11`) has no lint behind it.
- ESLint: `next/core-web-vitals` and `next/typescript` only (`frontend/eslint.config.mjs:17-19`). `frontend/package.json:9` calls `next lint`, which is deprecated since Next.js 15.5 and removed in 16 (not re-verified). It does not lint `e2e/`.
- pytest has no `filterwarnings` (`backend/pyproject.toml:42-47`). Local state: a recent run ended with 1,454 warnings.

**Why it matters**

- Rules that the code already tries to satisfy are not enforced, so new code need not satisfy them.
- A security finding at WARNING level passes without being seen.

**Suggested fix**

1. Add the ruff families S, B, BLE, DJ, PT and RUF with a baseline. RUF100 reports a `noqa` that suppresses nothing.
2. Add rule sets for plain Python, JavaScript and React (pinned, see F5) and scan `tools/` and `frontend/public/`.
3. Fail on WARNING for a reviewed list of rule ids.
4. Enable the recommended `jsx-a11y` rules and call the ESLint CLI directly.
5. Turn Django's deprecation warnings into errors.

Source: docs/audit/2026-12-27/cross/ci-gates.md
