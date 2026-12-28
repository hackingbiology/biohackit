# [review] Documents that no longer describe the workflows

Labels: review
Parent: #401

Part of #401

Finding `c000-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift · Severity: low
- Evidence:
  - `openspec/changes/x04-self-contained-runtime/tasks.md:10` ticks "remove the Postgres service from CI"; `ci.yml:47-64` still defines one. It is the secondary job that Q727 asks for (`docs/QUESTIONS.md:578`), so the task text should say "from the main job".
  - `docs/portability-gate.md:9` says CI passes `origin/main` and the gate fails when the allowlist or the baseline grew; `docs/mobile-gate.md:11` and `:61` describe the same for the mobile job. On pushes the check cannot fail (F8).
  - `docs/mobile-gate.md:80` still says the CI job "has not run on GitHub yet".
  - `tickets.yml:3` documents `Milestone: Mxx — ...` and `Parent: #N`; the filed tickets use other shapes (F4).
  - `openspec/changes/m00-foundations/tasks.md:121-123`: the three items that confirm CI on GitHub are still open (F10).
- Suggested fix: correct the five places when F8, F4 and F10 are handled.

Source: docs/audit/2026-12-27/files/c000.md
