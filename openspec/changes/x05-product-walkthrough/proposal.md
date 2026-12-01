# x05 — Product walkthrough: every module specified, every screen clickable on demo data

## Why
Fabio, 2026-12-01: the roadmap is long. He wants to do product work at a high level and complete it early: specify (almost) everything, then build the web interfaces and web workflows of every module on dummy but realistic example data, and review functional specification and user interaction as a whole, with a review process on top, before the backends of the later modules are written.

Agreed approach (Fabio approved the order on 2026-12-01):
1. finish x04 up to c1/c2 (static frontend served by Django), because the demo builds on it;
2. write the OpenSpec change of every module still without one (M05–M13);
3. per module: an API contract, then the real pages and flows on a mock layer that answers that contract with demo data, then Fabio's review of the module on staging;
4. backends afterwards, implementing contracts Fabio has already reviewed.

Nothing is a throw-away prototype: pages use the real stack and components (accessibility, i18n), the mock layer is removed per endpoint as the real backend arrives, and the contracts become the backend's acceptance tests.

## What changes
- **Specifications first:** an OpenSpec change (proposal, tasks, spec deltas, open questions with defaults) for each of M05–M13, preceded by its ecosystem scan when missing (x01 rule). Capability specs already in `openspec/specs/` are the starting point.
- **API contracts:** one OpenAPI 3.1 file per module (`openspec/changes/<module>/api.yaml`), validated by the gates; existing M00–M04 endpoints are described too, so the demo covers the whole product.
- **Demo data, never mistaken for real data:** demo fixtures live only in `frontend/demo/` as JSON, every file carries `"demo": true` and a note on how it was made; values are plausible but invented and are never used as reference data, seeds, ranges or in exports; real identifiers (LOINC codes and names, UCUM units) may be used because they are real vocabulary, not data.
- **Mock layer:** a small hand-written layer in the frontend API client (no new dependency) that, when the build is made in demo mode, answers requests from the fixtures according to the contract; the backend never loads demo files.
- **Demo mode:** a build flag; every page in demo mode shows a fixed, translated, accessible banner "Example data — not real measurements, not medical advice"; staging serves the demo build.
- **Review process:** per module a walkthrough checklist (`docs/review/walkthrough-<module>.md`): user journeys to click, the spec scenarios each screen covers, open questions; Fabio's findings are recorded as answers in `docs/QUESTIONS.md` and turned into spec deltas and tasks.

## Impact
- Changes the build order (not the frozen criteria) of `docs/ROADMAP.md`: product walkthrough before the backends of M05–M13.
- New: `frontend/demo/`, `frontend/src/lib/demo/`, `docs/review/`, `api.yaml` per module change, a contract/fixture check in `tools/autodev2/gates.sh` and CI.
- Backend work on M03/M04 and the LOINC tasks 2–4 continues after the walkthrough of the module concerned.

## Decisions (defaults, see docs/QUESTIONS.md Q836–Q842)
Q836 hand-written mock layer, no MSW; Q837 demo fixtures may use real vocabulary codes, never real people or real measurements; Q838 staging serves the demo build, the real build runs elsewhere only when a backend exists; Q839 one review per module, in roadmap order, not blocking: work continues on the next module with defaults; Q840 OpenAPI 3.1 contracts written by hand and checked by a standard-library validator; Q841 demo personas (3: a self-tracker, a person on a clinician-guided protocol, a researcher running an n-of-1 study); Q842 the demo build is static and has no sign-in (a fixed demo user).
