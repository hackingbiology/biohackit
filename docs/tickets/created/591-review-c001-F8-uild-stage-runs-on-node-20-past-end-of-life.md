# [review] Build stage runs on Node 20, past end-of-life

Labels: review
Parent: #401

Part of #401

Finding `c001-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness / low (build tool chain only; the final image contains no Node).
- **Evidence:** `Dockerfile:10`; `.github/workflows/ci.yml:113`, `:147`; `tools/mobile/mobile_gate.py:40-42` (`NODE_VERSION = "20.20.2"`, "the Dockerfile and CI use Node 20");
  `tools/staging/smoke.py:41-42`; `frontend/package.json:51-53` (`"node": ">=18"`), contradicted by `docs/mobile-gate.md:76` (the build stops on Node 18).
- **Why it matters:** Node.js 20 reached end-of-life on 2026-04-30 according to the Node.js release schedule (from the reviewer's knowledge; not re-checked online, network calls were out of scope).
  The runtime that executes the allowed install scripts (`frontend/package.json:41-43`) and the bundler no longer gets fixes, and the Corepack bundled with it, which fetches and verifies pnpm (`Dockerfile:13`, `:20`), is frozen.
  All four places pin the same line, so the project will meet the forced upgrade in one step, on the day a dependency drops Node 20.
- **Suggested fix:** move the four places together (Dockerfile, CI, mobile gate, smoke) to a maintained LTS line and make `engines.node` say what is true.
  Newer Node lines no longer bundle Corepack (reviewer's knowledge), so decide at the same time how pnpm is installed, and add the integrity hash to `packageManager`
  (`frontend/src/__tests__/pnpm-build-policy.test.ts:28` already allows the `+sha...` suffix).

Source: docs/audit/2026-12-27/files/c001.md
