# M10 Genomics — OpenSpec Change Proposal (DRAFT)

> **Status: DRAFT for Fabio's review. Written 2026-12-27 by a static drafting lane: no code run, no test run, no git, no network.**
> Nothing here is approved. Every default below is a default, not a decision.
> Target location once accepted: `openspec/changes/m10-genomics/` (x05 task c10, `openspec/changes/x05-product-walkthrough/tasks.md:35`).
> Companion files in this directory: `design.md`, `tasks.md`, `specs/genomics/spec.md`, `QUESTIONS.md` (questions G1–G24, local numbers; global Q numbers are given when they are appended to `docs/QUESTIONS.md`).

**Author:** Fable static drafting lane · **Date:** 2026-12-27 · **Module issue:** unknown (no M10 issue was looked up: no network and no git in this lane)
**Roadmap row:** 10, "Genomics", capability `genomics`, status `todo` (`docs/ROADMAP.md:37`).
**Capabilities in scope:** `genomics`.
**Earlier skeleton reused:** `docs/drafts/2026-12-20/m10-genomics/proposal.md` (its "Why" opening; nothing else was in it).

## Why

The capability spec has three requirements and no implementation detail (`openspec/specs/genomics/spec.md:9-31`):

1. accept genomic data, interpreted variants or reports and, where provided, the raw gVCF, and treat it as publishable;
2. surface only the actionable interpretation, named as "pharmacogenomics (CYP metaboliser status; APOE)", while the raw gVCF is retained;
3. make genomic data public by default behind an explicit heightened consent that states identifiability, the exposure of biological relatives and the effective irreversibility of publication.

A fourth requirement was added by spec discovery and is not built either: import of raw-data files from six consumer DNA providers, with a refusal that stores nothing when a file cannot be parsed (`openspec/changes/s01-spec-discovery/specs/genomics/spec.md:3-12`).

Nothing of this exists in code. What exists is a closed door that waits for this module:

- A protocol item flagged `genomic: true` is never shown publicly and never copied by a fork, "because the genomics heightened consent does not exist in code yet (fails closed)" (`docs/QUESTIONS.md:358`, Q134; code `backend/protocols/facets.py:153-161`, `backend/protocols/publication.py:156-176`, `backend/protocols/forking.py:18-23`).
- OpenData, agent access and the public-by-default explanation already refer to public genomics and to its consent gate (`openspec/specs/analytics-and-open-data/spec.md:9-15`, `openspec/specs/agent-access/spec.md:24-30`, `openspec/changes/s01-spec-discovery/specs/analytics-and-open-data/spec.md:46-57`).

The decision to publish genomic data carries a flag for Fabio's confirmation in the spec itself: the data "is maximally identifying (of the user and their biological relatives), is a GDPR Art. 9 special category, and public release is effectively irreversible" (`openspec/specs/genomics/spec.md:33`). The consent gate is the only mitigation named. This change therefore treats the consent as the centre of the module, and the interpretation as a small, cited, deterministic lookup around it.

## What changes

One new Django app, `backend/genomics/`, with its API under `/api/genomics/` and `/api/public/genomics/`, and pages under `/genomics`. No new dependency. Details and alternatives are in `design.md`; the requirement text is in `specs/genomics/spec.md`.

- **Three ways in, one result model.**
  1. A raw genome file (gVCF, or a single-sample VCF) is uploaded, kept byte for byte and never re-called from reads.
  2. A raw-data file of a consumer DNA provider is uploaded and read by a layout written from a cited source (the six providers of s01).
  3. An interpreted result is typed from a report the person already has and is stored as reported, with laboratory, method and date.
- **Upload that fits one process.** The single-request body limit of the embedded server is 1073741824 bytes (`backend/.venv/lib/python3.12/site-packages/waitress/adjustments.py:246`, an installed package, not a tracked file; `backend/biohackit/cli.py:120` starts the server with its defaults). A genome file may be larger (the size of a real file was not measured: G8), so the upload is sent in parts and can resume; a desktop or self-hosted user can instead import a file from a local path with one command.
- **Review before keeping.** A file is recognised by its content. An unsupported file, a file with several samples or a damaged file is refused with the reason and nothing stays stored. A recognised file is scanned by a background job of the jobs table (x04) and waits for the owner's "keep this file" before it counts as stored; an unconfirmed file expires.
- **Interpretation is a lookup in a cited catalogue.** Genes, variants, named alleles, the diplotype-to-phenotype table and the gene-to-substance links are reference rows that each carry a `Source` (`backend/terminology/models.py:15-44`). **This change seeds no row.** The engine has no gene-specific code: it reads the genotype at each catalogued position, finds the pairs of catalogued alleles that explain what was read, and reports `determined`, `partial` or `not_determinable` with the reason. It never reads a missing position as "reference", never guesses phase, and applies no quality threshold of its own.
- **Private until the heightened consent, public by default after it.** Nothing genomic is public before an explicit consent step with four separate, unticked statements (identifiability, relatives, irreversibility, own sample) and a typed confirmation. The statement text is served by the API, versioned and hashed; the consent is an append-only record; it is given once for the interpreted results and once per raw file; it cannot be given by a manager; it can be withdrawn at any time, with the plain statement that copies made by others cannot be recalled. On a real instance the consent cannot be given until Fabio has approved the statement text (fails closed, as Q134 does today).
- **The closed door opens.** A protocol item flagged `genomic: true` appears in the public view only while its owner has an effective consent for results; withdrawal hides it again at once. A fork still never copies a genomic item (M03 rule unchanged).
- **Safety context, described, never prescribed.** When a stored result relates to a substance of the owner's protocols through a cited gene-to-substance link, the page says so and links the source. It gives no dose and no instruction. Other modules (M08 safety, M09 doctor sheet, M11 agent access, M12 OpenData) get read-only selectors; none of them is built here.
- **A public page and a raw download.** After consent, the public view lists the results and the raw files with size and SHA-256, and the raw file can be downloaded exactly as uploaded, throttled.
- **No AI.** Every word shown about a result is a fixed, translated sentence chosen by code. The AI surfaces map gets one more deterministic row; the three AI surfaces stay three (`backend/tests/test_ai_surfaces_map.py:40-47`). This module calls no model provider, so it enables neither LingSante nor any other.
- **Demo data.** Each of the three personas shows one way in: a consumer file made public, a typed report kept private, a gVCF made public with a genomic protocol item. Where the files come from is an open decision (G4).

The spec delta modifies the 3 requirements of the main spec and adds 15; it has 75 scenarios, and `tasks.md` names every one of them in a task.

## Relation to earlier changes

- **s01-spec-discovery** is not edited. Its requirement "Import of consumer DNA test files" and its two scenarios are implemented by this change; the delta adds how a file is recognised and that each layout cites its source.
- **M03** (`m03-interventions-protocols`) is not edited. Its fork rule "without any genomic item" stays (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:52`). The main protocols spec already says genomic elements are public behind the heightened consent (`openspec/specs/protocols/spec.md:76-82`); this change makes that true in code.
- **x04**: one process, SQLite, the jobs table, one data directory, no external service (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:3-4`, `:18-19`, `:52-53`, `:114-115`). The scan job is the first feature handler registered on the jobs table (`openspec/changes/x04-self-contained-runtime/tasks.md:24` says none is registered yet).
- **x05**: this draft is task c10; the contract is d10; the pages on demo data are e-m10; the walkthrough is f-m10 (`openspec/changes/x05-product-walkthrough/tasks.md:46-53`). x05 names "genomics pipelines" among the computations that may first be a listed `DEMO-STUB` (`openspec/changes/x05-product-walkthrough/proposal.md:9`); the tasks follow that order.

## Ecosystem scan

**Not done: this lane has no network.** x01 requires a scan before a module's change is written or implemented, fetched and never filled from memory (`docs/ecosystem/README.md:7-15`), and `backend/tests/test_ecosystem_docs.py:11-15` will need an entry for this change. The scan is task group TG0 and blocks every task that reads an external format or copies an external table. This draft was written before the scan, which is a deviation from x01; TG0 closes it before the change is accepted, and task sp1 then replaces this paragraph with the link to the scan. Until it exists, every licence, activity date and API of the candidates below is `unknown`.

Candidates the scan must cover (names only; no fact about them is asserted here):

- **Formats:** the VCF specification and the gVCF convention; the raw-data layouts of 23andMe, AncestryDNA, MyHeritage, FTDNA, Living DNA and Illumina.
- **get-based DNA module (AGPL-3.0-or-later per `docs/getbased-reuse-analysis.md:10`):** "47 SNP curati in 13 categorie, aplotipo APOE, 39 aplogruppi mtDNA, parser per sei provider" (`docs/getbased-reuse-analysis.md:65`). Candidates for reuse: the six parsers as the source of the layouts, and the APOE table. The SNP list is "a data task" (`docs/spec-discovery/getbased-reuse.md:34`); most of its categories are outside "actionable" and stay out.
- **Pharmacogenomic tables:** CPIC and PharmGKB are the standards the project names (`openspec/specs/data-standards-and-typing/spec.md:10`, `docs/hackingbiology-project-spec.md:314`); PharmVar and PharmCAT are further candidates. The README table has no verdict yet for CC-BY-SA (`docs/ecosystem/README.md:59`), so a table under such a licence cannot be seeded before that is answered.
- **Libraries:** pysam, cyvcf2 and other VCF readers; libraries that read consumer DNA files. Default: none adopted, standard library only (as Q74 and Q140 stopped earlier additions, `docs/QUESTIONS.md:217`, `docs/QUESTIONS.md:370`).
- **Standards for the contract:** FHIR R4 genomics resources and the HL7 genomics reporting guide; the OMOP genomic vocabulary.
- **Demo candidates (G4):** public reference genomes published with open consent.

## Impact

- **New:** `backend/genomics/` (models, migration `0001`, parsers, engine, selectors, views, urls, job handler, consent text); `openspec/contracts/m10/api.json`, `docs/contracts/m10.md`; `docs/api-genomics.md`; `docs/ecosystem/m10-genomics.md`; pages `frontend/src/app/genomics/**`, client `frontend/src/lib/genomics.ts` and `frontend/src/lib/genomics-upload.ts`; `docs/review/walkthrough-m10.md`.
- **Changed:** `backend/biohackit/settings.py` (app, throttle scopes, limits), `backend/biohackit/api_urls.py`; `backend/protocols/publication.py` (a genomic item is public only with an effective consent; without one the behaviour is today's); `backend/accounts/views.py:168-204` (the erasure notice lists genomic data); `backend/terminology/seed_loader.py` and `backend/terminology/seed/README.md` (catalogue models, no row committed); `backend/demo/{personas,load,models}.py` and `tools/demo/check_dataset.py` (a `genomics` block per persona); `frontend/src/lib/i18n.ts` (strings, `/more` link), `frontend/e2e/routes.json`; `docs/ai-surfaces.md`; `docs/user-guide.md`; `backend/tests/test_ecosystem_docs.py`.
- **Not changed:** no existing table of user data, no existing endpoint shape, no existing migration file. The only existing table that changes is the demo provenance table, which gets one nullable column and a third kind (`demo/migrations/0003`). With no consent recorded, every public response is byte-identical to today's.
- **Operations:** raw genome files live in the data directory next to the database (`backend/biohackit/settings.py:289-291`, `backend/biohackit/cli.py:94-95`), so "backup is a copy of the directory" (x04) now includes them. Size limits and quotas are settings whose defaults are open (G8).

## Out of scope

- Variant calling from raw reads (FASTQ, BAM, CRAM) and any re-analysis pipeline (`openspec/specs/genomics/spec.md:15`).
- Any interpretation outside the catalogue: disease risk beyond what Fabio admits for APOE (G3), ancestry, haplogroups, traits, polygenic scores, carrier status, relative matching.
- Calling alleles that the cited source defines by copy-number or structural changes; such a gene is "as reported only".
- A dose, a substance or a schedule recommendation of any kind (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:3-14`).
- AI narration of a result (M07), the safety gate that consumes the safety context (M08), the doctor sheet (M09), delegation of genomic actions to a manager and the agent gateway (M11), the OpenData snapshot, the research export and de-identification (M12). This change gives each of them a read-only selector and nothing more.
- Reading a report PDF automatically. A report may be attached to a typed result; it is stored, not parsed.
- FHIR and OMOP export of genomic data. Fabio's answer to Q55 allows a FHIR mapping once the licence statement and the pages it is derived from are fetched and recorded (`docs/QUESTIONS.md:566`). This lane could fetch nothing and the repository states no genomic mapping, so every contract schema states `x-mapping: none` until a mapping document exists (G20).
- Browser-only parsing in the style of get-based. It conflicts with a retained, publishable raw file and with the server-hosted posture (`docs/spec-discovery/getbased-reuse.md:36`, `docs/QUESTIONS.md:19`).
- Web Push or e-mail about genomic results (Q144 stands).

## Scientific-data policy

No variant identifier, genome coordinate, allele definition, function label, phenotype term, activity score, guideline level, allele frequency, quality threshold or file-size statistic is written in this change. The only numbers in it are quoted from repository files with their path (the get-based counts, the installed server limit) or are engineering settings whose default is an open question. Where the product needs such a value, the text says "from a cited source" and names the task that fetches it, or asks Fabio. Tests use placeholder catalogue rows that name no real gene. AI writes none of the words shown about a result. No LOINC content is written or committed by this change. All new code is AGPL-3.0-or-later, with the SPDX header the existing files carry.

## Decisions taken (defaults; Fabio may reverse)

| # | Decision | Default | Question |
|---|---|---|---|
| D1 | Where the code lives | new app `backend/genomics/`, nothing added to `core` | — |
| D2 | Dependencies | none; standard library readers; any library only after the scan and an approval | G17 |
| D3 | Ways in | raw genome file, consumer raw-data file, typed interpreted result | G9, G11 |
| D4 | Interpretation | lookup in a cited catalogue; no row seeded here; no gene-specific code | G1, G2 |
| D5 | Uncertain genotype | `not_determinable` with a reason; no reference inferred from absence; no phase guess; no own quality threshold | G10 |
| D6 | Where parsing runs | on the server, in a job of the jobs table | — |
| D7 | Large files | chunked, resumable upload; local-path import command for desktop | G8 |
| D8 | Persistence | scan first, the owner confirms, unconfirmed files expire | G8 |
| D9 | Consent | private until given; explicit, append-only, versioned text; one for results, one per raw file; never by a manager; withdrawable | G5, G6, G7 |
| D10 | Genomic protocol items | public only while a results consent is effective, checked at read time; forks never copy them | G13 |
| D11 | APOE | shown to its owner only after a reveal step | G3 |
| D12 | Safety context | names the result, the substance and the cited guideline, with a link; no dose text | G12 |
| D13 | AI | none in this module | — |
| D14 | Contract mapping | every schema `x-mapping: none`; candidates named, not asserted | G20 |
| D15 | Demo files | constructed excerpt files described in `data/demo/personas.json`, imported through the real pipeline; needs a delta to x05 | G4 |
| D16 | Erasure | delete-everything removes all genomic data; keep-for-research never keeps genomic data | G14 |
| D17 | Raw download | public after consent, anonymous, throttled, byte-identical, SHA-256 shown | G16 |
| D18 | Real instance | consent cannot be given until the statement text is approved | G6 |
| D19 | Demo instance | upload of a visitor's own file is switched off; only the example files load | G4 |
| D20 | Catalogue | readable by anyone, read-only, with its sources | — |

## Questions for Fabio

`QUESTIONS.md` in this directory: G1–G24, each with options and a recommended default. The ones that block work: **G1, G2** (which genes, which source and licence: without them no derived result and no demo result exists), **G4** (demo files), **G6** (consent wording and who approves it), **G8** (size limits: needs the size of a real file).
