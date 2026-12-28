# [review] When a label or milestone is not accepted, the ticket is filed with no label and no milestone, silently

Labels: review
Parent: #401

Part of #401

Finding `c000-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug (silent alteration of data) · Severity: medium
- Evidence: `.github/workflows/tickets.yml:34` (`|| gh issue create -t "$title" -b "$body"`), `:32-33`.
- Evidence in the repository: ten filed tickets carry a placeholder instead of a milestone title, for example `docs/tickets/created/222-m04-tgg-therapy-catalog-typed-parameters.md:3` (`Milestone: unknown (Q208)`), `docs/tickets/created/227-x03-b1-mobile-gate-playwright-axe.md:3`, `docs/tickets/created/377-m03-tgl4-product-label-pages.md:3`. The same module is written in several ways: `M02 Blood Layer` (24 files), `M02` (3), `M02 Blood layer` (2); `M00 Foundations` (12), `M00 — Foundations` (1); `X05` (20), `X05 Product walkthrough` (9). `gh issue create` refuses a milestone or label it does not find, so for these files the second call ran and also dropped `Labels: autodev, feature`.
- Why it matters: issues cannot be found by label or milestone and nothing reports it. The spec asks that the digest be "filed as a `digest` issue" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:47`): if that label is ever missing, the digest is filed unlabelled.
- Related: `Parent:` is free text. More than 40 tickets say `Parent: unknown…` (for example `docs/tickets/created/118-m02-tga2-analyte-category-dexa-microbiome-provenan.md:5`), which becomes the first line "Part of unknown (Q60)" of the issue (`tickets.yml:28`).
- Suggested fix: check header values first (`Parent: #<digits>`, milestone among the existing ones, labels created with `gh label create --force` or required to exist); if the milestone is the problem, retry without the milestone only; when anything is dropped, say so in the issue body and with a `::warning::`.

Source: docs/audit/2026-12-27/files/c000.md
