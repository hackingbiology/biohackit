## MODIFIED Requirements

### Requirement: Evipedia as the primary evidence source
The system SHALL use Forever Healthy's Evipedia knowledgebase as its primary source of intervention evidence reviews (via `ai-uses-and-attribution`), and SHALL run its own AI4L-audited ingestion only for interventions Evipedia does not cover. For a substance with a linked Evipedia review that is not withdrawn, the system SHALL show the conclusion and the grading of that review as Evipedia wrote them, SHALL NOT write a review of its own, and SHALL refuse a literature search run of its own. It MAY add structured claims for the studies that the Evipedia review cites.

#### Scenario: Base on Evipedia, extend where absent
- **WHEN** evidence for an intervention is needed
- **THEN** the platform first uses the Evipedia review (conclusion, grading, PMIDs), attributed to Forever Healthy
- **AND** it runs its own AI4L-audited ingestion only where Evipedia has no coverage

#### Scenario: Own search is refused for a covered substance
- **WHEN** a curator starts a literature search run for a substance that has a linked Evipedia review that is not withdrawn
- **THEN** the run is refused and the answer names the review
- **AND** no review text of the platform's own is created for that substance

#### Scenario: Claims for the studies an Evipedia review cites
- **WHEN** a curator starts a run over the citations of the current version of a linked Evipedia review
- **THEN** the study set of the run is exactly the citations of that version
- **AND** the conclusion and the grading shown for the substance stay those of Evipedia

### Requirement: Structured evidence claims
The system SHALL ingest literature (Europe PMC / PubMed / preprints) and extract, in batch, `EvidenceClaim` records of intervention × outcome × study. A claim SHALL name one intervention, one outcome and one study, SHALL carry a direction, and SHALL stay a draft or a proposal until a curator approves it. Only approved claims SHALL be shown, counted or exported. An approved claim SHALL NOT be edited: a correction SHALL be a retraction with a reason and a new claim.

#### Scenario: Batch extraction offline
- **WHEN** literature is ingested
- **THEN** claims are extracted in batch offline, not in an interactive request

#### Scenario: A draft claim is not shown
- **WHEN** a claim is a draft or belongs to a pending proposal
- **THEN** no public route returns it
- **AND** no summary counts it

#### Scenario: A correction is a retraction and a new claim
- **WHEN** a curator finds an error in an approved claim
- **THEN** the claim is retracted with a reason and a date, and a new claim is written
- **AND** the retracted claim stays stored and is no longer shown or counted

### Requirement: Confidence separate from effect size
The system SHALL grade confidence with GRADE-inspired weighted factors and report effect size separately, in the outcome's native units. The factors, their ratings and scores, the weights, the levels and their cut-offs SHALL be stored rows of a confidence scheme, each with a cited source; a scheme SHALL be used only after it is approved, and the system SHALL seed none. The level of a claim SHALL be computed by deterministic code from a curator's factor ratings, and SHALL read "not determinable", with the reason, when no approved scheme exists, a factor is not rated, or a weight, score or cut-off is missing. A grading given by an external review SHALL be stored and shown in the source's own words and SHALL NOT be converted to a level of the scheme. An effect size SHALL be stored only as a number read from the study, in the unit the study reports; the system SHALL NOT derive a percentage from absolute values. An effect size whose study reports no uncertainty SHALL be shown only together with the words that the uncertainty was not reported, and SHALL be left out of ranges and comparisons (see `scientific-method-and-evidence`).

#### Scenario: No percentages from absolutes
- **WHEN** an effect size is stored
- **THEN** it is in native units, not a percentage derived from absolute values
- **AND** confidence is a separate field from effect size

#### Scenario: No approved scheme, no level
- **WHEN** a claim is shown and no confidence scheme is approved
- **THEN** its confidence reads "not determinable" with the reason
- **AND** its effect size, if it has one, is still shown in its own field

#### Scenario: Same ratings, same level
- **WHEN** the same factor ratings are graded twice under the same approved scheme
- **THEN** both results are the same level
- **AND** the level is written by code, never typed by a person or produced by a model

#### Scenario: Scheme rows need a source
- **WHEN** a factor, a rating score, a weight or a level cut-off is entered without a cited source
- **THEN** it is refused
- **AND** a new installation holds no scheme until one is entered

#### Scenario: External grading is shown as written
- **WHEN** an Evipedia review carries a grading
- **THEN** the page shows that grading in Evipedia's words, with attribution
- **AND** no level of the platform's scheme is derived from it

#### Scenario: Effect without uncertainty is marked
- **WHEN** an approved claim has an effect size and its study reports no interval
- **THEN** the value is shown together with the words "uncertainty not reported by the study"
- **AND** it is left out of the range of reported effects and of the comparison with observed biomarkers

### Requirement: Directional evidence with study counts
The system SHALL record directional evidence with explicit counts of favourable, null, and unfavourable studies. The counts SHALL be computed by code from approved claims when they are read. They SHALL be given separately for human, animal and in-vitro studies and per evidence level, and SHALL NOT be added across them. The system SHALL NOT compute a pooled or average effect: it SHALL list the reported effects, and MAY give the lowest and the highest only among claims that share effect kind, unit and population kind.

#### Scenario: The nulls are counted
- **WHEN** evidence for a compound is summarised
- **THEN** favourable/null/unfavourable counts are all shown

#### Scenario: A direction without studies is still shown
- **WHEN** an outcome has approved claims and none of them has one of the three directions
- **THEN** that direction is shown with its count
- **AND** it is not left out of the summary

#### Scenario: Animal studies are counted apart
- **WHEN** approved claims for an outcome come from human studies and from animal studies
- **THEN** the summary gives one set of counts for human studies and another for animal studies
- **AND** no figure adds the two

#### Scenario: No pooled effect
- **WHEN** several approved claims report an effect for the same outcome
- **THEN** each effect is listed with its study
- **AND** no mean or pooled value is shown, and a lowest-to-highest range appears only when the claims share effect kind, unit and population kind

### Requirement: Outcome↔Biomarker link
The system SHALL map outcomes to biomarkers so literature predictions can be compared with observed cohort biomarkers. A link SHALL tie one outcome to one LOINC-coded biomarker, SHALL carry a cited source and a relation, either same quantity or surrogate, and SHALL be used only after a curator has reviewed it; the system SHALL seed none. A link proposed by a model SHALL stay a proposal until a curator approves it. For each reviewed same-quantity link the system SHALL expose, per substance, the counts by direction and the reported effects in the biomarker's unit; a surrogate link SHALL expose directions only. Effects reported in another unit SHALL be listed apart and SHALL NOT be converted.

#### Scenario: Enables the double column
- **WHEN** an outcome maps to a biomarker
- **THEN** the dashboard double-column can align literature and cohort (see `dashboards-and-doctor-view`)

#### Scenario: Unreviewed link is not used
- **WHEN** a link has no reviewer
- **THEN** no public route returns it
- **AND** the comparison route gives nothing for it

#### Scenario: Link without a source is refused
- **WHEN** a curator saves a link between an outcome and a biomarker without a cited source
- **THEN** the link is refused and the message names the missing source

#### Scenario: Predictions for a linked biomarker
- **WHEN** the comparison route is read for a substance that has approved claims on an outcome with a reviewed same-quantity link
- **THEN** the answer gives the LOINC code and the unit of the biomarker, the counts by direction and population kind, and the reported effects with their claim identifiers
- **AND** an effect reported in another unit is listed apart and is not converted

#### Scenario: Surrogate link gives directions only
- **WHEN** the comparison route is read for an outcome whose reviewed link is a surrogate
- **THEN** the answer gives the counts by direction
- **AND** it gives no effect size for comparison with the biomarker

### Requirement: Alerts on evidence change
The system SHALL alert users when evidence for a compound they use materially changes. A material change SHALL be a stored event of one of these kinds: a review is added, its conclusion changes, its grading changes, its list of citations changes, it is withdrawn, a claim is approved, a claim is retracted, a confidence level changes. No numeric threshold SHALL decide whether a change is material. An affected user SHALL be one with an active protocol that has an intervention whose name resolves to the substance of the event by exact match on a reviewed synonym. An alert SHALL be shown in the app, once per user and event, and SHALL NOT be sent by push or e-mail until a separate change adds such a channel with its own consent (Q144).

#### Scenario: New unfavourable evidence
- **WHEN** significant new evidence lands for an active compound
- **THEN** affected users are alerted

#### Scenario: A changed conclusion alerts the users of the substance
- **WHEN** a sync stores a new version of a linked review whose conclusion differs from the version before
- **THEN** one event is stored for the substance
- **AND** each user with an active protocol that names the substance gets one alert, which links to both versions

#### Scenario: A change outside conclusion, grading and citations alerts nobody
- **WHEN** a new version of a review differs from the version before only outside its conclusion, its grading and its citations
- **THEN** the version is stored
- **AND** no alert is created

#### Scenario: An approved unfavourable claim is named as such
- **WHEN** a curator approves a claim whose direction is unfavourable for a substance in a user's active protocol
- **THEN** the user's alert says that a study with an unfavourable result was added and links to the claim

#### Scenario: An unresolved name gets no alert
- **WHEN** an active protocol has an intervention whose name does not resolve to exactly one substance
- **THEN** no alert is created for that intervention
- **AND** no substance is guessed for it

#### Scenario: A draft or paused protocol gets no alert
- **WHEN** an event is stored for a substance named only in a user's draft or paused protocol
- **THEN** that user gets no alert

#### Scenario: Evidence alert stays in the app
- **WHEN** an alert is created
- **THEN** it appears in the user's list of alerts
- **AND** no push notification and no e-mail is sent

## ADDED Requirements

### Requirement: Evidence source is optional and read in the background
The system SHALL read the evidence source only in a background job or a command, never while a page or an API route answers, and SHALL work without it: with no source configured every page SHALL show the stored records, or say plainly that no evidence source is configured. Requests to the source SHALL follow the rules of the demo crawler (`product-walkthrough`, "The demo crawler is polite and its snapshots are traceable"): a generic user agent that carries no project or personal contact, `robots.txt` checked per host, at least one second between requests to a host. The application SHALL start no process other than its own to read the source.

#### Scenario: Page reads the local copy
- **WHEN** a visitor opens an evidence page
- **THEN** the data come from the local database
- **AND** no request is made to the evidence source

#### Scenario: No evidence source configured
- **WHEN** the instance has no evidence source set and holds no stored review
- **THEN** the evidence pages say that no evidence source is configured
- **AND** every other feature works as before

#### Scenario: A failed sync changes nothing
- **WHEN** the source cannot be reached, or its listing could not be read completely
- **THEN** the stored reviews stay as they were and no review is marked withdrawn
- **AND** the run is recorded as failed with its error

#### Scenario: Sync run twice
- **WHEN** the sync job runs twice on an unchanged source
- **THEN** the second run creates no version, no link, no synonym candidate and no event

#### Scenario: Source path disallowed by robots
- **WHEN** the `robots.txt` of the source disallows a path that the sync would request
- **THEN** the path is not requested and the skip is recorded with the run
- **AND** two requests to the source are never closer than one second

### Requirement: Reviews are stored as fetched, in immutable versions
The system SHALL store each review as fetched, with its address, its retrieval time and a hash of its content, and SHALL store a changed review as a new version; a stored version SHALL NOT be changed or deleted. A review that a completely read listing no longer holds SHALL be marked withdrawn and kept.

#### Scenario: Unchanged review, no new version
- **WHEN** a sync fetches a review whose content hash equals that of the current version
- **THEN** no version is created
- **AND** only the time of the last check changes

#### Scenario: Changed review, new version
- **WHEN** a sync fetches a review whose content differs from the current version
- **THEN** a new version with the next number is stored
- **AND** the earlier version can still be read by its number

#### Scenario: A stored version cannot be changed
- **WHEN** code tries to update or delete a stored review version
- **THEN** the attempt is refused with an error

#### Scenario: Withdrawn review is kept
- **WHEN** a completely read listing no longer holds a stored review
- **THEN** the review is marked withdrawn with the date and its versions are kept
- **AND** pages show it as withdrawn by its publisher

### Requirement: Evipedia content always carries its attribution
Wherever content of an Evipedia review is shown or exported, the system SHALL give with it Evipedia as the source, the address or identifier of the review, the retrieval date and the licence notice, all taken from the stored source record and not from text written in a page. A review that its source marks as generated with AI, or about which the source says nothing, SHALL carry a sentence saying that it is third-party content that may have been generated with AI by its publisher. No number SHALL be read by code from a review text into a claim, a range or any other field.

#### Scenario: Attribution on every review shown
- **WHEN** a review card or a full review is shown
- **THEN** the source name, the review address, the retrieval date and the licence notice are visible with it
- **AND** they are the values of the stored source record

#### Scenario: Attribution in every answer
- **WHEN** an API route or an export returns content of a review
- **THEN** the same object holds the source name, the review address, the retrieval time and the licence

#### Scenario: Upstream AI origin is said
- **WHEN** the stored record of a review says that it was generated with AI, or does not say how it was produced
- **THEN** the page says that the review is third-party content that may have been generated with AI by its publisher

#### Scenario: No number is read from a review text
- **WHEN** a stored review text contains numbers
- **THEN** no claim, range, threshold or other field is filled from them by code

### Requirement: A review is linked to a substance only through a reviewed name
The system SHALL link a review to a catalog substance only when its title or one of its alternate names matches exactly, after case and whitespace normalisation, a reviewed synonym, and all such matches point to one substance (the rule of `interventions-and-catalog`, "Synonyms carry provenance and resolve only by exact match"). Any other review SHALL wait as ambiguous in a queue for curators and SHALL NOT be shown under any substance. Alternate names of a linked review SHALL enter the synonym table as unreviewed candidates with the review identifier and the retrieval date as source.

#### Scenario: Exact reviewed name links the review
- **WHEN** the title of a fetched review equals a reviewed synonym of exactly one substance
- **THEN** the review is linked to that substance and the link records the synonym that matched

#### Scenario: Anything else waits for a curator
- **WHEN** no reviewed synonym matches the names of a review, or the names match several substances
- **THEN** the link is ambiguous and is listed in the curator queue with its candidates
- **AND** the review is shown under no substance

#### Scenario: A curator decides, nothing is preselected
- **WHEN** a curator opens an ambiguous link
- **THEN** no substance is preselected, and the curator can confirm one substance, reject the link, or mark the review as not about a catalog substance
- **AND** the decision stores the curator and the time

#### Scenario: Alternate names become unreviewed candidates
- **WHEN** a review is linked to a substance
- **THEN** each of its alternate names that is not yet stored is added as an unreviewed synonym with the review identifier and the retrieval date as source
- **AND** it resolves no submitted name until a reviewer approves it

#### Scenario: A link whose synonym lost its review returns to the queue
- **WHEN** the synonym behind a link is no longer reviewed, or now matches several substances
- **THEN** the link is ambiguous again after the next sync

### Requirement: Numbers in a claim are read from quoted source text and confirmed by a person
Every number of a claim (effect value, interval bounds, number of participants) SHALL be read by deterministic code from a quote that occurs word for word in the stored text of the study, and the claim SHALL be approved only after a named curator has confirmed each number against the quote. A model MAY point at spans of the study text and label them; it SHALL NOT supply a number. A quote that is not found in the stored text, or a number that is not found in its quote, SHALL block approval. A value written in a form the parser does not accept SHALL NOT be stored; the claim MAY then be approved with its direction and its quote only.

#### Scenario: Span not in the study text
- **WHEN** a proposal gives a quote that does not occur word for word in the stored text of the study
- **THEN** the item is marked as not verified
- **AND** it cannot be approved

#### Scenario: The stored number is the one code read
- **WHEN** a quote is found in the stored text
- **THEN** each stored number of the claim is the one the parser read from the quote, with the place where it was found
- **AND** a number that appears only in the answer of a model is never stored

#### Scenario: A curator confirms each number
- **WHEN** a claim has numbers
- **THEN** approval is refused until a curator has confirmed each of them against the quote
- **AND** the approval stores the curator and the time

#### Scenario: A claim typed by a curator passes the same check
- **WHEN** a curator writes a claim by hand with a quote and numbers
- **THEN** the same code check runs, and a number that is not in the quote blocks approval

#### Scenario: A value the parser does not accept is not stored
- **WHEN** a quote states a value as a range, with a thousands separator, or in words
- **THEN** no effect value is stored for the claim
- **AND** the claim can still be approved with its direction and its quote

### Requirement: Claim proposals are one block per study
Claims proposed by the extraction surface for one study SHALL be shown to a curator as one block, with the study text and the proposed spans. The curator SHALL be able to reject the whole block at any time, and to accept it as a whole once every number in it has been verified by code and confirmed by the curator; the curator MAY take single items out before accepting. A proposed item SHALL NOT be edited, and nothing SHALL be applied before the curator accepts (see `ai-uses-and-attribution`, "AI proposals are offered as a block").

#### Scenario: Whole block rejected
- **WHEN** a curator rejects a block
- **THEN** no claim is created from it
- **AND** the block and the decision stay stored

#### Scenario: Whole block accepted only with every number confirmed
- **WHEN** a curator accepts a block in which a number is not verified or not confirmed
- **THEN** the request is refused and names the items
- **AND** when every number is verified and confirmed, one approved claim is created per remaining item, marked as coming from an AI proposal

#### Scenario: An item taken out is not applied
- **WHEN** a curator takes an item out of a block and then accepts the block
- **THEN** no claim is created for that item

### Requirement: Studies carry a fetched record and an evidence level, claims a population kind
The system SHALL store for each study its bibliographic record as fetched from the literature source, with the source and the retrieval time, and SHALL let a curator set its evidence level, one of the levels of the published hierarchy (controlled trial, observational, N-of-1, anecdote; see `scientific-method-and-evidence`) or "not classified". Each claim SHALL name the population kind of the result it reports: human, animal or in vitro. A claim SHALL NOT be approved while its study is not classified or while it has no population kind. The text a claim is verified against SHALL be kept as a private snapshot, never served and never exported.

#### Scenario: Study added by its identifier
- **WHEN** a curator adds a study by its identifier
- **THEN** its record is fetched from the literature source and stored with the source and the retrieval time
- **AND** when no literature source is configured the request is refused with a plain message

#### Scenario: Unclassified study blocks approval
- **WHEN** a curator approves a claim whose study has the level "not classified", or a claim that has no population kind
- **THEN** the approval is refused and says what is missing

#### Scenario: Level and population are shown with each claim
- **WHEN** an approved claim is shown
- **THEN** the evidence level of its study and its own population kind are shown with it

#### Scenario: Study text is not served
- **WHEN** any route or export is read
- **THEN** it returns the quote of a claim and never the stored text snapshot of the study

### Requirement: Own literature runs are queued, resumable and screened
A literature search SHALL run as a background job. Its query SHALL be built by code from the name of the substance and its reviewed synonyms and SHALL be stored with the run. Its results SHALL be candidates that a curator includes or excludes, with a reason for an exclusion, before any extraction. Running the job of a run again SHALL NOT duplicate studies or candidates.

#### Scenario: The query of a run is stored
- **WHEN** a search run is started for a substance
- **THEN** the exact query sent to the literature source is stored with the run
- **AND** no model takes part in choosing the studies

#### Scenario: Run executed twice
- **WHEN** the job of a run is executed a second time
- **THEN** the studies and the candidates are the same as after the first execution

#### Scenario: Excluded study is not extracted
- **WHEN** a curator excludes a candidate with a reason
- **THEN** no extraction is requested for it
- **AND** the reason stays stored

### Requirement: Own reviews follow the Evipedia structure and are written around approved claims
For a substance without Evipedia coverage the system SHALL be able to produce a review of its own with the audited generation of `ai-uses-and-attribution`. The review SHALL be written only around approved claims, SHALL be stored in the same structure as an Evipedia review (conclusion, grading text, risk-benefit, ordered citations, dates), SHALL be labelled as generated with AI, and SHALL become public only when a curator publishes it. Every number and every citation in it SHALL be inserted by code from the approved claims. When an Evipedia review is later linked to the substance, the Evipedia review SHALL be shown first and the own review SHALL be kept and marked as superseded.

#### Scenario: No approved claims, no own review
- **WHEN** a curator asks for a review of a substance that has no approved claim
- **THEN** the request is refused with a plain message

#### Scenario: Own review is published by a curator
- **WHEN** a draft review has passed its audit
- **THEN** it is not public until a curator publishes it
- **AND** the published version names the model that wrote it and the time of publication

#### Scenario: Citations of an own review come from the claims
- **WHEN** an own review is published
- **THEN** its ordered citations are the studies of the approved claims it was written from, inserted by code

#### Scenario: Evipedia review supersedes an own review
- **WHEN** an Evipedia review is linked to a substance that has a published own review
- **THEN** the Evipedia review is shown first
- **AND** the own review is kept and marked as superseded

### Requirement: Public evidence pages
The system SHALL give any visitor the static pages `/evidence`, `/evidence/substance` and `/evidence/review`, which read the public evidence routes only and have no route with a parameter. `/evidence/substance` SHALL show, for one substance: the linked reviews with conclusion, grading, review dates and attribution; per outcome the counts by direction with human, animal and in-vitro studies apart, the confidence level or "not determinable", and the linked biomarker with its LOINC code; per claim its study, direction, effect in the study's unit with its uncertainty or the words that none was reported, evidence level and quote; the last material changes; and a link to the declared limits of the data. `/evidence/review` SHALL show a stored review as text, never as raw HTML, with its ordered citations and its stored versions. The pages SHALL compute, round, convert or invent no value, SHALL say in plain words when nothing is stored, when the source is not configured and when a call fails, and SHALL meet WCAG 2.2 AA at 320, 375 and 768 px. Text taken from a source SHALL be marked with its language.

#### Scenario: Substance evidence page shows review, counts and sources
- **WHEN** a visitor opens the evidence page of a substance that has a linked review and approved claims
- **THEN** the page shows the review card with its attribution, the counts of favourable, null and unfavourable studies per outcome with human and animal studies apart, and each claim with its study and quote
- **AND** every number on the page is shown as the API returned it

#### Scenario: Substance without structured claims
- **WHEN** a substance has a linked review and no approved claim
- **THEN** the page shows the review and says that no structured claims are stored yet
- **AND** it shows no empty counts as if they were findings

#### Scenario: Full review is shown as text with its citations
- **WHEN** a visitor opens a stored review
- **THEN** its text is rendered as text blocks, its citations are an ordered list, and the attribution is shown above and below the text
- **AND** an earlier version, when chosen, is shown with a notice that it is not the current one

#### Scenario: Evidence pages say what is missing
- **WHEN** nothing is stored, the evidence source is not configured, or a call fails
- **THEN** the page says so in plain words in one status message
- **AND** no placeholder value is shown

### Requirement: Evidence alerts page
The system SHALL give a signed-in user the static page `/evidence/alerts`, which lists the user's own open alerts, newest first, each with what changed, the substance, the protocol and intervention that made it relevant, and links to the evidence it refers to, and lets the user mark an alert as seen or dismiss it. The number of open alerts SHALL be shown next to the link to the page.

#### Scenario: Alert list shows what changed and why it concerns the user
- **WHEN** a signed-in user with an open alert opens the page
- **THEN** the alert names the kind of change, the substance, and the protocol and intervention of the user
- **AND** it links to the substance evidence page

#### Scenario: Dismissed alert leaves the list
- **WHEN** the user dismisses an alert
- **THEN** it is no longer listed among the open alerts and the count goes down by one
- **AND** another user's alerts are never listed

### Requirement: Curation pages for curators
The system SHALL give a curator static pages under `/evidence/curation` for: the state of the evidence source and a request for a sync; the queue of ambiguous review links; outcomes and their biomarker links; studies and claims, with the code check of the numbers shown next to the quote; literature runs and their candidates; and proposal blocks. No choice SHALL be preselected, an approval SHALL be offered only when its conditions are met, a rejection or retraction SHALL need a confirm step, and a user who is not a curator SHALL see one plain sentence and no list. The pages SHALL seed or invent no record and SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: A claim is approved only after its numbers are confirmed
- **WHEN** a curator writes a claim with a quote and asks for the check
- **THEN** each number the code read is shown next to the quote, with a control to confirm it
- **AND** "Approve" is offered only when every number is confirmed and the study is classified

#### Scenario: A user who is not a curator sees no curation list
- **WHEN** a signed-in user who is not a curator opens a curation page
- **THEN** the page shows one sentence saying that it is for curators
- **AND** no queue, claim or proposal is shown

#### Scenario: A curation action that fails changes nothing
- **WHEN** a curation request is refused or fails
- **THEN** the page says so in one status message, to which focus moves
- **AND** it says that nothing was changed

### Requirement: Evidence records in the demo are real and attributed
The demo dataset SHALL hold evidence records only for substances of the protocols of the three demo personas. The records SHALL be written by a command from stored rows and never typed: reviews as fetched, with address, retrieval date and hash; studies as fetched; claims and outcome↔biomarker links only if a human curator approved them. No evidence value SHALL be invented for the demo, and a feature whose records need a human approval that has not happened SHALL count as not shown. The file SHALL refer to an analyte by its LOINC code only and SHALL hold no name or other content of the LOINC table.

#### Scenario: Demo evidence record without provenance
- **WHEN** the demo evidence file holds a review without address, retrieval date and hash, or a claim without study identifier, quote and approval
- **THEN** the demo check fails and names the record

#### Scenario: Demo evidence outside the personas
- **WHEN** a demo evidence record names a substance that is in no persona protocol
- **THEN** the demo check fails and names the record

#### Scenario: Demo evidence file written twice
- **WHEN** the export command runs twice on the same stored rows
- **THEN** it writes byte-identical files

#### Scenario: Demo evidence file with a LOINC name
- **WHEN** the demo evidence file holds the name of an analyte, or any other text of the LOINC table, next to a LOINC code
- **THEN** the demo check fails and names the record
