# M05 Daily log & adherence, measurement planning — OpenSpec Change Proposal (DRAFT, interim revision)

> **Status: DRAFT, interim revision 1 (written 2026-12-20 by a static drafting lane: no code run, no test run, no git, no network).**
> Written incrementally so that an abrupt stop loses little. This revision holds the evidence read so far; the final
> structure (Why / What changes / Impact / Decisions / Questions for Fabio) replaces it in the next revision.
> Companion files in this directory (`design.md`, `tasks.md`, `specs/*/spec.md`) may still be absent or skeletons.
> Target location once accepted: `openspec/changes/m05-daily-log-measurement-planning/` (x05 task c05, `openspec/changes/x05-product-walkthrough/tasks.md:30`).

**Roadmap row:** 5, "Daily log & adherence, measurement planning", capabilities `daily-log-and-adherence`, `measurement-planning`, status `todo` (`docs/ROADMAP.md:32`).

## Findings so far (evidence, repo-relative path:line)

### What the specs ask
- `daily-log-and-adherence` main spec, four requirements: daily check-off with dose and slot pre-resolved; four-state adherence with daily and cumulative adherence; wellness check; adherence qualifies data downstream (`openspec/specs/daily-log-and-adherence/spec.md:9-38`).
- M04 delta on the same capability: one stored name per state, set only by the user; intake export; in-app reminders (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md:3-75`).
- s01 delta: reminders for intake, due tests and restock (`openspec/changes/s01-spec-discovery/specs/daily-log-and-adherence/spec.md:3-14`).
- `measurement-planning` main spec, five requirements: computed panel; phase-dependent cadence; pooling into one draw; Overdue as a safety signal (pauses with the protocol); calendar, year and table views with the Study overlay (`openspec/specs/measurement-planning/spec.md:9-49`).
- s01 delta: lab request generated from a pooled draw; measurement appointments recorded and closed by the result (`openspec/changes/s01-spec-discovery/specs/measurement-planning/spec.md:3-21`).
- x03 delta: the Today read lists intakes, therapy sessions and exercise sessions; "Planned measurements SHALL be left out until M05 exists" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:3-4`).

### What the code already provides
- Stored intake events with the four states, set only by the owner: `backend/protocols/models.py:195-264`, `backend/protocols/intake.py:91-110`.
- Read-only daily intake schedule with dose and slot from the version snapshot, plus in-app reminders: `backend/protocols/daily_schedule.py:71-86`.
- Today list (intakes, therapy sessions, exercise sessions) and one-call intake marking: `backend/protocols/today.py:74-83`, `backend/protocols/daily_log_views.py:49-91`, routes `backend/protocols/daily_log_urls.py:6-11`.
- Today page with a single "Done" action per row: `frontend/src/app/today/page.tsx:48-65`, client `frontend/src/lib/today.ts:72-76`.
- Typed cadence and due dates: `backend/core/cadence.py:101-126`.
- Protocol `measures` facet (LOINC code + purpose `efficacy | safety | baseline`): `backend/protocols/facets.py:12`, `backend/protocols/facets.py:214-225`.
- Three range tables, structure only: `backend/terminology/models.py:176-195`.

### Gaps found
- No production caller creates intake events: `generate_intake_events` is called only from tests (`backend/protocols/intake.py:26`; callers are all under `backend/tests/`).
- A protocol intervention has only a free-text `schedule`, no typed cadence (`backend/protocols/facets.py:164-173`; Q162 at `docs/QUESTIONS.md:415`).
- No adherence percentage is computed anywhere; nutrition days are stored with two other names and feed nothing (Q451, `docs/QUESTIONS.md:511`).
- No wellness check model, endpoint or page exists (no match for "wellness" under `backend/` or `frontend/src/`).
- No planner entity exists: no safety rule, no panel, no plan item, no draw, no appointment, no calendar (Q163 `docs/QUESTIONS.md:417`, Q377 `docs/QUESTIONS.md:509`).
- No demo dataset is committed (`docs/DEMO-DATA.md:8-15`), and a demo protocol is a Draft without a version, so it can have no intake event (Q1445-Q1447, `docs/QUESTIONS.md:675-679`).

## Why
(next revision)

## What changes
(next revision)

## Impact
(next revision)

## Questions for Fabio
(next revision — open decisions are listed here, never guessed)
