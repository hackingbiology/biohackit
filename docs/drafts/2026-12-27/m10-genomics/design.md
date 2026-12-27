# M10 design — genomics (DRAFT)

> Static draft, 2026-12-27: no code was run, nothing was fetched. Evidence is cited as repo-relative `path:line`.
> Companion files: `proposal.md` (why, scope, decisions table), `specs/genomics/spec.md` (requirements), `tasks.md`, `QUESTIONS.md` (G1–G24).
> A statement about an external format, tool or table is marked **(TG0)** when it must be confirmed by the ecosystem scan before code relies on it.

## 1. Context and constraints

| Constraint | Source |
|---|---|
| OpenSpec first; tests for every scenario | `docs/ROADMAP.md:7-9`, `docs/ROADMAP.md:22` |
| No invented data; every seed row cites a source | `docs/ROADMAP.md:10-13` |
| Plain language, WCAG 2.2 AA, mobile first, i18n | `docs/ROADMAP.md:14-15` |
| AI writes words, never numbers; every AI surface listed | `docs/ROADMAP.md:16-19` |
| One process, one data directory, SQLite, jobs table, no broker, no required external service | `docs/ROADMAP.md:20-21`; `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:3-4`, `:18-19`, `:52-53`, `:63-64`, `:114-115` |
| Contract, pages on demo data and review come before deep logic | `docs/ROADMAP.md:48` |
| A feature is done only when coherent demo data show it | `docs/ROADMAP.md:50-53` |
| Genomics is public by default behind a heightened consent | `openspec/project.md:22`; `openspec/specs/genomics/spec.md:25-33` |
| Describes, never prescribes | `openspec/project.md:23`; `openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-14` |
| Stops instead of guessing; fails loudly | `openspec/project.md:26`; `docs/hackingbiology-project-spec.md:124-126` |
| Every external fact is fetched, never recalled | `docs/ecosystem/README.md:7-15` |

What the code offers today and this design reuses:

- **Private file store with generated names.** `private_storage()` has no base URL, so it can never yield a URL (`backend/core/models.py:216-218`); the lab original is saved under the report id, never under the user's file name (`backend/core/models.py:221-223`), with SHA-256 and size (`backend/core/models.py:234-242`), and is deleted when its row is deleted (`backend/core/models.py:277-285`). `biohackit serve` puts that store inside the data directory (`backend/biohackit/cli.py:95`).
- **Cited reference rows.** `Source` and the abstract `SourcedModel` with a mandatory source (`backend/terminology/models.py:15-44`); the seed loader that validates a whole file before writing and commits no row without a licence (`backend/terminology/seed/README.md`); the precedent of a mapping table that ships empty and cites a file path and a 40-hex commit (`backend/core/models.py:584-589`).
- **Append-only records.** `ImmutableModel` (`backend/protocols/models.py:27-47`) and the logged acknowledgment `ActivationAcknowledgment` (`backend/protocols/models.py:170-192`).
- **Jobs table.** `registry.register` and `registry.enqueue` (`backend/jobs/registry.py:31-53`); handler rules: safe to run twice, small payload, own transaction (`docs/jobs.md:28-34`).
- **Preview, then confirm.** The CSV import evaluates in a transaction that is rolled back, and stores only on confirm (`backend/core/lab_import.py:342-401`).
- **The closed door.** `_genomic` (`backend/protocols/facets.py:153-161`); the public view drops a genomic item (`backend/protocols/publication.py:170-175`); a fork drops it (`backend/protocols/forking.py:18-23`).
- **Erasure.** One endpoint, a notice about clones, a `deletes` list (`backend/accounts/views.py:142-204`).
- **Demo.** `demo_stub` (`backend/demo/stubs.py:21-45`), `DemoProvenance` (`backend/demo/models.py:25-85`), three persona ids (`backend/demo/personas.py:28-32`), the dataset check (`tools/demo/check_dataset.py:8-16`). No dataset is committed today (`docs/DEMO-DATA.md:8-15`).

Limits measured in the repository:

- The embedded server refuses a request body above 1073741824 bytes and serves with 4 threads (`backend/.venv/lib/python3.12/site-packages/waitress/adjustments.py:246`, `:149`; installed package, not a tracked file). `biohackit serve` starts it with these defaults (`backend/biohackit/cli.py:120`).
- Django reads a non-file request body only up to 2621440 bytes and writes a larger uploaded file to a temporary file (`backend/.venv/lib/python3.12/site-packages/django/conf/global_settings.py:304-315`). A part is therefore sent as a multipart file field, as the lab import does (`backend/core/lab_import.py:197-199`).
- The CSV import caps a file at 1 MiB (`backend/core/lab_import.py:38`); a genome file needs its own limits.

## 2. Decisions, with alternatives considered

**D1. A new app `backend/genomics/`.** Models, readers, engine, selectors, views, urls and the job handler live there; `core` gets nothing.
- *Alternative:* extend `core` next to `LabReport`. Rejected: `core/models.py` is already 677 lines, and the later refactoring is judged on modularity (`docs/ROADMAP.md:55-58`).
- *Consequence:* `protocols.publication` asks `genomics.selectors` one yes/no question (D10). The import is local to the function, so no cycle arises.

**D2. No new dependency.** Files are read with the standard library (`gzip`, `zipfile`, text iteration, `hashlib`).
- *Alternatives:* a C-backed VCF library (indexed access, speed), a pharmacogenomic caller run as an external program. Not adopted here: each needs a fetched licence and a wheel or a second runtime, and adding a package was stopped before (`docs/QUESTIONS.md:217`, `docs/QUESTIONS.md:370`). The scan (TG0) evaluates them; adoption would be its own task (G17).
- *Consequence:* no index is used; a scan is one streaming pass over the file (section 4.3). Whether the standard library reads block-compressed VCF files as ordinary gzip is checked with a fixture in TG-h1 **(TG0)**.

**D3. Three ways in.** Raw genome file; consumer raw-data file; typed interpreted result.
- *Alternative A:* files only. Rejected: the main spec names "interpreted variants/reports" first (`openspec/specs/genomics/spec.md:10`), and a typed laboratory result is the only honest way in for a gene that cannot be read from a file (D4).
- *Alternative B:* typed results only. Rejected: the gVCF must be stored and publishable (`openspec/specs/genomics/spec.md:12-15`) and s01 requires the six consumer formats.

**D4. Interpretation is a lookup in a cited catalogue; no gene-specific code.**
- The engine knows only: variants at loci, alleles defined by sets of variants, a table from a pair of alleles to a phenotype. Which genes exist, which are derivable from a file, which have structural alleles and which are gated are columns of the catalogue.
- A gene is derivable from a file only when its seed row says so (`derivable_from_files` defaults to false: fails closed).
- *Alternative A:* port get-based's table of "47 SNP curati in 13 categorie" whole (`docs/getbased-reuse-analysis.md:65`). Rejected as the catalogue: most categories are outside "actionable" (`openspec/specs/genomics/spec.md:23`). Its parsers and its APOE table remain reuse candidates (TG0).
- *Alternative B:* run a dedicated caller. Rejected for now (D2); it also would not remove the need for cited tables.
- *Alternative C:* hard-code a few well-known variants. Rejected: every such identifier is a scientific datum and must come from a cited source (`docs/ROADMAP.md:10-13`).

**D5. Three statuses and no guess.** `determined`, `partial`, `not_determinable` (spec "A derived result states how far it goes").
- A missing position is never read as reference; phase is never assumed; no quality threshold is applied unless a cited one is stored; builds are never converted.
- `partial` exists because the main scenario speaks of a variant being present, not of a full call (`openspec/specs/genomics/spec.md:20-23`), and because a consumer file often cannot give a full call. Saying "this variant was found; the rest was not read" is true; saying "normal" is a guess.
- *Alternative:* treat unread positions as reference, which would give a full result for many more files. Rejected: it turns missing data into a reassuring result (principle 8, `docs/hackingbiology-project-spec.md:126`).

**D6. Parsing on the server, in a job.**
- *Alternative:* parse in the browser, nothing on the server (get-based). Rejected for this product: the raw file must be retained and publishable, and the product is server-hosted (`docs/spec-discovery/getbased-reuse.md:36`; `docs/QUESTIONS.md:19`).
- *Consequence:* the scan is the first feature handler on the jobs table (`openspec/changes/x04-self-contained-runtime/tasks.md:24`). It runs in the worker thread of `biohackit serve`, or in `manage.py run_jobs` on a hosted instance (`docs/jobs.md:9-10`).

**D7. Upload in parts, resumable; plus a local-path import.**
- *Alternative A:* one request with a raised server limit. Rejected as the only way: a long single request holds one of 4 threads, cannot resume, and the limit would have to be raised for every route.
- *Alternative B:* an existing resumable-upload protocol and library. Not adopted (D2); the scan lists it as learn-from **(TG0)**.
- The import command covers the desktop case of x04 without any upload.

**D8. Scan first, then the owner's review, then "kept".** Mirrors "Human review before persistence" (`openspec/specs/biomarkers-and-labs/spec.md:62-68`). The CSV pattern (send the file twice) does not fit a large file, so the file waits in a `review` state and expires if not confirmed.

**D9. Consent: private until given; explicit; append-only; two scopes.**
- Scope `results`: the interpreted results and the genomic items of protocols. Scope `file`: one raw file, named by size and SHA-256.
- *Alternative A:* one consent for everything, including files uploaded later. Rejected: a later upload would become public without a new decision, and publication cannot be undone.
- *Alternative B:* consent as a tick box in the upload form. Rejected: the spec asks for an explicit step (`openspec/specs/genomics/spec.md:26`); bundling it with another action weakens it.
- *Alternative C:* consent per gene. Rejected as too fine: per-gene withholding exists under the `results` consent, and a public raw file reveals every gene anyway (the page says so).
- The statement text is served by the API and hashed, as the protocol acknowledgment accepts only the API's own statement (`frontend/src/components/ProtocolReasonAck.tsx:63`).
- A manager can never give it. The delegation spec leaves "who owns the risk acknowledgment" open (`openspec/specs/management-and-delegation/spec.md:49`); for genetic data this design closes it on the side of the person.

**D10. A genomic protocol item is public only while the owner's `results` consent is in effect, checked when the view is read.**
- *Alternative:* check at publish time and pin the answer. Rejected: a withdrawal would not hide the item until the next publication.
- Forks still never copy a genomic item (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:52`), so M03 is not modified (G13).

**D11. A gated gene is revealed by its owner first.** Default: APOE is seeded as gated (G3). The result is computed and stored; it is shown after the owner asks, and it is public only after that.
- *Alternative:* show everything at once. Rejected as the default: a result of this kind can be unwelcome news, and harm reduction for beginners is the ethical core (`openspec/project.md:7`).

**D12. Safety context = result + substance + cited guideline + link.** No dose, no instruction (spec "Safety context describes and never prescribes"). Whether the guideline's own recommendation may be quoted is G12.

**D13. No AI in this module.** Explanations are fixed sentences keyed by a phenotype code. `docs/ai-surfaces.md` gets a deterministic row; the test that fixes the AI surfaces at three is untouched (`backend/tests/test_ai_surfaces_map.py:40-47`).

**D14. Contract mappings: `x-mapping: none` everywhere at first.** The repository states no FHIR or OMOP mapping for genomic data, and a contract does not guess one (`docs/CONTRACTS.md:28-32`). Candidates are listed in section 5.4 (G20).

**D15. Demo files are constructed excerpts, described in `data/demo/personas.json` and imported through the real pipeline.** Section 10 (G4).
- *Alternatives:* an excerpt of a public reference genome published with open consent; genotype statements extracted from public posts; no demo genome. Each is weighed in G4.

**D16. Erasure deletes all genomic data; "keep for research" never keeps it.** Genetic data cannot be de-identified, so it cannot enter the de-identified retention that Q57 introduced (`docs/QUESTIONS.md:226`, `docs/QUESTIONS.md:258`).

**D17. Public raw download: anonymous, throttled, limited in number at a time, byte-identical.** Mirrors "Original report file retained and public raw" (`openspec/specs/biomarkers-and-labs/spec.md:118-124`). Whether a download should need sign-in is G16.

**D18. A real instance cannot record a consent until the statement text is approved** (setting `GENOMICS_CONSENT_APPROVED_VERSION`, empty by default). This keeps today's fail-closed behaviour (`docs/QUESTIONS.md:358`) until Fabio signs the wording (G6).

**D19. On a demo instance a visitor cannot upload their own file.** The demo database is public and is reset from the dataset (`openspec/changes/x05-product-walkthrough/proposal.md:12`); a real genome must never land there.

**D20. The catalogue is readable by anyone.** "Every claim has a source" (principle 5, `docs/hackingbiology-project-spec.md:123`): a reader can see exactly which positions are read and where each definition comes from.

## 3. Data model

App `genomics`, migration `0001_initial`. Text columns hold what the source or the file writes; nothing is normalised beyond what is stated.

### 3.1 Catalogue (reference rows; each extends `terminology.SourcedModel`; nothing seeded)

| Model | Fields | Constraints |
|---|---|---|
| `Gene` | `symbol` (32), `name` (200, blank), `external_id` (64, blank), `external_system` (64, blank), `derivable_from_files` (bool, default false), `structural_alleles` (bool, default false), `gated` (bool, default false) | `symbol` unique and not blank; `external_id` and `external_system` both set or both blank |
| `Variant` | `gene` (FK, PROTECT), `key` (64: stable id inside the catalogue), `identifier` (64, blank), `identifier_system` (64, blank), `kind` (`snv`, `insertion`, `deletion`, `other`) | unique (`gene`, `key`); identifier and system both set or both blank |
| `VariantLocus` | `variant` (FK, CASCADE), `build` (`GRCh37`, `GRCh38`), `chromosome` (8, no `chr` prefix), `position` (positive integer, counted as the VCF specification counts **(TG0)**), `ref` (255), `alt` (255) | unique (`variant`, `build`); `position` at least 1; `ref` and `alt` not blank and different |
| `Allele` | `gene` (FK, PROTECT), `name` (64, as the source writes it), `function` (100, blank, as the source writes it), `is_reference` (bool), `structural` (bool, default false) | unique (`gene`, `name`); at most one `is_reference` per gene; a `structural` allele is never matched from a file |
| `AlleleVariant` | `allele` (FK, CASCADE), `variant` (FK, PROTECT) | unique (`allele`, `variant`); both of the same gene (checked in `clean`) |
| `Phenotype` | `gene` (FK, PROTECT), `term` (100, as the source writes it), `code` (slug 64: key of the fixed explanation) | unique (`gene`, `term`) |
| `DiplotypePhenotype` | `gene` (FK, PROTECT), `allele_a`, `allele_b` (FK `Allele`, PROTECT), `phenotype` (FK, PROTECT) | unique (`gene`, `allele_a`, `allele_b`); `allele_a_id` not greater than `allele_b_id`; all of the same gene |
| `GeneSubstanceLink` | `gene` (FK, PROTECT), `substance` (FK `substances.Substance`, PROTECT), `guideline_title` (300), `guideline_url` (URL 500), `evidence_level` (50, blank, as the source writes it) | unique (`gene`, `substance`, `source`) |
| `CatalogueState` | `fingerprint` (64 hex), `updated_at` | one row |

Notes:

- The fingerprint is the SHA-256 of a canonical serialisation of every catalogue row with its source (sorted keys, sorted rows). The seed loader recomputes it after a load. No manual version number exists.
- One `Variant` is one change (one `alt`). A site with several alternative alleles is several `Variant` rows at the same locus.
- The two build names are the initial choices of `VariantLocus.build`; G21 decides the list, and a further build is added by a migration.
- Seed models added to the loader: `genomic_gene`, `genomic_variant`, `genomic_variant_locus`, `genomic_allele`, `genomic_allele_variant`, `genomic_phenotype`, `genomic_diplotype_phenotype`, `genomic_gene_substance_link`. Rules as for the existing models: upsert by natural key, a file is validated whole before writing, a `Source` is never modified (`backend/terminology/seed/README.md`).
- A seed file is produced by a committed script from downloaded source tables, never typed by hand (task TG-j); the downloaded tables stay in the git-ignored `data/vendor/`.
- No LOINC code is written into the catalogue, the seeds or the contract (frozen rule: nothing from LOINC is committed).

### 3.2 Layouts (code, not rows)

A layout is a module under `backend/genomics/formats/` registered in `formats/registry.py`. It declares `ID`, `VERSION`, `SOURCE` (URL or repository path), `SOURCE_VERSION` (version or 40-hex commit) and `SOURCE_RETRIEVED` (ISO date). The registry refuses a layout with a blank declaration, and a static test lists them. Layouts: `vcf` (VCF and gVCF) and one per consumer provider. A layout exposes:

- `matches(head) -> bool`: decides from the first lines only;
- `describe(head) -> FileFacts`: kind, number of samples, reference build and the text that states it, provider or program text;
- `observations(lines, loci) -> iterator`: raw observations for the catalogued loci of the file's build.

### 3.3 The person's data

| Model | Fields | Constraints and behaviour |
|---|---|---|
| `UploadSession` | `owner` (FK, CASCADE), `original_name` (200), `size_bytes` (big integer), `part_bytes`, `parts_expected`, `parts_received` (JSON list of integers), `own_sample_declared_at`, `created_at`, `expires_at`, `state` (`open`, `completed`, `aborted`) | `size_bytes` and `parts_expected` at least 1; parts are written at their offset into one file named by the session id in the private store, under `genomics/uploads/` |
| `GenomicFile` | `owner` (FK, CASCADE), `kind` (`gvcf`, `vcf`, `array`), `layout`, `layout_version`, `provider_text` (200, blank), `sample_name_text` (200, blank, as written in the file, shown to the owner only), `reference_build` (`GRCh37`, `GRCh38`, `unknown`), `build_evidence` (300, blank), `compression` (`none`, `gzip`, `zip`), `original_file` (private store, name `genomics/<id>`), `original_name` (200, shown to the owner only), `size_bytes`, `sha256` (64, null until hashed), `state` (`received`, `scanning`, `review`, `kept`, `failed`), `failure_reason` (closed list, blank), `scan_bytes_done`, `scan_catalogue_fingerprint`, `engine_version`, `via` (`upload`, `local_import`, `demo`), `own_sample_declared_at`, `uploaded_at`, `scanned_at`, `review_expires_at`, `confirmed_at` | `confirmed_at` is set exactly when `state` is `kept`; `sha256` is set in `review` and `kept`; the stored file is deleted when the row delete commits (pattern of `backend/core/models.py:277-285`) |
| `Observation` | `file` (FK, CASCADE), `variant` (FK, PROTECT), `status` (`read`, `reference_block`, `no_call`, `filtered`, `absent_variants_only`, `not_covered`, `reference_mismatch`, `unmappable`, `build_unknown`), `allele_1`, `allele_2` (255, blank), `quality` (JSON: field names and values as text, as the file writes them) | unique (`file`, `variant`); alleles set exactly for `read` and `reference_block` |
| `DerivedResult` | `file` (FK, CASCADE), `gene` (FK, PROTECT), `status` (`determined`, `partial`, `not_determinable`), `reason` (closed list, blank), `detail` (JSON text snapshot: pair, candidate pairs, variants found, positions not read, phenotype term and code, limits, sources), `catalogue_fingerprint`, `engine_version`, `computed_at` | unique (`file`, `gene`); the snapshot keeps the result readable after the catalogue changes |
| `ReportedResult` | `owner` (FK, CASCADE), `gene` (FK, null, PROTECT), `gene_text` (64), `genotype_text` (200), `phenotype_text` (200, blank), `phenotype` (FK, null, PROTECT), `laboratory` (200, blank), `method` (200, blank), `reported_on` (date, null), `report_file` (private store, null), `report_sha256`, `report_size`, `validation_state` (the five states of `backend/core/models.py:201-207`), `created_at`, `updated_at` | `gene` and `phenotype` are set only by an exact match with the catalogue; the texts are never changed; the report file is deleted with its row |
| `ResultPreference` | `owner` (FK, CASCADE), `gene` (FK, CASCADE), `withheld` (bool, default false), `revealed_at` (null) | unique (`owner`, `gene`) |
| `Consent` (`ImmutableModel`) | `user` (FK, CASCADE), `scope` (`results`, `file`), `file` (FK, null, SET_NULL), `file_sha256` (64, blank), `file_size` (null), `action` (`given`, `withdrawn`), `statement_version` (32), `statement_language` (10), `statement_sha256` (64), `acknowledged` (JSON: four keys, all true for `given`), `timestamp` | `scope` `file` needs `file_sha256`; `given` needs the three statement fields; append-only; the file's hash and size are copied so the history survives the deletion of the file |

Effective state is computed, never stored: the latest `Consent` row per (`user`, `scope`, `file`) decides. Selectors in `genomics/selectors.py`:

- `results_public(user) -> bool`, `file_public(file) -> bool`;
- `public_view(user) -> dict | None`: results not withheld, gated ones only if revealed, files with an effective consent; `None` when nothing is public or the profile is not public (`backend/accounts/models.py:36`, `:75`);
- `safety_context(user) -> list`;
- `personal_export(user) -> dict` and `open_data(user) -> dict` for the later personal export and snapshot.

When the owner deletes a public file, a `withdrawn` record is written first, then the file is deleted.

## 4. Processing

### 4.1 Recognition (synchronous, on completion of an upload)

1. Look at the first bytes: plain text, gzip, or zip **(TG0 for the exact signatures)**. A zip must hold exactly one regular member; nothing is extracted to disk by member name.
2. Read the first lines through the decompressor, with a cap on bytes read.
3. Ask each registered layout `matches(head)`. No match, or more than one match: refuse.
4. `describe(head)`: more than one sample: refuse. A VCF that carries the markers of the gVCF convention **(TG0)** is `gvcf`, otherwise `vcf`.
5. On refusal the session's bytes are deleted and the answer names the reason (closed list: `unsupported`, `several_samples`, `archive_not_single_file`, `not_text`, `too_large`). No content of the file is echoed.
6. On success a `GenomicFile` in state `received` is created and `genomics.scan_file` is enqueued with `{"file_id": <id>}`.

### 4.2 Upload

- `POST uploads/` validates the declared size against `GENOMICS_MAX_FILE_BYTES` and the owner's quota, and needs `own_sample: true`.
- Each part is a multipart file field `part`, at most `GENOMICS_PART_BYTES`; it is written at `index * part_bytes`; the last part may be shorter; a repeated index overwrites the same bytes.
- `complete/` checks that every index is present and that the file size equals the declared size, then runs 4.1.
- Sessions past `expires_at` are deleted when the owner next lists or creates a session, by `manage.py expire_genomic_uploads`, and at the start of `biohackit serve`. No self-rescheduling job is added.
- In demo mode `POST uploads/` answers 403; `POST demo-example/` re-imports the signed-in demo user's example file through the same steps.
- `manage.py import_genome --username <name> --own-sample <path>` copies the file into the private store as a stream and continues at 4.1. A `biohackit import-genome` subcommand wraps it for the packaged desktop install (`backend/biohackit/cli.py:203-247` has only `serve` today).

### 4.3 Scan job `genomics.scan_file` (safe to run more than once)

1. Load the file. If the row or its stored bytes no longer exist (the owner deleted the file meanwhile), or its state is not `received` or `scanning`, return.
2. Set `scanning`. Compute the SHA-256 by streaming the stored bytes if it is not set.
3. Collect the catalogue loci of the file's build into a map from (chromosome, position) to variants. If the build is `unknown`, record every observation as `build_unknown` and go to step 6.
4. Stream the lines through the layout; keep raw observations for catalogued loci; enforce `GENOMICS_MAX_DECOMPRESSED_BYTES` and `GENOMICS_MAX_LINE_BYTES`; update `scan_bytes_done` at intervals.
5. Loci never met get the default status of the kind: `not_covered` for a gVCF and for a consumer file, `absent_variants_only` for a VCF.
6. Derive one result per gene (4.5). In the first slice this step is a listed `DEMO-STUB` that returns the recorded result of the demo dataset.
7. In one transaction: delete the file's earlier observations and results, write the new ones, set `review`, `scanned_at`, `review_expires_at`, the catalogue fingerprint and the engine version.

A known problem (limit passed, unreadable content) sets `failed` with its reason and returns normally, so the jobs table does not retry it. An unexpected error sets `failed` with `internal_error` and is raised again so the job row records it; a retry then returns at step 1. Error text stored on the job never contains file content.

### 4.4 Reading rules

VCF and gVCF **(TG0: exact column names, header keys and symbolic alleles are taken from the fetched specification)**:

- A record exactly at a catalogued position: its reference allele must equal the catalogue's for the file's build, else `reference_mismatch`. The genotype indices are mapped to allele sequences. A missing genotype is `no_call`. A record whose filter column is neither the pass value nor the missing value is `filtered`. Otherwise `read`, with the two allele sequences as written; an allele that is not the catalogue's `alt` is kept as written and makes the gene's pair undeterminable.
- A reference block that covers a catalogued position: `reference_block`, both alleles set to the catalogue's reference allele. The file states the reference base only at the start of the block, so the reference allele cannot be compared inside a block; the observation says so in `quality` (`reference_checked: "no"`).
- A record that overlaps a catalogued position in a form the catalogue row does not describe (another representation of an insertion or deletion, a spanning deletion, a genotype with one allele): `unmappable`.
- Contig names with and without the `chr` prefix are treated as equal; no other renaming is done.
- Phase information is read and kept in `quality`; the engine does not use it (D5).

Consumer files **(TG0: each provider's columns, build statement, no-call token, strand and insertion or deletion tokens come from the provider's documentation or from the get-based parser at a pinned commit)**:

- A line is matched to a catalogued locus by chromosome and position of the file's stated build. When the line also gives an identifier in the same system as the catalogue row and the two differ, the observation is `unmappable`.
- The genotype is mapped to two allele sequences only when the layout's cited source says how (strand, token for no call, tokens for insertions and deletions). Anything else is `unmappable` or `no_call`.

### 4.5 Engine (`genomics/engine.py`, pure functions, no database, no gene name in code)

Input for one gene: its variants, its alleles as sets of variants, the pair-to-phenotype table, its flags, and the observations of one file.

1. `derivable_from_files` false: `not_determinable`, reason `as_reported_only`. The default seed of G1 marks a gene with structural alleles this way.
2. No position read: `not_determinable`, reason `nothing_read`, or `build_unknown` when the file's build could not be established.
3. For each read variant, count how many of the two alleles equal its `alt` (0, 1 or 2). An allele that is neither `ref` nor `alt` marks the variant as `other_allele`. "A variant was found" below means: at least one variant has a count above 0.
4. If any variant of the gene is not read or is `other_allele`: `partial` when a variant was found (the variants found, the catalogued alleles that carry them, the positions not read); else `not_determinable`, reason `positions_not_read`.
5. If the gene has `structural_alleles` true (and Fabio chose to derive it all the same): never `determined`. `partial` when a variant was found; else `not_determinable`, reason `structural_not_assessed`.
6. Otherwise all variants are read: list every unordered pair of non-structural catalogued alleles whose summed variant counts equal the observed counts at every variant.
   - Exactly one pair: `determined`; the phenotype is the row of `DiplotypePhenotype` for the pair, or none.
   - Several pairs: `partial`, reason `several_pairs`, every candidate pair listed, no phenotype. (Several pairs can only arise when a variant was found.)
   - No pair: `partial`, reason `no_catalogued_pair`, the variants found listed.
7. Every result carries the limits as codes: `catalogue_alleles_only`, `other_positions_not_examined`, `phase_not_used`, and `structural_not_assessed` where it applies.

So `not_determinable` is returned only when no catalogued variant was read as present and something prevents a full statement; whenever a variant was read as present the person is told so.

The same inputs always give the same output; `ENGINE_VERSION` is a constant that changes with any change of these rules.

## 5. API

All routes under `/api/genomics/` need a signed-in user and show only that user's rows; another user's row is a 404. A browser-session write without a CSRF token is a 403. The contract is `openspec/contracts/m10/api.json` (task TG2), with notes in `docs/contracts/m10.md` and the reference page `docs/api-genomics.md`.

### 5.1 Owner routes

| # | Route | Method | Purpose | Statuses |
|---|---|---|---|---|
| 1 | `/api/genomics/uploads/` | POST | open a session: `original_name`, `size_bytes`, `own_sample` | 201, 400, 401, 403 (CSRF, or demo mode), 429 |
| 2 | `/api/genomics/uploads/{id}/` | GET, DELETE | state of the session (parts held); abort | 200 / 204, 401, 403, 404 |
| 3 | `/api/genomics/uploads/{id}/parts/{index}/` | PUT | one part as multipart field `part` | 204, 400, 401, 403, 404, 413, 429 |
| 4 | `/api/genomics/uploads/{id}/complete/` | POST | assemble and recognise | 201 (the file), 400 (parts missing, or refused with `reason`), 401, 403, 404 |
| 5 | `/api/genomics/demo-example/` | POST | demo mode only: re-import the example file of this demo user | 201, 401, 403, 404 (not demo mode) |
| 6 | `/api/genomics/files/` | GET | the owner's files | 200, 401 |
| 7 | `/api/genomics/files/{id}/` | GET, DELETE | detail with state, progress and review summary; delete with its observations and results | 200, 401, 403, 404 |
| 8 | `/api/genomics/files/{id}/confirm/` | POST | keep the file after review | 200, 400 (not in review), 401, 403, 404 |
| 9 | `/api/genomics/files/{id}/rescan/` | POST | scan again with the current catalogue | 202, 400 (not kept, or same fingerprint), 401, 403, 404, 429 |
| 10 | `/api/genomics/files/{id}/download/` | GET | the owner's own bytes | 200 (binary), 401, 404 |
| 11 | `/api/genomics/results/` | GET | per gene: derived results, typed results, preference, whether they differ; the catalogue fingerprint; an `empty_reason` when the catalogue is empty | 200, 401 |
| 12 | `/api/genomics/results/preferences/{gene}/` | PUT | `withheld`, `revealed` for one gene | 200, 400, 401, 403, 404 |
| 13 | `/api/genomics/reported-results/` | GET, POST | list; type a result (multipart when a report file is attached) | 200 / 201, 400, 401, 403, 413 |
| 14 | `/api/genomics/reported-results/{id}/` | GET, PATCH, DELETE | read; change the validation state; delete | 200 / 204, 400, 401, 403, 404 |
| 15 | `/api/genomics/consent/` | GET, POST | current statement and effective state per scope; give a consent | 200 / 201, 400, 401, 403, 409 (statement not approved on this instance) |
| 16 | `/api/genomics/consent/withdraw/` | POST | withdraw one scope | 200, 400, 401, 403, 404 |
| 17 | `/api/genomics/consent/history/` | GET | the owner's consent records | 200, 401 |
| 18 | `/api/genomics/safety-context/` | GET | entries for the owner's protocols | 200, 401 |

Notes:

- A typed result is edited by deleting it and typing it again, apart from its validation state; the reported text is never patched in place.
- Route 15 `POST` body: `scope`, `file_id` (for `file`), `statement_version`, `statement_sha256`, `acknowledge` (four booleans), `username`. A missing or false acknowledgment, a wrong username or a stale statement is a 400 that names the field. The 409 follows the erasure endpoint, which answers 409 for a choice that is not available yet (`backend/accounts/views.py:197-201`).
- Route 15 accepts session authentication only; a token or any later agent credential is refused for `POST` (spec scenario "Consent cannot be given through a manager or a token").
- Every owner response carries `Cache-Control: no-store`. The service worker never caches `/api/` (`docs/pwa.md:8`).

### 5.2 Routes without sign-in

| # | Route | Method | Purpose | Statuses |
|---|---|---|---|---|
| 19 | `/api/genomics/catalogue/` | GET | genes, variants, alleles, phenotypes, links, each with its source; the fingerprint | 200, 429 |
| 20 | `/api/public/genomics/{username}/` | GET | the public view | 200, 404, 429 |
| 21 | `/api/public/genomics/files/{id}/download/` | GET | a public raw file, as uploaded | 200 (binary), 404, 429, 503 (too many downloads at once, with `Retry-After`) |

- Routes 20 and 21 read no session and no token, as the public protocol routes do (`backend/protocols/views.py:246-258`).
- Throttle scopes added to `backend/biohackit/settings.py:252-267`: `genomics_upload`, `genomics_write`, `genomics_catalogue`, `genomics_public`, `genomics_download`.
- A download is streamed, with `Content-Disposition: attachment` under a generated name, `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`, so a withdrawal is not defeated by a cache this instance controls.

### 5.3 Settings (engineering values; the defaults are open, G8)

`GENOMICS_MAX_FILE_BYTES`, `GENOMICS_USER_QUOTA_BYTES`, `GENOMICS_PART_BYTES`, `GENOMICS_UPLOAD_TTL`, `GENOMICS_REVIEW_TTL`, `GENOMICS_MAX_DECOMPRESSED_BYTES`, `GENOMICS_MAX_LINE_BYTES`, `GENOMICS_MAX_PUBLIC_DOWNLOADS`, `GENOMICS_CONSENT_APPROVED_VERSION`. None of these is a scientific value. A task does not hard-code one without recording it as a question, as Q70 and Q71 did for the lab import (`docs/QUESTIONS.md:211`).

### 5.4 Contract notes: mapping and coded fields

| Schema | Mapping in the first contract | Candidate to verify by fetch (not asserted) |
|---|---|---|
| `UploadSession`, `Refusal`, page wrappers | `x-mapping: none` | none: no clinical content |
| `GenomicFile` | `x-mapping: none` | FHIR R4 `DocumentReference` (a stored document with hash and size) |
| `Observation` (genotype at a locus) | `x-mapping: none` | FHIR R4 `Observation`; the FHIR genomics reporting guide; OMOP `MEASUREMENT` with the OMOP genomic vocabulary |
| `DerivedResult`, `ReportedResult` | `x-mapping: none` | FHIR R4 `Observation` |
| `Consent` | `x-mapping: none` | FHIR R4 `Consent` |
| `SafetyContextEntry` | `x-mapping: none` | none stated |
| `CatalogueGene`, `CatalogueVariant`, `CatalogueAllele`, `CataloguePhenotype`, `GeneSubstanceLink` | `x-mapping: none` | none stated |
| `PublicGenomics` | `x-mapping: none` | as its parts |

- Reason for `none`: no repository file states a genomic mapping, and Q1595 fixed that a contract does not guess one. A test fails when an `x-fhir`, `x-omop`, `x-coded` or `x-code-system` key appears in the M10 contract, so a mapping arrives together with its source document and a change of that test (pattern of `docs/contracts/m04.md:44-50`).
- Coded fields: `identifier` with `identifier_system`, and `external_id` with `external_system`, are codes of external systems. They are marked `x-coded` only when the system URI has been copied from a fetched source into `docs/contracts/m10.md`; until then they are plain text, as `sex` is in the M00 contract (`docs/CONTRACTS.md:30-32`).
- `enum` lists (file states, observation statuses, result statuses, reasons, scopes, actions) are compared with the model choices by a test, as M04 does.
- The binary answers (routes 10 and 21) have no JSON schema; the contract documents the status without `content`.

## 6. Pages and flows

Static export, data fetched in the browser, strings in `frontend/src/lib/i18n.ts` (`genomicsStrings`), client in `frontend/src/lib/genomics.ts`, uploader in `frontend/src/lib/genomics-upload.ts`. Every route is added to `frontend/e2e/routes.json` (`docs/mobile-gate.md:40`). No dynamic route is added, so `DYNAMIC_ROUTES` stays as it is (`backend/biohackit/frontend_views.py:27-31`).

| Route | Signed in | What it shows |
|---|---|---|
| `/genomics` | yes | Two short paragraphs: what this page does (stores your file, reads a short list of genes, lets you publish) and what it does not (no diagnosis, no advice, nothing else in your DNA is interpreted). Then the files with their state in words, the results summary, the publication state, and links to the four pages below. Linked from `/more` (`frontend/src/lib/i18n.ts:2106-2121`). |
| `/genomics/upload` | yes | File chooser, the own-sample declaration, the time after which an unfinished upload is deleted; progress with pause, resume and cancel; then "what we found"; then the scan state; then the review summary with "Keep this file" and "Discard". In demo mode: a notice and "Load the example file". |
| `/genomics/results` | yes | One section per gene: the result in one sentence, the term as the source writes it, the status in words, the limits, "How we got this" (file, positions read with what was read, sources), related substances (safety context), the withhold switch. A gated gene shows its explanation and "Show my result". A typed and a derived result that differ, or the results of two files that differ, are shown side by side with a notice. |
| `/genomics/report/new` | yes | Form to type a result from a report: gene, genotype text, phenotype text, laboratory, method, date, optional file. Text is stored as typed. |
| `/genomics/consent` | yes | The consent step (section 8.2), the effective state per scope, withdrawal, and the list of consent records. |
| `/genomics/catalogue` | no | "What biohack.it reads in your DNA": genes, positions, alleles and links with their sources, in plain language first, the table second. |
| `/genomics/shared?u=<username>` | no | The public view of one user: results, files with size and SHA-256 and a download link, the notice that the data was published by its owner under the heightened consent. Placement is provisional until M09 defines the public profile (G15). |

Main flow (first upload):

1. `/genomics`: "Add my DNA file".
2. `/genomics/upload`: choose the file, tick "This file is from my own sample", start. Parts are sent one after the other; a dropped connection shows "Paused: connection lost" and "Resume".
3. Recognised: "This looks like a gVCF, one sample, reference build … (as stated in the file)". Refused: the reason, and "Nothing was stored".
4. Scan: a status line updated at a slow interval; the person may leave the page; the state is on `/genomics` when they return.
5. Review: positions read and not read, the genes that will get a result (a gated gene is named, its result is not shown), "Keep this file" or "Discard".
6. Kept: "Your file is stored and private." Two next steps of equal weight: "See my results" and "Make it public", with one sentence each.
7. `/genomics/consent`: section 8.2.

Other flows: type a result (4 fields and save); withhold one gene (switch, with the note about a public file when one exists); withdraw (button, the clones notice, confirm); delete a file (if public, the page says it is withdrawn first); rescan after a catalogue change ("Newer definitions are available. Your result has not changed. Scan again?").

## 7. Accessibility and i18n

Accessibility (WCAG 2.2 AA; the mobile gate checks every route at 320, 375 and 768 px with axe, `docs/mobile-gate.md:15-23`):

- **Consent step.** A `fieldset` with a `legend`; each statement is the label of its own checkbox; all unticked on load; the typed username has a visible label and accepts paste; the username to type is shown on the page. Errors: one message region with `role="alert"`, focus moved to it, each missing control marked `aria-invalid` and described by the message (pattern of `frontend/src/app/labs/import/page.tsx:149-161`). No time limit. "Publish" and "Keep private" are two plain buttons of the same size; neither is pre-selected. The step is a page, not a dialog, so focus and reading order are the document's.
- **Error prevention for a commitment that cannot be undone** (success criterion 3.3.4): the step lists exactly what becomes public before the final button, and the typed username is the confirmation.
- **Upload.** A native file input, not drag-and-drop only (2.5.7). Progress is a `progress` element with its value as text; changes are announced through a polite live region at most once per interval, never on every part. Pause, resume and cancel are buttons with text.
- **Status** is always text, with an icon as decoration only (1.4.1). Tables of positions sit in a labelled, focusable scroll region (pattern of `frontend/src/app/labs/import/page.tsx:211-216`) and become a list at 320 px where that reads better.
- **Targets** at least 24 by 24 CSS px, with the project's `min-h-11` on links and buttons; the bottom bar and the demo banner never cover the focused control (2.4.11).
- **Codes.** Gene symbols and allele names are wrapped with `translate="no"`; a screen-reader text spells an allele name in words where the visual form relies on symbols.
- **Consistent help** (3.2.6): the link "What does this mean?" to `/genomics/catalogue` sits in the same place on every genomics page.

i18n:

- Locales are `en`, `it`, `zh` (`frontend/src/lib/i18n.ts:6`). Interface strings start in EN with IT and ZH falling back to EN and marked `lang="en"`, as the other pages do (`frontend/src/lib/i18n.ts:2123-2124`); the x05 slice asks for EN, IT and ZH (`openspec/changes/x05-product-walkthrough/tasks.md:49`), so the translation task is part of the pages group.
- **The consent statement is server text** (`backend/genomics/consent_text.py`): one entry per language with a version; the hash covers the exact text shown. A language without an approved translation is served in English and the record stores `en`. A machine translation of this text is not acceptable; a person who reads the language signs it off (G6).
- Result explanations are fixed sentences keyed by `Phenotype.code`; a code without a sentence shows the source's term and a note (spec scenario "Words about a result are not written by AI").
- Gene names, allele names, phenotype terms and guideline titles are shown as the source writes them and are not translated.
- Dates and sizes are formatted with `Intl`; a SHA-256 is shown in a monospaced, wrappable form with a copy button.

## 8. Privacy and consent

### 8.1 What is private, what is public

| Item | Before consent | After consent for results | After consent for a file |
|---|---|---|---|
| Raw file bytes | owner only | owner only | public download |
| File name given by the owner | owner only | owner only | owner only |
| Size, SHA-256, kind, build, upload date | owner only | owner only | public |
| Observations (genotypes at catalogued positions) | owner only | public, inside each result's "how we got this" | no change (they can be worked out from the public file, and the page says so) |
| Derived and typed results | owner only | public, unless withheld or gated and not revealed | no change |
| Attached report file of a typed result | owner only | owner only (it may hold a name and identifiers; publishing it follows the open question Q62 on lab originals, `docs/QUESTIONS.md:191`) | owner only |
| Genomic items of a published protocol | hidden | public, unless withheld in the publication | no change |
| Safety context entries | owner only | owner only (M08 and M09 decide what a public page shows) | owner only |
| Consent records | owner only | owner only | owner only |

### 8.2 The consent step (EN draft of the statement; words only; not approved, G6)

> **Make my genetic data public**
>
> biohack.it publishes data so that other people can learn from it. Genetic data is different from every other kind of data. Read each point and tick it only if you agree.
>
> 1. This data identifies me. Even without my name, someone can link it to me or to my family.
> 2. This data also reveals information about my biological relatives, such as my parents, my children and my brothers and sisters. They have not been asked.
> 3. Once this data is public, anyone can copy it. I can stop publishing it here at any time, but copies that other people have made cannot be recalled.
> 4. This is my own genetic data, from my own sample.
>
> Type your username to confirm.

The step then lists what will become public (the results, with a switch per gene; or the one file, with its size, its SHA-256, the sample name written in it and the sentence "This file is published exactly as it is, including any text the laboratory wrote in it") and offers "Publish" and "Keep private". After "Publish" the page says what is public now, where to see it, and how to withdraw.

### 8.3 Safeguards in the design

- **Fail closed.** No consent record, no public genomic item anywhere. A real instance records no consent until the statement is approved (D18).
- **Personal.** Only the owner's own signed-in session can give a consent (D9). The upload needs the own-sample declaration; a file with several samples is refused, which also keeps other people's genomes out.
- **Named and hashed.** A file consent names the file by size and SHA-256, so a consent can never be read as covering another file.
- **The file's own text.** A raw file is published byte for byte, so whatever the laboratory or the provider wrote in its header lines is published too; that can include a sample name. The review summary and the file consent show the sample name found in the file and offer to view the header lines, and the step says that the file is published exactly as it is. A published copy with that text replaced is not proposed: it would no longer be the file as uploaded (G6).
- **Withdrawal is real on this instance and honest about the rest.** The wording follows `CLONES_NOTICE` (`backend/accounts/views.py:162-165`).
- **No content in logs or errors.** A refusal names a reason code; job errors are cut and carry no file content (`backend/jobs/worker.py:26`); the owner's file name is never used on disk or in a public answer.
- **Hostile files.** Caps on decompressed bytes and line length; a zip is never extracted by member name; one sample only; parsing is line by line with no evaluation of content.
- **Demo.** No upload on a demo instance (D19).
- **No admin browsing.** The user-data models are not registered in the Django admin.
- **Erasure.** Rows cascade from the user; files are removed by the delete signal; the erasure notice lists genomic data; "keep for research" excludes it (D16).
- **At rest.** Files and the database are not encrypted by the application; they sit in the owner-only data directory (`backend/biohackit/dboptions.py:35-38`, `backend/biohackit/cli.py:94-95`). Disk encryption is the operator's task and the desktop guide says so (risk R8).

### 8.4 Legal points that are Fabio's, not this draft's

The spec itself flags genetic data as a special category and the consent gate as the mitigation to confirm (`openspec/specs/genomics/spec.md:33`); Q21 asks for his reading on erasure and clones (`docs/QUESTIONS.md:37`). This draft adds no legal claim. G6 and G14 ask who reviews the wording, whether relatives need more than a statement, what applies to minors, and whether any consent record must outlive erasure.

## 9. Migration

- `genomics/migrations/0001_initial.py` creates the tables of section 3. No existing table of user data changes. No data migration. Nothing is seeded.
- `demo/migrations/0003_*`: `DemoProvenance` gets a third target (a genomic file) and a third kind, `constructed` (section 10); the two existing check constraints are widened (`backend/demo/models.py:61-84`).
- `backend/biohackit/settings.py`: `"genomics"` in `INSTALLED_APPS` (`:49-74`), five throttle scopes (`:252-267`), the settings of 5.3 with safe defaults.
- `backend/biohackit/api_urls.py`: `path("genomics/", include("genomics.urls"))` and `path("public/genomics/", include("genomics.public_urls"))`.
- `backend/protocols/publication.py:170-175`: the filter `not item.get("genomic")` becomes "not genomic, or the owner's results consent is in effect". With no consent row the output is identical to today's; `test_genomic_item_is_never_public` (`backend/tests/test_protocol_publication.py:79`) stays valid for that case and gains two siblings. `forking.py` is not touched.
- `backend/accounts/views.py:175-180`: the `deletes` list gains "genetic files, results and consent records"; the keep-for-research description gains the sentence that genetic data is not kept.
- Rollback: revert the one changed condition in `publication.py`, remove the two URL includes and the app from `INSTALLED_APPS`. Public behaviour is then today's again. Stored files stay in the private store until the tables are dropped.
- Operations: the data directory now holds large files; the backup note of the desktop guide (x04 e3) and `docs/STAGING.md` get a paragraph.

## 10. Demo data

Rules that apply: the same three personas and one timeline; every feature shown by a demo record; demo values are extracted from public posts or sampled from their distributions, and a value without a distribution is left out (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:21-22`, `:40-41`, `:98-107`). A genome file cannot come from a forum post, so this module needs an explicit exception. It is an open decision (G4); the default below is written so that it can be swapped.

**Default (option A of G4): constructed excerpt files.**

- `data/demo/personas.json` stays the single file. Each persona gets a `genomics` block: the kind of input, the layout, the build, the upload and consent dates on the persona's timeline, the genotype to write at each catalogued position (named by catalogue key, never by a typed identifier), the recorded result per gene, and a provenance block of kind `constructed` with the note "constructed example, not from a person".
- `build_personas` writes the block by a fixed rule from the catalogue (no sampling of frequencies, no AI): for each persona a named scenario, such as "every position read, one pair", "one variant found, positions not read", "several pairs". The rule and the scenario names are code; the genotypes follow from the catalogue rows.
- `load_demo` renders each block into a small file in the layout's format (a few header lines and the catalogued positions), stores it through the same service as an upload, runs the scan and the engine, checks that the output equals the recorded result, and writes the consent records with the persona's dates.
- `tools/demo/check_dataset.py` learns the `genomics` key and the `constructed` kind (`tools/demo/check_dataset.py:78`).
- The x05 requirement "Demo data are derived from public posts" needs one added sentence for this exception; the delta is part of task TG-z.

| Persona (`backend/demo/personas.py:28-32`) | Way in | Publication | Shows |
|---|---|---|---|
| `self-tracker` | consumer raw-data file | consent for results and for the file | upload, recognition, a `partial` result from a consumer file, the public view, the raw download |
| `clinician-guided-protocol` | result typed from a laboratory report | no consent: everything private | typed result as reported, the safety context next to a substance of the persona's protocol, the private state and the invitation to publish |
| `n-of-1-researcher` | gVCF excerpt | consent for results and for the file; one gene withheld; a published protocol with one genomic item | reference blocks read, a `determined` result, a gated result revealed, withholding with a public file, the genomic protocol item in the public view, withdrawal on the timeline |

Dependencies of the demo:

- Catalogue rows must exist (G1, G2). With an empty catalogue the demo can show upload, storage, consent, publication and download, but no result.
- The safety context needs a persona protocol whose substance resolves to a registry record and a catalogued link to a gene; the persona protocols come from the crawl, which yields nothing today (`docs/DEMO-DATA.md:8-15`; x05 b3a2).
- A protocol must have left Draft to be published; the demo loader keeps protocols in Draft today (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:197`), so the genomic protocol item depends on the M05 demo slice that activates a persona protocol.

## 11. Tests

- Every scenario of `specs/genomics/spec.md` and the two s01 scenarios get a test tagged `# scenario: genomics::<slug>` (`tools/trace/matrix.py:15-16`).
- Engine and readers are tested with placeholder catalogue rows (a gene named as a placeholder, alleles named `A1`, `A2`), in the way the protocol tests use `Synth B` and `22222-2` (`backend/tests/test_protocol_publication.py:40-45`). No real identifier appears in a test.
- File fixtures are tiny constructed files under `backend/tests/fixtures/genomics/` with a README that says so.
- Contract tests compare every route and method of the two URL files with the contract in both directions (pattern of `docs/CONTRACTS.md:53-54`).
- Pages: Jest tests per page, axe in the mobile gate, one fixture per route that needs data.

## 12. Risks

| # | Risk | Mitigation in this design | Left open |
|---|---|---|---|
| R1 | A person publishes a genome and regrets it; publication cannot be undone | consent as its own step, four statements, typed confirmation, named file, approval switch on a real instance | a waiting period before publication takes effect (G7) |
| R2 | A wrong result (wrong build, strand, representation) is read as a medical fact | reference-allele check, `unmappable` and `reference_mismatch` statuses, no build conversion, limits shown with every result, typed laboratory result shown next to it | validation against files with known results (TG-h5) |
| R3 | "Not determinable" for most genes from consumer files disappoints | `partial` status says what was found; the page explains why | which genes to include (G1) |
| R4 | No catalogue source has a usable licence | the module still stores, publishes and takes typed results; derived results stay off | G2 |
| R5 | A scan of a large file slows the one process | job thread, streaming, progress, `manage.py run_jobs` in a second process for hosted instances | measurement on a real file (TG-h5); a library with index access (G17) |
| R6 | Storage grows with every genome; backups grow | size limit, quota, expiry of unconfirmed files | the default values (G8) |
| R7 | Public downloads exhaust the 4 server threads | a cap on downloads at a time, throttle, 503 with `Retry-After` | sign-in for downloads, or a front proxy (G16) |
| R8 | Files at rest are readable by whoever reads the data directory | owner-only directory, no route to private files, guide text | application-level encryption (G24; not proposed) |
| R9 | Someone uploads another person's genome | own-sample declaration, one sample only, consent restates it | stronger proof is not possible here (G18) |
| R10 | Demo misuse: a visitor uploads a real genome to the public demo | upload switched off in demo mode | — |
| R11 | The demo cannot show results because the dataset is empty and the catalogue is unseeded | the walkthrough can still show storage, consent and publication | G1, G2, G4; x05 b3a2 |
| R12 | Scope creep towards general DNA interpretation | "actionable" is defined as the catalogue; nothing outside it is shown | Fabio controls the catalogue (G1) |
| R13 | Statements in this draft about file formats are from general knowledge | each is marked (TG0) and no code depends on them before the scan | TG0 |
| R14 | The consent wording is not legally sufficient | not live on a real instance until approved | G6 |
