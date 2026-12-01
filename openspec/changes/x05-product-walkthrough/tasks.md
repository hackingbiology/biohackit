# Tasks — x05 product walkthrough

Fabio 2026-12-01: specify (almost) everything, then build every web interface and workflow on dummy but realistic demo data, with a functional and interaction review on top; backends afterwards. Order: x04 up to c2 first, then this change, then backends. Rules: demo data marked and isolated (spec), no new dependency without the licence gate, AI writes words only.

## TG-a Demo infrastructure (after x04 c1/c2)
- [ ] a1 (code) Demo build flag and mock layer in `frontend/src/lib/demo/` (hand-written, no dependency, Q836); fixed demo user (Q842); the banner on every page in demo mode (EN/IT/ZH, accessible); the real build contains no fixture.
- [ ] a2 (code) Fixture and contract check (`tools/demo/check.py`, standard library only) in gates.sh and CI: `"demo": true` on every fixture, no `frontend/demo` reference under `backend/`, contracts parse and resolve their references, fixtures validate against the contract, walkthrough coverage.
- [ ] a3 (data) Demo personas (Q841) and their base fixtures: profile, a year of lab results with real LOINC codes and invented values, intakes, protocols; every file says how its values were made.
- [ ] a4 (code) Staging serves the demo build (Q838).

## TG-b Specifications (one task per module, roadmap order; ecosystem scan first if missing)
- [ ] b05 (spec) M05 daily log, adherence, measurement planning
- [ ] b06 (spec) M06 n-of-1 studies, statistics, scientific method
- [ ] b07 (spec) M07 evidence layer and AI narration
- [ ] b08 (spec) M08 safety guardrails
- [ ] b09 (spec) M09 dashboards and doctor view
- [ ] b10 (spec) M10 genomics
- [ ] b11 (spec) M11 procurement and inventory, management and delegation, agent access
- [ ] b12 (spec) M12 community, analytics and open data
- [ ] b13 (spec) M13 hardening, onboarding (product side: first-run journey, help)

## TG-c Contracts (one task per module; M00–M04 describe existing endpoints)
- [ ] c00 (spec) contracts for M00–M02 existing endpoints
- [ ] c03 (spec) M03–M04 contracts (existing plus planned)
- [ ] c05 … c13 (spec) one task per module M05–M13, each after its b task

## TG-d Interfaces on demo data (one or more tasks per module, after its c task)
- [ ] d02 (code) M02 gaps: every M02 journey clickable in demo mode
- [ ] d03 (code) M03 catalogue and protocols
- [ ] d04 (code) M04 pills, therapeutics, nutrition, exercise
- [ ] d05 … d13 (code) one group per module M05–M13; every page with unit tests, axe check, EN/IT/ZH strings

## TG-e Review (per module, after its d tasks)
- [ ] e-mNN (docs) Walkthrough checklist `docs/review/walkthrough-mNN.md` for each module; a ticket with label `question` asks Fabio to review it on staging. Fabio's findings arrive as answers in docs/QUESTIONS.md and become spec deltas and tasks (planner rule).
