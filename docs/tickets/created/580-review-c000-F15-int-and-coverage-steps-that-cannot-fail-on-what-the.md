# [review] Lint and coverage steps that cannot fail on what they look at

Labels: review
Parent: #401

Part of #401

Finding `c000-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: a11y-i18n / test · Severity: low
- Evidence: `.github/workflows/ci.yml:120-121` runs `next lint` (`frontend/package.json:9`) without `--max-warnings`; `frontend/eslint.config.mjs:18` extends `next/core-web-vitals`, in which the installed eslint-config-next 15.5.29 sets every `jsx-a11y` rule to "warn". `next lint` covers `src/` only, so `frontend/e2e/*.ts` and `frontend/playwright.config.ts` are not linted (they are type-checked by the mobile gate). `ci.yml:34-38` lints `backend/` only: the Python under `tools/` (about 6,200 lines, including the gates CI runs) is not linted or format-checked anywhere. `ci.yml:126-127` computes Jest coverage (`frontend/package.json:11`) with no threshold (`frontend/jest.config.js:15-23`) and uploads nothing.
- Why it matters: a missing `alt` text or an invalid ARIA attribute found by the linter prints a warning and CI stays green, in a project whose rule is WCAG 2.2 AA.
- Suggested fix: `next lint --max-warnings 0 --dir src --dir e2e`; run ruff on `tools/`; set a coverage threshold or drop `--coverage`.

Source: docs/audit/2026-12-27/files/c000.md
