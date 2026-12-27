# M07 — Evidence layer (Evipedia) and AI4L narration — OpenSpec change proposal (DRAFT)

**Status:** DRAFT written 2026-12-27 by a static drafting lane. No code, test, build, server, network call or git command was run. Nothing here is implemented or approved.
**Roadmap row:** 7, "Evidence layer (Evipedia MCP) + AI4L narration", capabilities `evidence-layer` and `ai-uses-and-attribution`, status `todo` (`docs/ROADMAP.md:34`). x05 task: c07 (`openspec/changes/x05-product-walkthrough/tasks.md:32`).
**Target location once accepted:** `openspec/changes/m07-evidence-layer-ai-narration/`.
**Supersedes:** the skeleton `docs/drafts/2026-12-20/m07-evidence-layer-ai-narration/proposal.md`.
**Companion files:** `design.md` (decisions, data model, API, pages), `tasks.md`, `specs/evidence-layer/spec.md`, `specs/ai-uses-and-attribution/spec.md`, `QUESTIONS.md` (questions E1 to E33; global Q numbers are given when they are appended to `docs/QUESTIONS.md`).

## Why

1. **Two capabilities are specified and nothing is built.**
   - `evidence-layer` has six requirements in the main spec (`openspec/specs/evidence-layer/spec.md:9-51`) and one more in s01, the Claims Validator (`openspec/changes/s01-spec-discovery/specs/evidence-layer/spec.md:3-30`). No scenario has a test: 0 of 12 (`docs/TRACEABILITY.md:17`).
   - `ai-uses-and-attribution` has eight requirements in the main spec (`openspec/specs/ai-uses-and-attribution/spec.md:9-77`), four more in s01 (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:3-56`) and three more in ai02 (`openspec/changes/ai02-lingsante-evaluation/specs/ai-uses-and-attribution/spec.md:3-43`). One scenario of 18 has a test (`docs/TRACEABILITY.md:9`), the one about the AI surfaces map.
   - The backend has no evidence model and no AI code. `GET /api/services/` answers a fixed `"ai": "not_configured"` (`backend/core/services_status.py:37-42`), and the architecture page lists "Evipedia evidence integration" and "AI4L generated reviews" as specified, not built (`docs/architecture.md:43-44`).
2. **Earlier modules left work for this one.** M02 and M04 put AI narration out of scope and named M07 (`openspec/changes/m02-blood-layer/proposal.md:28`, `openspec/changes/m04-pills-therapeutics-nutrition-exercise/proposal.md:35`). M03 left the Evipedia link unbuilt because the content licence was open (`openspec/changes/m03-interventions-protocols/tasks.md:34-35`).
3. **The licence question is now answered.** Fabio, 2026-12-09: Evipedia content is under the same licence as AI4L (MIT); review content may be stored, shown and exported, with Evipedia named as the source, the review URL or id, the retrieval date and the MIT notice (`docs/QUESTIONS.md:647`). The main specs still say CC BY 4.0 (`openspec/specs/ai-uses-and-attribution/spec.md:36`, `openspec/project.md:25`); this change aligns them (question E1).
4. **Frozen criterion 4** asks for "AI4L everywhere it fits — words, never numbers", with every AI output "labelled + cached + listed in the AI surfaces map" (`docs/ROADMAP.md:16-19`). Today no mechanism enforces any of the three.
5. **Later modules need it.** The double column "literature vs observed" of the dashboards (`openspec/specs/dashboards-and-doctor-view/spec.md:54-60`) and the informed-decision panel (`openspec/specs/community-and-social/spec.md:20-24`) read the evidence layer. Research programme R1 needs a literature pipeline with human checks (`docs/ROADMAP.md:70-81`).
6. **x05 requires the specification first:** every module has an OpenSpec change with proposal, tasks, spec deltas and open questions before any of its pages is built (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:3-8`).

## What changes

The change adds two backend apps, `backend/evidence` and `backend/ai`, their pages, one contract and the demo data that show them. The design is in `design.md`; the list below is the summary.

### A. Evidence layer (`evidence-layer`)

- **Evipedia reviews are copied into the local database and shown with attribution.** A sync job reads Evipedia over plain HTTP with the Python standard library and stores each review as fetched (payload, hash, URL, retrieval time). Pages read the local copy and never call Evipedia. The npm MCP server is not run, because it needs Node.js at run time (`docs/ecosystem/integrations.md:34`) and the runtime allows no second service (`openspec/changes/x04-self-contained-runtime/proposal.md:19`). Design D1, D2; question E2.
- **Every change of a review is a new immutable version**, so the review dates, the history and the change alerts rest on stored facts (D3).
- **A review is linked to a catalog substance only by the M03 rule**: exact match on a reviewed synonym, otherwise the link waits as `ambiguous` in a queue for curators (`backend/substances/synonyms.py:95-117`). Alternate names from Evipedia enter the synonym table as unreviewed candidates, which closes M03 TG-h (D4).
- **Structured claims, intervention × outcome × study**, each with a direction (favourable, null, unfavourable), an effect size in the units the study reports, and a confidence that is a separate field. A claim is shown only after a named curator has approved it and checked each number against the quoted source text (D5, D6).
- **The outcome ↔ biomarker link** is curated reference data: an outcome is tied to a LOINC-coded `core.Biomarker` with a cited source and a reviewer. Nothing is seeded (D7).
- **Directional summary with counts**, computed by code from approved claims at read time. Human, animal and in-vitro studies are counted apart. No pooled effect and no average is computed (D8).
- **Own ingestion only where Evipedia has no review**: a batch job searches the literature source, an AI extraction step proposes claims as quoted spans, deterministic code reads each number from the quoted text, and a curator accepts or rejects. An AI4L-audited review text is then written around the approved claims (D5, D12). For a substance that Evipedia covers there is no own search and no own review; claims may be added only for the studies that the Evipedia review cites (question E32).
- **Alerts when evidence changes** for a compound in a user's active protocol. A change is a stored event of a closed list of kinds (a review appears or is withdrawn, its conclusion, grading or list of citations changes, a claim is approved or retracted, a confidence level changes). No numeric threshold decides it. Alerts are shown in the app only (D9; Q144, `docs/QUESTIONS.md:378`).
- **Claims Validator** (s01): specified here as the last task group, blocked until an evidence corpus and an AI provider exist (D22).

### B. AI uses and attribution (`ai-uses-and-attribution`)

- **One AI gateway.** Every model call goes through `backend/ai`, for a surface that is registered in code. A call for an unregistered surface is refused, so no AI output can exist outside the AI surfaces map (D10).
- **Words, never numbers, enforced by construction.** The model receives facts with placeholders in place of every value, date and count, and writes text that keeps the placeholders. Code puts the numbers in afterwards. A deterministic check rejects any draft that contains a digit or a number word outside the placeholders and the names it was given. The model never sees a measured value (D11).
- **The AI4L cycle for every surface:** create, audit against a versioned checklist, correct, for at most a configured number of rounds. A draft that does not pass is never shown; the page then shows the deterministic facts only (D12).
- **Generated once, cached, labelled.** A generation is a stored record: surface, template and checklist hashes, model, input fingerprint, every draft and audit result. Pages read the cache only. No model call runs during an ordinary page load; a generation runs as a job from the jobs table (`docs/jobs.md:12-34`) after an explicit action. Every AI text reaches the browser inside an envelope that names the model, its origin and the date, and the page shows it with a visible "written by AI" label (D10, D17).
- **No provider is switched on by this change.** With no AI settings every AI surface says "not configured" (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:114-119`). A provider can be enabled only for a model that has a governance record with Fabio's decision (`openspec/changes/ai02-lingsante-evaluation/specs/ai-uses-and-attribution/spec.md:21-35`). LingSante is not enabled (D13; question E9).
- **Consent before personal context leaves the instance**, per provider and model, revocable; and the monthly credit allowance of s01, with no amount fixed in code (D15, D16; Q19, `docs/QUESTIONS.md:33`).
- **Two narration surfaces are built here:** the plain-language explanation of a lab report (left to M07 by M02) and the plain-language summary of the evidence for a substance. Other modules register their own surfaces on the same gateway.
- **AI surfaces map with three sanctioned kinds** (extraction, narration, evidence-review generation) and one row per concrete surface, checked against the code registry in both directions, plus a list of third-party content that may be AI-generated upstream (D17).
- **Attribution register** shown on the Ecosystem page: for each reused work the licence, the notice text and where the product shows it; and a register of upstream notifications, in which nothing is sent without Fabio's approval (D18).

### C. Contract, pages, demo data

- **Contract:** `openspec/contracts/m07/api.json` for the routes under `/api/evidence/` and `/api/ai/`. Every schema states `x-mapping: none` until a FHIR or OMOP mapping is fetched and cited; LOINC and UCUM fields are marked as coded with the two system URIs of `backend/core/fhir.py:19-20` (design, section "API").
- **Pages (static routes, no new dynamic route):** `/evidence`, `/evidence/substance`, `/evidence/review`, `/evidence/alerts`, `/evidence/curation` and its sub-pages for curators; an explanation panel on the lab report page; an AI block on `/settings`; the updated `/docs/ai-surfaces`; an attribution section on `/ecosystem`.
- **Demo data:** the three personas of x05 and their one timeline. Evidence records are real Evipedia reviews of the substances in the personas' protocols, written to the demo dataset by a command. Claims are real claims approved by a human curator. Narrations are recorded generations with a truthful label. No evidence value is invented for the demo (tasks, group TG-p).

## Impact

- **Specs:** `evidence-layer`: all 6 main requirements modified (each keeps its first sentence and its existing scenario, and gains rules and scenarios), 13 added. `ai-uses-and-attribution`: 6 of the 8 main requirements modified, 13 added. The two deltas hold 146 scenarios in all (78 and 68), 13 of them kept from the main specs under the same names so that their test ids stay the same. The pending requirements of s01 and ai02 are implemented by tasks of this change and are not restated.
- **Other specs touched by reference, not edited here:** `interventions-and-catalog` "Evipedia content is stored as identifiers" (M03 delta) is out of date after the Q15 answer (question E1). `dashboards-and-doctor-view`, `community-and-social` and `safety-guardrails` read this module through its API. The lab report explanation implements the narration sentence of `biomarkers-and-labs` (`openspec/specs/biomarkers-and-labs/spec.md:39-45`); its requirement is written in `ai-uses-and-attribution` (question E15).
- **Code (new):** `backend/evidence/` (models, client, sync, links, verifier, claims, summary, confidence, alerts, ingestion, views, urls, management commands), `backend/ai/` (surface registry, tokens and number check, provider port and adapters, pipeline, consent, credits, views, urls, prompts, model register), `backend/core/narration_facts.py`, `frontend/src/app/evidence/**`, `frontend/src/lib/evidence.ts`, `frontend/src/lib/ai.ts`, `frontend/src/components/AiText.tsx`, `frontend/src/components/LabExplanation.tsx`, `frontend/src/components/EvidenceAttribution.tsx`.
- **Code (changed):** `backend/biohackit/settings.py` (apps, settings, throttle scopes), `backend/biohackit/api_urls.py`, `backend/core/services_status.py` and `frontend/src/lib/services.ts` (the `ai` value becomes `configured` or `not_configured`; a new `evidence_source` value), `backend/demo/load.py` and `tools/demo/check_dataset.py` (demo evidence and recorded generations), `frontend/src/components/LabReportView.tsx`, `frontend/src/app/settings/page.tsx`, `frontend/src/app/ecosystem/page.tsx`, `frontend/src/lib/i18n.ts`, `frontend/e2e/routes.json`, `docs/ai-surfaces.md`, `tools/docs/export_ai_surfaces.py`, `tools/ecosystem/export_page_data.py`, `tools/mutmut/targets.txt`, `tools/mypy/strict_apps.txt`, `backend/tests/test_ai_surfaces_map.py` (the test that fixes exactly three AI rows, `backend/tests/test_ai_surfaces_map.py:40-46`, changes to "exactly three kinds").
- **Data:** `data/demo/evidence.json` and `data/demo/ai.json`, each written by a command and never edited by hand.
- **Docs:** `docs/ecosystem/m07-evidence-layer-ai-narration.md` (the scan, see below), `docs/analysis/evipedia-field-mapping.md`, `docs/ecosystem/ATTRIBUTIONS.md`, `docs/ecosystem/NOTIFICATIONS.md`, `docs/api-evidence.md`, `docs/api-ai.md`, `docs/contracts/m07.md`, `docs/review/walkthrough-m07.md`, `docs/services.md`, `docs/architecture.md`.
- **Other changes:** closes M03 TG-h (`openspec/changes/m03-interventions-protocols/tasks.md:34-35`); implements the pending requirements of s01 on the two capabilities (the Claims Validator in the last task group) and the label rule of ai02 ("No silent provider choice"); builds on x04 (jobs table, optional services) and on x05 (contracts, demo mode, the three personas). Four ai02 scenarios about reading lab reports and evaluating models stay with ai02 and M02.
- **Dependencies:** none added. HTTP calls use the standard library, as `tools/crawl/` does.
- **Database:** new tables only, nothing seeded by a migration, ORM-portable (no `RunSQL`, no `django.contrib.postgres`, no `nulls_distinct` constraint).
- **Runtime:** two optional outbound services (the evidence source and the AI provider), both off by default. An instance with neither still runs every existing feature.

## Ecosystem scan

The scan for this module does not exist yet, and the rule is that a module change links its scan (`openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:3-8`). This lane may not fetch anything, so the scan is task a1 and must be done before this draft is moved to `openspec/changes/`. Facts used in this draft come from the two scans already in the repository, with their dates:

- **AI4L:** MIT, last activity 2026-11-08, decision "learn-from only", verified 2026-11-24 (`docs/ecosystem/integrations.md:18-25`).
- **evipedia-mcp:** MIT, an npm package run over stdio, tools `search_reviews`, `list_reviews`, `list_updates`, `get_conclusion`, `get_review`, `get_metadata`, `suggest_review`, `get_version`; `suggest_review` is outward-facing and is not called without Fabio's approval (`docs/ecosystem/integrations.md:27-35`; re-checked 2026-11-27, `docs/ecosystem/m03-interventions-protocols.md:88-98`).
- **Evipedia public endpoints** `/reviews.json`, `/search.json`, `/{slug}.md`, `/{slug}.meta.json` and the host `mcp.evipedia.ai` are named in the main spec (`openspec/specs/ai-uses-and-attribution/spec.md:36`). Their base URL, response fields, rate limits and terms have not been fetched: unknown until a1.
- **Europe PMC, PubMed, the GRADE handbook, the wire format of a model endpoint:** not scanned: unknown until a1.

`design.md`, section "Inputs for the ecosystem scan", lists what a1 must fetch.

## Out of scope

- Enabling any AI model or provider, and choosing one (ai02, Q75, Q169; question E9). LingSante stays not enabled.
- AI reading of lab reports (M02 and ai02 own the extraction surface and its verbatim gate; they will call the gateway built here).
- Statistics: pooled effects, meta-analysis, cohort comparison, percentiles (M06, M12). This module counts studies and lists reported effects.
- The dashboard double column and the doctor sheet (M09); the informed-decision panel, the Evidence Badge and the public review of contested claims (M12); safety rules and critical-value alerts (M08). Each reads the API of this module.
- Research programme R1, optimal ranges (`docs/ROADMAP.md:70-81`): its own change `r1-optimal-ranges`; it can reuse the ingestion run and the curation pages.
- The MCP gateway that gives agents access to biohack.it (`agent-access`, M11).
- Web Push and e-mail for alerts (Q144).
- Machine translation of Evipedia text. It is shown in English, marked `lang="en"`.
- A full Italian and Chinese translation of the new pages (M13); only the AI label, the consent text and the "not configured" sentences are translated in this change.

## Scientific-data policy

- This change seeds nothing. No review, claim, outcome, biomarker link, confidence scheme, weight or grade is written by a migration or typed by an implementer.
- No number in an evidence record comes from a model. A number is read by code from text that was fetched and stored, and a named person confirms it before it is shown.
- No confidence weight, level list or factor list is written in this change. They are rows that need a cited source and an approval (question E6). Until a scheme is approved, a claim's confidence reads "not determinable", and the Evipedia grading is shown as Evipedia wrote it.
- Operational numbers (rate limits, the number of audit rounds, timeouts, the credit allowance) are settings. Where this draft needs a value it points to an existing one in the repository or asks (questions E12, E16, E24).
- No URL, endpoint path, field name or package name outside those already written in the repository is stated as a fact. Where one is needed, the text says "to fetch in a1".
- Nothing from the LOINC table is committed. Demo files and fixtures name an analyte by its LOINC code only; a recorded AI text refers to it through a token, and the name is taken from the tables of the instance.

## Decisions taken (defaults; Fabio may reverse)

| # | Decision | Default taken | Question |
|---|---|---|---|
| D1 | How Evipedia is read | plain HTTP with the standard library behind a small port; the npm MCP server is not run | E2 |
| D2 | Where reviews live | synced into the local database by a job; pages never call Evipedia; the source is off by default | E3, E24 |
| D3 | Review history | each changed payload is a new immutable version | — |
| D4 | Review ↔ substance | exact match on a reviewed synonym, else a queue for curators; Evipedia names become unreviewed synonym candidates | E4, E27 |
| D5 | Numbers in claims | the model points at quoted text, code reads the number, a curator confirms it; for a substance Evipedia covers, claims only for the studies its review cites | E5, E32, E33 |
| D6 | Confidence | structure and a deterministic function; no scheme, weight or grade seeded | E6 |
| D7 | Outcome ↔ biomarker | curated rows with a cited source and a reviewer; nothing seeded | E7 |
| D8 | Summary | counts by direction, human, animal and in-vitro apart, no pooling | E8 |
| D9 | Material change | a stored event of a closed list of kinds; in-app alerts only | E10 |
| D10 | AI calls | one gateway, registered surfaces only, generation as a job, pages read the cache | — |
| D11 | Numbers in AI text | value-blind prompts with placeholders; a deterministic check rejects digits and number words | E11 |
| D12 | AI4L | create, audit, correct with versioned checklists; AI4L's own texts used verbatim at a pinned commit if a1 confirms them | E12 |
| D13 | Provider | none enabled; a governance record and Fabio's decision are needed first | E9 |
| D14 | Demo narration | recorded generations replayed by a `recorded` adapter, with a truthful label | E13 |
| D15 | Consent | asked per provider and model before a personal generation; revocable | E14 |
| D16 | Credits | a ledger and a setting; no amount in code | E16 |
| D17 | AI surfaces map | three kinds, one row per surface, checked against the registry | E17 |
| D18 | Attribution | a register file shown on `/ecosystem`; notifications register | E18 |
| D19 | Who sees a narration | its owner only; never in open data | E15 |
| D20 | Routes | static routes with query parameters | — |
| D21 | Literature source | one source chosen in a1; abstracts are not stored until its terms are read | E19 |
| D22 | Claims Validator | last task group, blocked on a corpus and a provider | E20 |
| D23 | Local model and user endpoint | specified by s01; built last, blocked on Q28 and Q32 | E21 |
