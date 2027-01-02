## ADDED Requirements

### Requirement: Every module is specified before its interface is built
Each roadmap module SHALL have an OpenSpec change with proposal, tasks, spec deltas and open questions (each with the default taken) before any page of that module is built.

#### Scenario: Interface task without a specification
- **WHEN** the planner considers an interface task for a module whose OpenSpec change does not exist
- **THEN** it schedules the module's specification task first and not the interface task

### Requirement: Each module has a contract mapped to scientific standards
Each module SHALL have an OpenAPI 3.1 contract describing every endpoint its pages use; every resource schema SHALL state its FHIR R4 and/or OMOP CDM mapping or state that none applies, and every coded field SHALL carry its code system.

#### Scenario: Broken or unmapped contract
- **WHEN** a module's `api.json` (OpenAPI 3.1 written as JSON, Q1570) references an undefined schema, or a resource schema has neither `x-fhir`, `x-omop` nor `x-mapping: none`
- **THEN** the contract check fails and names the file and the schema

#### Scenario: API drifts from its contract
- **WHEN** the test suite calls an endpoint and the response does not validate against the module's contract
- **THEN** the contract test fails and names the endpoint and the property

### Requirement: Demo data are derived from public posts, attributed to the poster's pseudonym
Demo values SHALL be either invented and marked synthetic, or extracted, without AI, from public posts; the two SHALL never share a file. Fabio 2026-12-28 (#670): the records of the three demo personas are invented, realistic and marked synthetic; nothing else (citation, code, reference range, threshold, label dose) is ever invented. A synthetic value SHALL carry only the provenance kind `synthetic` and the fixed note `synthetic demo data, invented: not a measurement of any person`, with no pseudonym, site, post URL, post date, snapshot hash or citation, in a file whose top level holds `"synthetic": true`. Synthetic values SHALL never be a source for distributions, ranges, evidence, statistics about people or open-data exports. The rules below apply to extracted values. Fabio 2026-12-04: the posters are biohackers who publish their data to share it, in the same spirit as biohack.it, so the demo dataset MAY keep each record's forum pseudonym (username or display name as published) and post URL, and SHALL show them as attribution wherever the record is displayed. The dataset SHALL NOT contain real names (unless the pseudonym itself is one), e-mail addresses, avatars or photos, or any data not in the public post. It SHALL record provenance per record (site, post URL, post date, snapshot hash) and at corpus level (date window, queries, number of posts). A pseudonym listed in `backend/demo/removals.txt` (a takedown request) SHALL be dropped on the next build.

#### Scenario: Data beyond the pseudonym in the demo dataset
- **WHEN** a file of the demo dataset contains an e-mail address, an avatar URL, or a record without a post URL and snapshot hash
- **THEN** the demo check fails and names the file

#### Scenario: Synthetic record with attribution refused
- **WHEN** a value of kind `synthetic` carries a pseudonym, site, post URL, post date, snapshot hash, citation or any other key, or a note other than the fixed one
- **THEN** the demo check fails and names the file, `load_demo` refuses the file, and the database refuses such a provenance row

#### Scenario: Synthetic and extracted values not mixed
- **WHEN** a personas file marked synthetic holds a post or sampled value, or a file without the marker holds a synthetic value
- **THEN** the demo check fails and names the file

#### Scenario: Synthetic values excluded from distributions
- **WHEN** a record marked synthetic is given to the distributions builder or to the persona generator
- **THEN** it is refused with an error and no distribution or persona is written from it

#### Scenario: Takedown
- **WHEN** a pseudonym is added to `backend/demo/removals.txt` and the dataset is rebuilt
- **THEN** no record, persona or attribution with that pseudonym remains

#### Scenario: Reproducible dataset
- **WHEN** the extraction and the persona generator run twice on the same snapshots and seed
- **THEN** they produce byte-identical demo datasets

#### Scenario: Values within observed ranges
- **WHEN** a persona's lab value for an analyte is generated
- **THEN** it lies within the observed range of that analyte and unit in the extracted distribution

### Requirement: Personas are built deterministically from extracted records
The demo SHALL have exactly three personas (Q841): a self-tracker, a person on a clinician-guided protocol and a researcher running an n-of-1 study. The committed personas are invented by hand (Fabio 2026-12-28, see "Committed demo dataset"). Personas written by `build_personas` SHALL be built without AI and without floats from the extracted lab records, therapy records and distributions. Where a pseudonymous poster published a series for an analyte and unit, the persona SHALL use it with the poster's pseudonym and post links; every other value SHALL be sampled with a seeded generator, carry the provenance "sampled from distribution <code>/<unit>", and an analyte or therapy without a distribution SHALL be omitted, never invented by the generator. All personas SHALL carry no real names, e-mail addresses or avatars.

#### Scenario: Real series preferred with attribution
- **WHEN** a poster has published two or more values for an analyte and unit in the records
- **THEN** a persona's series for it holds those values with the poster's pseudonym, post URL, post date and snapshot hash

#### Scenario: Gaps filled by seeded sampling
- **WHEN** no poster has published a series for an analyte and unit that has a distribution
- **THEN** the persona's values are sampled with the given seed, lie within the observed min..max, and carry the "sampled from distribution" provenance

### Requirement: Demo data are marked and isolated
Demo data SHALL be loaded only into a demo database, every demo record SHALL be marked as demo, and no seed, reference range, statistic or export of a real instance SHALL read demo data. A lab report file downloaded from the demo SHALL say itself which values are invented, because the banner stays on the site: the FHIR Bundle in `Observation.note[].text` of each synthetic result, the OMOP file with `"synthetic": true` and the note at its top level. An export without a synthetic value SHALL carry neither.

#### Scenario: Synthetic lab report export marked
- **WHEN** a demo user downloads a lab report with synthetic values as FHIR or as OMOP
- **THEN** each FHIR Observation of a synthetic result holds the stored note, and the OMOP file holds `"synthetic": true` and the note at its top level, while the export of a report without synthetic values has no such mark

#### Scenario: Demo mode on a real database
- **WHEN** demo mode is started on a database that contains a user not marked as demo
- **THEN** the process refuses to start and says why

#### Scenario: Sign-up closed in demo mode
- **WHEN** demo mode is on and a visitor tries to sign up (REST register, allauth account or social sign-up, headless sign-up, or the sign-up page)
- **THEN** the attempt is refused and no non-demo user is created, so the startup check keeps passing on restart

### Requirement: Unfinished computations are listed stubs
A computation not yet implemented SHALL be a function marked in a comment `DEMO-STUB(<change-id>#<task-id>)` (e.g. `DEMO-STUB(x05-product-walkthrough#a4)`) and decorated with `demo_stub` from `backend/demo/stubs.py`, returning a recorded demo result, and SHALL be callable only in demo mode. The id SHALL resolve to a `- [ ] <task-id>` or `- [x] <task-id>` line in `openspec/changes/<change-id>/tasks.md`.

#### Scenario: Stub outside demo mode
- **WHEN** a stubbed function is called with demo mode off
- **THEN** it raises a not-implemented error instead of returning the recorded result

#### Scenario: Stub inventory
- **WHEN** the gates run
- **THEN** they list every DEMO-STUB with its task id, and fail if a task id does not exist in an OpenSpec tasks.md

### Requirement: Demo entry page
In demo mode the application SHALL offer an entry page listing the demo users, and choosing one SHALL fill the sign-in form with that user's demo credentials; outside demo mode the page SHALL not exist.

#### Scenario: Enter as a persona
- **WHEN** a visitor opens `/demo` on the demo instance and chooses the self-tracker
- **THEN** the sign-in form is filled with that user's credentials and signing in shows that user's data

#### Scenario: No demo page on a real instance
- **WHEN** `/demo` is requested with demo mode off
- **THEN** the response is 404

### Requirement: Demo mode is always visible
Every page rendered in demo mode SHALL show a fixed banner stating that the data are examples, not real measurements and not medical advice, translated in every supported language and exposed to assistive technology.

#### Scenario: Banner on every page
- **WHEN** any route is opened in demo mode, in any supported locale
- **THEN** the banner is visible, has the translated text and is exposed as a landmark or status region

### Requirement: Each module has a walkthrough with screenshots and links
Each module SHALL have a walkthrough listing its user journeys with a staging link and a mobile and desktop screenshot per step, and every scenario of the module's spec SHALL be reached by at least one journey.

#### Scenario: Scenario not reachable
- **WHEN** a spec scenario of the module is not linked to any journey in its walkthrough
- **THEN** the walkthrough check reports it as uncovered

### Requirement: Every feature is shown by coherent demo data
A feature SHALL count as complete only when the demo dataset exercises it (Fabio 2026-12-07). Demo data SHALL be produced coherently across all modules: the same three personas and one consistent timeline, so that records in one module refer to records in the others (lab reports, protocols, intakes, daily logs, studies, dashboards, genomics, inventory, community). Each module's walkthrough SHALL map every feature to the demo records that show it.

#### Scenario: Feature without demo data
- **WHEN** a feature listed in a module's walkthrough has no demo record that exercises it
- **THEN** the demo check fails and names the module and the feature

#### Scenario: Incoherent cross-module reference
- **WHEN** a demo record refers to a persona, substance, protocol, planned activity or lab report that does not exist in the demo dataset, or dates outside that persona's timeline
- **THEN** the demo check fails and names the record

### Requirement: The demo crawler is polite and its snapshots are traceable
The demo crawler (`tools/crawl/`) SHALL use only the Python standard library, send a generic user agent that carries no project or personal contact, check `robots.txt` per host before every fetch, wait at least one second between requests to a host (honouring `Retry-After` on HTTP 429), and stop paginating at a configured maximum. It SHALL write one raw snapshot per fetched URL, with the URL, the UTC fetch date, the SHA-256 of the body and the HTTP status, to the git-ignored `data/vendor/crawl/`, and list it in an `index.jsonl` manifest.

#### Scenario: Robots-disallowed path not fetched
- **WHEN** `robots.txt` of a host disallows a path the crawler would visit
- **THEN** the crawler does not request that URL, logs the skip, and writes no snapshot for it

#### Scenario: Topics listed by tag and category, never by search
- **WHEN** the crawler lists the topics of a Discourse source
- **THEN** it requests `/tag/<tag>.json` and `/c/<slug>/<id>.json` a page at a time, stops on an empty page, on a page with no new topic or at the maximum, fetches each topic once, and never requests a URL under `/search`

#### Scenario: Rate limit between requests
- **WHEN** the crawler makes consecutive requests to the same host
- **THEN** at least the configured delay, never below one second, passes between them, and after HTTP 429 it waits the `Retry-After` time before retrying

#### Scenario: Snapshot records URL, date, hash
- **WHEN** a URL is fetched with HTTP 200
- **THEN** its snapshot file holds the URL, the UTC fetch date, the SHA-256 of the body, the HTTP status and the raw body, and the manifest has a matching line

#### Scenario: Recrawl skips unchanged snapshot
- **WHEN** a URL is fetched again and the SHA-256 of the body equals that of its existing snapshot
- **THEN** the snapshot file and the manifest are not rewritten

### Requirement: Lab values are extracted with precision over recall
The lab-value recognizer SHALL keep a line (or every cell of a table row) only when all of it matches `<known analyte> [:=]? <plain ASCII number> <known unit>`, with at most one closing `.`, `,` or `;`. Analyte names and units SHALL be passed in by the caller, the number SHALL have no sign, exponent or thousands separator, and any other character, symbol or word SHALL drop the whole line with a reason. The recognizer SHALL NOT classify, clean or partly read a dropped line.

#### Scenario: Exact line accepted
- **WHEN** a line is exactly a known analyte, an optional `:` or `=`, a plain number and a known unit
- **THEN** the recognizer returns the analyte, the number as a decimal and the unit, matching the analyte case-insensitively on its whole name and the unit exactly

#### Scenario: Any other content dropped
- **WHEN** a line holds anything else, such as a comparator, tilde, range, qualifier word, second value, missing or unknown unit, or a word after the unit
- **THEN** the whole line is dropped with a reason and no value is returned

#### Scenario: Non-ASCII line dropped
- **WHEN** a line holds any non-ASCII character, such as a no-break space, full-width digit or a Unicode comparator or tilde
- **THEN** the whole line is dropped with the reason `non-ascii`

#### Scenario: Table line with a qualifier cell dropped
- **WHEN** a line holds `|` or a tab and any of its non-empty cells is not a clean lab value, such as `ferritin 85 ng/mL | approx.`, `Roughly<TAB>LDL 100 mg/dL` or `| ferritin 5 ng/mL | < |`
- **THEN** the whole line is dropped once, with the reason of the failing cell, and no record is produced from its other cells

### Requirement: Extracted lab values are coded and attributed
The extractor SHALL map each recognized analyte name to exactly one LOINC code through `LoincTerm`, `LoincConsumerName` and English `LoincLinguisticVariant` names, and SHALL accept only units present in the UCUM `Unit` table. Each record SHALL carry loinc_code, value (decimal string), ucum unit, pseudonym, post URL, post date and snapshot hash; the pseudonym and post date SHALL come only from the stored public post JSON, never from text in a post. Text quoted from another post SHALL NOT be read. Snapshots whose body does not match the recorded sha256, and pseudonyms in `backend/demo/removals.txt`, SHALL produce no record.

#### Scenario: Analyte mapped to one LOINC code
- **WHEN** a recognized analyte name matches exactly one LOINC code
- **THEN** a record with that code, the value and the UCUM unit is written

#### Scenario: Ambiguous or unknown analyte dropped
- **WHEN** an analyte name matches two or more LOINC codes, or none
- **THEN** no record is written and the line is counted under its reason (`ambiguous-analyte`, or `no-exact-match` when the name is not known)

#### Scenario: Record carries provenance
- **WHEN** a record is written
- **THEN** it holds the pseudonym, post URL, post date and snapshot hash, and the demo dataset check passes on the output

### Requirement: Therapy lines are extracted with precision over recall
The therapy recognizer SHALL keep a line (or every cell of a table row) only when all of it matches `<known substance> [:=]? <plain ASCII number> <known UCUM mass unit> <frequency>`, with at most one closing `.`, `,` or `;`, where the frequency is one of a closed list (`daily`, `weekly`, `twice daily`, `every other day`) that code maps to a FHIR Timing (frequency, period, periodUnit). Substance names, units and frequencies SHALL be passed in by the caller. The extractor SHALL map the substance name to exactly one registry `Substance` through its name or a reviewed `SubstanceSynonym`, and each therapy record SHALL carry substance id, dose (decimal string), UCUM unit, timing, pseudonym, post URL, post date and snapshot hash, with the same removal, snapshot-hash and quoted-text rules as lab records. Therapy records SHALL be written to a separate file next to the lab records.

#### Scenario: Therapy line accepted
- **WHEN** a line is exactly a known substance, an optional `:` or `=`, a plain number, a UCUM mass unit and a listed frequency
- **THEN** a therapy record is written with the substance id, the dose, the unit, the FHIR Timing and the post provenance

#### Scenario: Therapy line any other content dropped
- **WHEN** a line holds anything else, such as a tilde, range, qualifier word, question mark, unknown unit or frequency, a missing part, a non-ASCII character, or text in a quote, a removed pseudonym or a snapshot with a wrong hash
- **THEN** the whole line is dropped with a reason and no therapy record is written

#### Scenario: Ambiguous or unknown substance dropped
- **WHEN** a substance name matches two or more registry substances, or none, or only an unreviewed synonym
- **THEN** no therapy record is written and the line is counted under its reason (`ambiguous-substance`, or `no-exact-match`)

### Requirement: Distributions are computed from accepted records only
`extract_demo` SHALL write, next to the records, a distributions file (default `<out stem>.distributions.json`, or `--distributions-out`) computed only from accepted lab and therapy records, with no AI and no floating-point numbers. A lab distribution SHALL be grouped by (LOINC code, UCUM unit) and a therapy distribution by (substance, UCUM unit, FHIR Timing); units SHALL never be mixed or converted. Each holds count, number of distinct posters, minimum, maximum and median as exact decimal strings (for an even count the median is the mean of the two middle values) and the sorted contributing post URLs. The file SHALL embed corpus-level provenance: sources, listing queries read from the crawl manifest, snapshot and post counts, and the first and last post date. Records of a pseudonym in `removals.txt` SHALL never reach a distribution.

#### Scenario: Distribution per analyte and unit
- **WHEN** accepted lab records share a LOINC code and a UCUM unit
- **THEN** one distribution holds their count, distinct posters, min, median and max as exact decimal strings, and a different unit or code forms a separate distribution

#### Scenario: Distribution per therapy dose
- **WHEN** accepted therapy records share a substance, a UCUM unit and a FHIR Timing
- **THEN** one distribution holds the count, distinct posters, min, median and max of the doses

#### Scenario: Distribution carries corpus provenance
- **WHEN** the distributions file is written
- **THEN** it embeds the sources, listing queries, snapshot and post counts and the date window of the corpus

### Requirement: Demo dataset is loaded into demo users
`manage.py load_demo --personas <file>` SHALL first run the `tools/demo/check_dataset.py` rules on the personas file, refuse (non-zero exit, naming the problem, changing nothing) when the database holds any user with `is_demo=False`, and then create or update one demo user per persona (`is_demo=True`, username = persona id, password from `BIOHACKIT_DEMO_PASSWORD`; the command skips with a message when it is unset). It SHALL replace only those users' own lab reports in one transaction, creating one manual `LabReport` per persona and date and one `LabResult` per point, with the value as the exact decimal string of the file and the persona's UCUM unit as the reported unit. Every `LabResult` SHALL have exactly one `DemoProvenance` row: a post (pseudonym, site, post URL, post date, snapshot hash), a note that the value was sampled from a distribution, or the synthetic note. Only for a file marked synthetic, and only after the checks above passed, the command SHALL first create the missing `Unit` and `Biomarker` rows of the codes the file uses, under one `Source` named "Synthetic demo data", with the plain name the file gives in `analytes`; it SHALL never change an existing row and SHALL create no range, threshold, category, conversion or `LoincTerm`. For the products of such a file it SHALL also create, with its name only, without a code or a class, each `Substance` that is missing by the rule below. A series whose LOINC code has no `Biomarker`, whose unit has no terminology `Unit`, or whose biomarker requires laboratory and method SHALL be skipped and counted by reason; for a file of post or sampled values no `Biomarker` or `Unit` SHALL be created, and the loader SHALL never invent a value. In the same transaction the command SHALL load each persona's therapies into the existing protocols model, with no new therapy model: a persona with at least one loadable therapy gets exactly one `Protocol`, owned by its demo user and created through `protocols.services` (never by a direct write that skips validation), titled with the persona title, with `in_effect_since` = the earliest loaded therapy date and one intervention per loaded therapy, in file order: `name` = the name of the registry `Substance`, `amount` = the exact dose string of the file, `unit` = its UCUM unit, and `schedule` = the closed-list frequency wording (`demo.extract.FREQUENCIES`) that code maps one-to-one to the therapy's FHIR Timing (frequency, period, periodUnit). The protocol SHALL stay a Draft with no level, because a level is chosen by a user and never by the loader (Q1446); no intake event SHALL be generated. A therapy SHALL be mapped to exactly one registry `Substance`: first by the file's substance codes (system and code), then, when no code matches, by the substance name or a reviewed `SubstanceSynonym`. A therapy with no match (`no-substance`), several matches (`ambiguous-substance`), a unit with no terminology `Unit` (`no-unit`) or a timing outside the closed list (`no-timing`) SHALL be skipped and counted by reason; no `Substance` SHALL be created for a therapy, and no `Unit` except for a file marked synthetic as above. Every loaded therapy SHALL have exactly one `DemoProvenance` row that points to its protocol and intervention position, with the same post, sampled or synthetic content as a lab value; a provenance row SHALL point to exactly one target: a lab result, a protocol intervention, a product, an intake, a nutrition plan, a nutrition day, an exercise profile, a marked exercise session, a therapy or a therapy session. Because the demo user can edit the draft, a therapy provenance row SHALL also hold a hash of the intervention it was loaded for and SHALL vouch only for that exact content at that position: when a protocol is saved, every row whose intervention was changed, moved or removed SHALL be deleted, and a reader SHALL treat a row whose hash does not match the current intervention as no provenance. A reload SHALL replace only the demo users' own protocols.

For a persona of a file marked synthetic that holds products, a protocol and intakes, the command SHALL, in the same transaction and through the existing services of M03 and M04, create each product with the ingredients, label address and reading day of the file; create one protocol already running since the date of the file, at the level the file gives (never a level chosen by the loader), with one intervention per item, linked to its product and, where the file gives a catalog entry, to the substance of that entry (an item that holds only a name and a free-text schedule is stored with these words alone), and with the tests the file declares (`measures`); and create the intakes that fall due in each run of the file that has a state, marked with that state. It SHALL store no intake for a run without a state, nor for the load day and the days after it: the site computes those from the schedules. Only the demo loader dates a mark (the due day) or the tracking of a protocol (its start) in the past. The command SHALL refuse, changing nothing, a file whose intakes do not end before the load day, and anything the services refuse; nothing of this part is skipped. Each product, intervention and intake SHALL have exactly one `DemoProvenance` row of kind `synthetic`, and a product or an intake that the demo user changes SHALL lose its row; adding, editing or removing an ingredient changes the product. A reload SHALL replace these records without duplicates.

A name in the products and the protocol of a file marked synthetic SHALL mean the substance whose own name is that name (case and spacing made equal), never one that only has it as a synonym; a substance whose own name still waits for a review is not used. When several substances have it, the oldest (lowest id) SHALL be used; when none has it, one is created. So the result is the same before and after the catalog is linked, a product ingredient and an intervention keep the name on the label, and neither several matches nor a synonym accepted later stop the load. The therapies of a file keep the rule above.

An intervention of such a file MAY hold `catalog_entry`, the slug of an entry of the evidence catalog. The dataset check SHALL refuse a slug that is not well formed, and the key in any other place or in a file not marked synthetic. The command SHALL set `substance_id` of the intervention to the substance linked to the live entry with that slug. When the entry is absent, withdrawn or not linked, it SHALL load the intervention without the link, count it in the output and succeed. It SHALL never look for an entry by a name.

For a persona of a file marked synthetic that holds nutrition, exercise or therapy sessions, the command SHALL, in the same transaction and only through the existing services of M04, store the nutrition plan with one logged day for each day that has a state, the exercise profile with one marked session for each due session that has a state, and each therapy as a type without parameters, a rhythm and one session for each due day of the file, with its state or none. Marks SHALL be dated at noon UTC of their day. It SHALL also create the therapy sessions due on the load day and on the 14 days after it, and SHALL never mark a session of those days; due exercise sessions are computed on read and need no row. A day further back than the services accept (366 days) SHALL be left out and counted by kind in the command output: it is not a failure, and the limit is not bypassed. The command SHALL refuse, changing nothing, a file whose days do not end before the load day, and anything else the services refuse. Each nutrition plan, nutrition day, exercise profile, marked exercise session, therapy and therapy session SHALL have exactly one `DemoProvenance` row of kind `synthetic`, and a record that the demo user changes SHALL lose its row. A reload SHALL replace all of them, therapies before their types.

#### Scenario: Demo personas loaded with provenance
- **WHEN** `load_demo` runs on a demo-only database with a valid personas file
- **THEN** the three personas exist as demo users with their lab points as results whose values equal the file's decimal strings, and each result has one provenance row with post URL and snapshot hash, or the sampled note

#### Scenario: Synthetic personas loaded and marked
- **WHEN** `load_demo` runs on a demo-only database with a file marked synthetic
- **THEN** its personas exist as demo users, no lab series is skipped for a missing biomarker or unit, and every loaded value has one provenance row of kind `synthetic` with the fixed note and empty post fields

#### Scenario: Synthetic catalogue rows created in demo database only
- **WHEN** a file marked synthetic uses a LOINC code or a UCUM unit with no row
- **THEN** on a demo-only database the missing `Biomarker` and `Unit` rows are created under the source "Synthetic demo data" and existing rows stay unchanged, while on a database with a non-demo user, or for a file not marked synthetic, no such row is created

#### Scenario: Load demo refused on real database
- **WHEN** `load_demo` runs while any non-demo user exists, or the file fails the dataset check
- **THEN** the command exits non-zero naming the problem and no row is created, changed or deleted

#### Scenario: Demo therapies loaded with provenance
- **WHEN** `load_demo` runs on a demo-only database and a persona has therapies whose substance, unit and timing are known
- **THEN** that persona's demo user owns one draft protocol, returned by the protocols API for that user, with one intervention per therapy (registry substance name, the file's exact dose string, UCUM unit, the frequency wording of its FHIR Timing), and each intervention has one provenance row with post URL and snapshot hash, or the sampled note

#### Scenario: Unmapped demo therapy skipped
- **WHEN** a persona therapy has a substance that matches no registry substance or several, a unit with no terminology unit, or a timing outside the closed list
- **THEN** the therapy is skipped, counted with its reason in the command output, and no substance, unit, intervention or provenance row is created for it

#### Scenario: Edited demo therapy loses its provenance
- **WHEN** the demo user changes, moves or removes an intervention of the loaded draft protocol
- **THEN** no provenance row attributes the changed intervention to a post or a distribution, the untouched interventions keep theirs, and a reload restores the loaded therapies with their provenance

#### Scenario: Load demo reload idempotent
- **WHEN** `load_demo` runs twice on the same day with the same file
- **THEN** the second run leaves the same users, reports, results, values, protocols, protocol versions, products, intakes, nutrition plans and days, exercise profiles and sessions, therapies and their types and sessions, and provenance rows

#### Scenario: Synthetic protocol, products and intakes loaded
- **WHEN** `load_demo` runs on a demo-only database with a synthetic file whose persona holds products, a protocol and intakes
- **THEN** its demo user owns the products with their label address, one active protocol at the level and since the date of the file, and one stored intake for each due day to which the file gives a state, with that state, and none for the other days, and each of them has one provenance row of kind `synthetic`

#### Scenario: The demo personas have a plan
- **WHEN** `load_demo` has run with the committed file and a persona asks for their plan
- **THEN** the plan holds each test that the persona's protocol declares in the file, with its purpose, its rhythm if it has one, and the date of its last result in the file
- **AND** it still says that no safety rule is stored

#### Scenario: A persona's substance leads to its catalog entry
- **WHEN** `load_demo` runs with a synthetic file whose interventions name catalog entries
- **THEN** each intervention whose entry is live and linked holds the substance of that entry as `substance_id`, and its name, dose and product stay those of the file
- **AND** where the entry is absent, withdrawn or not linked, the intervention is loaded without the link and the output says how many links are missing

#### Scenario: The demo loads before and after the catalog is linked
- **WHEN** `load_demo` runs before the catalog is linked, after it, and again after a synonym equal to a name of the file is accepted by rule
- **THEN** each run succeeds, the product ingredients name the substance of the label, and the numbers of persona records, the lab values and the intakes are the same

#### Scenario: Synthetic habits loaded
- **WHEN** `load_demo` runs on a demo-only database with a synthetic file whose persona holds nutrition, exercise and therapy sessions
- **THEN** the existing nutrition, exercise and therapy routes return to its demo user the plan, the profile and the therapies of the file, with the state of the file on each marked day and none on the others, and each stored record has one provenance row of kind `synthetic`

#### Scenario: Old habit days left out
- **WHEN** `load_demo` runs more than 366 days after some nutrition, exercise or therapy days of the file
- **THEN** it succeeds, stores nothing for those days, keeps the later ones, and prints how many days of each kind were left out

#### Scenario: Edited habit loses its provenance
- **WHEN** the demo user changes a loaded nutrition plan, nutrition day, exercise profile, exercise session, therapy or therapy session
- **THEN** the provenance row of that record is deleted and the rows of the other records stay

#### Scenario: Demo today list is not empty
- **WHEN** `load_demo` has run and a persona asks for the Today list of the load day
- **THEN** the list holds at least one intake, beside the exercise and therapy sessions due that day, and no intake or session due on the load day or on the 14 days after it has a state

#### Scenario: Unmapped demo series skipped
- **WHEN** a persona series of a file not marked synthetic has a LOINC code with no biomarker or a unit with no terminology unit
- **THEN** the series is skipped, counted with its reason in the command output, and nothing is created for it

### Requirement: Committed demo dataset
The repository SHALL hold the demo dataset as the single file `data/demo/personas.json`, so that a clean clone has data for `load_demo`; only the drafts that a persona can try are in a file of their own, `data/demo/drafts.json`, invented and marked synthetic too (mvp1 4.2c2a). The file is invented, written by hand and marked synthetic (Fabio 2026-12-28), and SHALL hold exactly the three personas of Q841, each with lab reports on 4 to 6 dates over about 12 months, realistic values that change gradually, and only LOINC codes and UCUM units read in the source; a calculated value SHALL agree with the values it is calculated from. It SHALL hold no reference range, optimal range, threshold, monitoring rule or citation, and no text copied from the LOINC table; the one exception is the label of a product. Each persona SHALL also have products, one protocol and intakes on the same timeline: every date lies between the first and the last lab date of the persona, the runs of intakes of an intervention begin with the protocol and leave no day out, and every reference exists. An intervention MAY instead hold only a name and a free-text schedule, both in plain words without a digit: it SHALL have no product, dose, catalog entry or run of intakes. Each persona SHALL also have a nutrition plan with runs of days and an exercise profile with runs of sessions for each planned activity, and at least one persona SHALL have a therapy with runs of sessions, by the same rules: runs leave no day out (those of an activity or a therapy begin on its first day), states are known, a session names an activity the profile plans, and dates lie between the lab dates. A therapy SHALL hold only a name in plain words and a rhythm: no temperature, duration, intensity or other setting, because no source was read for one. Each protocol SHALL declare the tests that its persona repeats (`measures`): a code among the labs of that persona, a known purpose, never the same code and purpose twice, and optionally a rhythm in whole days, which is a distance between lab dates of that persona and never an interval of a guideline. The file SHALL hold no food, calories, exercise load, benefit claim or detail taken from a post. A dose SHALL be there only when a label that states it was read: the product holds the label address (on DailyMed or in the NIH Dietary Supplement Label Database), the day of reading and the quoted dose sentence, and `docs/DEMO-DATA.md` lists the same three. A substance without such a label SHALL be left out and named in that document. A `catalog_entry` SHALL be there only when that entry was opened, gives the name of the file as its main name or as one of its other names, and is about that one substance with its salts and forms, not about a class or a group of substances (Q3497, Q3498); `docs/DEMO-DATA.md` SHALL list its address and the day, and each name without an entry with the reason. The keys of these objects are a closed list. On screen the values are marked by the banner of "Demo mode is always visible", which already says that the data are examples and not real measurements. The output of `manage.py extract_demo` and `manage.py build_personas --seed 0`, the raw snapshots and the intermediate files SHALL stay in the git-ignored `data/vendor/`. When the pipeline yields no lab series, its output SHALL NOT be used as a dataset or completed by hand, and the extraction counts SHALL be recorded in `docs/DEMO-DATA.md` and as a question.

#### Scenario: Committed demo dataset passes check and loads
- **WHEN** `data/demo/personas.json` is present in the repository
- **THEN** it passes the demo dataset check, holds exactly three personas with at least one lab series, and `load_demo` on a migrated demo-only database, with no biomarker, unit or substance prepared by hand, creates three demo users, each with an active protocol, at least one product, intakes, a nutrition plan with logged days and an exercise profile with marked sessions, at least one of them with a therapy, and skips no series and no therapy

#### Scenario: Demo dose without a read source refused
- **WHEN** a dose in the synthetic file names no product, or its product lacks the label address on a known label site, the day of reading or the quoted sentence
- **THEN** the demo check fails and names the file and the product, and `load_demo` refuses the file

#### Scenario: Empty pipeline output is not a dataset
- **WHEN** `build_personas` runs on extraction output without any lab or therapy record
- **THEN** the file it writes fails the demo dataset check and `load_demo` refuses it, so it is neither committed nor loaded

### Requirement: Corpus counts behind a demo data decision are reproducible
`manage.py demo_unit_gap --snapshots <dir>` SHALL print, without writing any file or database row and without any pseudonym, post URL or value, (a) per source the snapshots read, the snapshots that are not a topic and the posts read, and (b) how many lines or table cells the lab recognizer would keep if any token without a space counted as a unit, under the same line, table-row, longest-name and plain-number rules; then how many of those names map to exactly one LOINC code, how many of those have a unit of the kind the LOINC property names, and the counts of the unit tokens. A unit token is text a poster wrote, so it SHALL be printed as written only when it is a unit of the kind the LOINC property names; every other token SHALL be reported only as its shape (each run of letters as `a`, each run of digits as `9`, punctuation kept) with a count. A count given in the docs or in a question to explain an empty or small extraction SHALL come from this command or from `extract_demo --summary`.

#### Scenario: Unit gap counted per source
- **WHEN** `demo_unit_gap` runs on crawl snapshots while the `Unit` table is empty
- **THEN** it prints the snapshot and post counts of each source and the counts of the values a unit seed could unlock, counting a table row only when every cell is clean, and it writes nothing

#### Scenario: Unit gap output holds no poster text
- **WHEN** a counted line has a number, a pseudonym, an e-mail address or a link where the unit would be
- **THEN** `demo_unit_gap` counts the line and prints only the shape of that token, never the token

### Requirement: Whole Discourse threads are crawled and read
After each Discourse topic (`/t/<id>.json`) the demo crawler SHALL request, exactly once and in chunks of a fixed size, the post ids listed in the topic's `post_stream.stream` whose post is not in the topic's `post_stream.posts`, through `/t/<id>/posts.json?post_ids[]=<id>&...`, with the same `robots.txt` check, rate limit, snapshot and manifest as every other fetch, and never through `/search`. The extractor SHALL read the posts of such a chunk snapshot as posts of its topic, with the post URL `<base>/t/<id>/<post_number>`, and SHALL read a post that two snapshots hold once, from the snapshot fetched last; it SHALL read a post of a chunk snapshot only while its post id is in the `post_stream.stream` of the newest snapshot of its topic body, so a post deleted or hidden since an older crawl is not read, while an unchanged chunk (for which the crawler writes no new snapshot) is still read after its topic body changed.

#### Scenario: Full thread fetched in chunks
- **WHEN** a topic's `post_stream.stream` lists more post ids than its body holds
- **THEN** the crawler requests every missing id exactly once, in chunks of at most the chunk size, after the topic, snapshots each chunk, requests no URL under `/search`, and skips and logs a chunk URL that `robots.txt` disallows

#### Scenario: Later posts extracted with their post URL
- **WHEN** a record comes from a post of a chunk snapshot
- **THEN** it carries the pseudonym, the post URL `<base>/t/<id>/<post_number>`, the post date and the chunk snapshot hash, and a post also present in another snapshot of the same source is read once

### Requirement: Corpus provenance credits only what was read
The `corpus` block written by `extract_demo` SHALL list under `sources` only the sources from which at least one post was read, and under `queries` only the listing queries of those sources.

#### Scenario: Source with no post read not credited
- **WHEN** the snapshots of a source give no post read (for example only a WordPress listing, or only empty listings)
- **THEN** that source and its listing queries are absent from `corpus.sources` and `corpus.queries`, while its snapshots are still counted
