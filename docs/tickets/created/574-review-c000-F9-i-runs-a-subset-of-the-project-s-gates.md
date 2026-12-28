# [review] CI runs a subset of the project's gates

Labels: review
Parent: #401

Part of #401

Finding `c000-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: medium
- Evidence: the jobs of `ci.yml` against the 24 steps of `tools/autodev2/gates.sh`. In CI: ruff check and format, pytest on both databases, eslint, tsc, jest, mobile, portability, demo stubs and dataset, contracts (11 steps). Not in CI: missing migrations (`:22`), traceability and scenario coverage (`:32-36`), licences (`:38-39`), coverage of changed backend files (`:41-42`), pip-audit (`:44-45`), openspec validate (`:47-48`), semgrep (`:50-51`), mypy (`:53-54`), mutmut (`:56-57`), pnpm audit (`:59-60`), landscape data (`:62-63`), secret-like strings (`:17-18`). The `dev-process` spec has a requirement for most of them (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:68`, `:94`, `:101`, `:116`, `:135`, `:150`, `:165`); they are enforced only on the autodev host.
- Why it matters: a pull request from a contributor, or a push not made by the orchestrator, is checked by ruff, pytest, eslint, tsc, jest and four scripts. A model change without a migration, a type error in a strict app, an AGPL-incompatible dependency or a dependency with a known advisory passes CI. Nobody outside the host can see that the gates passed.
- Suggested fix: one CI job that calls the same gate script (with the autodev-only steps behind a flag), so the two lists cannot drift; or add the cheap ones now (`makemigrations --check --dry-run`, `tools/trace/matrix.py --strict`, licences, landscape, openspec validate) and run the slow ones (mutmut, semgrep, the two audits) on a schedule.

Source: docs/audit/2026-12-27/files/c000.md
