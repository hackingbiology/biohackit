# Tasks — x05 product walkthrough

Fabio 2026-12-01: specify (almost) everything, then build every web interface and workflow on realistic demo data, with a functional and interaction review per module (screenshots + staging links); deep logic afterwards. Answers Q836–Q842 in docs/QUESTIONS.md. Order: x04 up to d1 and e2 first (one process, one container), then this change.

## TG-a Demo data from public posts
- [ ] a1 (analysis) Sources and terms: robots.txt and terms of use of rapamycin.news and lifespan.io, public endpoints, rate limits, what may be stored; record in `docs/analysis/crawl-sources.md`. Fabio 2026-12-04: proceed in any case: the sites are public, only public data are interpreted, and the owners have given Fabio their OK. Record the terms found, but do not stop; keep a generic user agent and a polite rate limit.
- [ ] a1b (analysis) Candidate further sources (Q844): public sites/forums/subreddits where people publish blood tests, supplements or anti-ageing drugs; for each: URL, public API or endpoints, volume estimate, terms of use and robots.txt status, recommendation. Proposal only in `docs/analysis/crawl-sources.md`; nothing is crawled before Fabio approves it (question ticket).
- [x] a2 (code) `tools/crawl/`: repeatable crawler (Discourse /search.json and /t/<id>.json, WordPress /wp-json/wp/v2/posts), generic user agent, rate limit, robots.txt; raw snapshots in git-ignored `data/vendor/crawl/` with URL, date, hash. Shared with the M03 peptide ranking (Q111).
- [x] a2b (code) Discourse adapter lists topics via `/tag/<tag>.json` and `/c/<slug>/<id>.json` (paged), never `/search` (disallowed by rapamycin.news robots.txt); base URL `https://www.rapamycin.news`; default tags in `sources.json`: blood-test, dosing, side-effect, supplements (Q970 findings).
- [x] a3a (code) `backend/demo/patterns.py`: pure whole-line lab-value recognizer, no database, no AI; keeps a line only when all of it is `<known analyte> [:=]? <plain ASCII number> <known unit>`, drops anything else with a reason (precision over recall, Fabio 2026-12-09); analyte and unit sets are injected.
- [x] a3b (code) Deterministic mapping: analyte name/synonym → LOINC via the terminology tables (LoincTerm/LoincLinguisticVariant), unit → UCUM (`backend/demo/extract.py`, `manage.py extract_demo`; table rows are accepted only when every cell is clean); sex/age moved to a3b2; output per-record values with pseudonym, post URL, post date and snapshot hash (Fabio 2026-12-04: pseudonyms are kept as attribution).
- [ ] a3b2 (code) Sex and age when stated in a post, with the same whole-line precision rule (not extracted in a3b).
- [x] a3c1 (code) Therapy records: `backend/demo/patterns.py` `recognize_therapy_line` and `extract_demo` write whole-line `<known substance> [:=]? <number> <UCUM mass unit> <closed-list frequency>` lines as therapy records (substance id, dose, unit, FHIR Timing, pseudonym, post URL, date, snapshot hash) to a separate file; same precision rule as lab values.
- [x] a3c2 (code) Per-analyte and per-therapy distributions with corpus-level provenance.
- [x] a4a (code) `backend/demo/personas.py`, `manage.py build_personas`: 3 demo personas (Q841) built deterministically from the extracted records and distributions, preferring real pseudonymous series (with pseudonym and post links) and filling gaps by seeded sampling within observed min..max; takedown list `backend/demo/removals.txt` applied; `tools/demo/check_dataset.py` hardened (malformed distributions) and recognises `personas.json`; file-based only, no DB writes.
- [x] a4b1 (code) `backend/demo/load.py`, `manage.py load_demo`: loads `data/demo/personas.json` lab series into three demo users (`is_demo`, username = persona id) as LabReport/LabResult rows with a `demo.DemoProvenance` row each; refuses a database with a non-demo user or a file failing `check_dataset`; unmapped series skipped and counted; idempotent reload.
- [x] a4b2 (code) `load_demo` also loads the persona therapies. Storage decision: no new model; each persona's therapies become one draft `protocols.Protocol` created through `protocols.services` (one intervention per therapy), and `demo.DemoProvenance` gains a link to the protocol and intervention position (migration demo.0002). Unmapped therapies are skipped and counted (Q1445-Q1451). A provenance row holds a hash of its intervention and is dropped when the demo user edits that intervention.
- [ ] a4c (code) Nightly reset of the demo data directory.

## TG-b Demo mode
- [x] b1 (code) Demo mode setting; `/demo` entry page with the three personas filling the sign-in form (Q842); banner on every page (EN/IT/ZH, accessible); 404 outside demo mode.
- [x] b1b (code) Usernames (Q1095, Fabio 2026-12-09): unique case-insensitive `username` on the user model (migration, backfilled for existing users), chosen after first e-mail sign-in, pre-filled from the social handle with override, editable in profile settings; demo personas get usernames and `/api/demo/personas` returns them.
- [ ] b1b2 (code) Profile-settings page where a signed-in user edits their username later (the `PATCH /api/me/username` API and the `/welcome/username` chooser exist from b1b; no settings page exists yet).
- [x] b2 (code) `DEMO-STUB(<task>)` helper (raises outside demo mode) and the gate's stub inventory; demo check on the dataset (no e-mail, avatar or unattributed record; removals applied).
- [x] b3a (code) Demo dataset from the real crawl: the merged pipeline (`extract_demo`, `build_personas --seed 0`) was run on the real snapshots on 2026-12-11 and gave 0 lab records and 0 therapy records (1121 posts), so no `data/demo/personas.json` is committed and nothing is invented; counts and causes in `docs/DEMO-DATA.md` and Q1395–Q1400; the read-only `manage.py demo_unit_gap` (`backend/demo/unit_gap.py`) reproduces the per-source counts and the any-unit counts. Spec delta "Committed demo dataset" and `backend/tests/test_committed_demo_dataset.py` guard the file once it exists.
- [ ] b3a2 (code) Commit `data/demo/personas.json` once the pipeline yields at least one lab series. Blocked on Q1395 (no UCUM `Unit` rows on a migrated database) and Q1396 (the corpus holds almost no whole-line lab values); rebuild commands in `docs/DEMO-DATA.md`. Before committing: `corpus.sources` (and the queries) must list only sources with at least one post read (Q1400; lifespan.io gave 0 posts), with a test.
- [ ] b3b (code) Staging compose (Fabio 2026-12-04: do not wait for x04 e2; after x04 e2 the single container takes over): demo mode on, `load_demo` at start, non-empty `BIOHACKIT_DEMO_PASSWORD`, the dataset and `tools/demo/` reachable in the container (the backend image context is `./backend`), a demo-only database, and the `Biomarker`/`Unit` rows the series need (Q1398). After b3a2.

## TG-c Specifications (one task per module, roadmap order; ecosystem scan first if missing)
- [ ] c05 (spec) M05 daily log, adherence, measurement planning
- [ ] c06 (spec) M06 n-of-1 studies, statistics, scientific method
- [ ] c07 (spec) M07 evidence layer and AI narration
- [ ] c08 (spec) M08 safety guardrails
- [ ] c09 (spec) M09 dashboards and doctor view
- [ ] c10 (spec) M10 genomics
- [ ] c11 (spec) M11 procurement and inventory, management and delegation, agent access
- [ ] c12 (spec) M12 community, analytics and open data
- [ ] c13 (spec) M13 hardening, onboarding (product side)

## TG-d Contracts (Q840)
- [x] d0 (code) Contract check (standard library: parse, references, `x-fhir`/`x-omop`/`x-mapping`) and contract-test helper that validates API responses in pytest. Done 2026-12-12: `tools/contracts/check.py` (in CI and gates), helper `backend/tests/contracts.py`, tests on fixture contracts in `backend/tests/test_contracts.py`, format in `docs/CONTRACTS.md`. Contracts are `openspec/contracts/<module>/api.json` (JSON, not YAML: Q1570); mapping, coded-field and keyword rules are defaults (Q1571–Q1575; an inline object schema must state its mapping too). No module contract written here.
- [ ] d02 (spec) Contracts for the existing M00–M02 endpoints, with mappings.
  - d02 split: part 1 done 2026-12-12 = M00 accounts (`openspec/contracts/m00/api.json`, nine routes of `backend/accounts/urls.py`, tests `backend/tests/test_contract_m00.py`; every schema `x-mapping: none`, Q1595–Q1600); part 2 done 2026-12-13 = M01 terminology (`openspec/contracts/m01/api.json`, two routes of `backend/terminology/urls.py`, tests `backend/tests/test_contract_m01.py`; LOINC and UCUM fields coded, `LoincTerm` `x-omop: CONCEPT`, every other schema `x-mapping: none`, Q1620–Q1625); part 3a done 2026-12-13 = M02 lab reports (`openspec/contracts/m02/api.json`, seven of the fourteen routes of `backend/core/urls.py`: completeness, report create, detail and delete, FHIR, OMOP, calculated, PhenoAge; tests `backend/tests/test_contract_m02.py`; FHIR and OMOP mappings from `docs/fhir/lab-report-mapping.md` and `docs/omop/measurement-mapping.md`, Q1695–Q1702; three defects recorded, not fixed: Q1699–Q1701); part 3b = M02 results (convert, ranges, validation) and imports (csv and getbased preview and confirm) remains, listed in `PENDING_PART_3B` of that test file.
- [ ] d03 (spec) Contracts for M03–M04.
- [ ] d05 … d13 (spec) one per module, after its c task.

## TG-e Module slices (per module, roadmap order, after its d task)
- [ ] e-mNN (code) Real models, migrations, serializers, endpoints (contract tests green) and pages for every journey of the module; logic not yet built as DEMO-STUBs; unit tests, axe, EN/IT/ZH. Start with the M02–M04 gaps, then M05…M13.

## TG-f Review (per module, after its e task)
- [ ] f-mNN (docs) `docs/review/walkthrough-mNN.md`: journeys, scenarios covered, staging link per step, Playwright screenshots mobile + desktop in git-ignored `data/review/mNN/`; a `question` ticket asks Fabio to review. The operator session sends screenshots and links to Fabio. His findings become answers in docs/QUESTIONS.md, then spec deltas and tasks.
- [ ] g1 (code) Demo coherence check: every walkthrough feature maps to demo records; cross-module references and persona timelines are consistent (Fabio 2026-12-07). Each module slice (TG-e) extends the shared demo dataset for its features in the same change.
