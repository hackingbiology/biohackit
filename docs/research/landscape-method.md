# Software landscape: method

Version 1.0, 2026-11-29. Part of the OpenSpec change `openspec/changes/x02-landscape-taxonomy` (task a1).

This document says how the biohack.it software landscape dataset is built and kept. It assesses nothing: it names no entry and gives no value for any entry.

The rules for the files themselves are in `data/landscape/README.md` and `data/landscape/schema/entry.schema.json` (schema 1.0.0, taxonomy 1.0.0, both dated 2026-11-28). This document restates them and adds the reasons and the limits. If the two ever disagree, the schema and the README win and this document is corrected.

Open choices are marked with a question number from `docs/QUESTIONS.md`. Each one has a default that is used until the owner decides.

## 1. Scope

The dataset describes software and resources that a person or a project could use for structured self-experimentation and personal health data: what each one is, what it offers, and on which page that can be read.

In scope:

- the entries of the old map, `docs/analysis/competitive-landscape.html` (19 segments). The old map was built from two AI chat answers, not from the entries' own pages (part 4, rule 11);
- every library, database and standard named in the module scans in `docs/ecosystem/`;
- new entries found by the segment tasks, under the inclusion criteria of part 3 (B).

Out of scope:

- **Judgement.** The dataset holds facts and evidence only. It has no score, no ranking and no "better" or "worse" (Q166). Positioning text belongs in separate signed analysis documents.
- **Health claims.** The dataset says what a source states a piece of software does. It does not say whether that works, is safe or is good for anyone.
- **People.** Individual people are not named in an entry, except as the listed authors of a cited publication or repository.
- **biohack.it's own decisions as facts.** The `reuse_decision` facet is the project's own decision, copied from a module scan. It is not a fact about the entry (Q175).

## 2. Kinds of entry

Every entry has one `kind`. The schema fixes seven values. The schema gives only the names; the working descriptions below are a default (Q251).

| `kind` | Working description |
|---|---|
| `product` | an application, service or device offered to end users, whose source code is not published |
| `open-source-app` | an application for end users whose source code is published |
| `library` | code made to be built into other software: a library or a framework |
| `database` | a database, a reference dataset, or a terminology distributed as data |
| `standard` | a published specification for data or its exchange |
| `research-initiative` | a research project, programme or community, not a single piece of software |
| `ai-model` | a trained model, identified by name and version |

An entry that could fit two kinds gets the kind of what its own main page offers first. The choice of `kind` does not change which facets or features can be filled: all kinds use the same schema.

An entry also has one `segment`. It is the name of the folder that holds its file, and the list is fixed in the schema. There are 24 folders:

- 19 from the old map: `biohacker-os`, `participatory-research`, `phr-aggregator`, `lab-first-commercial`, `consumer-tracker`, `peptide-tracker`, `quantified-self`, `bioage-leaderboard`, `cgm`, `sleep`, `nutrition`, `genomics`, `microbiome`, `neurofeedback`, `aging-clock-library`, `bioinformatics`, `wetlab-eln`, `wearable-infra`, `medical-infra`;
- 5 more: `new`, `register-libraries`, `register-reference-data`, `register-standards`, `register-ai-and-initiatives` (names are a default, Q175).

A segment is a place to file an entry. It is not a claim about the entry.

## 3. Inclusion criteria

There are two ways in, and they have different conditions.

**A. The migration list.** The change itself says that the entries of the old map and every library, database and standard named in the module scans in `docs/ecosystem/` become entries (proposal, "Migration"). It sets no further condition, and this document adds none. In particular, a migration-list entry does not need a page that can be fetched: see the rule on old-map entries below and Q260.

**B. New entries.** The change fixes no criteria for an entry found by a segment task. The criteria below are a default (Q252). A new entry is included when all of these hold:

1. A segment task found it as relevant to the scope of part 1.
2. It has a public page that can be fetched over http or https without an account, so that it can be quoted.

**Both ways.** Every entry, from A or from B, is written under these two rules, which follow from the schema:

- It has one of the seven kinds.
- It is one thing with one name. Two editions under one name are one entry; other names go in `aka`.

Further rules:

- **Inclusion is not endorsement.** There is no threshold of quality, size or popularity.
- **Each entry appears once.** An `id` is unique in the whole dataset, whatever the folder.
- **An entry that has closed or is no longer maintained stays.** Its maintenance facets say what the source states, with evidence. An entry is not deleted because it stopped (Q253).
- **A migration-list entry whose pages cannot be fetched is still written.** This is why the fetchable-page criterion (B, 2) applies to new entries only. As a default, such an entry is kept and not dropped (Q260). It is written with `unknown` values and, where a quotation exists in the old captures, `unverified-legacy` cells. The old captures are AI chat answers (part 4, rule 11). Such an entry may hold no dated evidence at all; part 6 says how it is treated.
- **A feature that has no node in the taxonomy** is not given an invented id. It becomes a question in `docs/QUESTIONS.md`, so that the taxonomy can get a new version.

## 4. Evidence rules

Every value other than `unknown` carries three things, the evidence triple:

- `url`: the page that was read (http or https). For an `unverified-legacy` cell it is the address of a shared AI conversation instead (rule 11);
- `fetched`: the date it was read, as `YYYY-MM-DD`;
- `quote`: a short quotation copied word for word from that page.

This holds for feature cells and for facets. The rules:

1. **Read, then write.** A value is written only from a page fetched on the stated date. It is never written from memory, from the tone of a page, or from what a similar entry does. The one exception is the `unverified-legacy` cell (rule 11).
2. **No evidence, no claim.** If no evidence was read, the value is `unknown`. `unknown` needs nothing and is always allowed.
3. **Silence is not `no`.** `no` means the source states that the feature is absent. A page that does not mention a feature gives `unknown`.
4. **The quotation must carry the claim.** A reader who sees only the quotation should be able to see why the value was chosen. A quotation is never reworded, corrected or completed.
5. **Machines follow the same rule.** No value is written by an AI model without a quotation that a person can check on the page. The `unverified-legacy` cell is the exception: its value and its quotation both come from an AI answer (rule 11), which is why it is not a claim.
6. **Which page.** The entry's own pages come first: site, documentation, repository, licence file. Another public source may be used when the entry's own pages are silent; the `url` shows which source it was (Q254). An AI answer is not a source under this rule; it is allowed only for an `unverified-legacy` cell (rule 11).
7. **Quotation length and language.** A quotation is short: as a default, one or two sentences and at most 300 characters, in the language of the page, not translated. The schema sets no limit; Q175 left this to the method (Q255).
8. **Free-text facets use the words of the source.** `pricing_model`, `target_user`, `privacy_posture`, `ai_use`, `data_types`, `standards_supported` and the maintenance signals have no closed list of values in this version (Q175, Q256).
9. **The licence facet** holds the SPDX identifier or expression where one exists, otherwise the licence name as the source states it. It is quoted like any other value.
10. **The reuse decision does not use the triple.** Its evidence is the module scan that records it: the `scan` path in `docs/ecosystem/` and the `decided` date, with no URL and no quotation (Q175). An entry task copies a decision from a scan; it does not take one.
11. **Legacy cells are quoted from AI answers. This is an exception to rules 1, 5 and 6.** The folder `analysis/sources/` holds two files and nothing else: word-for-word captures of one answer from the Claude chat assistant and one from the ChatGPT chat assistant, both captured on 2026-08-20. `analysis/README.md` says that everything in the old map derives from these two shared conversations, and that licence, pricing, region and status in them are indicative and must be verified per claim. The captures are not pages of the entries. So, for an `unverified-legacy` cell only:
    - the `quote` is a quotation of what an AI model answered about the entry, not of what the entry's own pages say;
    - the `url` is the address of the shared conversation, as given at the top of the capture file;
    - the `fetched` date is the date of the capture, 2026-08-20, not a date on which anyone read a page of the entry;
    - nobody has checked the quotation against the entry.

    This rule comes from `data/landscape/README.md` and Q175 (c), which this document does not change. Whether an AI answer should serve as the triple at all, or whether such cells should be plain `unknown`, is an open question (Q258).

## 5. The value scale

A feature cell has one of five values. Each key in `features` is the id of a feature node in `data/landscape/taxonomy.json`. A feature that is not listed counts as `unknown`.

| Value | Meaning | Needs |
|---|---|---|
| `yes` | the source shows the feature, as the node's inclusion criteria describe | `url`, `fetched`, `quote` |
| `partial` | the source shows part of it; several nodes say what counts as partial | `url`, `fetched`, `quote` |
| `no` | the source states that the feature is absent | `url`, `fetched`, `quote` |
| `unknown` | no evidence was read | nothing |
| `unverified-legacy` | a cell copied from the old matrix and not yet re-verified | `url`, `fetched`, `quote`, and `legacy_value` (`yes` or `no`) |

Notes:

- The scale is not ordered. It is not a score and values are not added up (Q166).
- `unknown` says something about the dataset, not about the entry: nobody has read evidence yet.
- `unverified-legacy` is not a claim. It keeps an old cell visible to the people who maintain the dataset until someone re-verifies it. Its evidence comes from the captures the old cell was built on (`analysis/sources/`, dated 2026-08-20). These are captures of two AI chat answers, not of pages of the entry, so the quotation of a legacy cell is a quotation of an AI answer and its `url` is the address of the shared conversation (part 4, rule 11; Q258). If no quotation can be found there, the cell is `unknown` (Q175). An old "?" cell is plain `unknown`. Legacy cells do not appear as facts on the public page (Q168).
- The facets `code_openness`, `data_openness`, `export` and `api` use the four values `yes`, `partial`, `no` and `unknown`. They never use `unverified-legacy`.
- The other facets have their own values, listed in `data/landscape/README.md`. Every facet is required; one that was not researched is `unknown`.

## 6. How often evidence is re-verified

Evidence goes stale: pages change, software changes, projects close.

- **Cadence: 90 days.** An entry whose newest evidence is older than 90 days is listed for re-verification. This is the spec requirement "Stale evidence is re-verified" and task e1 of the change.
- **An entry with no dated evidence is always due.** An entry can hold no `fetched` date at all: every feature and facet is `unknown`, and `unknown` carries no date. The schema has no date for the entry as a whole. Such an entry has no "newest evidence", so the 90-day rule alone would never list it. As a default, it is listed for re-verification every time the check runs, until at least one value has evidence (Q259). The spec is silent on this case; this is a default of the method, for task e1 and the freshness check to implement or to change. A `reuse_decision` with its `decided` date is not evidence about the entry and does not count here.
- **What a re-verification does.** As a default, it fetches the pages again and re-reads every value of the entry that has evidence, so that all `fetched` dates of the entry move together (Q257). A value that still holds keeps its value and gets the new date and a quotation from the page as it is now. A value that no longer holds is changed, with its new evidence.
- **When the page is gone.** If the source can no longer be fetched and no other page gives the evidence that day, the value goes back to `unknown`. It is not kept on the strength of the old quotation, and an archived copy of the page is not used as evidence (Q257).
- **Every change is recorded.** Each re-verification records what changed in the dataset changelog (`data/landscape/CHANGELOG.md`, which comes with task d4).
- **Re-verifying a legacy cell** means reading a current page and writing `yes`, `partial`, `no` or `unknown` with evidence in its place.

The watch task itself (e1) and the freshness check are not part of this document's task. Until they exist, nothing lists stale entries automatically.

## 7. Limits

Read the dataset with these limits in mind.

1. **A value is what a page said on a date.** It is not a test of the software. A source can be wrong, out of date or optimistic about itself.
2. **Most evidence comes from the entry's own pages.** These are written by the people who make the entry. The dataset does not check their statements against the software.
3. **`unknown` is common and means "not read".** It must not be read as `no`. Counts of `yes` across entries compare how much was read as much as what exists.
4. **`no` is rare by design.** It needs a source that states an absence, and few sources do.
5. **`partial` depends on the node.** Only some taxonomy nodes say what counts as partial. For the others the quotation is the only guide, and two authors may differ.
6. **Quotations are short extracts.** Context is lost. The `url` and the `fetched` date let a reader go back to the page, but the page may have changed since.
7. **The entry list is not complete and not a sample.** It starts from an older map made by this project and from the project's own reuse scans, so it leans towards what the project already knew. The older map was itself seeded by AI output (limit 15). It supports no statement about a whole market.
8. **Legacy cells are older than the cadence, and their source is an AI answer.** Their captures are dated 2026-08-20, which is more than 90 days before the date of this document. An entry that holds only legacy evidence is due for re-verification from the day it is written. The date says when the AI answer was captured; it does not say that the entry's pages were read on that day (part 4, rule 11).
9. **The newest date decides.** The 90-day rule looks at the newest evidence of an entry. If an entry were re-verified only in part, older values could sit beside a fresh one without being listed. The default in part 6 (re-read the whole entry) is there to prevent this.
10. **Language and access.** Only pages that can be fetched without an account are used. Features described only behind a login, in an app or in a paid document stay `unknown`.
11. **The taxonomy shapes what can be seen.** Version 1.0.0 comes from biohack.it's own specifications and the old matrix. A feature with no node cannot be recorded until the taxonomy has a new version.
12. **Free text is not comparable.** Facets in the words of the source cannot be grouped or counted reliably.
13. **Working definitions.** The descriptions of the kinds (part 2) and of the nodes that come only from an old segment name are working definitions and may be sharpened in a later version.
14. **Not a recommendation.** Nothing in the dataset is advice to use or avoid anything, and nothing in it is medical advice. The `reuse_decision` facet is about what biohack.it builds on, for its own reasons.
15. **The old entry list and the legacy cells come from AI output.** The entries of the old map were named by two AI chat answers to one prompt, captured on 2026-08-20 (`analysis/README.md`). An AI answer can name things that do not exist, miss things that do, and state features wrongly. A legacy quotation shows what the model answered, not what is true of the entry. Until a person or a task has fetched a page of an entry, the dataset has no evidence that the entry exists as described. This is why legacy cells are not shown as facts (Q168) and why every old entry needs at least one value with evidence from a fetched page before anything about it is published as a fact.
16. **Entries with no evidence say nothing.** An entry whose values are all `unknown` records only that a name was put on the list. It is listed as due at every check (part 6, Q259).

## 8. How to cite

The dataset is not yet released, and no citation text is fixed. Until then:

- **Licence.** The default taken in the proposal is CC BY 4.0 for `data/landscape/`; code stays under AGPL-3.0. This is a default and is not confirmed (Q165). Quotations from third-party pages are short and are kept as evidence.
- **Citation file.** `CITATION.cff`, the changelog, the dataset licence file and the release procedure come with task d4. This document gives no citation string, so that none is invented before that task.
- **No DOI.** The dataset has no DOI. None is requested, and no announcement is made, without the owner's approval (Q167).
- **What a citation should identify.** Whatever form task d4 fixes, a reader who reuses a value should be able to state the release of the dataset, the taxonomy version (`taxonomy_version` in the entry) and, for a single value, its `url` and `fetched` date. These are in every entry, so a value can always be traced even before a release exists.

## Open questions

Defined by earlier tasks and only referred to here: Q165 (dataset licence), Q166 (no judgement), Q167 (DOI and announcement), Q168 (legacy cells), Q175 (entry schema defaults).

Added by this document, each with the default used above:

| Question | About | Part |
|---|---|---|
| Q251 | working descriptions of the seven kinds | 2 |
| Q252 | inclusion criteria for new entries | 3 |
| Q253 | entries that have closed stay in the dataset | 3 |
| Q254 | which pages count as a source | 4 |
| Q255 | quotation length and language | 4 |
| Q256 | no closed lists for the free-text facets | 4 |
| Q257 | what a re-verification covers, and a source that is gone | 6 |
| Q258 | whether an AI answer may be the evidence of an `unverified-legacy` cell | 4, 5 |
| Q259 | an entry with no dated evidence is always listed as due | 6 |
| Q260 | a migration-list entry whose pages cannot be fetched is kept, not dropped | 3 |

## Checks run for this document (2026-11-29)

Every value name, kind and segment folder used above was checked against the schema.

| Command | Result |
|---|---|
| `grep -o -w -E '"(<the 7 kinds, 24 segment folders and 5 value names, joined with a bar>)"' data/landscape/schema/entry.schema.json \| sort -u \| wc -l` | 36: all 36 names are in the schema |
| scratch Python check: every lower-case name that stands alone in code marks in this document (kinds, folders, values, facets, fields) is looked up as `"<name>"` in the schema text | 59 names, 0 not found |
| same scratch check: every kind, segment and cell value in the schema's three lists is looked up in this document | 7 kinds, 24 segments, 5 values, 0 missing |
| same scratch check: for each Qnnn cited here, count the lines of `docs/QUESTIONS.md` that start with `**Qnnn**` | 1 for each of the 15 questions |
| `grep -c "90 days" openspec/changes/x02-landscape-taxonomy/specs/software-landscape/spec.md` | 1 |
| `ls analysis/sources` | 2 files: `chatgpt-landscape.md`, `claude-landscape.md` |
| `head -8` on each of the two files, and `analysis/README.md` lines 9 to 20 | each file names a shared-conversation address and says it is a verbatim capture of an AI answer, captured 2026-08-20; the README says everything derives from the two conversations |
| `python3 tools/trace/matrix.py --strict` | exit 0, unknown ids: 0 |

The scratch check is not in the repository: no code is part of this task.
