# [review] No self-hosting guide; the biohackit command the messages name is not installed (high)

Labels: review
Parent: #401

Part of #401

Finding `x-docs-onboarding-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- Evidence: `openspec/changes/x04-self-contained-runtime/tasks.md:28,31` (e1 package and e3
  guide open), `backend/pyproject.toml:21-22` (script declared, no `[build-system]`),
  `backend/biohackit/cli.py:185-187,193-196` (messages say "Install biohack.it again" and
  "biohackit serve --port N"), `openspec/changes/x04-self-contained-runtime/tasks.md:23`
  ("until then `python -m biohackit.cli serve`", recorded only there).

Source: docs/audit/2026-12-27/cross/docs-onboarding.md
