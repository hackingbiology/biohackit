# M10 Tasks (DRAFT)

> Draft of 2026-12-27. Target: `openspec/changes/m10-genomics/tasks.md`. Nothing below has been started.

Ordering: dependency order, and the order Fabio approved for the later modules (`docs/ROADMAP.md:48`): scan, spec, contract, then the real models, endpoints and pages on demo data with the computations as listed stubs (x05 e-m10), then the walkthrough (x05 f-m10), then the deep logic, then the demo coherence check. Each numbered task is one implementer run (about 60 tool calls). A task id is the text after the checkbox (`a1`, `h1`, …); a `DEMO-STUB(m10-genomics#<id>)` names the task that replaces it (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:62-63`).

"Req" names a requirement of `openspec/specs/genomics/spec.md` (main), of `openspec/changes/s01-spec-discovery/specs/genomics/spec.md` (s01) or of this change's delta (M10). Scenario tags are written without their `genomics::` prefix. Decisions D1–D20 are in `proposal.md`, questions G1–G24 in `QUESTIONS.md`, section numbers refer to `design.md`.

Rules for every task:

- No variant identifier, coordinate, allele definition, function label, phenotype term, guideline level, frequency or quality threshold is typed into code, a test, a fixture or a seed. Tests use placeholder catalogue rows (a placeholder gene, alleles `A1`, `A2`). A real row enters only through a seed file built by script from a cited source (TG-j).
- No dependency is added (D2). No task adds a service, a broker or a PostgreSQL-only construct (x04).
- A limit or a time used as a default is an engineering setting recorded with its question (G8); it is never presented as a scientific value.
- Every test that covers a scenario carries `# scenario: genomics::<slug>` (`tools/trace/matrix.py:15-16`).
- File fixtures are tiny constructed files under `backend/tests/fixtures/genomics/` with a README that says they are constructed.
- Every new source file starts with the `SPDX-License-Identifier: AGPL-3.0-or-later` header the existing files carry. No file of a LOINC release and no LOINC code is committed.
- A "Demo" line names the demo records that show the task's feature; the personas are the three of `backend/demo/personas.py:28-32`, on one timeline each. A task with "Demo: none" builds something no page shows by itself.

## TG0 — Ecosystem scan (prerequisite; needs network; x01)

- [ ] 01 (analysis) `docs/ecosystem/m10-genomics.md` in the entry format of `docs/ecosystem/README.md:28-42`, every field fetched or the word `unknown`. Entries: the VCF specification and the gVCF convention; the get-based DNA module at a pinned commit (parsers, SNP table, APOE table); CPIC, PharmGKB, PharmVar, PharmCAT; a VCF library candidate or two; a library that reads consumer DNA files; a resumable-upload protocol (learn-from). One decision per entry. Add `"m10-genomics": "m10-genomics.md"` to `MODULE_CHANGES` (`backend/tests/test_ecosystem_docs.py:11-15`) and regenerate `frontend/src/content/ecosystem.json` (`tools/ecosystem/export_page_data.py`).
  - Tests: `backend/tests/test_ecosystem_docs.py`, `backend/tests/test_ecosystem_page_data.py`.
  - Demo: none.
- [ ] 02 (analysis) `docs/ecosystem/m10-file-layouts.md`: for VCF and gVCF the header keys, column names, the genotype field, the filter values and the reference-block markers this design relies on (every place marked "(TG0)" in `design.md` sections 4.1 and 4.4), each with the section of the fetched specification; whether the standard library reads block-compressed files; for each of the six providers the columns, the statement of the build, the no-call token, the strand and the tokens for insertions and deletions, each from the provider's documentation or from the get-based parser file at a pinned commit. A provider whose layout cannot be cited is listed as `unknown` and gets no layout task.
  - Tests: none (document). Demo: none.
- [ ] 03 (analysis) `docs/research/genomics-catalogue-sources.md`: for each candidate source the tables it publishes (allele definitions, function terms, pair-to-phenotype, gene-to-substance), their format, version, licence text as fetched, and what attribution it asks. Lists the genes that satisfy option (a) of G1, as a consequence of the source. Copies no row.
  - Tests: none. Demo: none. Feeds G1 and G2.
- [ ] 04 (analysis) Standards for the contract: fetch and record the licence statement and the pages of the FHIR R4 resources and of the genomics reporting guide, and the OMOP genomic vocabulary pages, as Fabio's Q55 answer asks (`docs/QUESTIONS.md:566`). Output: the "Spec checked" head of `docs/fhir/genomics-mapping.md` and `docs/omop/genomics-mapping.md` (format of `docs/fhir/lab-report-mapping.md:6-19`), no mapping table yet.
  - Tests: none. Demo: none. Feeds G20.
- [ ] 05 (analysis) Only if G4 is answered (b): candidate public reference genomes, their consent terms, licence, release and file hashes; proposal only, recorded in `docs/ecosystem/m10-genomics.md`.
  - Tests: none. Demo: none; it decides where the demo files of TG-z come from.

## TG1 — Spec (this change)

- [ ] sp1 (spec) Move this draft to `openspec/changes/m10-genomics/` (proposal, design, tasks, `specs/genomics/spec.md`); replace the "Ecosystem scan: not done" paragraph of the proposal with the link to `docs/ecosystem/m10-genomics.md`; append G1–G24 to `docs/QUESTIONS.md` with global numbers and write those numbers back into the change; run the OpenSpec validation gate; regenerate `docs/TRACEABILITY.md`; tick x05 c10 (`openspec/changes/x05-product-walkthrough/tasks.md:35`).
  - Tests: `tools/openspec/validate_gate.py`, `backend/tests/test_ecosystem_docs.py`, `backend/tests/test_spec_discovery_register.py` if it lists capability headings.
  - Demo: none.

## TG2 — Contract (x05 d10)

- [ ] ct1 (spec) `openspec/contracts/m10/api.json`, part 1: routes 1–10 and 19 of section 5 (uploads, files, catalogue), schemas `UploadSession`, `GenomicFile`, `ReviewSummary`, `Refusal`, the catalogue schemas; every schema `x-mapping: none` (D14); `docs/contracts/m10.md` with the route table, the statuses and the reason for `none`. `backend/tests/test_contract_m10.py` with a `PENDING` list for the routes of part 2 and for routes not built yet, the route comparison in both directions, and a test that fails on any `x-fhir`, `x-omop`, `x-coded` or `x-code-system` key.
  - Tests: `tools/contracts/check.py`, `backend/tests/test_contract_m10.py`.
  - Demo: none.
- [ ] ct2 (spec) Contract part 2: routes 11–18, 20 and 21 (results, preferences, typed results, consent, safety context, public view, public download), schemas `GeneResults`, `DerivedResult`, `ReportedResult`, `Observation`, `ConsentState`, `ConsentRecord`, `SafetyContextEntry`, `PublicGenomics`. Enumerations are compared with the model choices once the models exist (TG-a to TG-f extend the test). Row for M10 in `docs/CONTRACTS.md:14-22`.
  - Tests: as ct1. Demo: none.

## TG-a — App and catalogue (no dependency; nothing seeded)

- [ ] a1 (code) App `backend/genomics/` (`apps.py`, `models.py` or a `models/` package, `migrations/0001_initial.py`) with the catalogue models of section 3.1 and their constraints; `"genomics"` in `INSTALLED_APPS` (`backend/biohackit/settings.py:49-74`). No admin registration for user data. Req: M10 "Catalogue rows carry a source and none is seeded uncited".
  - Tests: `backend/tests/test_genomics_catalogue_models.py`: a row without a source is refused; uniqueness and same-gene checks; `derivable_from_files` defaults to false. Scenario: `fresh-install-has-an-empty-catalogue` (model part).
  - Demo: none yet; the demo needs catalogue rows (TG-j or z1).
- [ ] a2 (code) Seed loader support for the eight catalogue models (`backend/terminology/seed_loader.py`, `backend/terminology/seed/README.md` with placeholder examples only), and `genomics/catalogue.py::fingerprint()` with the one-row `CatalogueState`, recomputed after a load. No seed file is committed.
  - Tests: `backend/tests/test_genomics_seed.py`. Scenarios: `no-catalogue-row-without-a-source`, `a-change-of-the-catalogue-changes-its-fingerprint`.
  - Demo: the loader is what puts catalogue rows into the demo database.
- [ ] a3 (code) `GET /api/genomics/catalogue/` (`genomics/views_catalogue.py`, `genomics/urls.py`, include in `backend/biohackit/api_urls.py`), without sign-in, throttle scope `genomics_catalogue`.
  - Tests: `backend/tests/test_genomics_catalogue_api.py`, contract test extended. Scenarios: `catalogue-is-public`, `fresh-install-has-an-empty-catalogue`.
  - Demo: the catalogue page of every persona's instance lists the loaded rows with their sources.

## TG-b — Upload sessions and the file store (depends on c1 for b2)

- [ ] b1 (code) Models `UploadSession` and `GenomicFile` (section 3.3) in the same migration or `0002`; the settings of section 5.3 with their interim defaults and question numbers (G8); routes 1 and 2 (open, state, abort) with the own-sample declaration, the size check and the quota check; throttle scope `genomics_upload`.
  - Tests: `backend/tests/test_genomics_upload_session.py`. Scenarios: `upload-without-the-own-sample-declaration-is-refused`; another user's session is a 404.
  - Demo: none (demo mode refuses, b3).
- [ ] b2 (code) Route 3 (a part as multipart field `part`, written at its offset, repeated index accepted) and route 4 (`complete/`: all parts present, size equal, then `formats.detect.recognise`; refusal deletes the bytes and names a reason; success creates the `GenomicFile` in `received` and enqueues the scan). Depends on c1.
  - Tests: `backend/tests/test_genomics_upload_parts.py`. Scenarios: `upload-resumes-after-an-interruption`, `a-part-sent-twice-is-stored-once`, `unsupported-file` (s01), `file-with-several-samples-is-refused`, `archive-with-more-than-one-file-is-refused`, `format-recognised-from-content-not-from-the-name`.
  - Demo: none.
- [ ] b3 (code) Expiry (`manage.py expire_genomic_uploads`, lazy expiry on list and create, call at `biohackit serve` start); demo mode: route 1 answers 403 and route 5 (`demo-example/`) re-imports the signed-in demo user's example file through the same service.
  - Tests: `backend/tests/test_genomics_upload_expiry.py`, `backend/tests/test_genomics_demo_mode.py`. Scenarios: `unfinished-upload-expires`, `upload-is-refused-in-demo-mode`.
  - Demo: "Load the example file" on each persona's upload page.
- [ ] b4 (code) `manage.py import_genome --username --own-sample <path>` and the `biohackit import-genome` subcommand (`backend/biohackit/cli.py:203-247`); streaming copy into the private store; same recognition and scan.
  - Tests: `backend/tests/test_genomics_import_command.py`. Scenario: `import-from-a-local-path`.
  - Demo: none.

## TG-c — Recognition and layouts (blocked by task 02 per layout)

- [ ] c1 (code) `genomics/formats/registry.py` (refuses a layout without `SOURCE`, `SOURCE_VERSION`, `SOURCE_RETRIEVED`), `genomics/formats/detect.py` (first bytes, gzip and zip handling, cap on bytes read, one-member rule), `genomics/formats/vcf.py` with `matches` and `describe` only (kind gVCF or VCF, number of samples, build and its evidence, program text). Req: M10 "A genomic file is recognised by its content and a cited layout".
  - Tests: `backend/tests/test_genomics_detect.py`, `backend/tests/test_genomics_layout_registry.py`. Scenarios: `layout-without-a-citation-is-not-registered`, `format-recognised-from-content-not-from-the-name`, `build-not-established` (describe part).
  - Demo: the researcher persona's gVCF excerpt is recognised as a gVCF with one sample.
- [ ] c2 (code) Layout of the first consumer provider: `matches` and `describe` (`genomics/formats/arrays/<provider>.py`), with its citation from task 02 and a constructed fixture. Req: s01 "Import of consumer DNA test files".
  - Tests: `backend/tests/test_genomics_layout_<provider>.py`. Scenario: `supported-file` (s01, recognition part).
  - Demo: the self-tracker persona's consumer file uses this provider's layout.
- [ ] c3 (code) Layout of the second provider, as c2.
- [ ] c4 (code) Layout of the third provider, as c2.
- [ ] c5 (code) Layout of the fourth provider, as c2.
- [ ] c6 (code) Layout of the fifth provider, as c2.
- [ ] c7 (code) Layout of the sixth provider, as c2. The six are the providers of s01 (`openspec/changes/s01-spec-discovery/specs/genomics/spec.md:4`); the order follows which layouts task 02 could cite first.

## TG-d — Scan job and file review (computations as listed stubs)

- [ ] d1 (code) `genomics/jobs.py`: handler `genomics.scan_file` registered in `GenomicsConfig.ready` (`docs/jobs.md:14-24`); the steps of section 4.3 with the SHA-256, the states, the progress field and the two failure paths. Models `Observation` and `DerivedResult`. Steps 4 and 6 call `read_observations` and `derive_results`, which in this task are `DEMO-STUB(m10-genomics#h1)` and `DEMO-STUB(m10-genomics#i1)` returning the recorded observations and results of the demo dataset for the file's SHA-256 (`backend/demo/stubs.py:21-45`).
  - Tests: `backend/tests/test_genomics_scan_job.py`: state machine, safe to run twice, a failing scan keeps no partial observation, the stubs raise outside demo mode. Scenarios: `scan-interrupted-by-a-stop-runs-again` (job part).
  - Demo: every persona file reaches `review` with its recorded results.
- [ ] d2 (code) Routes 6, 7, 8 and 10: list, detail with the review summary (kind, provider or program text, the sample name written in the file, build and its evidence, positions read and not read; a gated gene is named, its result is not shown), confirm, delete with observations and results, owner download as a stream.
  - Tests: `backend/tests/test_genomics_files_api.py`. Scenarios: `review-before-keeping`, `discarded-file-leaves-nothing`, `gvcf-stored-and-publishable` (stored part), `stored-file-equals-the-upload`, `owner-downloads-their-own-file-while-it-is-private`.
  - Demo: the researcher's gVCF and the self-tracker's consumer file are `kept`, with `confirmed_at` on the persona's timeline.

## TG-e — Results and typed results

- [ ] e1 (code) Route 11 (`genomics/selectors.py::results_for(user)`: per gene the derived results, the typed results, the preference, whether they differ, the catalogue fingerprint, `empty_reason`) and route 12 (model `ResultPreference`: `withheld`, `revealed`).
  - Tests: `backend/tests/test_genomics_results_api.py`. Scenarios: `gated-result-hidden-until-asked`, `position-outside-the-catalogue-is-not-interpreted` (nothing but catalogue genes is listed), `fresh-install-has-an-empty-catalogue` (results part), `results-from-two-files-differ`.
  - Demo: the researcher persona has one gated gene revealed and one gene withheld.
- [ ] e2 (code) Model `ReportedResult`, routes 13 and 14, exact-match linking to `Gene` and `Phenotype`, the optional report file in the private store with SHA-256 and size, the validation states of `backend/core/models.py:201-207`.
  - Tests: `backend/tests/test_genomics_reported_results.py`. Scenarios: `reported-result-stored-with-provenance`, `reported-gene-not-in-the-catalogue`, `reported-and-derived-results-differ`.
  - Demo: the clinician-guided persona has one typed result with laboratory, method and date on its timeline.

## TG-f — Consent (the centre of the module)

- [ ] f1 (code) Model `Consent` (append-only), `genomics/consent_text.py` (EN statement of section 8.2 with a version; IT and ZH entries only when approved, G6), route 15: `GET` returns the statement with version and hash and the effective state per scope; `POST` checks the four acknowledgments, the typed username, the current version and hash, the kept state of the file, session authentication only, and `GENOMICS_CONSENT_APPROVED_VERSION` outside demo mode. Req: M10 "Heightened consent is explicit, recorded and personal".
  - Tests: `backend/tests/test_genomics_consent.py`. Scenarios: `heightened-consent-before-genomics-goes-public`, `a-statement-left-unticked-refuses-the-consent`, `consent-for-a-raw-file-names-the-file`, `stale-statement-is-refused`, `consent-cannot-be-given-through-a-manager-or-a-token`, `statement-not-approved-on-a-real-instance`, `consent-is-recorded-with-what-was-shown`, `statement-in-the-owner-s-language-or-marked-as-english` (API part).
  - Demo: consent records of the self-tracker and of the researcher, dated on their timelines; none for the clinician-guided persona.
- [ ] f2 (code) Routes 16 and 17; selectors `results_public`, `file_public`; deleting a public file writes the withdrawal first; the clones notice reuses the wording of `backend/accounts/views.py:162-165`.
  - Tests: `backend/tests/test_genomics_consent_withdraw.py`. Scenarios: `withdrawal-hides-the-data-at-once`, `withdrawal-states-what-cannot-be-recalled`, `consent-history-is-kept`.
  - Demo: the researcher's history holds a consent, a withdrawal and a second consent.
- [ ] f3 (code) `backend/protocols/publication.py:170-175`: a genomic item is listed only while `genomics.selectors.results_public(owner)` is true, asked once per owner per request; `forking.py` unchanged. Update the docstrings that say "no genomics heightened consent exists yet" (`backend/protocols/publication.py:4-5`, `backend/protocols/facets.py:154-155`) and the i18n line "Genomic items are never shared" (`frontend/src/lib/i18n.ts:1787`).
  - Tests: `backend/tests/test_protocol_publication.py` (the existing genomic test stays for the no-consent case), `backend/tests/test_genomics_protocol_items.py`, `backend/tests/test_protocol_fork.py` unchanged and green. Scenarios: `genomic-item-hidden-without-consent`, `genomic-item-shown-after-consent`, `withdrawal-hides-the-genomic-item-without-republishing`, `fork-still-leaves-genomic-items-out`, `nothing-genomic-is-public-before-consent` (protocol part).
  - Demo: the researcher's published protocol has one genomic item, visible in its public view.
- [ ] f4 (code) Erasure: the `deletes` list and the keep-for-research text of `backend/accounts/views.py:142-181`; a test that every genomic row and file of the account is gone.
  - Tests: `backend/tests/test_account_erasure.py` extended. Scenarios: `erasure-removes-genomic-files-and-records`, `keep-for-research-never-keeps-genomic-data`.
  - Demo: none (erasure is not part of the demo dataset; the walkthrough shows the notice).

## TG-g — Public view and raw download

- [ ] g1 (code) `genomics/public_urls.py`, route 20: `selectors.public_view(user)`, no session or token read, throttle scope `genomics_public`, the same 404 for an unknown user and for a user with nothing public, nothing public when the profile is not public.
  - Tests: `backend/tests/test_genomics_public_view.py`. Scenarios: `public-view-lists-only-what-the-consent-covers`, `user-with-nothing-public-is-not-found`, `nothing-genomic-is-public-before-consent`, `public-by-default-once-consent-is-given`, `gated-result-not-public-before-its-owner-has-seen-it`, `withheld-result-with-a-public-file-is-explained` (API flag).
  - Demo: the public views of the self-tracker and of the researcher; the clinician-guided persona answers 404.
- [ ] g2 (code) Route 21: streamed download with the headers of section 5.2, throttle scope `genomics_download`, a counter that refuses with 503 and `Retry-After` above `GENOMICS_MAX_PUBLIC_DOWNLOADS`.
  - Tests: `backend/tests/test_genomics_public_download.py`. Scenarios: `public-raw-file-is-byte-identical`, `too-many-downloads-at-once`, `withdrawal-hides-the-data-at-once` (download part).
  - Demo: the two public files download with the SHA-256 shown.

## TG-sc — Safety context

- [ ] sc1 (code) `selectors.safety_context(user)` and route 18: results (`determined`, `partial`, typed and linked) joined to the substances of the owner's protocols through `GeneSubstanceLink`; a protocol substance counts only when it resolves to a registry record; the entry text is assembled from fixed sentences and holds no dose.
  - Tests: `backend/tests/test_genomics_safety_context.py`, including a check that no entry text contains a digit followed by a unit or the words of an instruction list kept in the test. Scenarios: `actionable-variant-surfaced-raw-retained`, `result-related-to-a-substance-in-the-protocol`, `no-dose-or-instruction-in-the-safety-context`, `no-link-without-a-catalogue-row`, `substance-matched-by-registry-record-only`.
  - Demo: one entry for the clinician-guided persona (typed result and a substance of its protocol) and one for the researcher. Depends on a persona protocol whose substance is in the registry and on a catalogued link (G1, G2; x05 b3a2).

## TG-p — Pages (EN first; every page in `frontend/e2e/routes.json`; Jest and axe)

- [ ] p1 (code) `/genomics` hub, `frontend/src/lib/genomics.ts` (client of routes 6, 11, 15), `genomicsStrings` in `frontend/src/lib/i18n.ts`, the link in `moreEn.sections` (`frontend/src/lib/i18n.ts:2110-2120`), layout with `RequireSignIn`, route entry with a fixture.
  - Tests: `frontend/src/__tests__/genomics-hub.test.tsx`, `frontend/src/__tests__/mobile-routes.test.ts`. Scenario: `status-is-not-shown-by-colour-alone`.
  - Demo: the hub of each persona shows its files, results summary and publication state.
- [ ] p2 (code) `/genomics/upload` and `frontend/src/lib/genomics-upload.ts` (slicing, sending parts in order, pause, resume from the session state, cancel); the declaration; the stated expiry; "what we found"; the scan state with a polite live region; the review summary; keep and discard; the demo-mode variant.
  - Tests: `frontend/src/__tests__/genomics-upload.test.tsx`. Scenarios: `upload-resumes-after-an-interruption` (client part), `review-before-keeping` (page part), `upload-is-refused-in-demo-mode` (page part).
  - Demo: "Load the example file", then the review of that file.
- [ ] p3 (code) `/genomics/results`: one section per gene with the sentence, the term, the status, the limits, "How we got this", the safety context, the withhold switch with its note when a file is public, the gated explanation and "Show my result", the notice when a typed and a derived result differ, the "earlier catalogue" mark with "Scan again".
  - Tests: `frontend/src/__tests__/genomics-results.test.tsx`. Scenarios: `result-explained-in-one-sentence`, `words-about-a-result-are-not-written-by-ai`, `gated-result-hidden-until-asked` (page part), `withheld-result-with-a-public-file-is-explained` (page part), `reported-and-derived-results-differ` (page part).
  - Demo: the three personas' results pages; each of the three statuses appears on at least one of them.
- [ ] p4 (code) `/genomics/report/new`: the form of a typed result; text stored as typed; optional file.
  - Tests: `frontend/src/__tests__/genomics-report.test.tsx`. Scenario: `reported-result-stored-with-provenance` (page part).
  - Demo: the clinician-guided persona's typed result can be opened and a second one typed.
- [ ] p5 (code) `/genomics/consent`: the step of section 8.2 as a page with a `fieldset`, four unticked checkboxes labelled by the API's statement, the typed username, the list of what becomes public (for a file: size, SHA-256, the sample name written in it and the sentence that it is published exactly as it is), "Publish" and "Keep private", the refusal handling with focus, the state per scope, withdrawal with the clones notice, the history.
  - Tests: `frontend/src/__tests__/genomics-consent.test.tsx` (keyboard path, labels, unticked start, refusal focus, English mark when the statement language is `en` on another locale). Scenarios: `consent-with-keyboard-and-screen-reader`, `statement-in-the-owner-s-language-or-marked-as-english` (page part), `a-statement-left-unticked-refuses-the-consent` (page part), `withdrawal-states-what-cannot-be-recalled` (page part).
  - Demo: the clinician-guided persona sees the invitation and can walk the step; the researcher sees the state and the history.
- [ ] p6 (code) `/genomics/catalogue` (no sign-in) and `/genomics/shared?u=` (no sign-in; component `PublicGenomics`, G15).
  - Tests: `frontend/src/__tests__/genomics-public.test.tsx`. Scenarios: `catalogue-is-public` (page part), `public-view-lists-only-what-the-consent-covers` (page part).
  - Demo: the shared pages of the self-tracker and of the researcher.
- [ ] p7 (code) IT and ZH for `genomicsStrings`; IT and ZH statement entries only after a person has approved them (G6). Until then the fallback to English with its mark stays, and this task stays open.
  - Tests: the locale tests of the pages above. Demo: the pages in the three locales.

## TG-w — Walkthrough (x05 f-m10)

- [ ] w1 (docs) `docs/review/walkthrough-m10.md`: the journeys (first upload, review, results, typed result, consent, public view and download, withhold, withdraw, rescan notice), the scenarios each step covers, a staging link per step, mobile and desktop screenshots in the git-ignored `data/review/m10/`, the table "feature → demo records", and the list of stubs still in place. A question ticket asks Fabio to review.
  - Tests: the walkthrough check of x05 (every scenario reached by a journey). Demo: all three personas.

## TG-h — Readers (deep logic; after the review of the slice)

- [ ] h1 (code) `genomics/formats/vcf.py::observations`: the rules of section 4.4 for VCF and gVCF, written against the tokens recorded by task 02. Replaces `DEMO-STUB(m10-genomics#h1)` for VCF and gVCF. Req: M10 "Genotypes at catalogued positions are read without guessing".
  - Tests: `backend/tests/test_genomics_vcf_reader.py` on constructed fixtures. Scenarios: `position-inside-a-reference-block-counts-as-read`, `missing-position-in-a-variants-only-file-is-not-read-as-reference`, `no-call-and-filtered-records-are-not-read`, `reference-allele-mismatch`, `build-not-established`, `no-quality-threshold-is-invented`.
  - Demo: the researcher's gVCF excerpt gives the recorded observations (checked by z3).
- [ ] h2 (code) `observations` for each consumer layout that task 02 could cite (one run may cover two small layouts); a layout whose strand or tokens are not cited maps nothing and records `unmappable`. Replaces the stub for consumer files.
  - Tests: `backend/tests/test_genomics_array_reader.py`. Scenario: `supported-file` (s01, reading part).
  - Demo: the self-tracker's consumer file gives the recorded observations.
- [ ] h3 (code) Limits and hostile files: decompressed size, line length, a zip that lies about its size, binary content after a valid header; error text without file content.
  - Tests: `backend/tests/test_genomics_limits.py`. Scenario: `content-larger-than-the-limit-stops-the-scan`.
  - Demo: none.
- [ ] h4 (code) Determinism and re-run: the same file and catalogue give identical rows; a scan interrupted at each step and run again ends with one set of rows.
  - Tests: `backend/tests/test_genomics_scan_determinism.py`. Scenarios: `same-file-same-result`, `scan-interrupted-by-a-stop-runs-again`.
  - Demo: none.
- [ ] h5 (analysis) Measure a scan of a real-size file on the one-process runtime (time, memory, effect on page answers while it runs), with a file Fabio provides or a public one admitted by task 05. Record the numbers and the command in `docs/research/genomics-scan-measurement.md`; propose the limits of G8 and the answer to G17 from them.
  - Tests: none. Demo: none.

## TG-i — Engine

- [ ] i1 (code) `genomics/engine.py`: the pure functions of section 4.5 and `ENGINE_VERSION`. Replaces `DEMO-STUB(m10-genomics#i1)`. Req: M10 "A derived result states how far it goes".
  - Tests: `backend/tests/test_genomics_engine.py` on placeholder catalogue rows. Scenarios: `one-pair-explains-the-genotypes`, `several-pairs-explain-the-genotypes`, `variant-found-but-positions-missing`, `nothing-read-for-a-gene`, `gene-with-structural-alleles-is-not-determined-from-a-file`, `pair-without-a-phenotype-row`.
  - Demo: the recorded results of the three personas equal the engine's output (checked by z3).
- [ ] i2 (code) Route 9 (`rescan/`), the "derived with an earlier catalogue" mark in the results selector and in the public view.
  - Tests: `backend/tests/test_genomics_rescan.py`. Scenario: `stored-result-does-not-change-silently`.
  - Demo: none in the dataset; the walkthrough shows the notice with a second seed load on staging.

## TG-j — Catalogue seeds (BLOCKED by G1, G2 and task 03)

- [ ] j1 (code) `tools/genomics/build_catalogue_seed.py`: a deterministic transform from the downloaded source tables (kept in the git-ignored `data/vendor/genomics/`) to seed JSON, with the `Source` block of each row filled from the download record; it writes nothing a person typed. The script and its tests on a placeholder table are committed; no seed row is.
  - Tests: `backend/tests/test_genomics_seed_builder.py`. Demo: none.
- [ ] j2 (data) Run j1 on the approved source. Commit the seed file only if the licence allows it (G2 option a); otherwise document the local load (option c). Add the fixed explanation sentence for each phenotype code to `genomicsStrings` (words written by a person, EN first), and the gated flag of G3.
  - Tests: `backend/tests/test_genomics_seed.py` on the committed file if one exists; a test that every phenotype code has an EN sentence. Demo: the catalogue rows the personas' results refer to.
- [ ] j3 (data) Gene-to-substance links from the approved source, only for substances present in the registry with a code that the source also gives; no match by name.
  - Tests: as j2. Demo: the links behind the safety context entries of sc1.

## TG-l — Documents and registers

- [ ] l1 (docs) `docs/api-genomics.md` with every route of section 5, then `tools/docs/export_api_reference.py` to regenerate `frontend/src/content/api-reference.json`.
  - Tests: `backend/tests/test_api_reference_doc.py`. Demo: none.
- [ ] l2 (docs) One deterministic row in `docs/ai-surfaces.md` ("Genotype reading and result derivation from a cited catalogue") and the regenerated JSON; a genomics section in `docs/user-guide.md` and `docs/architecture.md`; the rationale for gVCF and for the pharmacogenomic sources in the data-standards section (`openspec/specs/data-standards-and-typing/spec.md:10`); a paragraph on large files in the backup notes.
  - Tests: `backend/tests/test_ai_surfaces_map.py`, `backend/tests/test_user_guide_doc.py`, `backend/tests/test_architecture_doc.py`. Demo: none.
- [ ] l3 (docs) After task 04 and G20: the mapping tables in `docs/fhir/genomics-mapping.md` and `docs/omop/genomics-mapping.md`; then the contract schemas change from `x-mapping: none` together with the test of ct1.
  - Tests: `backend/tests/test_contract_m10.py`. Demo: none.
- [ ] l4 (docs) `docs/ecosystem/GIVEBACK.md`: proposals only (for example a layout fix or a mapping that could go upstream); nothing is posted without Fabio's approval.

## TG-m — Selectors for other modules

- [ ] m1 (code) `selectors.personal_export(user)` (every file reference, observation, result, typed result and consent record of the owner), `selectors.open_data(user)` (exactly the public view, for the M12 snapshot) and `selectors.visible_to_agent(user)` (per the visibility rule of `openspec/specs/agent-access/spec.md:24-30`). No route.
  - Tests: `backend/tests/test_genomics_selectors.py`: the public selectors never return a withheld, gated-unrevealed or unconsented item. Demo: none directly; M11 and M12 use them.

## TG-z — Demo coherence (last; BLOCKED by G4, and by G1 and G2 for the results)

- [ ] z1 (code) Dataset format: a `genomics` block per persona in `data/demo/personas.json` (section 10) and the provenance kind `constructed`; `tools/demo/check_dataset.py` accepts the new key and kind and still fails on anything else (`tools/demo/check_dataset.py:78`); `demo/migrations/0003`: `DemoProvenance` gets the genomic-file target and the `constructed` kind (`backend/demo/models.py:61-84`). Spec delta to x05 "Demo data are derived from public posts": one sentence for constructed genomic example files.
  - Tests: `backend/demo/tests/` for the check, `backend/tests/test_committed_demo_dataset.py`. Demo: the format itself.
- [ ] z2 (code) `backend/demo/personas.py`: `build_personas` writes each persona's `genomics` block by the fixed scenario rule from the loaded catalogue (no sampling, no AI), with dates on the persona's timeline; byte-identical on a second run.
  - Tests: `backend/demo/tests/` for the builder (two runs, same bytes; an empty catalogue gives a block without results). Demo: the three blocks.
- [ ] z3 (code) `backend/demo/load.py::_load_genomics`: render each block into a file of its layout, store it through the upload service with `via=demo`, run the scan and the engine, compare with the recorded results and fail on a difference, confirm the file, write the consent records, preferences and the typed result with the persona's dates; reload is idempotent.
  - Tests: `backend/tests/test_load_demo.py` extended. Demo: after `load_demo` each persona shows the row of the table in section 10.
- [ ] z4 (code) Demo coherence for M10 in the x05 check (task g1 of x05, `openspec/changes/x05-product-walkthrough/tasks.md:53`): every feature of `docs/review/walkthrough-m10.md` maps to at least one demo record; every genomic record belongs to one of the three personas and is dated inside that persona's timeline (upload after the persona's first record, review and consent after the upload, withdrawal after the consent); the researcher's genomic protocol item refers to an existing published protocol; every safety context entry refers to an existing protocol substance and an existing catalogue link; no `DEMO-STUB(m10-genomics#…)` remains; `load_demo` twice leaves the same rows.
  - Tests: the demo check and `tools/demo/stubs.py`. Demo: the whole of M10 on the three personas.
