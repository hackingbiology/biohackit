# M07 design — Evidence layer (Evipedia) and AI4L narration (DRAFT)

**Status:** DRAFT, 2026-12-27, static drafting lane (no code, test, build, network or git command run). Companion of `proposal.md`. Questions E1 to E33 are in `QUESTIONS.md` of this folder.

Reading guide: section 1 lists the decisions with the alternatives that were considered; section 2 is the data model; section 3 the API; section 4 the pages and flows; sections 5 to 8 cover accessibility and i18n, privacy and consent, migration and risks; section 9 lists what the ecosystem scan (task a1) must fetch.

Words used here:

- **review**: a document that judges the evidence for one intervention (an Evipedia review, or one written here with AI4L).
- **claim**: one row "intervention × outcome × study" with a direction and, when the study reports one, an effect size.
- **surface**: one named place where AI text is produced, for example the explanation of a lab report.
- **generation**: one stored run of the AI pipeline for one surface and one input.
- **curator**: a signed-in person allowed to approve evidence records (who that is: question E27).

## 1. Decisions and alternatives

### D1 — Evipedia is read over plain HTTP from Python; the npm MCP server is not run

- **Facts.** `evipedia-mcp` is an npm package run over stdio (`docs/ecosystem/integrations.md:34`). The runtime rule is one process, with "no new runtime dependency that needs its own server" (`openspec/changes/x04-self-contained-runtime/proposal.md:19`), installable "on a machine with only Python" (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:7`). The main spec names two ways in: the MCP server at `mcp.evipedia.ai` and the public endpoints `/reviews.json`, `/search.json`, `/{slug}.md`, `/{slug}.meta.json` (`openspec/specs/ai-uses-and-attribution/spec.md:36`).
- **Alternatives.**
  - A. Start `evipedia-mcp` as a child process. Rejected: it needs Node.js on every machine that runs biohack.it.
  - B. Speak the MCP protocol over HTTP to the hosted server, with a client written here or an MCP library. Possible, but more protocol code or a new dependency whose licence has not been fetched.
  - C. Fetch the public JSON and Markdown endpoints with `urllib`, as `tools/crawl/` does (`tools/crawl/README.md:3`).
- **Choice: C**, behind a small port (`evidence/client.py`, class `EvidenceSourceClient` with `list_reviews()`, `get_metadata(id)`, `get_text(id)`), so that adapter B can be added if a1 finds that a field (for example the updates list) exists only through MCP. Tests use a fake opener, as `backend/tests/test_crawl.py` does.
- **Unknown until a1:** the base URL of the public endpoints, their fields, limits and terms. No URL is hard-coded: the base URL is the setting `BIOHACKIT_EVIPEDIA_BASE_URL`, with no default.
- **Question E2:** must the transport literally be MCP?

### D2 — Reviews are synced into the local database; no page calls Evipedia

- **Choice.** A job of kind `evidence.sync` (jobs table, `docs/jobs.md:12-34`) and the command `manage.py sync_evidence` copy the listing and each review into local tables. Pages and API routes read only local rows. The source is optional: with `BIOHACKIT_EVIPEDIA_BASE_URL` unset nothing is fetched and the pages say that the evidence source is not configured (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:114-119`).
- **Alternatives.** A live proxy per page view: rejected, because an ordinary page would depend on a third party, an offline desktop would show errors, and no history would exist for the change alerts. A snapshot of all reviews inside the package: rejected as the only path, because it goes stale; a small snapshot is kept for the demo only.
- **Politeness, as the crawler:** generic user agent with no project or personal contact, `robots.txt` checked per host, at least one second between requests, `Retry-After` honoured (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:109-110`).
- **Question E3:** is the source on or off by default, and how often is it synced (E24)?

### D3 — Every changed review is a new immutable version

- **Choice.** `ReviewDocument` is the stable identity; each fetch whose content hash differs creates a `ReviewVersion`, never an update in place. The pattern is the one of `ProtocolVersion` (`backend/protocols/models.py:27-47`, `:116-134`).
- **Why.** The spec asks for review dates (`openspec/specs/ai-uses-and-attribution/spec.md:44`) and for alerts on change (`openspec/specs/evidence-layer/spec.md:46-51`); both need the earlier content. A user can also see which text an alert refers to.
- **Alternative.** Overwrite in place and keep a hash: rejected, the earlier text is lost.

### D4 — A review is linked to a catalog substance by the M03 rule only

- **Choice.** For each review the sync classifies its title and alternate names with the exact-match rule on reviewed synonyms (`backend/substances/synonyms.py:95-117`). Exactly one substance gives a link in state `resolved`. Anything else gives `ambiguous`, which waits in a queue for curators and is shown under no substance. A curator can confirm, reject, or mark the review as "not a substance" (a therapy, a diet, exercise).
- **Alternate names** of a linked review enter `SubstanceSynonym` as unreviewed candidates with the Evipedia identifier as source, through `create_synonym` (`backend/substances/synonyms.py:54-79`). This is the M03 requirement "Seed and enrich the catalog from Evipedia" as modified by M03 (`openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:3-10`) and closes M03 TG-h (`openspec/changes/m03-interventions-protocols/tasks.md:34-35`).
- **Alternatives.** Fuzzy matching: rejected by the M03 rule that a near-match only proposes. A model that maps names: rejected, a mapping is reference data (answer on Q108, `docs/QUESTIONS.md:569`: "AI writes words only, not reference data").
- **Question E4:** should even an exact match wait for staff?

### D5 — Numbers in a claim: the model points, code reads, a person confirms

- **Choice.** A claim can come from two paths.
  1. A curator types it, with the sentence of the study that states it (the quote).
  2. The AI extraction surface proposes it. The model returns only spans of the source text and a label for each span ("this span is the effect value"). It returns no number.
  In both paths `evidence/verify.py` checks that the quote occurs verbatim in the stored snapshot of the source text, reads each number from the quote with a strict parser (plain ASCII digits, one optional decimal point, as `backend/demo/patterns.py:60-62`), and stores where it found it. A claim is approved only by a curator, who confirms each number against the quote.
- **Grounds.** ai02: a proposed value is accepted "only if deterministic code finds it verbatim in the document text" (`openspec/changes/ai02-lingsante-evaluation/specs/ai-uses-and-attribution/spec.md:3-12`). R1: every number "must be checked by a human before it is shown" (`docs/ROADMAP.md:74`). Catalog rule: the LLM never writes into constrained columns (`openspec/specs/interventions-and-catalog/spec.md:22-28`).
- **Alternatives.** The model writes the number and code searches for it in the text: rejected, the right number can sit next to the wrong outcome. Curator entry only, no AI: kept as the path that always works, also with no AI configured.
- **Proposals as a block.** s01 asks that AI proposals are accepted in full or rejected in full (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:15-21`). A proposal block is the set of claims proposed for one study. Reject-all is always possible. Accept-all is possible only when every number of the block has passed the code check and has the curator's tick. A curator may take single items out of a block before accepting it; items are never edited (question E5).

### D6 — Confidence: structure and a deterministic function now, no numbers until a scheme is approved

- **Facts.** The spec asks for "GRADE-inspired weighted factors" and for confidence as a field separate from the effect size (`openspec/specs/evidence-layer/spec.md:24-30`). It lists no factor, no weight and no level. The repository holds none. The project rule for M01 optimal ranges was "structure + provenance gate only" until sourced values exist (Q6, `docs/QUESTIONS.md:89`), and `evidence_grade` there is free text naming the grading system of the cited source (Q49, `docs/QUESTIONS.md:153`).
- **Choice.** A `ConfidenceScheme` is data: its levels, its factors, the allowed ratings of each factor, the score of each rating, the weight of each factor and the cut-off of each level. Every row cites a source, and a scheme is used only after approval. `evidence/confidence.py` is a pure function: weighted sum of the rating scores, compared with the level cut-offs. If any part is missing, or a factor is not rated, the result is "not determinable" with the reason. Nothing is seeded.
- **Evipedia's own grading** is stored and shown as Evipedia wrote it, as text, with attribution. It is never mapped to our scheme by code.
- **Alternatives.** Weights chosen by the implementer: forbidden (no invented data). A grade chosen by a model: forbidden (a constrained column). No confidence feature at all: rejected, the requirement exists.
- **Question E6:** who supplies the factor list, levels, scores, weights and cut-offs, and is confidence per claim or per body of evidence?

### D7 — The outcome ↔ biomarker link is curated reference data

- **Choice.** `Outcome` is a named thing a study measures. `OutcomeBiomarkerLink` ties an outcome to a `core.Biomarker` (LOINC code and UCUM unit are already mandatory there, `backend/core/models.py:54-64`), with a cited `terminology.Source` and a reviewer. The link has a relation: `same_quantity` (the outcome is this analyte) or `surrogate` (the analyte stands in for the outcome). Only `same_quantity` links feed the comparison of numbers; a `surrogate` link allows a comparison of directions only.
- **AI may propose a link**, as a proposal that no page uses until a curator approves it (the s01 safety rule, `openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-29`). Not built in the first tasks.
- **Question E7:** who curates outcomes and links, and is `surrogate` wanted?

### D8 — The summary is counted by code at read time; populations stay apart; nothing is pooled

- **Choice.** For a substance and an outcome, `evidence/summary.py` counts approved claims by direction (favourable, null, unfavourable). Counts are given per population kind (human, animal, in vitro; a field of the claim, because one paper can report several) and per evidence level of the study. The effect sizes are listed claim by claim. A lowest-to-highest range of reported effects is given only for claims that share the effect kind, the unit and the population kind. No mean, no pooled estimate, no percentage derived from absolute values.
- **Grounds.** "The nulls are counted" (`openspec/specs/evidence-layer/spec.md:32-37`); "show the range of the evidence, not an average invented by us" (`docs/ROADMAP.md:75`); posology provenance keeps human and animal apart (`openspec/specs/interventions-and-catalog/spec.md:61-67`); pooling is statistics and belongs to M06.
- **Evidence level of a study** uses the four names of the published hierarchy, controlled trial, observational, N-of-1, anecdote (`openspec/specs/scientific-method-and-evidence/spec.md:19-25`), plus `not_classified`. The publication types of the literature source are stored as given. Question E8 asks whether a finer list is wanted.
- **An effect size without a reported uncertainty** is shown only with the words "uncertainty not reported by the study" and is left out of the range and of the comparison route, because a number must carry value, uncertainty, provenance and evidence level (`openspec/specs/scientific-method-and-evidence/spec.md:45-51`). Question E8.

### D9 — A material change is a stored event of a closed list; alerts stay in the app

- **Choice.** The sync and the curation actions write `EvidenceChangeEvent` rows. Kinds: `review_added`, `review_conclusion_changed`, `review_grading_changed`, `review_citations_changed`, `review_text_changed`, `review_withdrawn`, `claim_approved`, `claim_retracted`, `confidence_changed`. Every kind except `review_text_changed` is material. No number decides materiality.
- **Affected users** are those with a protocol in state `active` (`backend/protocols/models.py:50-54`) that has an intervention whose name resolves, by the D4 rule, to the substance of the event. A protocol intervention is a free-text name today (`backend/protocols/facets.py:164-173`), so the match is made when the event is handled. One alert per user and event.
- **Channel.** In the app only: a list page and a count. No push and no e-mail (Q144, `docs/QUESTIONS.md:378`).
- **Alternatives.** A numeric rule ("alert when the share of unfavourable studies rises above x"): rejected, the number would be invented. Alert on every text change: rejected as noise.
- **Question E10.**

### D10 — One AI gateway; registered surfaces only; a generation is a job; pages read the cache

- **Choice.** `backend/ai` owns every model call. `ai/surfaces.py` holds the registry: id, kind (`extraction`, `narration`, `evidence_review`), spec reference, whether the input is personal, template and checklist. `ai.services.request_generation()` refuses an id that is not registered. A test compares the registry with `docs/ai-surfaces.md` in both directions, and a gate test fails when a model endpoint is called from outside `backend/ai/providers/`.
- **No model call in a page load** (s01, `openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:3-13`): a read route returns the stored text or says there is none. A generation starts only from an explicit request and runs as a job of kind `ai.generate`, whose payload is the generation id only (Q1527, `docs/QUESTIONS.md:601`). The handler is safe to run twice (`docs/jobs.md:30`).
- **Alternative.** Each module calls a model on its own: rejected, the map, the label and the number check could not be guaranteed.

### D11 — Value-blind prompts with placeholders; a deterministic check rejects digits and number words

- **Choice.** The owning module builds a `Facts` object with deterministic code. Before anything is sent, every value, bound, count and date is replaced by a token such as `[[v1]]`, and so is every text that a user typed (a protocol title, a note, a laboratory name). The model receives names from the registries (analytes, catalog substances, outcomes), categorical statuses and tokens, and must write the tokens where the numbers and the user's own words belong. After the last draft, code replaces each token with the exact text it stored for it.
- **Check after every draft** (`ai/numbers.py`): an unknown token fails; after tokens and the names that were passed in are removed, any digit fails; any entry of the number-word list of the language fails; the name of a catalog substance or analyte that was not in the facts fails. A failed draft goes to correction; after the last round the generation is rejected.
- **Why.** "The LLM writes words, never numbers" (`openspec/project.md:24`). The model cannot misreport a value it never received. No measured value leaves the instance, which also keeps the data sent to a provider small.
- **Alternatives.** Give the numbers and check that the output numbers are a subset of the input: rejected, a right number can be attached to the wrong marker. Templates only, no AI: this is the fallback every surface has, and it is what a page shows when AI is not configured or a draft is rejected.
- **Limits.** Names that contain digits (an analyte or substance name) pass only when the exact name was in the facts. A number-word list cannot be complete in every language; the audit checklist has an item for it. Question E11.

### D12 — The AI4L cycle: create, audit, correct, with versioned texts

- **Facts.** The main spec asks for "the AI4L create → audit → correct cycle against the QA checklist, restricted to trusted scientific sources" (`openspec/specs/ai-uses-and-attribution/spec.md:17-23`). The scan read AI4L's README only and took the decision "learn-from only" (`docs/ecosystem/integrations.md:18-25`). The files of AI4L (prompts, checklist) have not been read.
- **Choice.** `ai/pipeline.py` runs: create a draft; run the deterministic checks; ask for an audit against the checklist of the surface, answered as one pass or fail per checklist item; if anything failed, ask for a correction and repeat; stop after `BIOHACKIT_AI_MAX_ROUNDS`. An audit answer that cannot be parsed counts as failed. Templates and checklists are files under `backend/ai/prompts/<surface>/<version>/`, identified by their SHA-256, which is stored with each generation.
  - For the evidence-review surface, AI4L's own prompt and checklist texts are used word for word at a pinned commit, with the MIT notice, if a1 finds them as files. Our additions (tokens, entity lists) go in a separate overlay file.
  - For narration surfaces the checklist is ours. Each item cites the requirement it enforces: no recommendation of a compound or dose (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-4`); no causal wording (`openspec/specs/scientific-method-and-evidence/spec.md:37-43`); no number or quantity outside tokens; the three ranges named apart (`openspec/specs/domain-model/spec.md:54-60`); nothing stated that is not in the facts; no diagnosis (`openspec/changes/ai02-lingsante-evaluation/proposal.md:25-29`); insufficient data said plainly; the requested language.
- **"Trusted scientific sources"** holds by construction: the model has no tools and no browsing. It sees only the facts built by code, or, for extraction, the text of one study fetched from the literature source.
- **"Reproducible"** means: the same input fingerprint always shows the same stored text, and the record keeps what is needed to replay the run. It does not mean that a model gives the same words twice.
- **Alternatives.** One prompt, no audit: forbidden by the scenario "Audited generation, not single-shot". Import AI4L as a package: unknown whether it is one; a1 decides.
- **Question E12.**

### D13 — No provider is enabled; a model needs a recorded decision

- **Choice.** `BIOHACKIT_AI_PROVIDER` is empty by default and every surface reports `not_configured`. Adapters: `recorded` (replays stored generations; used by tests and by the demo) and `openai_compatible` (the wire format ai02 names for its harness, `openspec/changes/ai02-lingsante-evaluation/tasks.md:4`), written on `urllib`, with no vendor SDK. The request and response shapes are read from the published specification in a1 before any code.
- **Gate.** The gateway refuses a model id that is not in `backend/ai/model_register.json`. An entry is copied from a governance record under `docs/research/model-governance/` whose decision block, filled by Fabio, says adopt or adopt with limits (`docs/research/model-governance/README.md:161-164`). The entry gives the name and origin that the label shows (ai02 scenario "No silent provider choice"). No entry is written by this change. LingSante gets no entry.
- **Alternatives.** Ship with a default hosted model: rejected (Q169, `docs/QUESTIONS.md:426`; data would leave the instance by default). Let any operator set any model: question E9 (an explicit override setting for self-hosted instances, shown in the label).

### D14 — The demo shows recorded generations, labelled as recorded

- **Facts.** x05: computations not yet built, AI narration among them, "return a recorded demo result", marked `DEMO-STUB` (`openspec/changes/x05-product-walkthrough/proposal.md:9`). A feature without demo data is not done (`docs/ROADMAP.md:50-53`).
- **Choice.** The `recorded` adapter replays generations stored in the demo dataset. Each has `recorded = true` and a note that says truthfully how the text was made. The label shows the note. Recorded texts pass the same number check in a test.
- **Question E13:** who or what writes the recorded texts before a model has a governance record.

### D15 — Consent before personal context is sent

- **Choice.** A personal surface (input built from one user's data) needs an `AiConsent` row of that user for the provider and model now configured. The consent screen lists what is sent (names of analytes and substances, statuses, tokens; no values, no dates, no account data) and to whom (name, origin, country, from the model register). Consent can be withdrawn; a changed provider or model needs a new consent. Public-content surfaces (evidence summary, claim extraction, review generation) send no personal data and need none.
- **Grounds.** s01: the system "SHALL make clear which data leaves the user's machine for each choice" (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:41-42`). Question E14.

### D16 — Credits: a ledger and settings, no amount in code

- **Choice.** `AiCreditEntry` rows record each spend and refund; the balance is the allowance of the month minus the spends. The allowance (`BIOHACKIT_AI_MONTHLY_CREDITS`) and the cost per surface (`BIOHACKIT_AI_CREDIT_COSTS`) are settings with no default. A provider configured without them leaves personal surfaces `not_configured` and says why. A rejected or failed generation is refunded. Public-content generations are started by staff or by a command and cost a user nothing.
- **Grounds.** s01 allowance (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:3-13`); no amount exists (Q19, `docs/QUESTIONS.md:33`). Question E16.

### D17 — AI surfaces map: three kinds, one row per surface, checked against the registry

- **Facts.** The main scenario marks "only extraction, narration, and evidence-review generation" as AI (`openspec/specs/ai-uses-and-attribution/spec.md:12-15`), and a test fixes exactly three rows (`backend/tests/test_ai_surfaces_map.py:40-46`).
- **Choice.** The three become kinds. `docs/ai-surfaces.md` gets one row per concrete surface with its registry id and kind. New rows of this change: `evidence.claim_extraction` (extraction), `labs.report_narration` and `evidence.substance_summary` (narration), `evidence.review_generation` (evidence-review generation); later `evidence.page_claim_extraction` (extraction). A third table lists third-party content that may be AI-generated upstream (Evipedia reviews), because a reader of the map should learn that too. The public page adds the live state of this instance from `GET /api/ai/surfaces/`.
- **Status values** become `specified`, `implemented` (code exists, off by default) and `enabled on this instance` (shown from the live route only, never written in the file).
- **Question E17** (also Q43 and Q44, `docs/QUESTIONS.md:135-139`).

### D18 — Attribution register and notification register

- **Choice.** `docs/ecosystem/ATTRIBUTIONS.md`: one row per reused work with its licence as fetched, the notice text word for word with its source, and the pages that show it. `docs/ecosystem/NOTIFICATIONS.md`: one row per upstream whose work is included, with the state `not notified` or `notified on <date> by <role>`. Both are exported to the `/ecosystem` page by the existing exporter (`docs/ecosystem/README.md:72-74`). Nothing is sent by an agent (`docs/ecosystem/GIVEBACK.md:3`).
- **Evipedia attribution on a page** is built from the stored `terminology.Source` row (name, licence text, URL, retrieval date) and the review URL. No licence name is hard-coded in the frontend. Question E1 and E18.

### D19 — A personal narration is private to its owner

- **Choice.** Generations of personal surfaces are returned to their owner only, are not part of a public profile, and are left out of open data. The profile and its measurements stay public by default as before.
- **Why.** An AI text about one person's results, read by others, can be taken as a judgement on that person. Question E15.

### D20 — Static routes with query parameters

- **Choice.** `/evidence/substance?id=12`, `/evidence/review?id=7`. No new `[param]` route, so no new shell fallback in `DYNAMIC_ROUTES` (`backend/biohackit/frontend_views.py:27`) and no fixture path with a parameter in the mobile gate. Several M03 pages took the same rule (`openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:48-49`).

### D21 — One literature source, chosen in a1; study text is kept as a private snapshot

- **Choice.** The spec names Europe PMC, PubMed and preprints (`openspec/specs/evidence-layer/spec.md:17-18`). a1 reads their terms and picks one for the first version. The search query is built by code from the substance name and its reviewed synonyms and is stored with the run. The text a claim is verified against (an abstract, or open-access full text if the terms allow) is kept as a snapshot under the data directory, hashed, never served and never exported. A claim stores only the short quote.
- **Question E19.**

### D22 — The Claims Validator comes last

- **Choice.** The s01 requirement (`openspec/changes/s01-spec-discovery/specs/evidence-layer/spec.md:3-30`) is implemented by task group TG-j: public-address check before and after redirects, size and time limits, anonymous rate limit, the model only extracts candidate claims, matching by code. It is blocked until approved claims exist to match against and a provider is enabled. The project spec places it in phase 2 (`docs/hackingbiology-project-spec.md:254-256`). Question E20.

### D23 — Local model and user-supplied endpoint: specified by s01, built last

- **Choice.** s01 requires the choice of a local model or a user endpoint, called from the browser (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:41-56`; Q28, Q32, `docs/QUESTIONS.md:19`, `:27`). That needs the cycle of D12 and the check of D11 to run in the browser as well. It is task j3, blocked on E21: may a text made in the browser be stored on the server, and is a second implementation of the pipeline wanted?

## 2. Data model

Two new apps. `evidence` depends on `substances`, `core`, `terminology`, `protocols` (read only, for alerts), `jobs` and `ai`. `ai` depends on `accounts` and `jobs` only; it never imports `evidence`.

Rules that hold for every table below:

- Nothing is seeded by a migration.
- Text taken from a source is stored as given, never cut. A value that does not fit a column is refused with a field error (`openspec/specs/interventions-and-catalog/spec.md:22-28`).
- Decimals are exact: a value the database would store rounded is refused with `stored_exactly` (`backend/core/decimal_storage.py:13`, `:22-26`), never stored rounded.
- Portability: no `RunSQL`, no `django.contrib.postgres`, no `nulls_distinct` in a unique constraint (it is not created on SQLite); a uniqueness rule over a nullable column is written as two partial constraints. No CHECK compares decimal arithmetic.
- A person reference used as provenance (`decided_by`, `approved_by`, …) is `SET_NULL` on account erasure and the date is kept, as in `SubstanceSynonym` (`backend/substances/models.py:85-92`, `:109-114`).

### 2.1 `evidence` — reviews

**`ReviewDocument`** — the stable identity of a review.

| Field | Type | Notes |
|---|---|---|
| `origin` | choice `evipedia`, `biohackit` | `biohackit` = a review written here with AI4L |
| `external_id` | text 200 | the identifier the source gives; empty for `biohackit` |
| `url` | URL 500 | the review address as given by the source; empty for an unpublished own review |
| `title` | text 300 | latest title as given |
| `source` | FK `terminology.Source`, PROTECT, null | the knowledgebase row: name, licence, URL, retrieval date (`backend/terminology/models.py:15-27`) |
| `first_seen_at`, `last_checked_at` | datetime | |
| `withdrawn_at` | datetime, null | set when a complete listing no longer holds it; the row is never deleted |

Constraints: unique (`origin`, `external_id`) where `external_id` is not empty; `origin = evipedia` requires `external_id`, `url` and `source`.

**`ReviewVersion`** — one stored state of a review. Immutable.

| Field | Type | Notes |
|---|---|---|
| `document` | FK, PROTECT | |
| `number` | positive integer | 1, 2, … per document |
| `content_sha256` | text 64 | hash of the stored payloads |
| `retrieved_at` | datetime (UTC) | for an own review: when it was published |
| `raw_meta` | JSON | metadata payload as fetched |
| `raw_text` | text | review body as fetched (Markdown) |
| `conclusion` | text | as given |
| `grading_text` | text 300 | the source's grading in its own words; never mapped by code |
| `risk_benefit_text` | text | as given |
| `upstream_published_on`, `upstream_updated_on` | date, null | review dates as given |
| `alternate_names` | JSON list of text | as given |
| `upstream_ai_generated` | choice `yes`, `no`, `unknown` | default `unknown`; drives the third-party label |
| `generation` | FK `ai.AiGeneration`, PROTECT, null | own review only |
| `approved_by`, `approved_at` | FK user SET_NULL null, datetime null | own review only |

Constraints: unique (`document`, `number`); unique (`document`, `content_sha256`). Which JSON path fills each parsed field is decided in task a2 from real payloads; a field the payload does not give stays empty.

**`ReviewCitation`** — ordered citations of a version. Immutable.

| Field | Type | Notes |
|---|---|---|
| `version` | FK, CASCADE | |
| `position` | positive integer | order in the review |
| `pmid` | text 20 | as given, or empty |
| `doi` | text 200 | as given, or empty |
| `raw` | text | citation text as given |
| `study` | FK `LiteratureStudy`, SET_NULL, null | set when a study with that PMID is stored |

Constraints: unique (`version`, `position`); at least one of `pmid`, `doi`, `raw` is not empty.

**`ReviewSubjectLink`** — which catalog substance a review is about.

| Field | Type | Notes |
|---|---|---|
| `document` | FK, CASCADE | |
| `label` | text 300 | the intervention name as the source gives it |
| `state` | choice `resolved`, `ambiguous`, `confirmed`, `rejected`, `not_a_substance` | |
| `substance` | FK `substances.Substance`, PROTECT, null | |
| `matched_synonym` | FK `substances.SubstanceSynonym`, SET_NULL, null | the synonym that gave `resolved` |
| `candidate_substance_ids` | JSON list | as `SubstanceReviewItem` (`backend/substances/models.py:140`) |
| `decided_by`, `decided_at` | FK user SET_NULL null, datetime null | the curator's decision |

Constraints: unique (`document`, `label`); `substance` is set exactly in the states `resolved` and `confirmed`. Each sync re-checks a `resolved` link; if its synonym is no longer reviewed, or now matches several substances, the link returns to `ambiguous`.

**`SyncRun`** — one run of the sync: `started_at`, `finished_at`, `state` (`running`, `done`, `failed`), `listing_complete` (boolean), counts (`listed`, `fetched`, `new_versions`, `unchanged`, `errors`), `error_text`. A review is marked withdrawn only by a run whose listing was read completely.

### 2.2 `evidence` — studies, outcomes, claims

**`LiteratureStudy`**

| Field | Type | Notes |
|---|---|---|
| `pmid` | text 20, null, unique | as given by the literature source |
| `doi` | text 200 | unique where not empty |
| `title` | text | as given |
| `journal`, `publication_year`, `publication_types`, `is_preprint` | text, small integer null, JSON list, boolean null | as given; null means the source does not say |
| `record_url` | URL | the record page as given |
| `source` | FK `terminology.Source`, PROTECT | the literature index, with licence and retrieval date |
| `raw` | JSON | bibliographic record as fetched |
| `retrieved_at` | datetime | |
| `text_snapshot_sha256` | text 64 | hash of the private text snapshot used for verification; empty if none |
| `evidence_level` | choice `controlled_trial`, `observational`, `n_of_1`, `anecdote`, `not_classified` | set by a curator; names from `openspec/specs/scientific-method-and-evidence/spec.md:20` |
| `classified_by`, `classified_at` | FK user SET_NULL null, datetime null | |

At least one of `pmid` and `doi` is set.

**`Outcome`** — `name` (text 200, unique ignoring case), `description`, `created_by`, `created_at`. English name; other languages: question E25.

**`OutcomeBiomarkerLink`** — extends `SourcedModel` (`backend/terminology/models.py:33-44`), so a cited source is mandatory.

| Field | Type | Notes |
|---|---|---|
| `outcome` | FK, CASCADE | |
| `biomarker` | FK `core.Biomarker`, PROTECT | carries the LOINC code and the UCUM unit |
| `relation` | choice `same_quantity`, `surrogate` | |
| `reviewed_by`, `reviewed_at` | FK user SET_NULL null, datetime null | a link is used only when both are set |

Constraint: unique (`outcome`, `biomarker`).

**`EvidenceClaim`** — intervention × outcome × study.

| Field | Type | Notes |
|---|---|---|
| `substance` | FK `substances.Substance`, PROTECT, null | null for an intervention that is not a catalog substance |
| `intervention_label` | text 300 | the intervention as the study names it; required |
| `outcome` | FK, PROTECT | |
| `study` | FK, PROTECT | |
| `arm_label` | text 200, default empty | tells apart several results of one study (a dose arm, a time point), as written |
| `direction` | choice `favourable`, `null_result`, `unfavourable` | required; `null_result` is the "null" of the spec, named so that it is never confused with an empty value |
| `outcome_change` | choice `increase`, `decrease`, `no_change`, `not_reported` | what happened to the measure; required |
| `population_kind` | choice `human`, `animal`, `in_vitro`; empty until set | the population of this result; one paper can report several; required for approval |
| `effect_kind` | choice `absolute_difference`, `absolute_change`, `ratio`, `standardised`, `percent_as_reported`, `other`; empty when no effect is stored | `percent_as_reported` only for a percentage the study itself states |
| `effect_measure_text` | text 200 | the name of the measure as the study writes it |
| `effect_value` | decimal (30, 12), null | read by code from the quote |
| `effect_unit` | FK `terminology.Unit`, PROTECT, null | the native unit, when it is a stored UCUM unit |
| `effect_unit_text` | text 64 | the unit as written |
| `interval_low`, `interval_high` | decimal, null | both or neither |
| `interval_label` | text 50 | how the study names the interval, as written |
| `p_value_text` | text 50 | as written, never parsed |
| `participants` | positive integer, null | read by code from the quote |
| `comparator_text`, `dose_text`, `duration_text`, `population_text` | text | as written; `dose_text` is never parsed into a dose field and is shown as "dose used in the study, not a recommendation" (question E33) |
| `quote` | text | the sentence or sentences that state the numbers |
| `quote_location` | text 100 | for example "abstract" |
| `source_text_sha256` | text 64 | the snapshot the quote was found in |
| `verified_numbers` | JSON | written by the verifier: field, text span, offsets |
| `origin` | choice `curator`, `ai_proposal` | |
| `proposal` | FK `ClaimProposal`, SET_NULL, null | |
| `state` | choice `draft`, `approved`, `retracted` | only `approved` is shown or counted |
| `approved_by`, `approved_at` | FK user SET_NULL null, datetime null | the curator who checked the numbers |
| `retracted_by`, `retracted_at`, `retraction_reason` | | |

Constraints:

- unique (`study`, `outcome`, `substance`, `intervention_label`, `arm_label`) where `substance` is set, and unique (`study`, `outcome`, `intervention_label`, `arm_label`) where it is null;
- a stored `effect_value` requires `effect_kind` and a non-empty `quote`;
- interval bounds are both null or both set;
- `state = approved` requires `approved_at` and a `population_kind`.

An approved claim is not edited. A correction is a retraction and a new claim, so the change events stay true.

**`ConfidenceScheme`** (extends `SourcedModel`): `name`, `version` (unique together), `description`, `levels` (JSON, ordered list of `{key, label, cut_off}`), `status` (`draft`, `approved`, `retired`), `is_default`, `approved_by`, `approved_at`. At most one approved default.

**`ConfidenceFactor`** (extends `SourcedModel`): `scheme`, `key`, `label`, `description`, `ratings` (JSON, ordered list of `{key, label, score}`), `weight` (decimal, null). Unique (`scheme`, `key`). The row's source cites where the factor, its ratings, scores and weight come from.

**`ClaimConfidence`**: `claim` (one to one), `scheme` (PROTECT), `ratings` (JSON, factor key to rating key), `note`, `level_key` (written by code; empty means not determinable), `not_determinable_reason`, `rated_by`, `rated_at`.

### 2.3 `evidence` — change events, alerts, ingestion

**`EvidenceChangeEvent`** — immutable: `kind` (the nine kinds of D9), `material` (boolean, set by rule from the kind), `substance` (FK, null), `document`, `from_version`, `to_version`, `claim` (FKs, null), `direction` (the direction of the claim, for claim events), `occurred_at`.

**`EvidenceAlert`**: `user` (CASCADE), `event` (CASCADE), `protocol` (FK `protocols.Protocol`, CASCADE), `intervention_name` (as written in the protocol), `created_at`, `seen_at`, `dismissed_at`. Unique (`user`, `event`).

**`IngestionRun`**: `kind` (`uncovered_search`, `review_citations`), `substance` (PROTECT), `query_text` (the exact query, for `uncovered_search`), `review_version` (FK, null; the Evipedia version whose citations form the study set, for `review_citations`), `source` (FK `terminology.Source`), `coverage_check` (JSON: the Evipedia documents linked to the substance when the run started), `requested_by`, `state` (`queued`, `searching`, `screening`, `done`, `failed`), `job_id`, `result_count`, `created_at`, `finished_at`.

- An `uncovered_search` run is refused while a non-withdrawn Evipedia review is linked to the substance (main requirement "Evipedia as the primary evidence source").
- A `review_citations` run is allowed for a covered substance: it adds claims for the studies the Evipedia review cites and writes no review of its own (question E32).

**`IngestionCandidate`**: `run`, `study`, `screening` (`pending`, `included`, `excluded`), `exclusion_reason`, `screened_by`, `screened_at`. Unique (`run`, `study`).

**`ClaimProposal`** — one block per study and generation: `study`, `run` (null), `substance`, `generation` (FK `ai.AiGeneration`, PROTECT), `items` (JSON: per proposed claim the categorical fields and the text spans), `verification` (JSON: per number, found verbatim or not, and the parsed value), `curator_checks` (JSON: per number, who ticked it and when), `excluded_items` (JSON list), `state` (`pending`, `accepted`, `rejected`), `decided_by`, `decided_at`.

### 2.4 `ai`

**`AiGeneration`**

| Field | Type | Notes |
|---|---|---|
| `surface` | text 64 | registry id |
| `kind` | choice `extraction`, `narration`, `evidence_review` | copied from the registry at creation |
| `owner` | FK user, CASCADE, null | null for a public-content surface |
| `subject_key` | text 200 | for example `core.labreport:42`, `evidence.substance:12` |
| `locale` | text 10 | `en`, `it`, `zh` |
| `input_fingerprint` | text 64 | SHA-256 of the canonical JSON of the facts, values included |
| `status` | choice `queued`, `running`, `passed`, `rejected`, `failed` | only `passed` is shown |
| `provider`, `model_id`, `model_version`, `model_name`, `model_origin` | text | name and origin copied from the model register |
| `params` | JSON | parameters sent to the provider |
| `template_id`, `template_sha256`, `checklist_sha256` | text | |
| `prompt_context` | JSON | exactly the data that was sent: value-blind |
| `output_template` | text | the accepted text, with tokens |
| `placeholders` | JSON | token to the exact text code prints for it, and where the value came from |
| `verdict_status` | choice `green`, `yellow`, `red`, `grey`; empty when the surface has no verdict | set by code, never by the model |
| `rounds` | JSON | per round: draft, results of the deterministic checks, audit result per checklist item |
| `rejection_reason` | text 100 | `numbers_check`, `audit_failed`, `provider_error`, `timeout`, … |
| `credits_charged` | positive integer | |
| `recorded`, `recorded_note` | boolean, text 300 | true for a replayed generation; the note says how the text was made |
| `job_id`, `created_at`, `started_at`, `finished_at` | | |
| `superseded_by` | FK self, SET_NULL, null | set when a newer generation replaces this one |

Constraints: unique (`surface`, `subject_key`, `locale`, `input_fingerprint`) among rows in the states `queued`, `running` and `passed`; `status = passed` requires a non-empty `output_template`. Index on (`owner`, `surface`, `subject_key`).

**`AiConsent`**: `user` (CASCADE), `provider`, `model_id`, `text_sha256` (the version of the consent text shown), `locale`, `granted_at`, `revoked_at`. At most one row without `revoked_at` per (`user`, `provider`, `model_id`).

**`AiCreditEntry`**: `user` (CASCADE), `period` (text 7, year and month in UTC), `amount` (integer; a spend is negative), `reason` (`generation`, `refund_rejected`, `refund_failed`, `adjustment`), `generation` (SET_NULL, null), `created_at`.

**Not tables:** the surface registry (`ai/surfaces.py`), templates and checklists (files), the model register (`ai/model_register.json`), the number-word lists (`ai/numbers/<locale>.txt`). Secrets (`BIOHACKIT_AI_API_KEY`) are read from the environment only, never stored in the database and never returned by a route.

### 2.5 Settings added

| Setting | Default | Meaning |
|---|---|---|
| `BIOHACKIT_EVIPEDIA_BASE_URL` | unset | set = the evidence source is configured |
| `BIOHACKIT_EVIDENCE_SYNC_HOURS` | unset | how often a sync is queued; unset = only on request (E24) |
| `BIOHACKIT_LITERATURE_BASE_URL` | unset | the literature source chosen in a1 |
| `BIOHACKIT_AI_PROVIDER` | empty | empty, `openai_compatible` or `recorded`; `recorded` works only in demo mode and in tests |
| `BIOHACKIT_AI_ENDPOINT`, `BIOHACKIT_AI_API_KEY`, `BIOHACKIT_AI_MODEL`, `BIOHACKIT_AI_AUDIT_MODEL` | unset | the audit model defaults to the same model |
| `BIOHACKIT_AI_MAX_ROUNDS`, `BIOHACKIT_AI_TIMEOUT_SECONDS` | unset; required when a provider is set | E12, E24 |
| `BIOHACKIT_AI_MONTHLY_CREDITS`, `BIOHACKIT_AI_CREDIT_COSTS` | unset | E16 |
| `BIOHACKIT_AI_ALLOW_UNRECORDED_MODEL` | off | E9 |

Throttle scopes `public_evidence`, `evidence_curation`, `ai_texts`, `ai_generate` are added to `DEFAULT_THROTTLE_RATES` with the default the existing scopes use, `60/min` (`backend/biohackit/settings.py:252-267`), overridable by an environment variable each.

A configured provider with a missing required setting does not start half-working: `services_status` reports `not_configured` and the staff status route names the missing setting (never its value).

## 3. API

Conventions follow the existing apps: JSON bodies; `401` when not signed in; `403` for a browser-session write without a CSRF token or for a user who lacks the role; `404` for an unknown row and for a row of another owner; `400` with one message per field; `429` from a named throttle scope; paged lists as the lab report list (`backend/core/views.py:278-280`). Decimals travel as text, as in the M01 contract (`docs/CONTRACTS.md:87-88`). A status is listed in the contract only when a test receives it (Q1600).

Three URL files: `backend/evidence/public_urls.py` under `/api/public/evidence/`, `backend/evidence/urls.py` under `/api/evidence/`, `backend/ai/urls.py` under `/api/ai/`. They are included in `backend/biohackit/api_urls.py`.

### 3.1 Public evidence routes (no sign-in, scope `public_evidence`)

Evidence is public knowledge and holds no personal data. The pattern is the one of `/api/public/protocols/` (`backend/biohackit/api_urls.py:20`). Question E26 asks whether sign-in is wanted instead.

| Route | Method | Answers | Statuses |
|---|---|---|---|
| `/api/public/evidence/substances/` | GET | paged list: substance id and name, whether a review is linked, number of approved claims, date of the last material change; `q` filters by name | 200, 400, 404, 429 |
| `/api/public/evidence/substances/{id}/` | GET | overview: linked reviews (current version: title, conclusion, grading text, review dates, URL, retrieval time, third-party label), summary per outcome (D8), reviewed biomarker links, last events, attribution | 200, 404, 429 |
| `/api/public/evidence/substances/{id}/claims/` | GET | approved claims, paged; `outcome` filters | 200, 400, 404, 429 |
| `/api/public/evidence/substances/{id}/predictions/` | GET | the literature side for the double column: per reviewed `same_quantity` link, the biomarker (LOINC code, unit), counts by direction and population kind, the comparable effects with their claim ids, the lowest and highest reported effect when comparable | 200, 404, 429 |
| `/api/public/evidence/reviews/` | GET | paged list of the reviews that a curator marked as not about a catalog substance (title, address, review dates), for the block "Other interventions" | 200, 400, 404, 429 |
| `/api/public/evidence/reviews/{id}/` | GET | current version in full: text, ordered citations, dates, list of stored versions (number, retrieval time, hash), attribution | 200, 404, 429 |
| `/api/public/evidence/reviews/{id}/versions/{number}/` | GET | one stored version | 200, 404, 429 |
| `/api/public/evidence/outcomes/` | GET | outcomes with their reviewed biomarker links | 200, 429 |
| `/api/public/evidence/attribution/` | GET | the evidence sources of this instance: name, licence text, URL and retrieval date from `terminology.Source`, and the notice text | 200, 429 |

Rules: a review whose link is `ambiguous` or `rejected` is not listed under a substance. A claim in state `draft` or `retracted` is never returned by a public route. Every review object carries `source_name`, `review_url`, `retrieved_at` and `licence`, so that no page can show Evipedia content without its attribution.

### 3.2 Owner routes (signed in)

| Route | Method | Answers | Statuses |
|---|---|---|---|
| `/api/evidence/alerts/` | GET | own alerts, paged; `state=open` or `all`; each with the event kind, the substance, the protocol and intervention name that made the user affected, and a link target | 200, 400, 401, 429 |
| `/api/evidence/alerts/{id}/seen/` | POST | marks one alert as seen | 200, 401, 403, 404, 429 |
| `/api/evidence/alerts/{id}/dismiss/` | POST | hides one alert | 200, 401, 403, 404, 429 |

### 3.3 Curator routes (role check, scope `evidence_curation`)

Every route below answers `401` when not signed in and `403` for a user who is not a curator; they are not repeated in the table.

| Route | Method | Answers | Other statuses |
|---|---|---|---|
| `/api/evidence/source/` | GET | whether the source is configured, the last `SyncRun`, a queued sync | 200 |
| `/api/evidence/source/sync/` | POST | queues a sync | 202, 409 (`source_not_configured`, `sync_already_queued`), 429 |
| `/api/evidence/links/` | GET | review links by `state` | 200, 400 |
| `/api/evidence/links/{id}/confirm/` | POST `{substance}` | the curator names the substance | 200, 400, 404, 409 |
| `/api/evidence/links/{id}/reject/`, `…/not-a-substance/` | POST | | 200, 404, 409 |
| `/api/evidence/outcomes/` | GET, POST | all outcomes with all links; create | 200, 201, 400 |
| `/api/evidence/outcomes/{id}/biomarker-links/` | POST | a link with its cited source | 201, 400, 404 |
| `/api/evidence/biomarker-links/{id}/review/` | POST | marks a link reviewed | 200, 404, 409 |
| `/api/evidence/studies/` | GET, POST | list; add a study by identifier (fetched from the literature source) | 200, 201, 400, 409 (`literature_source_not_configured`), 429 |
| `/api/evidence/studies/{id}/classification/` | PATCH | evidence level of the study | 200, 400, 404 |
| `/api/evidence/claims/` | GET, POST | list with drafts; create a draft | 200, 201, 400 |
| `/api/evidence/claims/{id}/` | GET, PATCH | read; edit a draft | 200, 400, 404, 409 |
| `/api/evidence/claims/{id}/verify/` | POST | runs the code check: per number, found in the quote or not, and the quote found in the snapshot or not | 200, 404 |
| `/api/evidence/claims/{id}/approve/` | POST | approves when every number is verified and ticked and the study is classified | 200, 400, 404, 409 |
| `/api/evidence/claims/{id}/retract/` | POST `{reason}` | | 200, 400, 404, 409 |
| `/api/evidence/claims/{id}/confidence/` | PUT | factor ratings; the level is computed by code | 200, 400, 404, 409 (`no_approved_scheme`) |
| `/api/evidence/confidence-schemes/` | GET, POST | | 200, 201, 400 |
| `/api/evidence/confidence-schemes/{id}/approve/` | POST | | 200, 400, 404, 409 |
| `/api/evidence/ingestions/` | GET, POST | list; start a run | 200, 202, 400, 409 (`covered_by_evipedia`, `literature_source_not_configured`) |
| `/api/evidence/ingestions/{id}/` | GET | the run with its candidates | 200, 404 |
| `/api/evidence/ingestions/{id}/candidates/{cid}/screen/` | POST | include or exclude, with a reason | 200, 400, 404 |
| `/api/evidence/ingestions/{id}/propose/` | POST | queues the AI extraction for the included studies | 202, 404, 409 (`ai_not_configured`) |
| `/api/evidence/proposals/`, `/api/evidence/proposals/{id}/` | GET | pending blocks; one block with spans, parsed numbers and check results | 200, 404 |
| `/api/evidence/proposals/{id}/items/{n}/check/`, `…/exclude/` | POST | the curator's tick on one number; take one item out | 200, 400, 404, 409 |
| `/api/evidence/proposals/{id}/accept/`, `…/reject/` | POST | accept all remaining items, or reject all | 200, 400, 404, 409 |
| `/api/evidence/substances/{id}/review-draft/` | POST | queues an AI4L review for a substance without Evipedia coverage | 202, 404, 409 (`covered_by_evipedia`, `no_approved_claims`, `ai_not_configured`) |
| `/api/evidence/reviews/{id}/publish/` | POST | publishes a passed draft as a version | 200, 400, 404, 409 |

### 3.4 AI routes

| Route | Method | Who | Answers | Statuses |
|---|---|---|---|---|
| `/api/ai/surfaces/` | GET | anyone | the registry (id, kind, spec reference, personal or not) and, per surface, the state on this instance and the model name and origin when configured | 200, 429 |
| `/api/ai/status/` | GET | signed in | provider configured or not, model name and origin, the user's consent state, and the allowance: amount, used, remaining, month, the day it renews; or `not_configured` | 200, 401 |
| `/api/ai/consent/` | PUT, DELETE | signed in | give or withdraw consent for the configured provider and model | 200, 204, 400, 401, 403, 409 (`ai_not_configured`) |
| `/api/ai/texts/` | GET | owner for a personal surface, anyone for a public-content surface | the envelope for `surface`, `subject`, `locale`; never starts a model call | 200, 400, 401, 404, 429 |
| `/api/ai/texts/` | POST | signed in | queues a generation; the answer gives the generation id and the allowance before and after | 202, 400, 401, 403 (`consent_required`), 404, 409 (`ai_not_configured`, `already_current`, `insufficient_data`, `not_requestable`), 429 (`allowance_exhausted` with the renewal date, or the throttle) |
| `/api/ai/generations/{id}/` | GET | owner, or a curator for a public-content surface | state of one generation, for polling | 200, 401, 404 |
| `/api/ai/generations/` | GET | curator | generations of public-content surfaces with their rounds, for audit | 200, 400, 401, 403 |

**The envelope** returned by `GET /api/ai/texts/` and inside a passed generation:

```json
{
  "state": "current | stale | pending | rejected | none | not_configured",
  "locale": "en",
  "text": "the accepted text with every token replaced by code",
  "verdict": { "status": "green | yellow | red | grey", "tip": "…" },
  "label": {
    "ai_generated": true,
    "surface": "labs.report_narration",
    "kind": "narration",
    "model": { "id": "…", "name": "…", "origin": "…" },
    "generated_at": "…",
    "recorded": false,
    "recorded_note": "",
    "audit": { "checklist": "…", "passed": true },
    "based_on": ["…"]
  },
  "fallback": ["deterministic sentences built by code from the same facts"],
  "regenerate": { "offered": true, "cost": "…", "remaining": "…" }
}
```

- `text` and `label` are present together or not at all. The frontend type makes `label` mandatory wherever `text` exists.
- `verdict` is null for a surface without a verdict. Its `status` is computed by code (s01, `openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:23-34`).
- `fallback` is always present, so every state can show the facts without AI.
- `state = stale` means the input fingerprint no longer matches; `text` is then the earlier text and the page presents it as earlier (question E23).

**`GET /api/services/`** changes: `ai` is `configured` or `not_configured`, and a new key `evidence_source` takes the same two values. It still returns no host, key or path (`docs/services.md:11`). The route has no contract today; it is described in the M07 contract unless another change describes it first.

### 3.5 Contract notes (task group TG-b)

- File: `openspec/contracts/m07/api.json`, OpenAPI 3.1 written as JSON, format and keywords as `docs/CONTRACTS.md:107-197`. Notes in `docs/contracts/m07.md`. A test compares the routes of the three URL files with the contract in both directions, as the M04 test does (`docs/contracts/m04.md:35-41`).
- **Mapping.** Every schema states `x-mapping: none` in the first version. Reasons, per resource:

  | Schema | FHIR R4 | OMOP CDM | Note |
  |---|---|---|---|
  | Review, ReviewVersion, Citation | none stated | none | the repository states no mapping; candidate FHIR resources for evidence and citations must be read from hl7.org on the day of task b1, as M04 did for its status codes (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/proposal.md:20`); no resource name is asserted here (E29) |
  | Study, Claim, Summary, Prediction | none stated | none | same; OMOP CDM tables describe persons and their records, and the repository maps only lab results and drug exposures (`docs/omop/measurement-mapping.md`, `docs/omop/drug-exposure-mapping.md`) |
  | Outcome, OutcomeBiomarkerLink | none | none | the biomarker reference inside it is coded, see below |
  | ChangeEvent, Alert | none | none | |
  | AiText envelope, Generation, Consent, Allowance, Surface | none | none | AI text is not written into any FHIR or OMOP export; in particular it is not a `DiagnosticReport` conclusion |
  | error bodies, page wrappers | none | none | |

- **Coded fields.** `loinc_code` of a biomarker reference: `x-coded: true`, `x-code-system: http://loinc.org`. A unit that is a stored UCUM `Unit` (`biomarker.unit`, `effect_unit`): `x-code-system: http://unitsofmeasure.org`. Both URIs are the constants of `backend/core/fhir.py:19-20`. `effect_unit_text`, `pmid`, `doi` and substance codes are not marked: the repository names no code system URI for them (the M03 contract marks no coded field either, `openspec/changes/x05-product-walkthrough/tasks.md:45`).
- **Enums** in the contract are compared by a test with the model choices: link states, claim states, direction, outcome change, effect kind, evidence level, population kind, event kinds, generation status, envelope state, verdict status.

## 4. Pages and flows

All routes are static pages of the export (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:92-97`). Each page fetches in the browser, has a loading, an empty, a failed and a signed-out state in plain words, and is listed in `frontend/e2e/routes.json` with a fixture for the mobile gate.

### 4.1 `/evidence` (public)

- A search box over substance names, a list of substances with evidence: name, "Evipedia review" when one is linked, the number of approved claims, the date of the last change.
- A block "Other interventions": the reviews that are not about a catalog substance, by their own title, each linking to `/evidence/review`.
- States: the evidence source is not configured and nothing is stored ("No evidence source is configured on this instance."); stored rows exist but the source is off (the list, with the date of the last sync); empty search.
- Linked from `/more` and from each substance on `/substances`.

### 4.2 `/evidence/substance?id=` (public)

Order of the page, top to bottom:

1. **Name** of the substance, with a link to its entry in the catalog (its codes are shown there, to signed-in users, as today).
2. **Plain-language summary** (`AiText`, surface `evidence.substance_summary`). When there is no approved claim, the surface is not offered and the page says so.
3. **Review card**, one per linked review: title, the conclusion as written, the grading as written, the review dates given upstream, "retrieved on" date, a link to the full text here and a link to the original. Below it the attribution line and, when the upstream flag is `yes` or `unknown`, the sentence that the review is third-party content that may have been generated with AI by its publisher.
4. **Outcomes table**: per outcome the counts of favourable, null and unfavourable studies, human studies first, animal and in-vitro in their own rows; the confidence level or "not determinable"; the linked biomarker with its LOINC code. A row opens the list of claims: study (title, year, link), direction, effect size in the study's unit with its interval or the words "uncertainty not reported by the study", evidence level, the quote.
5. **What changed**: the last material events with dates.
6. **Limits**: a link to the page that states the nature and limits of the data (`openspec/specs/scientific-method-and-evidence/spec.md:11-17`), and the sentence that the platform describes and never prescribes.

No number on this page comes from a model. Each number shows where it came from.

### 4.3 `/evidence/review?id=` (public)

- The review text of the current version, rendered through the existing block parser (`frontend/src/lib/markdown-blocks.ts`), never as raw HTML. The citations as an ordered list; a PMID is shown as text with a link built by code.
- A "Versions" list (number, retrieval date); `&version=` shows a stored version with a banner that it is not the current one.
- The attribution block at the top and at the bottom. The text container has `lang="en"`.

### 4.4 `/evidence/alerts` (signed in)

- The user's open alerts, newest first: what changed, for which substance, which protocol and intervention made it relevant, links to the substance page and to the review version. "Mark as seen" and "Dismiss".
- A count of open alerts is shown next to the link on `/more`. Nothing is sent outside the app.

### 4.5 `/evidence/curation` and sub-pages (curators)

- `/evidence/curation`: source status and "Sync now"; the queue of ambiguous review links (confirm with a chosen substance, none preselected; reject; not a substance), as the M03 review page works (`openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:66-67`).
- `/evidence/curation/outcomes`: outcomes; add a biomarker link with its source; mark a link reviewed.
- `/evidence/curation/claims`: add a study by identifier; classify it; write a claim with its quote; "Check numbers" shows each number the code read from the quote next to the quote; the curator ticks each; "Approve" is offered only when all are ticked. Retract with a reason. Rate the confidence factors when an approved scheme exists; otherwise the page says that no scheme is approved.
- `/evidence/curation/ingestions`: start a run for a substance (refused with a plain sentence when Evipedia covers it and the run is a search); screen the candidates.
- `/evidence/curation/proposals`: one block per study: each proposed claim with the highlighted spans in the source text, the number code read from each span, a tick per number, "Take out" per item, "Accept all" (enabled when every remaining number is ticked) and "Reject all". Nothing is applied before one of the two.
- A non-curator sees one sentence that the page is for curators, and no list.

### 4.6 Lab report page: the explanation panel

The existing page `/labs/reports/[id]` (`frontend/src/components/LabReportView.tsx`) gets one panel under the results, `AiText` for the surface `labs.report_narration`. States:

| State | What the panel shows |
|---|---|
| AI not configured | the deterministic sentences (`fallback`) and "AI explanations are not set up on this instance." |
| no consent | the deterministic sentences, what would be sent and to whom, and "Allow" |
| none yet | the deterministic sentences and "Write an explanation", with its cost and the remaining allowance |
| pending | "Writing the explanation…"; the page polls the generation; the result is announced once |
| current | verdict (shape, word and colour), tip, text, the label, "About this text" |
| stale | "Your results changed since this text was written." and "Write a new explanation"; the earlier text behind a disclosure, with its date |
| rejected | the deterministic sentences and "The draft did not pass our checks, so no AI text is shown. You were not charged." |
| allowance used up | the date the allowance renews |

The facts of this surface are, per result: the analyte name, its validation state, and for each of the three ranges the status computed by `result_ranges` (`backend/core/result_ranges.py:1-9`), plus which of the user's active protocols list the analyte as an efficacy, safety or baseline marker (`backend/protocols/facets.py:214-225`). The panel states no change between two reports: whether a difference is real or noise is a statistical question that belongs to M06 (`openspec/specs/statistical-methodology/spec.md:5`).

Verdict status, by code (question E22): grey when no result can be compared with any range; red when a result is outside a stored safety threshold; yellow when no result is red and one is outside its reference range or its displayable optimal range; green otherwise.

Code also checks the two limits that s01 fixes for a verdict, "a short tip of at most 18 words" and "a detail of one to four sentences" (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:24`); a draft outside them goes to correction like any other failed check.

### 4.7 `/settings`: the AI block

- Status line (already there, `frontend/src/app/settings/page.tsx:66-88`): now "configured: <model name>, <origin>" or "not configured".
- Consent: what is sent, to whom; "Allow" / "Withdraw".
- Allowance: amount, used, remaining, renewal day; or "not set up".
- Evidence source: configured or not, and the date of the last sync.

### 4.8 `/docs/ai-surfaces` and `/ecosystem`

- `/docs/ai-surfaces`: three tables (AI surfaces grouped by kind; computed by code; third-party content that may be AI-generated) and a block "On this instance" from `GET /api/ai/surfaces/`.
- `/ecosystem`: two new sections from `ATTRIBUTIONS.md` and `NOTIFICATIONS.md`.

### 4.9 Demo data (the three personas, one timeline)

Personas: `self-tracker`, `clinician-guided-protocol`, `n-of-1-researcher` (`backend/demo/personas.py:28-32`). No substance or analyte is named here: the persona dataset decides them, and it is not committed yet (`docs/DEMO-DATA.md:8-15`). The rules:

| Feature | Demo records that show it |
|---|---|
| Synced, attributed review with versions | for every substance in a persona protocol that Evipedia covers: its review document, current version and citations, fetched by `sync_evidence` and written to `data/demo/evidence.json` by a command |
| Review ↔ substance link, and the curator queue | the links of those reviews; at least one review of the snapshot whose title matches no reviewed synonym stays `ambiguous` in the queue |
| Claims, counts, native units, confidence separate | approved claims for at least one persona substance and one outcome, each from a real study, numbers confirmed by a human curator (E28) |
| Outcome ↔ biomarker link, predictions route | an outcome linked to an analyte that the personas have lab series for, with a cited source, reviewed by a human curator (E28) |
| Evidence-change alert | `clinician-guided-protocol`: an alert from the approval of one of those claims, dated inside the timeline; needs that persona's protocol to be active (Q1445, `docs/QUESTIONS.md:675`) |
| Lab explanation, state current | `self-tracker`: a recorded generation for the latest lab report, consent given, part of the allowance used |
| Lab explanation, state stale | `clinician-guided-protocol`: a recorded generation older than the latest result of the same report |
| Lab explanation, no consent | `n-of-1-researcher`: no consent row; the panel shows the consent step and the deterministic sentences |
| Grey verdict | any persona report whose analytes have no stored range |
| Evidence summary | a recorded generation for the persona substance that has approved claims |
| Own ingestion and proposals | `n-of-1-researcher` is a curator in the demo: one ingestion run with screened candidates and one pending proposal block for a persona substance that Evipedia does not cover, if the dataset has one; otherwise a `review_citations` run on a covered one |
| AI not configured | every page on an instance started without AI settings; shown in the walkthrough by a second screenshot set |

A feature whose records depend on a human curation step is not done until that step has happened (E28).

Nothing from the LOINC table is committed with the demo: `data/demo/evidence.json` and `data/demo/ai.json` name an analyte by its LOINC code only, and a recorded text refers to it through a token bound to that code; the loader takes the name from the tables of the instance.

## 5. Accessibility and i18n

**WCAG 2.2 AA, checked at 320, 375 and 768 px as the existing pages.**

- **The AI label is text**, not a colour or an icon alone: "Written by AI" before the text, in the reading order, inside the same region as the text it labels (1.3.1, 1.4.1). "About this text" is a native `details` element.
- **Verdict status** is given by a word and a shape as well as a colour ("Within the ranges", "Outside a range", "Outside a safety limit", "Not enough data"); contrast of text and of the shape against the background meets 1.4.3 and 1.4.11.
- **Status messages** (4.1.3): one polite live region per panel. A pending generation is announced when it starts and when it ends, not at every poll. A rejected draft and a used-up allowance are announced once.
- **Focus** (2.4.3, 2.4.11): after "Write an explanation" the focus stays on the button, which becomes disabled with a visible reason; when the text arrives focus is not moved. After an action in a curation queue, focus moves to the live region of that action, as on the M03 review page. The bottom bar never hides the focused control.
- **Targets** (2.5.8) keep the size the existing pages use (`min-h-11`); the mobile gate fails a control smaller than 24×24 CSS px (`docs/mobile-gate.md:20`).
- **Tables** (outcomes, claims, map) have a caption, column and row headers and scroll inside a focusable region with a name, as `frontend/src/app/docs/ai-surfaces/page.tsx:34-39`.
- **Quoted source text and highlighted spans** on the proposals page: a span is marked with `mark` and a text prefix ("effect value:"), not colour alone; the parsed number is shown next to it as text.
- **Language of parts** (3.1.2): Evipedia text, study titles and quotes carry `lang="en"` (or the language the source states); an AI text carries the locale it was generated in; strings that fall back to English carry `lang="en"`, as `frontend/src/app/settings/page.tsx:18-19`.
- **No time limit**: polling stops after a configured time with the sentence "This is taking longer than expected. You can leave this page; the text will be here when it is ready."
- **Plain language first**: every count and effect has a one-sentence explanation written by code (frozen criterion 3, `docs/ROADMAP.md:14-15`).

**i18n.**

- Interface strings go in `frontend/src/lib/i18n.ts` (`evidenceStrings`, `aiStrings`, `curationStrings`). English first. Italian and Chinese fall back to English for the new pages (Q86), **except** the AI label, the consent text, the "not configured" sentences and the third-party label, which are written in the three languages in this change, because they carry trust and consent.
- An AI text is generated per locale and cached per locale. If none exists in the user's locale, the page offers to write one and does not show another language as if it were the user's.
- Evipedia text is never machine-translated. Outcome names are English in this change (E25).
- Numbers are printed by code exactly as stored, as text; dates in the ISO form the existing pages use.
- The number-word lists and the checklists exist per locale; a surface is offered in a locale only when its template, checklist and word list for that locale exist.

## 6. Privacy and consent

- **What leaves the instance.**

  | Call | Sent | Personal data |
  |---|---|---|
  | Evidence sync | requests for public review files; a generic user agent | none |
  | Literature search and study lookup | a query built from substance names; study identifiers | none |
  | Public-content AI surfaces | facts about substances, outcomes and studies; for extraction, the text of one study | none |
  | Personal AI surface (lab explanation) | analyte names, validation states, range statuses as words, the purpose of a marker in the user's protocols (efficacy, safety, baseline), tokens | yes: health-related, without values, dates, account or profile data, and without any text the user typed; sent only after consent |
  | Claims Validator (later) | the fetch of a public page given by a visitor; its text to the model | none stored about the visitor |

- **Consent** (D15) is per user, provider and model, records the version of the text shown, and can be withdrawn. Withdrawal stops new generations; stored texts stay until the user deletes them (a "Delete this text" action on the panel).
- **Governance before enablement** (D13): the data-flow table of the governance record (`docs/research/model-governance/README.md:63-72`) is filled for the model before it is enabled. No legal conclusion is drawn here (Q171, `docs/QUESTIONS.md:428`).
- **Stored AI records.** `prompt_context`, drafts and audit results of a personal generation belong to its owner: returned to the owner only, deleted with the account (CASCADE), included in the user's own export, excluded from open data and from the public profile (D19). Curators cannot list personal generations (question E31).
- **Logs.** Job rows hold a generation id only (Q1527). The provider adapter logs status and duration, never a prompt or an answer.
- **Secrets.** The API key is an environment variable; no route returns it; the services route returns `configured` or `not_configured` only.
- **Curators.** An approval stores the curator and the date. On account erasure the reference is nulled and the date kept; a claim, link or synonym whose approver is gone counts as not approved and goes to a re-approval list (the M03 rule, Q123, `docs/QUESTIONS.md:336`; question E27). Curator names are not shown on public pages.
- **Demo.** Evidence records in the demo are public reviews and studies; they hold no forum pseudonym. Recorded generations belong to demo users.
- **Untrusted text.** Study text and, later, product pages are input from outside. The model that reads them has no tools; its answer is accepted only as spans that code finds in the same text; nothing it writes is executed, followed or stored in a constrained column.

## 7. Migration

- **New apps** `evidence` and `ai`, each with an initial migration that creates tables only. `INSTALLED_APPS` gains both. `AppConfig.ready` registers the job kinds (`evidence.sync`, `evidence.alerts`, `evidence.ingest`, `ai.generate`), as `docs/jobs.md:14-24` describes.
- **No existing table changes.** `substances.SubstanceSynonym` gets new rows (unreviewed candidates) through its existing service.
- **`GET /api/services/`**: the literal `"not_configured"` type of `ai` (`backend/core/services_status.py:24-27`, `frontend/src/lib/services.ts:13-17`) becomes a two-value type, and `evidence_source` is added. The frontend guard `isStatus` and `backend/tests/test_optional_services.py` change in the same task.
- **AI surfaces map**: `docs/ai-surfaces.md` gains the `id` and `kind` columns and the third table; `tools/docs/export_ai_surfaces.py`, `frontend/src/content/ai-surfaces.json`, `backend/tests/test_ai_surfaces_map.py` and `frontend/src/__tests__/ai-surfaces.test.tsx` change together, in one task, so the gate never sees them out of step.
- **Specs**: this change modifies requirements of the two main specs. The M03 delta requirement "Evipedia content is stored as identifiers" contradicts the Q15 answer; since no code implemented it (M03 TG-h is unchecked), no data moves. Its text is corrected when E1 is answered.
- **Data directory**: study text snapshots under `<data dir>/evidence/texts/`, owner-only, as the mail folder (`docs/services.md:7`). A backup stays a copy of the directory.
- **Rollback**: both apps can be removed by reversing their migrations; no other app has a foreign key into them.

## 8. Risks

| # | Risk | What limits it |
|---|---|---|
| R1 | The Evipedia endpoints differ from what the spec names, or change | payloads are stored raw first; parsing sits in one module with fixtures from a1; a field that is missing stays empty; a failed sync changes nothing |
| R2 | The licence wording is unsettled (specs say CC BY 4.0, the answer says MIT) | pages print the licence from the stored source row; E1 |
| R3 | A review is linked to the wrong substance | exact match on reviewed synonyms only; everything else waits for a curator |
| R4 | A model states a quantity in words that the check does not know | checklist item; per-locale lists with tests; rejected drafts are counted per surface and reviewed; E11 |
| R5 | Too few curators: claims stay drafts, the summary stays empty | the page says "No structured claims yet" and still shows the review; the demo needs one curation session (E28) |
| R6 | No model gets a governance decision for a long time | every surface works in the not-configured state with deterministic sentences; the demo uses recorded generations (E13) |
| R7 | Text hidden in a study or a product page steers the extraction model | the model has no tools; only spans found verbatim are accepted; a curator approves |
| R8 | Health-related context reaches a provider | value-blind facts, consent, governance record, no values or identity sent |
| R9 | Cost grows | credits, cache by fingerprint, jobs, no call in a page load, public-content runs started by a curator or a command only |
| R10 | One worker thread: a long generation delays a sync or an alert | each provider call has a time limit; a generation is one job; order of jobs is by due time |
| R11 | Stored evidence goes stale | every card shows the retrieval date and the upstream review date; the curation page shows the last sync |
| R12 | Third-party Markdown is rendered unsafely | the block parser emits text nodes only; links are built by code from identifiers |
| R13 | Alerts are too many or unclear | a closed list of kinds, in-app only, dismissible; E10 |
| R14 | The AI text is read as medical advice | label, limits sentence, checklist (no recommendation, no diagnosis, no causal wording), verdict tied to stored ranges only |
| R15 | Upstream text that was itself written by AI contains numbers | it is shown as third-party content with that label; no number is read from it into a field |
| R16 | The demo cannot show claim features without human-checked claims | stated as a blocker (E28), never replaced by invented claims |

## 9. Inputs for the ecosystem scan (task a1)

Method and entry format: `docs/ecosystem/README.md:5-49`. Every fact is fetched on the day; what cannot be fetched is the word `unknown`.

1. **Evipedia public endpoints:** base URL; the fields of the listing, of the metadata file and of the review file; whether a list of updates exists over HTTP; `robots.txt`; any stated rate limit or terms; whether a review says how it was produced (for `upstream_ai_generated`); the licence statement for content, to set beside the Q15 answer. Save a few real payloads, with URL, date and hash, for fixtures.
2. **evipedia-mcp:** re-fetch licence and activity; whether the hosted server speaks MCP over HTTP; whether any tool has no HTTP equivalent.
3. **AI4L at a pinned commit:** the file list; where the prompts and the QA checklist are; the licence file; what "trusted sources" means there; whether it is a package or a set of texts. Re-take the decision (today "learn-from only").
4. **Literature source:** Europe PMC and PubMed: terms of use, what may be stored (abstracts, open-access full text), the search and record interfaces, limits, how preprints are marked. Choose one.
5. **Grading:** the GRADE handbook (licence, the list of factors and levels as written there) and any grading rubric of AI4L or Evipedia. Proposal only; E6 decides.
6. **Model endpoint format:** the published specification of the "OpenAI-compatible" request and response used by ai02's harness; licence of that specification text.
7. **FHIR R4 pages for evidence and citations** (for E29): which resources exist in R4, their maturity, and whether any fits a review, a study or a claim.
8. **Give-back candidates** for `GIVEBACK.md`: outcome ↔ LOINC links offered to Forever Healthy; reviews written here offered through `suggest_review` (E30). Nothing is posted.
