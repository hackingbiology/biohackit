# M07 — open decisions for Fabio (DRAFT)

**Status:** DRAFT, 2026-12-27. Numbering is local to this draft (E1 to E33, grouped by topic and therefore not in numeric order); global Q numbers are given when these are appended to `docs/QUESTIONS.md` (task a3). Each entry has the context, the options and the default this draft takes. Work continues with the default; Fabio may reverse any of them.

Decisions already taken elsewhere and only applied here: Q15 answer of 2026-12-09 (`docs/QUESTIONS.md:647`); Q110 and Q730, jobs table (`docs/QUESTIONS.md:310`, `:581`); Q144, in-app reminders only (`docs/QUESTIONS.md:378`); Q169, a governance record before a model is enabled (`docs/QUESTIONS.md:426`); Q836 to Q842, the demo on the real backend with three personas (`docs/QUESTIONS.md:623-630`); Fabio 2026-12-07, a feature is done only with coherent demo data (`docs/ROADMAP.md:50-53`).

The six that block something: **E1** (licence wording), **E6** (confidence scheme), **E9** (first model), **E13** (demo narration), **E16** (allowance), **E28** (curation session for the demo).

## A. Evipedia and the evidence store

**E1 · Licence wording for Evipedia content.** The main specs say CC BY 4.0 (`openspec/specs/ai-uses-and-attribution/spec.md:36`, `:55`; `openspec/specs/interventions-and-catalog/spec.md:59`; `openspec/project.md:25`, `:74`). Your answer of 2026-12-09 says the content is under the same licence as AI4L, MIT, and may be stored, shown and exported with the attribution rule and the MIT notice (`docs/QUESTIONS.md:647`). The M03 delta still forbids storing review text "until the content licence is confirmed" (`openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:40-46`).
- A. The specs follow your answer: this change rewrites the two requirements of `ai-uses-and-attribution` that name a licence; pages print the licence from the stored source record; a small follow-up delta corrects `interventions-and-catalog` and `project.md`.
- B. Keep "CC BY 4.0" in the specs and treat MIT as the notice only.
- C. Wait for a written statement from Forever Healthy before any review text is stored.
- **Default: A.** No licence name is written in a page; the wording is one stored row. Please confirm, and say whether a written statement from Forever Healthy exists that the source record can cite.

**E2 · Must the transport be MCP?** The roadmap row says "Evipedia MCP" (`docs/ROADMAP.md:34`). The published MCP server is an npm package run over stdio (`docs/ecosystem/integrations.md:34`), and the runtime allows no Node.js process (`openspec/changes/x04-self-contained-runtime/proposal.md:19`).
- A. Plain HTTP to the public endpoints the main spec names, from Python, behind a port that an MCP adapter can join later.
- B. MCP over HTTP to the hosted server, with client code written here.
- C. The npm server as a child process, only on hosted instances that have Node.js.
- **Default: A.** B is added only if the scan (a1) finds data that the public endpoints do not give.

**E3 · Is the evidence source on by default, and is Evipedia text part of exports?** An offline desktop must work with no third-party call (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:114-119`). Your Q15 answer allows export.
- A. Off unless the operator sets the base URL; on for staging and the hosted instance. Exports and the open-data snapshot hold our own records (links, claims, outcomes) and, for Evipedia, the identifiers, addresses, retrieval dates and hashes; the full review text is only in the demo dataset.
- B. As A, and the full review text is also in the open-data snapshot, with attribution.
- C. On by default everywhere.
- **Default: A.** B is a decision for M12, which owns open data.

**E4 · May code link a review to a substance without a person?** M03 lets a submitted name resolve by exact match on a reviewed synonym with no further check (`backend/substances/synonyms.py:95-117`).
- A. The same rule: an exact match on a reviewed synonym of one substance links the review; everything else waits for a curator.
- B. Every link waits for a curator, also an exact match.
- **Default: A.** Reviews about interventions that are not substances (a therapy, a diet, exercise) are kept and shown under "Other interventions" by their own title, with no alert, until a shared catalog of such interventions exists. Is that acceptable?

**E32 · Claims for substances that Evipedia covers.** The main requirement runs "its own AI4L-audited ingestion only for interventions Evipedia does not cover" (`openspec/specs/evidence-layer/spec.md:9-15`). The double column needs claims per outcome also for covered substances (`openspec/specs/dashboards-and-doctor-view/spec.md:54-60`), and an Evipedia review gives a conclusion and a grading, not rows per study.
- A. For a covered substance no search and no own review; claims may be added for the studies that the Evipedia review cites.
- B. For a covered substance no claims at all; the double column works only for uncovered substances.
- C. Claims from any study, covered or not.
- **Default: A.** This reading is written into the modified requirement; please confirm it.

**E19 · Literature source and what may be stored.** The spec names Europe PMC, PubMed and preprints (`openspec/specs/evidence-layer/spec.md:17-18`). No scan has read their terms.
- A. One source, chosen by the scan; study text is fetched for verification and kept as a private snapshot in the data directory, never served or exported; a claim stores only the short quote.
- B. As A, but no snapshot is kept: only its hash and the quote. A later re-check must fetch the text again.
- C. Abstracts are stored and shown, if the terms allow it.
- **Default: A**, changed to B if the terms read in a1 do not allow keeping a copy. Preprints are stored with the mark the source gives them and shown as preprints. Is that wanted?

**E30 · Proposing reviews to Evipedia.** The MCP server has a tool `suggest_review`, which submits to a public form (`docs/ecosystem/integrations.md:34`).
- A. Never called by code. A review written here for an uncovered substance is offered to Forever Healthy by you, as a give-back row.
- B. A curator may press "Suggest to Evipedia" after you approve the feature.
- **Default: A.**

## B. Claims, confidence, outcomes

**E5 · Who checks numbers, and how strict is "accept all"?** R1 asks for a human check of every number (`docs/ROADMAP.md:74`). s01 asks that AI proposals can be accepted in full or rejected in full (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:15-21`). For AI-read lab rows you chose no bulk confirm (Q92, `docs/QUESTIONS.md:274`).
- A. One curator confirms each number against its quote; "Accept all" works only when every number in the block is confirmed; single items may be taken out of a block, never edited.
- B. As A, and a second curator must countersign before a claim is public.
- C. "Accept all" after one acknowledgement for the whole block.
- **Default: A.**

**E6 · The confidence scheme.** The spec asks for "GRADE-inspired weighted factors" (`openspec/specs/evidence-layer/spec.md:24-25`) and gives no factor, weight or level. None may be invented.
- A. You name the source and approve the rows: the factor list, the ratings of each factor with their scores, the weights, the levels with their cut-offs. Until then every claim reads "not determinable", and Evipedia's own grading is shown as written.
- B. No weights: the confidence of a claim is the list of factor ratings a curator gave, shown as words, with no computed level. (This needs a change of the requirement, which says "weighted".)
- C. Adopt the grading rubric of AI4L or Evipedia word for word, if the scan finds one with its weights.
- **Default: A**, with C as the first proposal the scan brings you. Two more points to decide: is confidence graded per claim (one study), as the scenario "confidence is a separate field from effect size" suggests, or per body of evidence (substance and outcome)? Default: per claim. Who is allowed to approve a scheme? Default: you.

**E7 · Outcomes and their biomarker links.** The link is the project's own contribution (`openspec/specs/evidence-layer/spec.md:39-44`) and nothing may be seeded without a source.
- A. A curator writes each outcome and each link with a cited source; another action marks it reviewed; two relations, "same quantity" and "surrogate".
- B. Only "same quantity" links; surrogate outcomes (an event, a score) get no biomarker.
- **Default: A.** Who curates the first links: you, or a named person? Should a model be allowed to propose links (as proposals only) in this change? Default: not in this change.

**E8 · Evidence level of a study, and effects without uncertainty.** The published hierarchy has four levels: controlled trial, observational, N-of-1, anecdote (`openspec/specs/scientific-method-and-evidence/spec.md:19-25`). Literature also has meta-analyses, animal and in-vitro work. Every displayed number must carry its uncertainty or be marked not determinable (`openspec/specs/scientific-method-and-evidence/spec.md:45-51`).
- A. The four levels plus "not classified" for the study; the population kind (human, animal, in vitro) on each claim; the source's own publication types shown as given. An effect whose study reports no interval is shown only with the words "uncertainty not reported by the study" and is left out of ranges and comparisons.
- B. A finer list of study designs, taken from a source you name.
- C. An effect without a reported interval is not shown at all.
- **Default: A.** M06 owns the two requirements cited; this default should be checked against its draft.

**E33 · Showing the dose a study used.** A claim keeps the dose of the study as written (`dose_text`), and the platform "describes, never prescribes" (`openspec/project.md:23`). The informed-decision panel asks for "dose provenance" (`openspec/specs/community-and-social/spec.md:23`), and posology is tagged human-derived or animal-derived (`openspec/specs/interventions-and-catalog/spec.md:61-67`).
- A. Shown in the detail of a claim, as written, under the words "Dose used in the study, not a recommendation", next to the population kind of the claim. Never parsed, never compared with a user's dose by this module.
- B. Stored, shown to curators only.
- C. Not stored.
- **Default: A.** Any check of a user's own dose stays with the safety module (M08).

**E10 · What is a material change, and who is alerted?** The requirement says "materially changes" and "significant new evidence" (`openspec/specs/evidence-layer/spec.md:46-51`) and gives no rule.
- A. Material: a review is added or withdrawn, its conclusion, grading or list of citations changes, a claim is approved or retracted, a confidence level changes. Not material: other text changes. Alerted: users with an active protocol that names the substance. In the app only.
- B. As A, but only changes that point the unfavourable way alert (a retracted favourable claim, an approved unfavourable claim, a changed conclusion).
- C. As A, and users with a paused protocol are alerted too.
- **Default: A.** No numeric rule is used in any option.

**E27 · Who is a curator, and what happens when a curator's account is erased?** M03 uses the staff flag for its review pages (`backend/substances/views.py:36-42`). M03 also treats a synonym as unreviewed once its reviewer's account is erased (Q123, `docs/QUESTIONS.md:336`).
- A. A curator is a staff user or a member of a group "evidence curators". An approval whose curator was erased no longer counts; the claim or link goes to a re-approval list. Curator names are not shown on public pages.
- B. As A, but an approval stays valid after erasure: the date is kept, the person is not.
- C. Curators are named publicly on each claim.
- **Default: A**, to stay with Q123. Note the cost: one erasure can take many claims off the public pages until someone re-approves them.

## C. AI gateway

**E9 · Which model first, and may a self-hosted instance use any model?** No model has a governance record (`docs/research/model-governance/README.md:3`). Q75 and Q169 are open. LingSante is not to be enabled.
- A. You name one model and one way of running it (owned hardware, rented, hosted); task a4 writes its record; you decide. Until then every AI surface is "not configured" and the demo uses recorded texts. A self-hosted operator can run only models in the register.
- B. As A, and a self-hosted operator may run a model without a record by setting an explicit switch; the label then says "this model has no published governance record".
- C. Records for several candidate models are written now, in parallel, before any decision.
- **Default: A** for the project's instances and **B** for self-hosted ones, because the software is AGPL and an operator can change the code anyway; the label keeps it honest. Please name the first model.

**E11 · How strict is the number check?** Digits are easy to refuse. Number words are not: some are everyday words, and Chinese numerals are parts of common words.
- A. Strict: refuse every digit and every entry of a per-language list; accept that some harmless drafts are sent back for correction or rejected; keep the lists small and tested; add the checklist item "no quantity in words".
- B. Digits only by code; number words only by the audit checklist.
- **Default: A** for English and Italian; for Chinese the list holds only forms that can only be a quantity, and the rest is left to the checklist. A surface is offered in a language only when its list exists.

**E12 · AI4L texts and the number of rounds.** The earlier scan read only AI4L's README and decided "learn-from only" (`docs/ecosystem/integrations.md:18-25`). The requirement asks for AI4L's cycle "against the QA checklist".
- A. If the scan finds the prompts and the checklist as files: use them word for word at a pinned commit, with the MIT notice, for the evidence-review surface; our additions in a separate file. Narration surfaces use our own checklist. The largest number of rounds is the one AI4L's texts state, if they state one; otherwise you set it.
- B. Write our own texts after reading AI4L's, and name AI4L as the method.
- **Default: A.** Should the audit be done by the same model as the draft, or by another one? Default: the same, with a setting for another.

**E14 · Consent.** s01 asks that the user is told what leaves the machine (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:41-42`).
- A. Consent per user, for the provider and model now configured, off until given, withdrawable; a new provider or model asks again. What is sent: names of analytes and catalog substances, statuses in words, the purpose of a marker, tokens. Never: values, dates, account or profile data, or any text the user typed (a protocol title, a note, a laboratory name).
- B. Consent once for "AI explanations", whatever the provider.
- C. No consent screen, because no value is sent.
- **Default: A.** Who gives the legal reading of this flow is open (Q171, `docs/QUESTIONS.md:428`).

**E15 · Who sees a personal AI text?** Profiles and measurements are public by default (`openspec/project.md:19`).
- A. Only its owner; not on the public profile, not in open data; in the user's own export.
- B. Public by default like the data it describes, with the label.
- C. The owner chooses per text.
- **Default: A.** The requirement for the lab explanation is written in `ai-uses-and-attribution`, because that capability is in the scope of this module; tell us if you want it moved to `biomarkers-and-labs`.

**E16 · Allowance.** The project spec wants a visible monthly allowance with "a generous balance" and quotes another service's "3" and "10" only as its example (`docs/hackingbiology-project-spec.md:335`); Q19 fixed no amount (`docs/QUESTIONS.md:33`).
- A. You set, for the hosted instance, the monthly allowance and the cost of each surface. The code has no default: without the two settings the personal surfaces stay "not configured". The month is the calendar month in UTC. A rejected or failed generation is refunded.
- B. No allowance while only a local model is used on a desktop instance (an explicit setting "no limit").
- **Default: A**, with B as a setting for self-hosted instances. Please give the amounts.

**E21 · Local model and user endpoint in the browser.** s01 requires them, called from the browser (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:41-56`; Q28, Q32).
- A. Built last (task j3): the cycle and the number check run in the browser too; the text is kept in the browser only and is not stored on the server.
- B. As A, but the accepted text is stored on the server like any other, so that it is there on another device.
- C. Not built; a local model is used by configuring the server of a self-hosted instance.
- **Default: C until you decide**, because A and B need a second implementation of the pipeline in TypeScript. Which do you want?

**E31 · How long are AI records kept, and may staff read them?** A generation stores what was sent, every draft and every audit result.
- A. Kept until the owner deletes the text or the account. Staff and curators cannot read personal generations; they can read those of public-content surfaces, for audit.
- B. Drafts and audit results of personal generations are deleted after a set time; only the accepted text and its label stay.
- C. Staff may read personal generations to improve the checks.
- **Default: A.**

## D. Map, attribution, upstream

**E17 · Shape of the AI surfaces map.** The scenario allows three AI surfaces and a test fixes three rows (`backend/tests/test_ai_surfaces_map.py:40-46`). This change adds surfaces of the same three kinds. Q43 and Q44 are open (`docs/QUESTIONS.md:135-139`).
- A. Three kinds, one row per surface, a third table for third-party content that may be AI-generated upstream, the live state of the instance on the page, the attribution register linked from the page and published on `/ecosystem`.
- B. Keep three rows and describe the concrete surfaces in their text.
- **Default: A.**

**E18 · Who tells Forever Healthy, and when?** The requirement asks that upstreams are notified (`openspec/specs/ai-uses-and-attribution/spec.md:71-77`); agents contact nobody (`docs/ecosystem/GIVEBACK.md:3`).
- A. A register row per upstream reads "not notified" until you record a date. You tell Forever Healthy before reviews are shown on a public instance.
- B. Reviews may be shown on staging before any notification; the notification is needed before the public beta.
- **Default: B.**

## E. Pages and wording

**E22 · Status colour of a lab explanation.** s01 fixes four colours and that code computes the status (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:23-34`); it does not say from what.
- A. Grey: no result can be compared with any range. Red: a result is outside a stored safety threshold. Yellow: none is red and one is outside its laboratory reference range or its displayable optimal range. Green: every comparable result is inside every range that applies.
- B. As A, but outside the optimal range alone stays green, with a sentence.
- C. No colour on a lab report; the verdict shape is left to the dashboards (M09).
- **Default: A.** The rule uses only statuses that `backend/core/result_ranges.py` already computes; it adds no threshold.

**E23 · A text whose data changed.** s01: the verdict "says the setup changed and offers regeneration" (`openspec/changes/s01-spec-discovery/specs/ai-uses-and-attribution/spec.md:36-39`).
- A. The earlier text is behind a disclosure, with its date; the page shows the facts as sentences built by code and the offer to write a new text.
- B. The earlier text stays in view with a notice above it.
- C. The earlier text is removed.
- **Default: A.**

**E25 · Languages.** Pages fall back to English until M13 (Q86).
- A. The AI label, the consent text, the third-party label and the "not configured" sentences are written in English, Italian and Chinese now; everything else falls back. An AI text is generated per language; Evipedia text and outcome names stay English.
- B. Everything falls back to English until M13.
- **Default: A.** Who reviews the Chinese wording of the consent text?

**E26 · Are evidence pages public?** The substance catalog needs sign-in today (`backend/substances/views.py:77-78`); public protocols have routes without sign-in (`backend/biohackit/api_urls.py:20`).
- A. Evidence pages and their read routes need no sign-in, with a rate limit at the default of the existing scopes (`backend/biohackit/settings.py:252-267`).
- B. Sign-in needed.
- **Default: A.**

**E24 · When does the sync run, and other limits.** No scheduler exists; jobs are queued by code (`docs/jobs.md:12-26`).
- A. A sync runs only when staff ask for it or the command is run; the hosted instance runs the command from its own scheduler. Time limits of a provider call and of a fetch are settings without a default and must be set when the feature is configured.
- B. A setting gives an interval; each finished sync queues the next one.
- **Default: A**, with the setting of B present and unset. Please give the interval for the hosted instance when you want one.

**E29 · A FHIR form for evidence records?** Contracts must state a FHIR or OMOP mapping or "none" (`docs/CONTRACTS.md:118-131`). The repository maps only lab results and drug exposures.
- A. `x-mapping: none` for every schema of this module now; the scan reads the FHIR R4 pages for evidence and citations and proposes a mapping as a later task.
- B. The mapping is part of this change, and an export of claims in that form is built.
- **Default: A.**

## F. Demo and scope

**E13 · Where do the recorded AI texts of the demo come from?** The demo must show AI narration (`openspec/changes/x05-product-walkthrough/proposal.md:9`), and no model is enabled.
- A. Until a model is decided: the texts are written during development by the model that the implementing agent runs on, stored as recorded generations, and labelled on screen "Recorded example. Written during development by <model>; not produced by this instance."
- B. Wait: the demo shows only the not-configured state until a model has a decided record, then one real run of the pipeline is recorded. The feature counts as not done until then.
- C. A person writes the example texts; the label says "example written by a person" and the AI label is not shown.
- **Default: A now, replaced by a real recorded run after E9.** The label is truthful in each case. Does A agree with your reading of Q169?

**E28 · A curation session for the demo.** Claim-level features (counts, effect sizes, the biomarker link, the claim alert, the summary) can be shown only with claims that a person has checked.
- A. An agent prepares, for the persona substances, draft claims with their quotes and one outcome link with its source; you or a person you name approve or reject them on staging in one session; the approved rows are exported to the demo dataset.
- B. The demo shows only review-level evidence; the claim-level features stay "not done" in the demo check.
- C. Example claims about an invented substance. Not offered: it breaks the one-timeline rule and could be read as real evidence.
- **Default: A.** Who is the curator? One of the three personas (default: the n-of-1 researcher) is given the curator role in the demo so that the curation pages can be shown; is that acceptable on a public demo that is reset every night?

**E20 · Claims Validator: when?** s01 specifies it (`openspec/changes/s01-spec-discovery/specs/evidence-layer/spec.md:3-30`); the project spec places it in phase 2 (`docs/hackingbiology-project-spec.md:254-256`).
- A. Last task group of this change, started only when approved claims exist and a provider is enabled.
- B. Its own change after M07.
- **Default: A.** Its demo record would be a check of an example page that belongs to the project, never a real vendor's page.
