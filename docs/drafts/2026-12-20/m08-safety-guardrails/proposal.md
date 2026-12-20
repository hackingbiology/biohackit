# M08 Safety Guardrails — OpenSpec Change Proposal (DRAFT, work in progress)

**Status:** DRAFT in progress — written incrementally so that an abrupt stop loses little. This revision holds the findings read so far; the final structure (Why / What changes / Impact / Decisions / Questions for Fabio) follows in the next revision.
**Author:** Fable static drafting lane (no code run, no tests run, no git) · **Date:** 2026-12-20
**Roadmap row:** `docs/ROADMAP.md:35` (module 8, capability `safety-guardrails`, status `todo`)
**Capabilities in scope:** `safety-guardrails`

## Findings so far (evidence, repo-relative path:line)

### What the main spec asks (six requirements)
- Mandatory baseline AND risk acknowledgment before `Active` — `openspec/specs/safety-guardrails/spec.md:9-23`
- Safety markers inherited automatically — `openspec/specs/safety-guardrails/spec.md:25-30`
- Dose sanity check on three levels — `openspec/specs/safety-guardrails/spec.md:32-38`
- Interaction and critical-value alerts — `openspec/specs/safety-guardrails/spec.md:40-45`
- Escalation with a ready sheet — `openspec/specs/safety-guardrails/spec.md:47-53`
- Heightened acknowledgment for research-level or animal-derived dosing — `openspec/specs/safety-guardrails/spec.md:55-61`
- s01 additions: "Platform describes and never prescribes", "LLM-assisted curation requires human review" — `openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-29`

### What the code already provides
- Heightened acknowledgment gate (research level / animal-derived) with an append-only log: `backend/protocols/services.py:194-227`, `backend/protocols/services.py:273-285`, model `backend/protocols/models.py:170-192`.
- Per-weight posology gating and provenance tags: `backend/protocols/facets.py:94-116`, `backend/protocols/facets.py:193-201`.
- `measures` facet with purposes `efficacy | safety | baseline`, keyed by LOINC code: `backend/protocols/facets.py:12`, `backend/protocols/facets.py:214-225`.
- `SafetyThreshold` table (structure only, nothing seeded) and its inspection per lab result: `backend/terminology/models.py:194-195`, `backend/core/result_ranges.py:136-147`.
- Fork copies `level`, `basis`, `provenance`, `provenance_source` and the `measures` facet: `backend/protocols/forking.py:40-59`.

### What was explicitly left for this module
- Dose sanity check and baseline gate not built, because no cited threshold is stored: `docs/QUESTIONS.md:342` (Q126); `openspec/changes/m03-interventions-protocols/tasks.md:19`, `:23`.
- Substance interactions and safety markers not built: `openspec/changes/m03-interventions-protocols/tasks.md:9`.
- Safety markers and mandatory baseline on fork pending this module: `docs/QUESTIONS.md:366` (Q138); `openspec/changes/m03-interventions-protocols/tasks.md:28`.

## Why
(next revision)

## What changes
(next revision)

## Impact
(next revision)

## Questions for Fabio
(next revision — open decisions are listed here, never guessed)
