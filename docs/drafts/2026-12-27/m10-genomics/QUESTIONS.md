# M10 Genomics — open decisions for Fabio (DRAFT)

> Written 2026-12-27 by a static drafting lane. Numbers G1–G24 are local to this draft; global Q numbers are given when the questions are appended to `docs/QUESTIONS.md` (task TG1).
> Format per question: what is open and why · options · **recommended default** (work continues with it) · what it blocks.
> The questions are grouped by theme, so the numbers are not in order: catalogue and interpretation (G1, G2, G3, G10, G21, G22, G9, G12), consent and publication (G5, G6, G7, G13, G14, G16, G18, G19, G11), demo (G4), limits, placement and later links (G8, G15, G17, G20, G23, G24).
> No scientific value is proposed anywhere below. Where a number appears it is an engineering setting or is quoted from a repository file with its path.

## Blocking questions first

| Question | Blocks |
|---|---|
| G1, G2 | every derived result, the catalogue seeds, the demo results (TG-i demo check, TG-j, TG-z) |
| G4 | the demo dataset for genomics (TG-z) |
| G6 | any publication on a real instance (the approval switch of D18) |
| G8 | the default limits of upload and storage (TG-b) |

## Catalogue and interpretation

**G1 · Which genes are in the first catalogue?** The spec names "CYP metaboliser status; APOE" and no gene list (`openspec/specs/genomics/spec.md:18`). The engine is generic; the list is data.
- (a) APOE, plus every CYP gene for which the chosen source (G2) publishes both an allele definition table and a table from pairs of alleles to a phenotype, as listed on the day of the fetch. Genes whose alleles the source defines in part by copy-number or structural changes are loaded as "as reported only": a typed laboratory result can be stored, no result is derived from a file.
- (b) A shorter list that you name.
- (c) APOE only at first; CYP genes after you have reviewed the walkthrough.
- **Recommended default: (a).** The list is then a consequence of the source, not a choice made by an agent.
- Blocks: TG-j (seeds), TG-z (demo results).

**G2 · Which source supplies allele definitions, function terms, phenotype tables and gene-to-substance links, and under which licence?** The project names CPIC and PharmGKB (`openspec/specs/data-standards-and-typing/spec.md:10`, `docs/hackingbiology-project-spec.md:314`); PharmVar and the get-based tables (`docs/getbased-reuse-analysis.md:65`) are further candidates. No licence was fetched in this lane. The licence table has no verdict yet for CC-BY-SA (`docs/ecosystem/README.md:59`) and accepts CC-BY data only through an override (`docs/ecosystem/README.md:82`).
- (a) One source for everything, chosen after the scan (TG0) shows its licence allows storing and showing the rows with attribution.
- (b) Different sources per kind of row (definitions from one, links from another), each cited per row.
- (c) No row is committed to the repository; an operator loads the seed locally from files they download themselves, as LOINC is handled today (`backend/terminology/seed/README.md`, licence rule).
- **Recommended default: (a) if a licence allows it; otherwise (c).** In both cases the seed file is built by a committed script from the downloaded tables and never typed by hand.
- Blocks: TG-j; with (c) the committed demo needs its own small set of rows, see G4.

**G3 · APOE: what may the page say, and is the result hidden until the owner asks?** The spec lists APOE under "actionable" with no statement of what it informs (`openspec/specs/genomics/spec.md:18`). It is not a metaboliser status.
- (a) Gated: the owner sees a short explanation and a "Show my result" control; the page then names the genotype as the source writes it and links the cited source; no risk figure, no advice.
- (b) Not gated: shown like any other result, same content as (a).
- (c) As (a), plus a cited statement of what the genotype is associated with, in words approved by you, with its source and evidence level.
- **Recommended default: (a).** A risk statement is a scientific claim; it enters only with a source you approve.
- Blocks: the APOE seed rows and the explanation sentence (TG-j, TG-p3).

**G10 · Should a minimum call quality be required before a position counts as read?** Any such threshold is a number that needs a source.
- (a) No threshold of our own: the file's own filter decides; quality fields are shown as written.
- (b) A threshold taken from a cited source that you name, stored as a catalogue-level row with its source.
- **Recommended default: (a).**
- Blocks: nothing; (b) would add one model and one rule.

**G21 · Which reference builds are supported?**
- (a) Exactly the builds for which the chosen source gives coordinates; a file on any other build gets "not determinable: build not supported" for every gene. No conversion between builds.
- (b) One build only at first.
- **Recommended default: (a).**
- Blocks: the `build` choices of `VariantLocus` (a migration adds a build).

**G22 · When the catalogue changes, are stored results recomputed automatically?**
- (a) No. The stored result is kept and marked "derived with an earlier catalogue"; the owner is offered a new scan and the result changes only when they ask. If the result is public, the public view shows the same mark.
- (b) Yes, in a background job, with a notice to the owner when a result changed.
- **Recommended default: (a).** A health-related statement should not change without the person acting.
- Blocks: nothing.

**G9 · Is a plain VCF (variants only) accepted next to gVCF?** In such a file a missing position cannot be read as reference, so few genes will get a full result.
- (a) Accepted, stored and publishable; missing positions are "absent from a variants-only file".
- (b) Refused: only gVCF and the six consumer formats.
- **Recommended default: (a).** The file is still the person's data and may be the only one they have. Read formats (FASTQ, BAM, CRAM) are refused in both options.
- Blocks: nothing.

**G12 · Safety context: how much of a guideline may be shown?** The platform describes and never prescribes (`openspec/project.md:23`).
- (a) Gene, result, substance, the guideline's title, its evidence level as the source writes it, and a link. No text of the recommendation.
- (b) As (a), plus the guideline's own recommendation quoted verbatim with attribution, framed as "what the guideline says", if its licence allows.
- **Recommended default: (a).** A quoted dosing recommendation next to the person's own protocol reads as advice, whatever the frame.
- Blocks: the wording of the safety context entry (TG-s).

## Consent and publication

**G5 · What does one consent cover?**
- (a) Two scopes: one consent for the interpreted results and the genomic items of protocols; one consent per raw file, naming the file by size and SHA-256.
- (b) One consent for everything, including files uploaded later.
- (c) One consent per gene and per file.
- **Recommended default: (a).** With (b) a later upload becomes public without a new decision.
- Blocks: the `Consent` model (TG-f).

**G6 · Who approves the consent wording and its translations, and what else must it say?** The EN draft is in `design.md` section 8.2. The spec flags the legal weight of this step (`openspec/specs/genomics/spec.md:33`); Q21 already asks for your reading on erasure and clones (`docs/QUESTIONS.md:37`).
- Points to decide: (1) who signs off the EN text; (2) who signs off IT and ZH (a person who reads the language; no machine translation); (3) whether relatives need more than a statement; (4) what applies to a minor's data; (5) whether a new version of the statement leaves earlier consents valid; (6) a raw file is published byte for byte, so text the laboratory wrote in its header, such as a sample name, is published too: the default shows that name at the consent and says so, and offers no copy with the text replaced.
- (a) You approve the EN text; IT and ZH follow once reviewed; until a language is approved the step is shown in English. Earlier consents stay valid when the text changes; the new text applies to new consents. Minors: not addressed beyond the own-sample declaration, pending your answer.
- (b) A legal review before any real instance opens publication.
- **Recommended default: (a) for the demo, and the approval switch stays off on every real instance until you set it** (`GENOMICS_CONSENT_APPROVED_VERSION`).
- Blocks: publication on a real instance.

**G7 · Should publication take effect only after a waiting period, during which the owner can cancel?** Publication cannot be undone once copied.
- (a) No waiting period: public at once after the consent.
- (b) A waiting period of a length you set; the page shows the time left and a cancel button; nothing is public before it ends.
- **Recommended default: (b), if you name the length; (a) otherwise.** The length is a product decision and none is proposed here.
- Blocks: one field and one rule in the consent selectors.

**G13 · Genomic items of a protocol (follow-up of Q134, `docs/QUESTIONS.md:358`).** Two points.
- Who sets the flag: (a) the owner, with a checkbox "This item reveals genetic information" in the protocol builder (today the page only carries the key over, `docs/QUESTIONS.md:851`); (b) inferred from a cited list.
- Does a fork copy a public genomic item: (a) never, as M03 says (`openspec/changes/m03-interventions-protocols/specs/protocols/spec.md:52`); (b) yes when it is public.
- **Recommended default: (a) and (a).** No cited list exists; a genomic item is about one person's genes and is not something to copy.
- Blocks: nothing; the checkbox is a small M03 follow-up task.

**G14 · Erasure.** Two points.
- Consent records after erasure: (a) deleted with the account, as everything else; (b) a minimal record without identity (scope, statement version, times) is kept as evidence that a consent existed while the data was public.
- Keep-for-research (`docs/QUESTIONS.md:226`): (a) genetic data is never kept under it; (b) kept if still public.
- **Recommended default: (a) and (a).** Genetic data cannot be de-identified, and "delete everything" should mean it.
- Blocks: the erasure notice text.

**G16 · Who may download a public raw file, and what does the download say about reuse?**
- (a) Anyone, without sign-in, throttled and limited in number at a time. The page states that the owner published the file under the heightened consent; the licence line follows Q16, which is still open (`docs/QUESTIONS.md:47`).
- (b) Signed-in users only, with the download recorded.
- (c) As (a), served through a front proxy on hosted instances.
- **Recommended default: (a).** It matches "raw by default" (`openspec/project.md:21`) and public protocols. The server has 4 threads (`backend/.venv/lib/python3.12/site-packages/waitress/adjustments.py:149`), so the cap on downloads at a time matters.
- Blocks: nothing.

**G18 · Someone else's genome.** A person could upload the file of a child, a partner or a relative.
- (a) The own-sample declaration at upload and again in the consent; files with several samples are refused. No further check is possible in software.
- (b) As (a), and publication is limited to accounts that you or a curator have verified.
- **Recommended default: (a).**
- Blocks: nothing.

**G19 · Managers (M11) and genetic data.** The delegation spec leaves fine-grained scopes open (`openspec/specs/management-and-delegation/spec.md:49`).
- (a) A manager can never give or withdraw a consent. Whether a manager may upload a file or type a result for a managed user is decided in M11; until then no one but the owner can.
- (b) A manager may upload and type results but never consent.
- **Recommended default: (a).**
- Blocks: nothing in M10.

**G11 · What else is kept and publishable?**
- Consumer raw-data file: (a) kept as uploaded and publishable under its own consent, like a gVCF; (b) only the catalogued genotypes are extracted and the file is deleted after the review.
- Report file attached to a typed result: (a) kept privately, never published by M10; publication follows the answer to Q62 on lab originals (`docs/QUESTIONS.md:191`); (b) publishable under the file consent.
- Deleting a raw file: (a) its observations and results go with it; (b) the results are kept, marked "file no longer stored", and can no longer be scanned again.
- **Recommended default: (a), (a) and (a).** "Raw by default" covers the consumer file; a laboratory report usually carries a name and identifiers; a result without its file cannot be checked or derived again. Option (b) of the third point becomes interesting if storage limits (G8) force people to delete files.
- Blocks: nothing.

## Demo

**G4 · Where do the demo genome files come from?** x05 says demo values come from public posts, or are sampled from their distributions, and that a value without a distribution is left out (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:21-22`, `:40-41`). A genome file cannot come from a post. You accepted "dummy but credible values" produced by code, not by AI (`docs/QUESTIONS.md:626`). Every option needs one sentence added to that x05 requirement.
- (a) **Constructed excerpt files.** Code writes, for each persona, a small file that holds only the catalogued positions, with genotypes chosen by a fixed rule so that each interpretation outcome is shown once. Provenance kind `constructed`, note "constructed example, not from a person". No frequency is sampled, so the files are not realistic as a population; they are realistic as files.
- (b) **Excerpt of a public reference genome published with open consent**, cut down to the catalogued positions, with source, release and hash recorded. Nothing is constructed, but a real person's genotypes are shown under a demo persona, and the outcomes shown are whatever that genome holds.
- (c) **Genotype statements extracted from public posts** by the crawler with the same whole-line rule, attributed to the poster. Fits x05 as written; puts a named poster's genetic statement into the demo; the crawl gave no lab record at all so far (`docs/DEMO-DATA.md:8-15`).
- (d) **No demo genome** until a consenting real user provides one. The module then cannot be "done" (`docs/ROADMAP.md:50-53`).
- **Recommended default: (a).** It shows every outcome, needs no network, holds no real person's genetic data, and is reproducible. If you prefer that nothing is constructed, (b) is the alternative, after the scan has checked the terms of the genome.
- Blocks: TG-z.

## Limits, placement, later links

**G8 · Limits of upload and storage.** All are engineering settings, not scientific values. The server limit for one request is 1073741824 bytes (`backend/.venv/lib/python3.12/site-packages/waitress/adjustments.py:246`); the CSV import caps a file at 1 MiB (`backend/core/lab_import.py:38`). The size of a real gVCF and of a real consumer file was not measured: **please give the sizes of your own files.**
- Proposed interim values: largest file = the server's one-request limit quoted above, until a real file is measured; quota per user = one file of that size per kind; part size 8 MiB; an unfinished upload is deleted after 24 hours; an unconfirmed file after 7 days; raw downloads served at the same time: 2.
- (a) Accept the interim values. (b) Set your own. (c) No file limit on a desktop instance (the import command reads from a local path), limits only on hosted instances.
- **Recommended default: (a) for hosted instances and (c) for the import command.**
- Blocks: the defaults in TG-b.

**G15 · Where does the public genomics view live until M09 defines the public profile?** No public profile or public protocol page exists in the frontend yet.
- (a) A page of its own, `/genomics/shared?u=<username>`, built from a component that M09 later mounts on the public profile.
- (b) Wait for M09; M10 ships only the public API.
- **Recommended default: (a).** The demo must show that genomics is public.
- Blocks: one page of TG-p.

**G17 · May a library be added after the scan?** Standard library only is the default (D2). A scan of a large file is then one pass with no index.
- (a) No library; measure first (TG-h5).
- (b) Adopt a VCF library if the scan shows a compatible licence, wheels for every platform of x04 and active maintenance.
- (c) Run an external pharmacogenomic caller. It needs a second runtime, which x04 rules out for the default install.
- **Recommended default: (a), then decide with the measurement.**
- Blocks: nothing.

**G20 · FHIR and OMOP mapping of genomic data.** Your answer to Q55 allows FHIR mappings once the licence statement and the pages are fetched and recorded (`docs/QUESTIONS.md:566`). Candidates are listed in `design.md` section 5.4; none was verified.
- (a) The first contract states `x-mapping: none`; a later task writes `docs/fhir/genomics-mapping.md` and `docs/omop/genomics-mapping.md` from fetched pages and then changes the contract. No export route in M10.
- (b) Mapping documents and a FHIR export route are part of M10.
- **Recommended default: (a).**
- Blocks: nothing.

**G23 · Is the DNA upload offered during onboarding?** Onboarding is built around lab reports the person already has (`openspec/specs/accounts-and-profiles/spec.md:53-60`).
- (a) No. Genomics is reached from `/more` and from a line on the dashboard once M09 exists.
- (b) Yes, as an optional last step of onboarding.
- **Recommended default: (a).**
- Blocks: nothing.

**G24 · Are raw files encrypted at rest by the application?** They sit in the owner-only data directory next to the database (`backend/biohackit/dboptions.py:35-38`, `backend/biohackit/cli.py:94-95`). A key kept by the application would sit in the same directory.
- (a) No application-level encryption; the desktop guide and the hosting notes recommend disk encryption.
- (b) Encrypt each raw file with a key from the environment.
- **Recommended default: (a).**
- Blocks: nothing.
