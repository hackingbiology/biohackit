# [review] On a push to main the "may only shrink" checks compare the tree with itself

Labels: review
Parent: #401

Part of #401

Finding `c000-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug · Severity: medium
- Evidence: `.github/workflows/ci.yml:160` and `:173` (base ref `origin/main`), `:3-5` (push to main); `tools/mobile/mobile_gate.py:138-159`; `tools/portability/check.py:217-238` and `:241-265`. The documentation describes the rule as active in CI: `docs/portability-gate.md:9`, `docs/mobile-gate.md:11` and `:61`.
- Reason: in a push run the checkout fetches all branches and then makes sure `origin/main` is the pushed commit, which is also HEAD. So `git merge-base origin/main HEAD` is HEAD, the "base" file is the current file and the set of added entries is always empty.
- Failure scenario: a commit pushed to main adds an entry to `frontend/e2e/mobile-allowlist.json` together with the page that fails axe at 320 px, or a migration to `tools/portability/allowlist.json`, or a service to `tools/portability/compose_services.json`. CI is green. All work reaches main by direct push (`tools/autodev2/orchestrator.py:359`), so in CI the rule only ever applies to pull requests. The local gates enforce it for orchestrator merges (`tools/autodev2/gates.sh:65-69`); a push made outside the orchestrator is checked by nothing. The scenario "Mobile gate blocks a page that fails" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:21-23`) is then not met by CI: the failing page passes because its allowlist entry arrived in the same push.
- Suggested fix: pass the previous head on push events and the target branch on pull requests, for example `BASE: ${{ github.event_name == 'pull_request' && format('origin/{0}', github.base_ref) || github.event.before }}`; both gates already exit 2 when the base is not a commit.

Source: docs/audit/2026-12-27/files/c000.md
