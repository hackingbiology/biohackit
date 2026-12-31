# biohack.it — Autonomous build roadmap

Mandate (Fabio, 2026-11-09): build the whole platform end-to-end, autonomously, for weeks,
until *everything* is done; then Fabio starts using it as first user.

## Non-negotiable criteria (frozen — never relax)
1. **OpenSpec first.** Every module: write/refresh the spec as an OpenSpec change
   (`openspec/changes/<id>/{proposal.md,tasks.md,specs/...}`) BEFORE code. Code follows spec;
   any deviation updates the spec in the same commit.
2. **Very high scientific quality of the database.** Standards-coded (LOINC+UCUM, RxNorm/ATC/
   PubChem/UNII, SNOMED where licensed, FHIR vocab, OMOP export), provenance on every value
   (source, method, device, timestamp, unit-as-reported vs normalized), reference ranges with
   source + population, evidence graded. No invented data: every seed row cites a source.
3. **Very high end-user accessibility.** Plain language first, WCAG 2.2 AA, mobile-first PWA,
   i18n-ready (EN first, IT/ZH next), every number explained in one sentence.
4. **AI4L everywhere it fits — words, never numbers.** AI4L audit-based prompting for all
   narration, reviews, explanations, summaries; deterministic code for every number,
   threshold, mapping and statistic. Every AI output labelled + cached + listed in the AI
   surfaces map (`ai-uses-and-attribution`).
5. Stack (project.md): Django + SQLite (one file; PostgreSQL optional, ORM-portable only) · Next.js PWA as a static export served by Django · FHIR/OMOP · AGPL-3.0.
   **Self-contained runtime (Fabio 2026-11-30, design principle):** the whole application runs as ONE process with ONE data directory, installable and runnable on a personal desktop; no orchestration of several services, no database server, no Node.js server, no broker. TimescaleDB is dropped. See `openspec/changes/x04-self-contained-runtime/`.
6. Tests for every requirement scenario (SHALL ⇒ test). CI green before moving on.

## Module order (dependency-driven)
| # | Module | Capabilities | Status |
|---|---|---|---|
| 0 | Foundations: repo layout, Django+PG+Next skeleton, CI, auth | accounts-and-profiles, domain-model, data-standards-and-typing | todo |
| 1 | Terminology & reference data (LOINC/UCUM/RxNorm…) with provenance | data-standards-and-typing, biomarkers-and-labs | todo |
| 2 | Blood Layer: lab ingestion (CSV/PDF/manual), normalization, ranges | biomarkers-and-labs | spec written |
| 3 | Interventions catalog + protocols | interventions-and-catalog, protocols | spec written |
| 4 | Pills / therapeutics / nutrition / exercise | pills-management, therapeutics-management, nutrition-management, exercise-reporting | spec written |
| 5 | Daily log & adherence, measurement planning | daily-log-and-adherence, measurement-planning | todo |
| 6 | n-of-1 studies + statistics + scientific method | studies-nof1, statistical-methodology, scientific-method-and-evidence | todo |
| 7 | Evidence layer (Evipedia MCP) + AI4L narration | evidence-layer, ai-uses-and-attribution | todo |
| 8 | Safety guardrails | safety-guardrails | todo |
| 9 | Dashboards + doctor view | dashboards-and-doctor-view | todo |
| 10 | Genomics | genomics | todo |
| 11 | Procurement/inventory, management & delegation, agent access | procurement-and-inventory, management-and-delegation, agent-access | todo |
| 12 | Community, analytics & open data (OMOP/FHIR export, consent, de-id) | community-and-social, analytics-and-open-data | todo |
| 13 | Hardening: a11y audit, security review, i18n, docs, first-user onboarding | all | todo |
| 13b | Fable architectural re-analysis and refactoring (maintainability, modularity, security; not scalability), after full functionality — see below | all | todo |
| 14 | Ex-post review with Superpowers, module by module: methodology and documentation rework, findings from Fabio's product-owner testing (see "Final phase" below) | all | todo — starts only after 0–13 are done |

Fabio reviews each module's spec in `docs/QUESTIONS.md`; work does not block on him —
reasonable defaults are taken and flagged, and reversed if he disagrees.

## Product walkthrough before the later backends (Fabio 2026-12-01)
Build order change (criteria unchanged): after x04 up to c1/c2, every module still without an OpenSpec change (M05–M13) is specified first; then, module by module, an API contract, the real pages and flows on clearly marked demo data, and Fabio's functional and interaction review on staging. Backends follow, implementing reviewed contracts. Change: `openspec/changes/x05-product-walkthrough/`.

## Definition of done: every feature, shown in the demo data (Fabio 2026-12-07)
- **Complete implementation** means every feature of every module (M00–M13, x02/x03, research programmes) is built **and** is exercised by the demo dataset. A feature with no demo data that shows it is not done.
- The demo is a showcase of the system's capabilities: its data SHALL be produced **coherently** across modules (the same three personas, one consistent timeline: lab reports, protocols, intakes, daily logs, studies, dashboards, genomics, inventory, community… all refer to each other), not as unrelated samples per screen.
- Every module's walkthrough (x05 TG-f) SHALL list, per feature, the demo records that show it; the demo check fails on a feature with none.

## After full functionality — Fable architectural re-analysis (Fabio 2026-12-07) — TODO
- **When:** only once the overall functionality above is reached (all modules done and demonstrated). Not before.
- **What:** a complete re-analysis of the software run with Fable, with a request for architectural refactoring where needed, judged on **maintainability, modularity and security**. Scalability is explicitly **not** a criterion.
- **Output:** a refactoring change in OpenSpec (`rf-...`) with findings as tasks, executed through the normal graph; the Superpowers ex-post review (below) follows or is merged with it, as Fabio decides then.

## Final phase — ex-post review (Fabio 2026-11-29)
- **Order:** autodev builds every module (M00–M13, plus x02/x03 and the research programmes) to completion first. Only then does the review start. No review framework is added to the build graph before that.
- **Review:** a large ex-post review, module by module, run with the Superpowers skills library (`obra/superpowers`, pinned to a reviewed commit), covering:
  1. methodology: re-working each module's approach and decisions (QUESTIONS.md defaults confirmed or reversed);
  2. documentation: re-working specs, guides and research documents;
  3. findings from Fabio's hands-on testing as product owner on staging.
- **Output per module:** a review change in OpenSpec (`rv-mNN-...`) with the findings as tasks, then fixes through the normal graph.

## Research programmes (cross-module)

### R1 — Optimal ranges by age, sex, ancestry (Fabio 2026-11-24: a macro research theme)
- **Started 2026-12-31 as its own project: [biomarkers-range](https://github.com/hackingbiology/biomarkers-range)** (#719, #33). It widens the goal below: also reference intervals, decision limits, values with a disease or a medicine, for the United States, Europe and China. The site uses it at a fixed version: change `openspec/changes/r1-optimal-ranges/`. The rules below still hold, above all the check by a person.
- **Goal:** for each analyte, give optimal ranges (distinct from lab reference ranges and safety thresholds), stratified by age, sex and, where the evidence supports it, ancestry.
- **Method:**
  1. Run a multi-LLM literature search with AI4L audit-based prompting, using Forever Healthy's Evipedia as the primary knowledgebase.
  2. **LLMs only propose candidate sources.** Every number must be extracted from a cited primary source (study, guideline, cohort), with population, endpoint (all-cause mortality, CVD, …) and evidence grade, and must be checked by a human before it is shown. This follows the frozen rule "the LLM writes words, never numbers".
  3. Where sources disagree, show the range of the evidence, not an average invented by us.
- **Deliverables:**
  - an OpenSpec change `r1-optimal-ranges`;
  - a research dataset with full provenance (CC BY 4.0);
  - a review UI to approve candidates;
  - outreach to Forever Healthy for a data partnership.
- **Gate:** no optimal range is displayable without complete provenance (M01 gate).

## Build first, fix later (Fabio 2026-12-28)

Implementation continues to full functionality of all modules, with every feature visible in coherent, realistic demo data. Known defects are recorded, not fixed now: one issue per finding, label `review`, register issue #401 (review round of 27 Dec 2026, reports in `docs/audit/2026-12-27/`). When the product is complete, Fabio reviews it and decides what stays and what changes; then a large round verifies, deduplicates and fixes the recorded defects (together with rows 13b and 14). First drafts of the changes for M05–M11 are in `docs/drafts/2026-12-27/`.

## Focus: M05, M09 and M11 (Fabio 2026-12-28)

M05 (daily log, measurement planning), M09 (dashboards, doctor view) and M11 (inventory, delegation, agent access) are specified and built first; with M01–M04 they make a product a person can use every day. M06, M07, M08, M10, M12 and M13 wait. Order: M05 → M09 → M11a → M11b → M11c. Each module gets a readable page in `docs/review/`; its code starts only after Fabio approves that page. The demo uses three invented, clearly marked personas. M08 (safety) must be done before real users are admitted. Tickets: #669, #670.

## MVP 1 first (Fabio 2026-12-30)
A first release comes before the rest of M05, M09 (core tasks) and M11: a person records what they take and their blood tests, and gets the state of their health indicators and a plan of what to monitor, how often and why. It includes the import of PDF reports and a first connection for the person's own AI (MCP and skill file). By invitation. In the test phase a person's data are visible only to them, and they may choose to share them with the group. Then version 0.1 is offered to a community as a beta. Specification and tasks: #715. The outside contributor's M09 tasks go on unchanged.
