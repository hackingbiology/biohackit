## MODIFIED Requirements

### Requirement: Published AI surfaces map — "what is AI, what is NOT AI"
The system SHALL maintain and publish a canonical map of every surface where AI is used and every surface where it is deliberately not, so a reader can trust the numbers. AI surfaces SHALL be of three kinds only: extraction, narration and evidence-review generation. The map SHALL have one row per concrete surface, with its identifier and its kind, and SHALL agree with the registry of surfaces in the code in both directions. It SHALL also list, apart from the platform's own surfaces, third-party content shown by the platform that may have been generated with AI by its publisher. The published page SHALL show, for the instance that serves it, which surfaces are enabled and with which model.

#### Scenario: The numbers are not AI
- **WHEN** a user views a computed value (safety threshold, index, sex/age percentile, trend, schedule)
- **THEN** the AI surfaces map documents these as deterministic and reproducible, not AI-generated
- **AND** only extraction, narration, and evidence-review generation are marked as AI surfaces

#### Scenario: Surface in the code but not on the map
- **WHEN** the code registers a surface that the map does not list, or the map lists as built a surface that the code does not register
- **THEN** the test suite fails and names the surface

#### Scenario: A fourth kind is refused
- **WHEN** a surface is registered with a kind other than extraction, narration or evidence-review generation
- **THEN** the registration fails with an error

#### Scenario: Third-party AI content is listed apart
- **WHEN** the platform shows reviews taken from Evipedia
- **THEN** the map lists them as third-party content that may have been generated with AI by its publisher
- **AND** they are not counted among the platform's own AI surfaces

#### Scenario: Live state of the instance
- **WHEN** a visitor opens the map on an instance
- **THEN** each AI surface shows whether it is enabled on that instance
- **AND** an enabled surface shows the name and the origin of its model

### Requirement: AI4L as the framework for AI-generated reviews and evidence queries
The system SHALL use Forever Healthy's **AI4L** audit-based-prompting framework for any AI-generated evidence review or evidence data query, rather than ad-hoc prompting. Every other AI text of the platform (narration, summaries, explanations) SHALL be produced by the same cycle: a draft; an audit of the draft against a versioned checklist, answered item by item; a correction when an item fails; for at most a configured number of rounds. A draft that still fails SHALL be rejected and never shown. Templates and checklists SHALL be files identified by a hash that is stored with each generation, and for evidence reviews the texts of AI4L SHALL be used at a pinned version with its licence notice. "Cached and reproducible" SHALL mean that the same input always shows the same stored text and that the stored record is enough to run the generation again; it SHALL NOT be read as a promise that a model returns the same words twice.

#### Scenario: Audited generation, not single-shot
- **WHEN** the platform generates or refreshes an evidence review, or answers an evidence query with AI
- **THEN** it runs the AI4L create → audit → correct cycle against the QA checklist, restricted to trusted scientific sources
- **AND** outputs are cached and reproducible, and the LLM never writes numbers into constrained fields (see `interventions-and-catalog`, `biomarkers-and-labs`)

#### Scenario: Narration uses the same cycle
- **WHEN** a narration text is generated
- **THEN** it is drafted, audited against the checklist of its surface, and corrected when an item fails
- **AND** a text that did not pass an audit is never shown

#### Scenario: A draft that keeps failing is rejected
- **WHEN** the audit still fails after the configured number of rounds
- **THEN** the generation is stored as rejected, with the items that failed
- **AND** the page shows the facts as sentences built by code, with no AI text

#### Scenario: An audit answer that cannot be read counts as failed
- **WHEN** the answer of an audit does not give a pass or a fail for every item of the checklist
- **THEN** the round counts as failed

#### Scenario: Same input shows the same stored text
- **WHEN** a text is read again for an input that did not change
- **THEN** the stored text is returned
- **AND** no model is called

#### Scenario: The model sees only what code gives it
- **WHEN** a generation runs
- **THEN** the model receives only the facts built by code or, for extraction, the stored text of one study
- **AND** it has no tool and no access to the network

### Requirement: AI4L output conforms to the project's strict normalization
The system SHALL ensure AI4L-generated reviews and evidence queries conform to biohack.it's strict data normalization — analytes coded to LOINC/UCUM, substances resolved to RxNorm/ATC/PubChem/UNII, outcomes mapped to biomarkers — rather than free-text entities. The system SHALL achieve this with its own databases: a generation SHALL receive the entities it may mention as a closed list built by code from the catalog, and a draft that names a catalog substance or analyte outside that list SHALL be refused by code. An entity that a model names in free text during extraction SHALL be resolved by code through the reviewed synonym table and the analyte registry, and SHALL be marked ambiguous and queued when it does not resolve to exactly one entry.

> DECISION: of the two options left open in the main spec, (b) is taken: the prompting uses biohack.it's databases. Option (a), extending AI4L itself to use LOINC, UCUM and the substance vocabularies, is offered upstream through the give-back register and is not built here.

#### Scenario: Generated review is normalized
- **WHEN** AI4L produces or refreshes a review, or answers an evidence query
- **THEN** its interventions, analytes and outcomes are resolved to the project's coded vocabularies (see `interventions-and-catalog`, `biomarkers-and-labs`)
- **AND** non-resolvable entities are marked ambiguous for review, never left as silent free text

#### Scenario: A draft names an entity it was not given
- **WHEN** a draft contains the name of a catalog substance or analyte that was not in the list it was given
- **THEN** the draft is refused by code
- **AND** it is corrected, or the generation is rejected

#### Scenario: An extracted name that does not resolve is queued
- **WHEN** an extraction proposal names an intervention that does not match a reviewed synonym of exactly one substance
- **THEN** the item is marked ambiguous and waits for a curator
- **AND** no claim is created with that name until a curator has decided

### Requirement: Integrate the Evipedia knowledgebase, attributed
The system SHALL integrate Forever Healthy's **Evipedia** as an external evidence knowledgebase, read through its public endpoints (`/reviews.json`, `/search.json`, `/{slug}.md`, `/{slug}.meta.json`) or its MCP server (`mcp.evipedia.ai`), without needing any process other than the application's own. It SHALL attribute Forever Healthy wherever Evipedia content is surfaced or exported, by giving Evipedia as the source, the address or identifier of the review, the retrieval date and the licence notice recorded for the source. The licence shown SHALL be the one stored with the source record (Fabio's answer to Q15 of 2026-12-09: the same licence as AI4L, MIT), never a licence name written in a page.

#### Scenario: Review retrieved and attributed
- **WHEN** an intervention has an Evipedia review
- **THEN** the platform can retrieve its conclusion, metadata (alternate names, PMIDs), and full review via the Evipedia MCP or JSON/MD endpoints
- **AND** any surfaced Evipedia content carries visible attribution to Forever Healthy, with the licence notice recorded for the source

#### Scenario: Evipedia is read from the application's own process
- **WHEN** the application reads Evipedia
- **THEN** it does so from its own process
- **AND** no Node.js process and no other service is started

#### Scenario: The licence shown comes from the source record
- **WHEN** the licence recorded for the Evipedia source is changed
- **THEN** every page and every export shows the new text
- **AND** no code change is needed for it

### Requirement: Previous-work and license register
The system SHALL maintain a register of reused prior work with its license and attribution, and SHALL keep every integration compatible with the project's AGPL-3.0 license. For each reused work the register SHALL hold the licence as fetched, the notice text that the licence asks for, word for word and with its source, and the places in the product where the notice is shown. The register SHALL be published on the Ecosystem page and linked from the AI surfaces map.

#### Scenario: License recorded before reuse
- **WHEN** a component or dataset is reused — Evipedia (licence as recorded for its source), AI4L (MIT), `get-based` (AGPL), LOINC / UCUM / RxNorm / ATC / PubChem / UNII
- **THEN** its license and required attribution are recorded and shown
- **AND** any license incompatibility is flagged before integration proceeds

#### Scenario: Public trust artifact
- **WHEN** a physician or researcher asks "can I trust these numbers?"
- **THEN** the published AI surfaces map + attribution register answers where AI runs, where it does not, and whose vetted knowledge is reused

#### Scenario: Register row without a notice or a place
- **WHEN** a reused work is in the register without its notice text, or without a place where the notice is shown
- **THEN** the test suite fails and names the work

### Requirement: Notify upstreams of their inclusion
The system SHALL notify each upstream project whose work is included or built upon, so biohack.it acts as a **connector** of others' data effort rather than a silent consumer. The system SHALL keep a register with one row per included upstream and its state, "not notified" or "notified" with the date. No code and no agent SHALL send a notification: it is made by the owner, or with the owner's approval, and is then recorded.

#### Scenario: Upstream is told, credited, and given back
- **WHEN** a component or dataset is included (e.g. Evipedia, get-based)
- **THEN** its maintainers are notified of the inclusion and credited
- **AND** contributions back (e.g. LOINC mapping upstream) are offered where they help

#### Scenario: Included upstream without a row
- **WHEN** an ecosystem scan records a work as adopted or reused and the notification register has no row for it
- **THEN** the test suite fails and names the work

#### Scenario: Nothing is sent by the software
- **WHEN** a work is included
- **THEN** no message is sent to its maintainers by any code or agent
- **AND** its row reads "not notified" until the owner records a notification

## ADDED Requirements

### Requirement: One gateway for every model call
Every call to an AI model SHALL be made by the AI gateway, for a surface that is registered in code. A request for a surface that is not registered SHALL be refused. No other part of the code SHALL call a model endpoint.

#### Scenario: Unregistered surface is refused
- **WHEN** code asks the gateway for a text of a surface that is not in the registry
- **THEN** the request is refused with an error
- **AND** no model is called

#### Scenario: Model call outside the gateway
- **WHEN** code outside the gateway's provider adapters opens a connection to a model endpoint
- **THEN** a gate test fails and names the file

### Requirement: AI text contains no number that code did not insert
The gateway SHALL send a model no measured value, bound, count or date, and no text that a user typed (a protocol title, a note, the name of a laboratory): each SHALL be replaced by a token before sending, and code SHALL put the stored text of each token into the accepted draft. Deterministic code SHALL refuse a draft that holds an unknown token, a digit outside the tokens and the names it was given, or an entry of the number-word list of its language. A surface SHALL be offered in a language only when its template, its checklist and its number-word list exist for that language.

#### Scenario: A measured value is never sent
- **WHEN** the context of a generation is built for a user's lab report
- **THEN** it holds analyte names, statuses in words and tokens
- **AND** it holds no digit of any measured value, bound or date

#### Scenario: Text typed by a user is never sent
- **WHEN** the facts of a generation include a protocol title, a note or a laboratory name that a user typed
- **THEN** the context sent holds a token in its place
- **AND** the typed text appears only in the text that code builds for the user

#### Scenario: Digit in a draft
- **WHEN** a draft contains a digit that is not part of a token or of a name given in the facts
- **THEN** the draft is refused
- **AND** it is corrected, or the generation is rejected

#### Scenario: Number word in a draft
- **WHEN** a draft contains an entry of the number-word list of its language
- **THEN** the draft is refused

#### Scenario: A name with a digit passes only when it was given
- **WHEN** a draft contains a name with a digit in it
- **THEN** the draft passes only if exactly that name was in the facts

#### Scenario: The number shown is the stored one
- **WHEN** an accepted text is shown
- **THEN** each number in it is the exact stored text of its token
- **AND** the model wrote none of them

### Requirement: Every AI text is labelled where it is shown
Wherever a text written by AI is shown, the system SHALL show with it, as text and not by colour or icon alone, that it was written by AI, the name and origin of the model, the date it was written, what it was based on, and a link to the AI surfaces map. No API route SHALL return an AI text without these fields. The label, the consent text and the "not configured" sentences SHALL be available in every supported language.

#### Scenario: AI text without a label is not returned
- **WHEN** an API route returns a text written by AI
- **THEN** the same object holds the surface, the model name and origin, the time of writing and what the text was based on
- **AND** the interface renders an AI text only through the component that shows this label

#### Scenario: The label is text
- **WHEN** an AI text is shown
- **THEN** the words saying that it was written by AI come before the text in the reading order
- **AND** they are exposed to assistive technology

#### Scenario: Label in every supported language
- **WHEN** the interface language is English, Italian or Chinese
- **THEN** the label, the consent text and the "not configured" sentences are shown in that language

### Requirement: A generation is a stored record
The system SHALL store, for every generation, the surface, the language, a fingerprint of its input, the provider and model with its version, the hashes of the template and the checklist, exactly the data that was sent, every draft with the results of the deterministic checks and of each audit, the accepted text with its tokens, the text of each token, and the times. A finished generation SHALL NOT be changed; a new text for the same subject SHALL be a new generation.

#### Scenario: Record of a passed generation
- **WHEN** a generation has passed
- **THEN** its record holds the data sent, each draft, each audit result, the model and the hashes of the template and the checklist

#### Scenario: A rejected generation keeps its drafts and reasons
- **WHEN** a generation is rejected
- **THEN** its drafts, the failed checks and the reason stay stored
- **AND** no text of it is returned by a read route

#### Scenario: A new text is a new record
- **WHEN** a text is written again for the same subject
- **THEN** a new generation is stored and the earlier one is marked as replaced
- **AND** the earlier record is unchanged

### Requirement: A generation runs as a background job after an explicit request
A generation SHALL start only from an explicit request of a user or a curator, or from a command. It SHALL run as a job of the jobs table, whose stored payload SHALL be the identifier of the generation only, and SHALL be safe to run twice. A read SHALL return the stored text or say that none exists, and SHALL never start a generation.

#### Scenario: A request answers at once
- **WHEN** a user asks for a text
- **THEN** the request is answered at once with the identifier of a queued generation
- **AND** the page learns of the result by asking for the state of that generation

#### Scenario: Generation job run twice
- **WHEN** the job of a generation is executed a second time
- **THEN** one generation exists with one result, and the user is charged once

#### Scenario: A read never starts a generation
- **WHEN** a page asks for the text of a subject that has none
- **THEN** the answer says that none exists
- **AND** no job is queued

### Requirement: AI is optional and off by default
With no provider configured, every AI surface SHALL report "not configured", and every page that has a place for an AI text SHALL show the same facts as sentences built by code. No provider and no model SHALL be enabled by default. A provider configured without a required setting SHALL count as not configured, and the status for staff SHALL name the missing setting without its value.

#### Scenario: Instance without AI settings
- **WHEN** the application runs with no AI settings
- **THEN** the services status reports AI as not configured
- **AND** every page with a place for an AI text shows the facts as sentences built by code and says that AI explanations are not set up

#### Scenario: The fallback holds the same facts
- **WHEN** a page shows the sentences built by code in place of an AI text
- **THEN** every fact that an AI text would have been given is in those sentences

#### Scenario: Half-configured provider
- **WHEN** a provider is set and a required setting is missing
- **THEN** the surfaces report "not configured"
- **AND** the status for staff names the missing setting and never shows a key

### Requirement: A model is used only with a recorded decision
The gateway SHALL refuse to call a model that is not in the model register. An entry SHALL exist only for a model whose governance record carries the owner's decision to adopt it, with or without limits (see "Model governance record before adoption"), and SHALL give the name and the origin that the label shows.

> OPEN: whether the operator of a self-hosted instance may run a model without such a record, behind an explicit setting and with a label that says so (question E9).

#### Scenario: Model without an entry is refused
- **WHEN** the configured model has no entry in the model register
- **THEN** every surface reports "not configured" and no model is called

#### Scenario: Register entry without a decided record
- **WHEN** the model register holds an entry whose governance record does not exist or carries no decision to adopt
- **THEN** the test suite fails and names the entry

### Requirement: Consent before personal context is sent
Before a generation whose input is built from one user's data, the system SHALL have that user's consent for the provider and the model now configured. The consent screen SHALL say what is sent and to whom, with the name, the origin and the country of the provider. A user SHALL be able to withdraw consent, and a change of provider or model SHALL need a new consent. A generation whose input holds no personal data SHALL need no consent.

#### Scenario: No consent, no call
- **WHEN** a user without a consent for the configured provider and model asks for a personal text
- **THEN** the request is refused and says that consent is needed
- **AND** no model is called and nothing is charged

#### Scenario: The consent screen says what is sent and to whom
- **WHEN** the consent screen is shown
- **THEN** it lists the kinds of data that are sent and those that are not, and names the provider, its origin and its country

#### Scenario: Withdrawn consent stops new generations
- **WHEN** a user withdraws consent
- **THEN** a later request for a personal text is refused
- **AND** texts already stored stay until the user deletes them

#### Scenario: A changed model needs a new consent
- **WHEN** the configured provider or model changes
- **THEN** an earlier consent does not cover it
- **AND** the user is asked again before the next personal generation

### Requirement: A personal AI text is private to its owner
A generation whose input is built from one user's data SHALL be returned to that user only, SHALL NOT be part of a public profile or of open data, SHALL be part of that user's own export, and SHALL be deleted with the account. Curators and staff SHALL NOT be able to list such generations.

#### Scenario: Another user gets nothing
- **WHEN** a user asks for the AI text of another user's lab report
- **THEN** the answer is the one given for a report that does not exist

#### Scenario: Personal AI text is not published
- **WHEN** a public profile or an open-data snapshot is produced
- **THEN** it holds no AI text built from a user's data

#### Scenario: Personal AI text is deleted with the account
- **WHEN** a user erases the account
- **THEN** that user's generations, consents and allowance entries are deleted

### Requirement: Allowance and costs are settings, and a failed generation is not charged
The monthly allowance and the cost of each surface (see "LLM usage is capped by a monthly credit allowance") SHALL be settings of the instance with no default amount in the code. A provider configured without them SHALL leave the personal surfaces "not configured". A generation that is rejected or fails SHALL be refunded. A generation whose input holds no personal data SHALL be started by a curator or a command and SHALL charge no user.

#### Scenario: Provider without an allowance setting
- **WHEN** a provider is configured and no allowance is set
- **THEN** personal surfaces report "not configured" and say that the allowance is not set

#### Scenario: Rejected generation is refunded
- **WHEN** a generation that was charged is rejected or fails
- **THEN** the same amount is given back
- **AND** the remaining allowance shown is the one before the request

#### Scenario: Public-content generation charges no user
- **WHEN** a curator starts the summary of the evidence for a substance
- **THEN** no user's allowance changes

### Requirement: Recorded generations are labelled as recorded
A generation that is replayed from a stored record, in the demo or in tests, SHALL be marked as recorded, SHALL say truthfully how its text was made, and SHALL pass the same deterministic checks as a live one. Outside demo mode and tests the recorded adapter SHALL NOT be used. A recorded generation kept in the repository SHALL refer to an analyte by a token bound to its LOINC code and SHALL hold no name or other content of the LOINC table; the name SHALL be taken from the tables of the instance when the record is loaded.

#### Scenario: A recorded file holds no LOINC name
- **WHEN** a recorded generation of the demo dataset names an analyte
- **THEN** the file holds a token and the LOINC code of the analyte, and no analyte name
- **AND** the page shows the name that the instance itself holds for that code

#### Scenario: A recorded text says how it was made
- **WHEN** a recorded text is shown in the demo
- **THEN** its label says that it is a recorded example and how its text was made

#### Scenario: A recorded text with a digit outside its tokens
- **WHEN** a recorded generation of the demo dataset holds a digit outside its tokens and the names of its facts
- **THEN** the demo check fails and names the record

#### Scenario: Recorded adapter outside demo mode
- **WHEN** the recorded adapter is configured with demo mode off
- **THEN** the surfaces report "not configured"

### Requirement: Lab report explanation
The system SHALL offer, on a stored lab report of the signed-in user, a plain-language explanation produced through the gateway, in the verdict shape (see "AI verdict shape with insufficient-data state"). Its facts SHALL be only: the name of each analyte, the validation state of each result, the status of each result against each of its three ranges as computed by code, and the markers that the user's active protocols list for efficacy, safety or baseline. Its status colour SHALL be computed by code from those statuses, and SHALL be grey when no result can be compared with any range. The explanation SHALL state no change between two reports, SHALL recommend no compound and no dose, and SHALL give no diagnosis.

#### Scenario: Explanation built from range statuses only
- **WHEN** the facts of a lab report explanation are built
- **THEN** they hold the analyte names, the validation states, the status against each range and the protocol markers
- **AND** they hold no earlier report and no comparison between two results

#### Scenario: No range, grey status
- **WHEN** no result of the report can be compared with any range
- **THEN** the status is grey and the text says what is missing
- **AND** no other colour is shown

#### Scenario: The status colour is computed by code
- **WHEN** the same report is explained twice, by two different models
- **THEN** the status colour is the same both times

#### Scenario: Lab results changed after the explanation
- **WHEN** a result of the report is added, changed or confirmed after the explanation was written
- **THEN** the page says that the results changed and offers a new explanation
- **AND** the earlier text is shown only as an earlier text, with its date, and no model is called until the user asks

#### Scenario: A draft that recommends a dose is not shown
- **WHEN** a draft recommends a compound or a dose and the audit marks that item as failed in every round
- **THEN** the generation is rejected
- **AND** the user sees the sentences built by code and is not charged

### Requirement: Plain-language evidence summary
The system SHALL offer, on the evidence page of a substance that has approved claims, a plain-language summary produced through the gateway from those claims, their counts by direction, their population kinds and their confidence levels. The summary SHALL NOT be given the text of an external review and SHALL NOT restate its conclusion; the review is shown as its publisher wrote it. A summary SHALL be started by a curator or a command, stored once per language, and shown to every visitor with its label.

#### Scenario: No approved claim, no summary
- **WHEN** a substance has no approved claim
- **THEN** no summary is offered or generated for it
- **AND** the page says that no structured claims are stored yet

#### Scenario: The summary is not given the review text
- **WHEN** the facts of a summary are built
- **THEN** they hold claims, counts, population kinds and confidence levels
- **AND** they hold no text of an Evipedia review

#### Scenario: The summary names every count
- **WHEN** a summary is audited
- **THEN** the checklist requires that the favourable, the null and the unfavourable counts are all mentioned, with human and animal studies apart
- **AND** a draft that leaves one out fails the audit

#### Scenario: Claims changed after the summary
- **WHEN** a claim of the substance is approved or retracted after the summary was written
- **THEN** the summary is shown as written for earlier evidence, with its date
- **AND** a new one is written only when a curator or a command asks for it
