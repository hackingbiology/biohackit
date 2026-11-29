# Tasks — x02 landscape taxonomy

Analysis tasks (kind "analysis") can run in parallel lanes. Each one covers a disjoint set of entries and touches only its own files under data/landscape/entries/<segment>/.

## TG-a Foundations
- [x] a1 (analysis) Methodology `docs/research/landscape-method.md`: scope, entry kinds, inclusion criteria, evidence rules, the value scale, re-verification cadence, limits, and how to cite.
  - Done 2026-11-29: method 1.0 with the 8 parts, restating schema 1.0.0 and `data/landscape/README.md` (7 kinds, 24 folders, 5 values, evidence triple, 90 days); no product assessed, no DOI and no citation string (Q165, Q167, d4). Legacy evidence stated as AI chat answers (Q258); an entry with no dated evidence is always due (Q259, for e1). Q251–Q259.
- [x] a2 (analysis) Taxonomy v1 `data/landscape/taxonomy.json`, derived from `openspec/specs/*` capabilities and the competitive-landscape feature matrix. Each node has id, label, definition, inclusion criteria, parent, and `maps_to` (biohack.it requirement titles). Also a JSON Schema for entries in `data/landscape/schema/entry.schema.json`.
  - Done 2026-11-28: taxonomy 1.0.0 (9 domains, 32 capabilities, 99 features; all 158 requirement titles of `openspec/specs` mapped once; 14 features with no requirement), entry schema (draft 2020-12) and `data/landscape/README.md` (layout, 24 fixed segment folders, how a segment task adds entries, checks run). No entry and no cell value written. The old matrix has 9 columns, not ~25: 8 map to a node, "Target" to the `target_user` facet. Q173–Q175.
- [x] a3 (code) Validator `tools/landscape/validate.py` (stdlib), with tests: schema, taxonomy ids exist, every non-`unknown` cell has URL, date and quote, no duplicate ids, segment folder matches. Add a gate step appended to gates.sh.
  - Done 2026-11-29: the validator reads `entry.schema.json` at run time and covers every keyword it uses (an unsupported keyword stops the run with exit 2); extra checks for feature ids, duplicate ids, file name, segment folder, `unknown` alone in a list facet and repeated JSON keys. Exit 0/1/2. Tests in `backend/tests/test_landscape_validate.py` (synthetic entries in tmp_path only); gate step `landscape`; usage in `data/landscape/README.md`. No entry written. Q176–Q178.

## TG-b Product entries, one task per segment (analysis)
- [x] b01 Emerging Biohacker OS (Protocol, Aurboda, Outliyr, Trialist), plus get-based and other open "lab dashboard" apps found
  - Done 2026-11-29: five files in `data/landscape/entries/biohacker-os/` (`outliyr`, `trialist`, `aurboda`, `get-based`, `protocol`). Product URLs are not in the repository; they were found by search and are a default (Q276). "Protocol" could not be identified: every value `unknown`, one `unverified-legacy` cell (Q277). Other apps seen are listed, not added (Q282). Each quotation was checked against the page fetched again the same day. Q276–Q285.
- [x] b02 Participatory / n-of-1 research (Open Humans, Quantified Flu, openSNP, Personal Science Wiki, Bearable)
  - Done 2026-11-29: five entries in `data/landscape/entries/participatory-research/` (taxonomy 1.0.0). 82 values with URL, date and quotation, 3 of them `unverified-legacy`; everything else `unknown`. openSNP is recorded as closed. No `reuse_decision` (no scan in `docs/ecosystem/` names these projects). Q301–Q307.
- [x] b03 PHR / health-data aggregators (Fasten Health, Mere Medical, Open mHealth, Heads Up Health, Guava, Android Health Connect)
  - Done 2026-11-29: six files in `data/landscape/entries/phr-aggregator/` (`fasten-health`, `mere-medical`, `open-mhealth`, `heads-up-health`, `guava`, `android-health-connect`), taxonomy 1.0.0. 73 features listed, 36 with a value and evidence (`yes`, `partial` or `no`), 37 `unknown`; no `unverified-legacy` cell; every `reuse_decision` is `unknown`. Evidence read on the day from 39 pages. Checks: `python3 -m json.tool <file> /dev/null` exit 0 for each file; every feature key is a feature id of `taxonomy.json` (one-line Python check, 0 unknown ids); a scratch script found each quotation in the captured page and validated each file against `schema/entry.schema.json` (0 errors). The validator of task a3 (`tools/landscape/validate.py`) was not in this worktree, so it was not run. Q326–Q332.
- [x] b04 Lab-first commercial platforms (Function Health, Superpower, SiPhox, Mito, One Twenty, InsideTracker, Lifeforce)
  - Done 2026-11-29: seven files in `data/landscape/entries/lab-first-commercial/` (`function-health`, `superpower`, `siphox`, `mito-health`, `onetwenty`, `insidetracker`, `lifeforce`), taxonomy 1.0.0. 106 values with URL, date and quotation: 60 facet values and 46 feature cells (29 `yes`, 9 `partial`, 5 `no`, 3 `unverified-legacy`). `unknown`: 66 facet values and 48 listed feature cells; in all seven `licence`, `code_openness`, `data_openness`, `standards_supported`, `last_release`, `commit_activity` and `reuse_decision` (no file in `docs/ecosystem/` names these products). Product URLs were found by search (Q401); "Mito" is read as Mito Health and "One Twenty" as OneTwenty, both a default (Q402, Q403). Evidence read on the day from 27 pages of the products' own sites; the 3 legacy cells quote the capture `analysis/sources/claude-landscape.md` (Q404). Checks: a scratch script fetched each of the 27 pages again and found each quotation again in the fetched page, and each legacy quotation in its capture (0 missing); `python3 tools/landscape/validate.py` exit 0 (28 entry files, 0 findings); `python3 tools/trace/matrix.py --strict` exit 0. Q401–Q411.
  - Review fix 2026-11-29: two cells went back to `unknown` because their quotation did not carry the claim (InsideTracker `analyte-ranges-with-provenance`, SiPhox Health `biological-clocks`; Q411), and the OneTwenty `ai_use` value was cut to the words of its quotation ("an AI health coach" removed). No page was fetched again in that round: the fetch command was refused, so no new quotation was added. (109 values before that round, 107 after it.)
  - Review fix 2 2026-11-29: InsideTracker `intervention-biomarker-link` went from `unverified-legacy` to `unknown` (the capture sentence names no link from an intervention to a biomarker; Q404 updated). The OneTwenty `data_types` quotation for blood pressure now starts with the card heading: "Blood pressure […] Readings from your cuff, averaged by the week."; `https://onetwenty.com/` was read again with WebFetch on 2026-11-29 and gave the heading "Blood pressure" above that sentence (a direct `curl` of the page was refused, so the heading was read through WebFetch's text extraction, not from raw HTML). The counts in the Done line were recounted from the seven files by a scratch script after this fix (106; 107 before). `python3 tools/landscape/validate.py` exit 0 (28 entry files, 0 findings).
- [ ] b05 Consumer protocol/stack trackers (Biohackr, Biomarq, MyStack, Stackd)
- [ ] b06 Peptide trackers (PeptIQ, PepStack Pro, Peptide Tracker, Pep AI, Peptify)
- [ ] b07 Quantified-self & wearables analytics (Exist.io, Welltory, HRV4Training, Cardiogram, Qardio, Withings, Garmin, Apple Health)
- [ ] b08 Biological-age leaderboards (Rejuvenation Olympics, Longevity World Cup, NOVOS)
- [ ] b09 CGM ecosystems (Levels, Signos, Dexcom, FreeStyle Libre, January AI, Nightscout)
- [ ] b10 Sleep / recovery (Bevel, Athlytic, Oura, WHOOP, Eight Sleep, Sleep Cycle, AutoSleep)
- [ ] b11 Nutrition (Cronometer, MacroFactor, MyFitnessPal, ZOE)
- [ ] b12 Genomics / DNA (SelfDecode, Promethease, SNPedia, 23andMe)
- [ ] b13 Microbiome (Biomesight, Ombre, Viome)
- [ ] b14–b19 The remaining segments of `docs/analysis/competitive-landscape.html` § Category map: one task each, products as listed there
- [ ] b20 New entrants since the original map (2025-26): search, add with evidence, flag as `new`

## TG-c Reuse register entries (analysis)
- [ ] c1 Libraries and frameworks from `docs/ecosystem/m00..m04*.md` (kind `library`)
- [ ] c2 Databases, terminologies and reference datasets (LOINC, UCUM, RxNorm, SNOMED, OMOP vocabularies, FoodData Central, Open Food Facts, Ciqual, ...), each with licence terms, quoted
  - c2 part 1 done 2026-11-29: 5 terminologies; part 2: food and activity datasets. Files `loinc.json`, `ucum.json`, `rxnorm.json`, `snomed-ct-gps.json`, `omop-standardized-vocabularies.json` in `data/landscape/entries/register-reference-data/`. 23 quotations, each found again in the saved page by a scratch check in the first round; all five files parse as JSON after the review fixes (the schema check was not run again; `tools/landscape/validate.py` does not exist yet). loinc.org returned HTTP 403 twice, so every LOINC facet is `unknown` (Q353). `reuse_decision` is `unknown` for LOINC, UCUM and RxNorm until Q351 fixes the mapping; UCUM `data_openness` is `partial` (Q352). Q351–Q357.
- [ ] c3 Standards (FHIR R4/R5 resources used, OMOP CDM, IEEE 1752, Open mHealth)
- [ ] c4 AI models and research initiatives (AI4L, Evipedia, LingSante, ...), linking to the ai02 governance record

## TG-d Publication (code)
- [ ] d1 Export `tools/landscape/export.py` → `frontend/src/content/landscape.json` plus release CSV/JSON; tests.
- [ ] d2 Docs page `/landscape`: taxonomy browser plus filterable matrix with evidence pop-overs. WCAG 2.2 AA, i18n strings, mobile.
- [ ] d3 Gap report generated from `maps_to`: taxonomy features no biohack.it requirement covers, and biohack.it requirements no other entry offers.
- [ ] d4 `CITATION.cff`, `data/landscape/CHANGELOG.md`, dataset licence file; release procedure documented. No DOI without Fabio.

## TG-e Freshness (analysis + code)
- [ ] e1 Watch task: re-verify entries whose evidence is older than 90 days; diff recorded in the changelog
- [ ] e2 Migrate `docs/ecosystem/getbased-watch-2026-11.md` into the get-based entry's history
