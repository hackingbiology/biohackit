# [review] Tool versions float or are old, and are set in several places

Labels: review
Parent: #401

Part of #401

Finding `c000-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability · Severity: low
- Evidence: `.github/workflows/ci.yml:11`, `:49`, `:97`, `:131`, `:164` (`ubuntu-latest`); actions by major tag (`:17`, `:22`, `:106`, `:111` and their copies); `:113` and `:147` (Node 20) next to `tools/mobile/mobile_gate.py:42` (20.20.2) and `frontend/package.json:52` (`node >=18`); `:108` and `:142` (`version: 9`) next to `frontend/package.json:39` (`pnpm@9.15.9`); `:52` (`postgres:16`); `:160`, `:173`, `:177-178`, `:181` (the runner's own `python3`); `frontend/package.json:9` (`next lint`, announced as removed in the next major of Next.js).
- Why it matters: Node 20 is past its upstream end of life (April 2026 by the Node.js release schedule; not re-checked here) and holds the test tools back (`docs/QUESTIONS.md:541`, open question Q526). `ubuntu-latest` will change under a pinned Playwright 1.61.1, whose `--with-deps` knows a fixed list of distributions. CI, the images and the gate each name their own versions.
- Suggested fix: name the runner image; answer Q526 and set the Node version once; use `package_json_file: frontend/package.json` instead of `version: 9`; add Dependabot for `github-actions`.

Source: docs/audit/2026-12-27/files/c000.md
