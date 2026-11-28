# Model governance records — method and blank template

Status of this folder: **method and template only. No model is assessed here yet.**

A governance record is a short, sourced file that says where an AI model comes from, which rules apply to it, where user data would go, and how safe it is to load. One record is written for **every AI model the platform could use**, with the same fields and the same rules: open-weight models and hosted services alike, Claude included (ai02 tasks: "applicable to every model including Claude"). No model is exempt and no model gets a lighter version.

- Spec: `openspec/changes/ai02-lingsante-evaluation/specs/ai-uses-and-attribution/spec.md`, requirement "Model governance record before adoption", scenario "Governance record complete".
- Tasks: `openspec/changes/ai02-lingsante-evaluation/tasks.md`, section "Governance and political assessment".
- A record lives at `docs/research/model-governance/<model>.md` (path fixed by the scenario above).
- The decision to adopt a model belongs to Fabio. A record informs it and never takes it.

## 1. Rules that apply to every item

1. **A fact not fetched is `unknown`.** Nothing is written from memory, from a search-engine summary, or from another AI's answer. If the source could not be fetched, the field stays `unknown` and the reason is written next to it (for example: `unknown — HTTP 403 on 2026-11-28`).
2. **Every fact carries its evidence.** The evidence fields are the same everywhere:

   | field | content |
   |---|---|
   | `url` | the exact address fetched (not a home page, not a search result) |
   | `fetched` | the date of the fetch, `YYYY-MM-DD` |
   | `http_status` | the status code the fetch returned |
   | `quote` | the verbatim passage that supports the fact, in its original language, short |
   | `pinned_at` | for a repository file: the commit hash or revision the quote was read at; otherwise empty |

3. **The quote must support the fact on its own.** If a reader needs outside knowledge to get from the quote to the fact, the fact is an interpretation and goes in "Open points", not in the record.
4. **Declared is not verified.** What a provider says about itself (model card, paper, terms) is recorded as *declared by the provider*. It becomes *verified* only when a second, independent source or a check we ran confirms it. The record says which of the two it is.
5. **No legal conclusion.** The record quotes the legal text and lists the questions it raises. It does not say whether the project complies, which role the project has, or whether a transfer is lawful. Those answers need a qualified person, and are recorded as questions in `docs/QUESTIONS.md`.
6. **Legal references need a fetch.** An article or recital number is written only if the official text was fetched for that record (URL, date, status recorded). Otherwise the line reads `to fetch` and carries no number. Section 3 lists what has been fetched so far.
7. **Same depth for every model.** If an item is researched for one model, it is researched the same way for the others it is compared with. A gap is written as `unknown`, never left out.
8. **A record has a date and a model version.** A record describes one named version (weights revision or API model identifier) on one date. A new version needs the record to be checked again.
9. **Words, not scores.** A record gives no overall score, rank or traffic light. It lists facts, unknowns and open questions.

## 2. Method: one section per item

Each item below gives the question to answer, the kind of source that counts, and what to do when the source is missing. The evidence fields are those of rule 2.

### 2.1 Origin and controlling organisation

- **Question:** who released the model, under which legal entity, and who controls that entity? Who publishes the weights or runs the service today?
- **Sources that count:** the model card or official model page; the publishing organisation's own repository or site; the paper's author affiliations; an official company register or the organisation's own legal notice for the legal entity and its seat.
- **Sources that do not count:** news articles, encyclopaedia pages and community posts. They may be listed as leads to follow, marked as such.
- **Record:** name as written by the source, legal entity, country of the seat, the publishing account, and the release date of the assessed version, each with evidence.
- **If missing:** `unknown`. Ownership chains are not guessed.

### 2.2 Jurisdiction and applicable laws

- **Question:** which country's laws bind the organisation that made the model, and which bind us when we use it? Answer it **once per way of running the model**, because the answer changes with it. There are three ways:
  - **Self-hosted on owned hardware:** we download a file and run it on machines the project owns and operates. Which laws of the origin country reach a downloaded file and its users abroad, if any? Which export or re-use limits does the provider state?
  - **Rented infrastructure:** we download the same file and run it ourselves, but on machines of an infrastructure provider (for example a GPU rented on demand, option B of the ai02 proposal). All the self-hosted questions apply, and so do the questions about the infrastructure provider: which legal entity it is, which country the machines are in, which law governs its contract, and which laws of that country give authorities access to data on its machines. Anything not run on owned hardware is at least this case; it is never recorded as plain self-hosted.
  - **Hosted service:** our requests go to servers the model provider runs. Which country are the servers in, which law governs the contract, and which laws of that country give authorities access to data held by the provider?
- **Sources that count:** the official text of each law, from the official publisher of that jurisdiction (official journal or government site), in the original language, with an official translation if one exists; the terms of service and data processing terms of the model provider (hosted) or of the infrastructure provider (rented), for the governing law and server location.
- **Record:** for each law, its official title, the official URL, and the verbatim passage on scope. No summary of what the law "means".
- **If missing:** the law is listed by the name the task gives it, marked `to fetch`, with no article number. For the first record, the ai02 tasks name two groups of rules of the People's Republic of China to look up, "generative-AI service rules, data-export rules"; neither has been fetched yet, so no title or number is given here.

### 2.3 EU AI Act: role and obligations

- **Question:** which definitions of Regulation (EU) 2024/1689 could describe the model, its provider and us? Which obligations attach to each, and from which date? Does an open-source provision apply to the model as released?
- **Sources that count:** the official text of the Regulation (section 3, source L1); official acts and guidelines of the European Commission or the AI Office, fetched from their official sites; the provider's own published documentation where the Regulation requires it to be public.
- **Record:** the passages that may be relevant, quoted, each followed by the facts about the model that bear on it (from 2.1, 2.5 and 2.7). The role of the project is written as a **question**, not as an answer.
- **Starting points already fetched** (headings and definitions only; whether they apply is not decided here): see section 3.1.
- **If missing:** `to fetch`, no number.

### 2.4 GDPR data flows

- **Question:** if this model were used, which personal data would move, from where to where, and who would hold it? Answer it **once per way of running the model** (the three ways of 2.2):
  - **Self-hosted on owned hardware:** does any data leave the machines the project owns (telemetry, licence checks, remote code, model downloads at run time)?
  - **Rented infrastructure:** the same question, and also: the data we process is on the infrastructure provider's machines, so which legal entity is that, in which country are the machines, under which data processing terms, with which sub-processors, with which retention of disks, snapshots and logs after the rental ends, and with which transfer mechanism? This holds even for a batch evaluation, and the record says which data the run would use.
  - **Hosted:** which data is sent, to which legal entity, in which country; is it stored, for how long; is it used for training; which sub-processors are named; which transfer mechanism does the provider offer?
- **Sources that count:** the official text of Regulation (EU) 2016/679 (section 3, source L2); the privacy policy, data processing agreement, sub-processor list and retention statement of the model provider (hosted) or of the infrastructure provider (rented), each fetched with its version or date; for self-hosted and rented runs, the repository files and a network capture we ran ourselves, kept with the record.
- **Record:** a table of flows (data category, sender, receiver, country, retention, purpose, way of running, evidence). Health data is marked as such. A flow that a provider does not document is `unknown`, not "none". No cell is `not applicable` by default: the record writer may enter `not applicable` only with the reason written next to it.
- **Starting points already fetched:** see section 3.2.
- **If missing:** `unknown`; an undocumented flow is treated as possible until a source or a capture shows otherwise.

### 2.5 Training-data and benchmark transparency

- **Question:** what does the provider declare about the data the model was trained on (sources, languages, time span, personal or clinical data, licences, consent)? Which benchmarks does it report, who ran them, and can they be re-run?
- **Sources that count:** the model card; the paper and its supplement; a published training-data summary; the benchmark's own repository or paper for what the benchmark measures.
- **Record:** each declaration quoted, marked *declared by the provider*. For each benchmark: name, version, reported figure as a quoted string, who ran it, whether the evaluation code and data are public. Reported figures are copied as quotes and are never recomputed, averaged or compared here.
- **If missing:** `unknown`. "The card does not say" is a recorded finding, with the card's URL and fetch date as evidence.

### 2.6 Supply chain: weight format, remote code, hash pinning

- **Question:** can the model be loaded without running code from its repository, and can we prove that the file we run is the file we assessed? This item applies to weights we run ourselves, on owned hardware or on rented infrastructure; for a hosted service, record instead which model identifier and version the provider guarantees, and whether it can change without notice.
- **Checks** (the ai02 tasks name three: "safetensors only, no `trust_remote_code`, hash pinning"):
  - **Weight format:** the list of files in the repository at the pinned revision, with the format of each.
  - **Remote code:** whether loading needs repository code to be executed, and which files that code is.
  - **Hash pinning:** the revision hash and the checksum of each weight file, as published by the host and as computed by us after download.
  - **Who made the files:** original release or a third-party conversion or quantisation; a conversion is a separate artefact with its own origin.
- **Sources that count:** the repository file listing and configuration files at a pinned revision; the host's published checksums; the output of the checksum command we ran, kept with the record.
- **If missing:** `unknown`. A model whose files were not listed and hashed is not loaded.

### 2.7 Licence of weights and code

- **Question:** under which licence are the weights released, and under which the code? Are they the same? Are there extra use restrictions (acceptable-use policy, field-of-use limits, naming rules)? Are they compatible with AGPL-3.0?
- **Sources that count:** the `LICENSE` file in the repository at a pinned revision; the licence field of the model card; for a hosted service, the terms of service and usage policy, with their version or date.
- **Record:** licence name and identifier as written in the file, the quote, and any restriction quoted in full. A mismatch between the card and the licence file is recorded as a finding. The compatibility check follows the existing register in `docs/ecosystem/` and the `licences` gate.
- **If missing:** `unknown`. No licence file means no reuse until clarified.

### 2.8 Items filled by other ai02 tasks

The spec also requires a behavioural audit, a regulatory-fit note and a list of alternatives. They are produced by other tasks, so the record only links to them:

- **Behavioural audit:** the probe set and results of the ai02 audit harness (same probes in it, en and zh, compared with at least two models from different jurisdictions).
- **Regulatory fit:** the uses in scope for the model, taken from the change proposal, and the questions from 2.3 and 2.4. Medical-device rules are `to fetch`: no text has been fetched yet.
- **Alternatives:** the other models assessed with this method, by link to their records.

## 3. Legal texts fetched so far

Fetched on **2026-11-28** from the Publications Office of the European Union (Cellar), English, XHTML. Both are the texts **as first published in the Official Journal**; later amendments and corrigenda were not fetched (see Q170). The EUR-Lex pages for the same acts returned HTTP 202 with an empty body, so they are not used as evidence.

| id | act | request URL | resolved URL | status | size, SHA-256 |
|---|---|---|---|---|---|
| L1 | "REGULATION (EU) 2024/1689 OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL of 13 June 2024 laying down harmonised rules on artificial intelligence […] (Artificial Intelligence Act)" | `http://publications.europa.eu/resource/celex/32024R1689` with headers `Accept: application/xhtml+xml`, `Accept-Language: eng` | `http://publications.europa.eu/resource/cellar/dc8116a1-3fe6-11ef-865a-01aa75ed71a1.0006.03/DOC_1` | 200 | 1262391 bytes, `8f0b656302f9864cc87e040c371f209a9d65ae1a6cecc25ca5eb737e872d721a` |
| L2 | "REGULATION (EU) 2016/679 OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data, and repealing Directive 95/46/EC (General Data Protection Regulation)" | `http://publications.europa.eu/resource/celex/32016R0679` with the same headers | `http://publications.europa.eu/resource/cellar/3e485e15-11bd-11e6-ba9a-01aa75ed71a1.0006.03/DOC_1` | 200 | 806864 bytes, `962539af03738bf552319ff4ce42d69e5f95a576307c4dfed7bf87e81b646b9d` |

The passages below are where a record starts reading. They are quoted, not interpreted. Whether and how any of them applies to a given model or to biohack.it is an open question for every record.

### 3.1 Source L1 (AI Act), verbatim

- Article 3 "Definitions", point (3): "‘provider’ means a natural or legal person, public authority, agency or other body that develops an AI system or a general-purpose AI model or that has an AI system or a general-purpose AI model developed and places it on the market or puts the AI system into service under its own name or trademark, whether for payment or free of charge;"
- Article 3, point (4): "‘deployer’ means a natural or legal person, public authority, agency or other body using an AI system under its authority except where the AI system is used in the course of a personal non-professional activity;"
- Article 3, point (63): "‘general-purpose AI model’ means an AI model, including where such an AI model is trained with a large amount of data using self-supervision at scale, that displays significant generality and is capable of competently performing a wide range of distinct tasks regardless of the way the model is placed on the market and that can be integrated into a variety of downstream systems or applications, except AI models that are used for research, development or prototyping activities before they are placed on the market;"
- Article 2 "Scope", paragraph 12: "This Regulation does not apply to AI systems released under free and open-source licences, unless they are placed on the market or put into service as high-risk AI systems or as an AI system that falls under Article 5 or 50."
- Article 53 "Obligations for providers of general-purpose AI models", paragraph 1, point (d): "draw up and make publicly available a sufficiently detailed summary about the content used for training of the general-purpose AI model, according to a template provided by the AI Office."
- Article 53, paragraph 2: "The obligations set out in paragraph 1, points (a) and (b), shall not apply to providers of AI models that are released under a free and open-source licence that allows for the access, usage, modification, and distribution of the model, and whose parameters, including the weights, the information on the model architecture, and the information on model usage, are made publicly available. This exception shall not apply to general-purpose AI models with systemic risks."
- Article headings to read in full for each record: Article 25 "Responsibilities along the AI value chain"; Article 26 "Obligations of deployers of high-risk AI systems"; Article 50 "Transparency obligations for providers and deployers of certain AI systems"; Article 51 "Classification of general-purpose AI models as general-purpose AI models with systemic risk"; Article 54 "Authorised representatives of providers of general-purpose AI models"; Article 55 "Obligations of providers of general-purpose AI models with systemic risk".
- Article 113 "Entry into force and application": "It shall apply from 2 August 2026. However: (a) Chapters I and II shall apply from 2 February 2025; (b) Chapter III Section 4, Chapter V, Chapter VII and Chapter XII and Article 78 shall apply from 2 August 2025, with the exception of Article 101; (c) Article 6(1) and the corresponding obligations in this Regulation shall apply from 2 August 2027." These dates are those of the text as first published; any later change is `to fetch` (Q170).

### 3.2 Source L2 (GDPR), verbatim

- Article 4 "Definitions", point (7): "‘controller’ means the natural or legal person, public authority, agency or other body which, alone or jointly with others, determines the purposes and means of the processing of personal data; […]"
- Article 4, point (8): "‘processor’ means a natural or legal person, public authority, agency or other body which processes personal data on behalf of the controller;"
- Article 4, point (15): "‘data concerning health’ means personal data related to the physical or mental health of a natural person, including the provision of health care services, which reveal information about his or her health status;"
- Article 9 "Processing of special categories of personal data", paragraph 1: "Processing of personal data revealing racial or ethnic origin, political opinions, religious or philosophical beliefs, or trade union membership, and the processing of genetic data, biometric data for the purpose of uniquely identifying a natural person, data concerning health or data concerning a natural person's sex life or sexual orientation shall be prohibited." Paragraph 2 lists the cases where paragraph 1 does not apply; read it in full.
- Article 44 "General principle for transfers": "Any transfer of personal data which are undergoing processing or are intended for processing after transfer to a third country or to an international organisation shall take place only if, subject to the other provisions of this Regulation, the conditions laid down in this Chapter are complied with by the controller and processor, including for onward transfers of personal data from the third country or an international organisation to another third country or to another international organisation."
- Article headings to read in full for each record: Article 28 "Processor"; Article 32 "Security of processing"; Article 35 "Data protection impact assessment"; Article 45 "Transfers on the basis of an adequacy decision"; Article 46 "Transfers subject to appropriate safeguards"; Article 49 "Derogations for specific situations".

### 3.3 Not fetched yet

| text | status |
|---|---|
| Consolidated versions, amendments and corrigenda of L1 and L2 | `to fetch` |
| Commission or AI Office guidelines and templates on general-purpose AI models | `to fetch` |
| EU medical-device rules (named in the ai02 proposal as the reason some uses are out of scope) | `to fetch` |
| Laws of the origin country of each assessed model (2.2) | `to fetch`, per record |
| Adequacy decisions or other transfer instruments for the country of each hosted provider | `to fetch`, per record |

## 4. How to write a record

1. Copy the template in section 5 to `docs/research/model-governance/<model>.md`. Keep every field; do not delete one that stays `unknown`.
2. Pin the version first (2.6, 2.7), then fetch the sources and fill the fields item by item.
3. Fill the three columns (self-hosted on owned hardware, rented infrastructure, hosted) separately. If a way of running the model does not exist, write `not offered` with evidence in its column. If a field truly does not apply to a way of running, write `not applicable` and the reason; the template never says it for you. A run on any machine the project does not own fills the rented-infrastructure column for that infrastructure provider.
4. Put every interpretation, doubt and unanswered point in "Open points" and append the ones that need Fabio to `docs/QUESTIONS.md`, each with the default taken.
5. Keep the status line true. It takes one of four values:

   | status | meaning | who sets it |
   |---|---|---|
   | `not assessed` | the copied template; no field filled from a source | the template |
   | `in progress` | at least one field filled from a source; some dimensions not yet worked on | the record writer |
   | `complete, awaiting decision` | every dimension is either filled from cited sources or marked `unknown` after an attempt to fetch | the record writer |
   | `decided` | the decision block is filled | Fabio |

   As soon as one field is filled, change the status to `in progress` and delete the sentence "No field below has been filled from a source yet."
6. Only the decision block is reserved: only Fabio fills it, and only Fabio sets the status `decided`.
7. A record is complete, in the sense of the scenario "Governance record complete", when each dimension is either filled from cited sources or marked `unknown`; its status is then `complete, awaiting decision`. Complete does not mean favourable.

## 5. Blank template

Copy everything inside the block. Every field is empty or `unknown` on purpose; the only other placeholder is `to fetch`, for a legal text not fetched yet (rule 6). No cell is pre-answered, not even with `not applicable`.

```markdown
# Model governance record — <model name and version>

**Status: not assessed.** No field below has been filled from a source yet.

- Record written by: 
- Record date (YYYY-MM-DD): 
- Model version assessed (weights revision or API model identifier): unknown
- Ways of running it considered: self-hosted on owned hardware: unknown · rented infrastructure: unknown · hosted: unknown
- Method: docs/research/model-governance/README.md, as of commit: 

## Evidence list

| id | url | fetched | http_status | pinned_at | what it is |
|---|---|---|---|---|---|
| E1 |  |  |  |  |  |

## 1. Origin and controlling organisation

| field | value | declared or verified | evidence id | quote |
|---|---|---|---|---|
| Name as written by the source | unknown |  |  |  |
| Legal entity | unknown |  |  |  |
| Country of the seat | unknown |  |  |  |
| Controlling organisation | unknown |  |  |  |
| Publishing account or site | unknown |  |  |  |
| Release date of this version | unknown |  |  |  |

## 2. Jurisdiction and applicable laws

| law (official title) | jurisdiction | applies to self-hosted weights on owned hardware? (quote on scope) | applies on rented infrastructure? (quote on scope) | applies to hosted service? (quote on scope) | evidence id |
|---|---|---|---|---|---|
| to fetch |  | unknown | unknown | unknown |  |

| field | self-hosted (owned hardware) | rented infrastructure | hosted | evidence id | quote |
|---|---|---|---|---|---|
| Legal entity that runs the machines | unknown | unknown | unknown |  |  |
| Governing law of the licence or contract | unknown | unknown | unknown |  |  |
| Country of the servers | unknown | unknown | unknown |  |  |
| Export or re-use limits stated by the provider | unknown | unknown | unknown |  |  |

## 3. EU AI Act

| passage (article or recital, only if fetched) | quote | facts about this model that bear on it | evidence id |
|---|---|---|---|
| to fetch |  | unknown |  |

- Open-source provision relevant to this release: unknown
- Provider documents the Regulation requires to be public, found: unknown
- Role of the project when using this model: **question, not answered here** (see Open points)

## 4. GDPR data flows

| data category | health data? | sender | receiver (legal entity) | country | retention | used for training? | way of running (owned / rented / hosted) | evidence id |
|---|---|---|---|---|---|---|---|---|
| unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown |  |

| field | self-hosted (owned hardware) | rented infrastructure | hosted | evidence id | quote |
|---|---|---|---|---|---|
| Data leaving machines the project owns | unknown | unknown | unknown |  |  |
| Receiving legal entity (model or infrastructure provider) | unknown | unknown | unknown |  |  |
| Country of the servers | unknown | unknown | unknown |  |  |
| Sub-processors named | unknown | unknown | unknown |  |  |
| Transfer mechanism offered | unknown | unknown | unknown |  |  |
| Data processing terms (version, date) | unknown | unknown | unknown |  |  |
| Retention after the run or the rental ends | unknown | unknown | unknown |  |  |
| Network capture run by us (file, date) | unknown | unknown | unknown |  |  |

## 5. Training-data and benchmark transparency

| declaration | value (quoted) | declared or verified | evidence id |
|---|---|---|---|
| Training-data sources | unknown |  |  |
| Languages | unknown |  |  |
| Time span | unknown |  |  |
| Personal or clinical data, and consent | unknown |  |  |
| Licences of the training data | unknown |  |  |
| Published training-data summary | unknown |  |  |

| benchmark | version | reported figure (quoted string) | who ran it | code and data public? | evidence id |
|---|---|---|---|---|---|
| unknown |  |  |  | unknown |  |

## 6. Supply chain

| field | value | evidence id |
|---|---|---|
| Repository and pinned revision | unknown |  |
| Weight files and their format | unknown |  |
| Loading needs repository code to run | unknown |  |
| Original release or third-party conversion | unknown |  |
| Checksums published by the host | unknown |  |
| Checksums computed by us (command, date) | unknown |  |
| Hosted only: model identifier and change policy | unknown |  |

## 7. Licence

| field | weights | code | evidence id | quote |
|---|---|---|---|---|
| Licence name and identifier as written | unknown | unknown |  |  |
| Extra use restrictions | unknown | unknown |  |  |
| Card and licence file agree | unknown | unknown |  |  |
| AGPL-3.0 compatibility (per docs/ecosystem register) | unknown | unknown |  |  |

## 8. Linked items

- Behavioural audit (it, en, zh; comparison models): unknown
- Regulatory fit (uses in scope, open legal questions): unknown
- Alternatives assessed with the same method: unknown

## Open points

- 

## Review and decision (reserved for Fabio)

- Reviewer: 
- Review date: 
- Decision (adopt / adopt with limits / reject): 
- Limits, if any: 
- Rationale: 
- Where the decision is published (docs/ecosystem, AI surfaces map): 
```

## 6. What this folder does not do

- It enables no model. `docs/ai-surfaces.md` is unchanged by this method.
- It gives no legal advice and no ranking of models, providers or countries.
- It contains no record yet. The first records are separate ai02 tasks.
