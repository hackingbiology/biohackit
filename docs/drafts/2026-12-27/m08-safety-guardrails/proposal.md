# M08 Safety Guardrails — OpenSpec Change Proposal (DRAFT)

**Status:** DRAFT for Fabio's review. Not yet an OpenSpec change: when approved, this folder moves to `openspec/changes/m08-safety-guardrails/` (x05 task c08, `openspec/changes/x05-product-walkthrough/tasks.md:33`).
**Author:** Fable static drafting lane (files read only; no code, test, build, network call or git command was run) · **Date:** 2026-12-27
**Roadmap row:** `docs/ROADMAP.md:35` (module 8, capability `safety-guardrails`, status `todo`)
**Capabilities in scope:** `safety-guardrails`
**Files of this draft:** `proposal.md` (this file), `design.md`, `tasks.md`, `specs/safety-guardrails/spec.md`, `QUESTIONS.md`
**Earlier skeleton reused:** `docs/drafts/2026-12-20/m08-safety-guardrails/proposal.md` (its findings are folded into "Why")

## Why
The main spec calls safety guardrails "the module that justifies the project" (`openspec/specs/safety-guardrails/spec.md:5`). The Foundation's third principle reads "Harm reduction first. Safety guardrails are non-optional" (`docs/foundation.md:24`), and the project spec, in Italian, lists guardrails that cannot be switched off, a mandatory baseline and alerts on critical values as the mitigation for harm to a beginner (`docs/hackingbiology-project-spec.md:410`).

Today almost none of it exists:

- **Built:** only the heightened acknowledgment for research-level or animal-derived protocols, with an append-only log (`backend/protocols/services.py:194-227`, `:273-284`; model `backend/protocols/models.py:170-192`), and the per-weight posology gate (`backend/protocols/facets.py:193-201`).
- **Structure only:** a `SafetyThreshold` table with no row (`backend/terminology/models.py:194-195`), read per lab result (`backend/core/result_ranges.py:136-147`); the `measures` facet with purposes `efficacy | safety | baseline` (`backend/protocols/facets.py:12`, `:214-225`).
- **Explicitly left for this module:** the dose sanity check and the baseline gate (Q126, `docs/QUESTIONS.md:342`; `openspec/changes/m03-interventions-protocols/tasks.md:19`, `:23`), substance interactions and safety markers (`openspec/changes/m03-interventions-protocols/tasks.md:9`), safety markers and mandatory baseline on a fork (Q138, `docs/QUESTIONS.md:366`; `openspec/changes/m03-interventions-protocols/tasks.md:28`).
- **Not started:** all twelve `safety-guardrails` scenarios are untagged (`docs/TRACEABILITY.md:28`, `:381-396`).

Two facts shape the change more than any other:

1. **No safety knowledge is stored, and none may be invented.** There is no row that says which marker to monitor for which substance, no dose limit, no interaction, no critical value, and no ecosystem scan of where such rows may come from (`docs/ecosystem/` has scans for M00 to M04 only). The roadmap forbids invented data (`docs/ROADMAP.md:10-13`) and lets AI write words, never numbers (`docs/ROADMAP.md:16-19`). So this change builds the machinery and a reviewed way to fill it, and seeds nothing.
2. **A protocol item is free text.** An intervention is a typed name, amount, unit and schedule text (`backend/protocols/facets.py:164-186`); nothing links it to a catalog `Substance`. Every safety check needs that link, and must say so plainly when it cannot be made. The M05 draft of the same day plans optional typed keys on an item (a catalog link and a cadence, `docs/drafts/2026-12-27/m05-daily-log-measurement-planning/proposal.md:53`); this change uses them when they are there and does not depend on them.

## What changes
- **A new backend app `backend/safety/`** for the safety knowledge, the checks, the records and the API under `/api/safety/`. It gives the `SafetyRule` of the domain model (`openspec/specs/domain-model/spec.md:10`, `:70-71`; in the project spec, translated from the Italian: if you take X, monitor Y with cadence Z; alert threshold W, `docs/hackingbiology-project-spec.md:156`) its baseline and alert parts. The M05 draft creates the same table for its monitoring part; there must be one table, and where it lives is M08-Q31. One process, SQLite, the existing jobs table; no broker, no new dependency.
- **A cited, reviewed, versioned safety knowledge base:** three new tables (safety rules, dose limits, interactions) plus the existing `SafetyThreshold`. Every row has a `Source`, a locator in that source and, for every number, the sentence of the source quoted verbatim. A row is never edited: a change is a new revision, and a withdrawn row stays readable. Nothing is seeded by this change.
- **A curation queue:** a proposal (from a curator, the community, or an offline AI batch) is stored apart from the tables the checks read. Code writes the typed row only when a named curator with the right permission approves it. A proposal that holds a number without a quoted source cannot be approved. This implements the s01 requirement "LLM-assisted curation requires human review" (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-29`).
- **Substance resolution for safety:** an item's catalog link is used when it has one; otherwise each intervention name is resolved to a catalog substance by exact match only; product ingredients are already linked. An item that cannot be resolved, or whose substance has no reviewed safety row, is shown as "not checked" with the reason. It is never shown as safe.
- **The activation gate** inside the one write path of a protocol (`backend/protocols/services.py:230-285`): required baseline markers recorded **and** a logged acknowledgment, neither replacing the other (`openspec/specs/safety-guardrails/spec.md:9-23`). The user acknowledges exactly the check they were shown: the request carries the hash of that check, and a check that changed in the meantime is refused. The gate also covers resuming from Paused, adding a substance to an active protocol, and the already-running import (which cannot be blocked after the fact and instead records the missing baseline as an open finding).
- **Inherited safety markers:** computed from the live rules of the substances in the user's active protocol versions, with the reason and source of each. They cannot be dismissed, and they follow a fork because the fork holds the same substances (`openspec/specs/safety-guardrails/spec.md:25-30`). Measurement planning (M05) reads them through one selector.
- **The dose sanity check** on three levels (`openspec/specs/safety-guardrails/spec.md:32-38`): plain decimal arithmetic that compares like with like (same unit or a stored conversion, same basis, same period). Where it cannot compare, it says "not checked" and why. It flags; it never blocks a draft; the two upper levels need a logged confirmation at activation. A per-weight dose is never multiplied by a body weight.
- **Interaction warnings and critical-value alerts** (`openspec/specs/safety-guardrails/spec.md:40-45`): pairs among all substances of the user's active protocols, each shown with its source and declared evidence level; a stored result compared with the cited thresholds of its analyte when it is saved. Alerts are records with a life cycle (open, acknowledged, closed); they cannot be deleted.
- **Escalation:** every critical-value alert carries a fixed "consult a physician" message and asks the doctor-view module (M09) to prepare the protocol sheet privately; the user can also start an escalation at any time (`openspec/specs/safety-guardrails/spec.md:47-53`). Sharing the sheet stays the user's own act.
- **Pages:** `/safety` (alerts, markers, acknowledgment log), an alert page, a safety panel and gate on the existing protocol page, a dose note in the builder, a read-only knowledge page `/safety/kb` and a curator page `/safety/curation`. Fixed, translated wording (EN, IT, ZH for every statement a user accepts); WCAG 2.2 AA at 320, 375 and 768 px.
- **Contract:** `openspec/contracts/m08/api.json`, every schema `x-mapping: none` until a mapping is fetched and stated in the repository (Q1621, `docs/QUESTIONS.md:734`); the M03 contract gains two optional request fields (`check_hash`, `locale`) and the gate's refusals on `PATCH /api/protocols/<id>/` and `POST /api/protocols/`.
- **Demo:** safety records of the three personas are produced by running the real checks on the persona data and the cited knowledge rows. No threshold, limit or alert is typed by hand.

## Impact
- **Behaviour change for existing users of the protocol API:** every activation now needs `acknowledge: true` and the hash of the check (a standard statement is always due), not only research-level or animal-derived protocols. The twelve test files that touch an active protocol are listed in design.md § 7 and are adapted in the task that wires the gate.
- **Code:** new `backend/safety/` (strict typing, Q41); a call from `backend/protocols/services.py` into the gate; a read-only lookup added next to `substances.synonyms.resolve_name` (`backend/substances/synonyms.py:142-157`), which today queues a review item as a side effect; job handlers registered through `backend/jobs/registry.py:31-54`; `backend/demo/load.py` runs the checks after loading.
- **Frontend:** `frontend/src/lib/safety.ts`, new pages under `frontend/src/app/safety/`, changes to `ProtocolDetail.tsx`, `ProtocolStateChange.tsx`, `ProtocolReasonAck.tsx`, `ProtocolVersionedEdit.tsx`, `ProtocolForm.tsx`, `ResultRanges.tsx`, the Today page and `/more`; strings in `frontend/src/lib/i18n.ts`.
- **Docs:** `docs/ecosystem/m08-safety-guardrails.md` (scan, first task), `docs/api-safety.md`, `docs/contracts/m08.md`, rows in `docs/ai-surfaces.md`, `docs/review/walkthrough-m08.md`, the user guide, the changelog.
- **Other modules (seams, not built here; design.md § 11 compares the drafts of the same day):** M05 shares the `SafetyRule` table, reads the inherited markers and supplies the typed item keys; M09 builds the sheet that an escalation asks for and reads markers and open alerts through two ports this change fills; M07 or a later change produces AI proposal batches, which this change only imports from a file; M11 decides delegation (default here: only the person who takes the substances can acknowledge); M12 decides what of this is open data.
- **Main specs touched by the delta:** `safety-guardrails` only (six requirements modified, ten added). Two defaults read other capabilities more strictly than their text and are raised as questions, not as deltas: several `SafetyThreshold` rows for one analyte (Q82 point 4, `docs/QUESTIONS.md:252`) and the canonical substance name in resolution (Q118).

## Out of scope
- **Any safety number or rule.** No dose limit, threshold, interaction or marker association is written in this change. Filling the knowledge base is curation work that starts after the ecosystem scan and Fabio's answers (QUESTIONS.md M08-Q1 to M08-Q5).
- **Producing AI proposals.** This change imports a proposal file and never calls a model; no LingSante enablement.
- **Measurement planning** (cadence scheduling, pooling, Overdue: M05), **the doctor sheet itself** (M09), **the informed-decision panel on public protocol pages** (M12), **delegation** (M11), **pharmacogenomic safety context** (M10, `openspec/specs/genomics/spec.md:17-23`).
- **Rules for interventions that are not substances** (therapies, procedures, exercise, nutrition): the therapy catalog is per owner and has no shared identity to attach a rule to (`backend/protocols/models.py:328-347`).
- **Thresholds relative to a reference limit or to the user's baseline** (a multiple of a reference limit, a change of a given share from the baseline): a rule can state one in words, shown and not evaluated (M08-Q22).
- **Class-level interactions, contraindications by condition, food interactions** (M08-Q23).
- **Push or e-mail delivery of alerts:** in-app only, as decided for reminders (Q144, `docs/QUESTIONS.md:378`); see M08-Q25 for the risk.
- **FHIR or OMOP export of safety records** (M08-Q24; FHIR is learn-from only until Q55).

## Scientific-data policy
No reference range, dose, limit, threshold, effect size or other clinical or statistical number is written in this draft, except two kinds of text quoted from repository files with their path: the three example entries of the existing scenario "The extra zero" (`openspec/specs/safety-guardrails/spec.md:36-38`), restated unchanged in the delta because a modified requirement restates its scenarios, and existing code parameters cited by path. Where a number is needed, the draft names the kind of source that must supply it and asks Fabio. Tests use synthetic substances, analytes and limits that are visibly not real (design.md § 12); a test that needs a real limit is skipped until a cited row exists. Source names that appear in QUESTIONS.md are candidates recalled without a fetch; the first task verifies each before anything is stored.

## Decisions taken (defaults; Fabio may reverse)
The numbers are those of `design.md` § 2, which gives the alternatives considered for each.

| # | Decision | Default | Question |
|---|---|---|---|
| D1 | Where the code lives | a new app `backend/safety/`; one `SafetyRule` table shared with M05 | M08-Q31 |
| D2 | Link from an item to a substance | the item's catalog link when it has one, else resolved by name at check time; recorded in the check; this module writes nothing into the item | — |
| D3 | Resolution rule | exact match on a reviewed synonym or on the catalog name; a read queues nothing | M08-Q10 |
| D4 | Item not resolved, or substance with no reviewed row | "not checked", said in words, queued for review, acknowledged; activation is not blocked | M08-Q9 |
| D5 | Knowledge rows | immutable revisions, each with a source, a locator and a verbatim quote | M08-Q1 to M08-Q4 |
| D6 | Curation | proposals stored apart; approval by a named curator who is not the proposer | M08-Q5 |
| D7 | Where the knowledge base lives | reviewed seed files in the repository are the primary copy | M08-Q28 |
| D8 | Scope of the gate | every activation, resume and added substance; the already-running import is not blocked | M08-Q6, M08-Q26 |
| D9 | Required baseline | markers of live rules that need a baseline, plus the protocol's baseline measures and those of the fork source | M08-Q29 |
| D10 | What counts as recorded | a dated value of the owner, not disputed and not retracted, dated on or before the start | M08-Q7, M08-Q8 |
| D11 | Acknowledgment | one logged record per pass of the gate, bound to the hash of the check shown | M08-Q16, M08-Q17 |
| D12 | Dose check | like with like only; the lowest cited limit of a kind decides the level; all limits are shown | M08-Q12 |
| D13 | Frequency | typed only from the item's cadence (M05) or four closed words; otherwise "not checked" | M08-Q14 |
| D14 | Dose confirmation | the two upper levels need a logged statement at activation; a draft is never blocked | M08-Q11 |
| D15 | Interaction confidence | the evidence hierarchy the project already declares, or "not determinable", plus the source's own words | M08-Q15 |
| D16 | Critical values | every stored threshold of the analyte is evaluated; any crossing raises one alert | M08-Q13 |
| D17 | Alerts | stored records with a fingerprint and a life cycle; never deleted; owner-only | M08-Q19, M08-Q25 |
| D18 | Escalation | automatic on a critical value, also on request; the sheet is prepared privately by M09 | M08-Q18 |
| D19 | Runtime AI | none; every message is a fixed template filled by code | — |
| D20 | Stubs | only the M09 sheet seam is a `DEMO-STUB`; no recorded safety result, because it would be an uncited number | — |
| D21 | Who acknowledges | only the person who takes the substances | M08-Q20 |
| D22 | Contract mappings | `x-mapping: none` for every schema | M08-Q24 |
| D23 | Demo | records produced by the real checks; a feature with no triggering record is reported, not faked | M08-Q21 |

Open points with no decision number: relative thresholds (M08-Q22), interactions beyond a pair (M08-Q23), how numbers are written (M08-Q27), and how much knowledge is needed before launch (M08-Q30).
