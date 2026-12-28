# [review] Gates that do not exist

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F23` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low (each)

**Evidence** (searched for and not found)

- Dead links: no check of internal links in `docs/**/*.md`, in the generated documentation pages, or of the `href`s of the app against the route list. The route list exists (`frontend/e2e/routes.ts:72-74`).
- Bundle size: the output of `next build` is not read, and there is no budget.
- Accessibility beyond F10: no desktop or dark-mode run.
- Containers and scripts: no Dockerfile lint, no shell lint for `gates.sh` and `run.sh`, no workflow lint.
- Licence headers: some files carry an SPDX line and others do not (`tools/licence/check_licences.py:1`, `tools/trace/matrix.py:1-2`). Nothing checks.
- Commit messages: "Every commit message references issues" (`tools/autodev/PROMPT.md:24`; `tools/autodev2/prompts/implementer.md:15`). The squash message takes `refs` from the planner unchecked (`orchestrator.py:474-476`).
- Migrations: no explicit step in CI (F3), and no check that a migration can be reversed.
- Language: no check for user-facing strings written into a page. It is a reviewer lens only (`tools/autodev2/prompts/reviewer.md:7`).
- Generated files: `docs/TRACEABILITY.md` has no in-sync test (F2).

**Why it matters**

- The roadmap criteria on accessibility, documentation and the ticket trail rest on review for these points.

**Suggested fix**

- Add them in this order of value for the effort: dead links (the data is already there), the commit-message check, the explicit migrations step in CI, the Dockerfile and shell lint, the bundle budget.

Source: docs/audit/2026-12-27/cross/ci-gates.md
