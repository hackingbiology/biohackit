## MODIFIED Requirements

### Requirement: Mandatory baseline AND risk acknowledgment before following a protocol
The system SHALL require BOTH (a) the required baseline safety markers to be recorded — by import or manual entry — AND (b) an explicit, logged risk acknowledgment, before a user can set a copied/followed protocol to `Active`. Neither substitutes for the other. The same gate SHALL apply to every move to `Active`: a copied protocol, a protocol written from scratch and a resume from `Paused`; and to every substance that an edit adds to an `Active` protocol (M08-Q6).

The required baseline markers SHALL be: the analytes of the live safety rules that are marked as needing a baseline, for every substance resolved in the protocol (see "Substances are resolved for safety without guessing"); the protocol's own measures with purpose `baseline`; and, for a copy, the measures with purpose `baseline` of the public source version it was copied from, even when the copy no longer lists them.

A marker SHALL count as recorded only when the owner has a stored value of that analyte that has a calendar date, is dated on or before the day the substance starts under this protocol (the day of activation, or `in_effect_since` for an already-running import), and is neither disputed nor retracted (M08-Q8). Where the rule states a maximum age of the baseline with its source, an older value SHALL NOT count (M08-Q7). The system SHALL show, for each required marker, the reason it is required, the value used with its date, or that it is missing.

The acknowledgment SHALL be given for the check as it was shown: the system SHALL compute a hash of the check content, the request SHALL carry that hash, and a request whose hash no longer matches the current check SHALL be refused and change nothing. Every refusal of the gate SHALL return the current check, so that a request whose content the system has not seen before (an edit, an already-running import) can be shown and accepted in a second request. Each pass of the gate SHALL be written to an append-only record with the actor, the time, the protocol version, the path (activation, resume, edit, already-running import), the content of the check and every statement accepted with the language it was shown in.

An already-running import (`protocols`, "Import an already-running protocol") SHALL NOT be blocked for a missing baseline, because a baseline cannot be recorded after the fact; it SHALL still need the acknowledgment and SHALL record each missing marker as an open finding (M08-Q26).

> RESOLVED (2026-08-04): baseline values are required *and* an acknowledgment is required; acknowledgment is never a bypass for missing baseline.

#### Scenario: Beginner cannot start blind
- **WHEN** a beginner copies a protocol containing an off-label compound
- **THEN** the system blocks activation until the required baseline markers are recorded
- **AND** the user has also explicitly acknowledged the risk (recorded, timestamped)
- **AND** the required safety markers for that compound are already attached

#### Scenario: Acknowledgment alone is not enough
- **WHEN** a user acknowledges the risk but has not recorded the required baseline
- **THEN** activation remains blocked
- **AND** the UI states which baseline markers are still missing

#### Scenario: Baseline alone is not enough
- **WHEN** every required baseline marker is recorded and the user asks to activate without the acknowledgment
- **THEN** activation is refused and the statements to accept are returned
- **AND** no version and no gate record is created

#### Scenario: A value dated after the start is not a baseline
- **WHEN** the only stored value of a required marker is dated after the day of activation, or has no date
- **THEN** the marker is shown as missing, with the reason
- **AND** activation remains blocked

#### Scenario: A disputed or retracted value is not a baseline
- **WHEN** the only stored value of a required marker is in state `disputed` or `retracted`
- **THEN** the marker is shown as missing
- **AND** the value is named with its state

#### Scenario: The acknowledgment is for the check that was shown
- **WHEN** a user accepts the statements of a check, and a rule, a result or the protocol changed after that check was shown
- **THEN** the request is refused with the code `check_changed` and nothing is changed
- **AND** the user is shown the new check before accepting again

#### Scenario: A protocol written from scratch passes the same gate
- **WHEN** a user moves to `Active` a protocol they wrote themselves, with no source protocol
- **THEN** the same required baseline and acknowledgment apply as for a copy

#### Scenario: A substance added to an active protocol needs its baseline
- **WHEN** a user edits an `Active` protocol and adds a substance whose live rule needs a baseline that is not recorded
- **THEN** the edit is refused and the missing markers are named
- **AND** an edit that adds no substance and raises no new finding needs no new acknowledgment

#### Scenario: An already-running protocol is not blocked and shows the gap
- **WHEN** a user imports a protocol as already running and a required baseline marker is not recorded
- **THEN** the protocol becomes `Active` after the acknowledgment
- **AND** each marker with no value dated on or before `in_effect_since` is listed as an open finding "baseline not recorded" on the safety page, closed by code when such a value is added later

#### Scenario: A dropped baseline measure of the source still counts
- **WHEN** a user copies a published protocol that lists a baseline measure, deletes that measure from the copy and asks to activate
- **THEN** the measure is still listed as required, with the source version as the reason

#### Scenario: Every pass of the gate is logged
- **WHEN** a protocol becomes `Active` through the gate
- **THEN** one record holds the actor, the time, the version, the path, the check content, its hash and the statements accepted
- **AND** the record cannot be changed or deleted

### Requirement: Safety markers inherited automatically
The system SHALL attach a substance's associated safety markers to the user's measurement plan whenever that substance becomes active — safety is not opt-in. The markers SHALL be derived by code from the live safety rules of every substance in the user's `Active` protocol versions, counting both the interventions and the declared ingredients of the products they use. Each marker SHALL be shown with the substance and rule it comes from, the reason in words, and the source of the rule. A user SHALL NOT be able to remove, hide or switch off an inherited marker. Declining to add a proposed marker to the protocol's own `measures` list SHALL NOT remove it from the plan. For a substance that is not resolved, or that has no reviewed rule, the system SHALL say that no marker could be derived; it SHALL NOT show an empty list as if nothing needed monitoring. For a draft, the same derivation SHALL be shown as what will apply on activation.

#### Scenario: Inheriting on copy
- **WHEN** a protocol is copied
- **THEN** its safety markers travel with it into the follower's plan (see `protocols`)

#### Scenario: A marker cannot be dismissed
- **WHEN** a user looks for a way to remove an inherited safety marker while the substance is active
- **THEN** no page and no API route removes or hides it
- **AND** the marker shows which substance and rule require it

#### Scenario: Rejecting a proposed measure does not remove the marker
- **WHEN** the builder proposes the safety markers of the added interventions as an accept-all or reject-all block and the user rejects it
- **THEN** the protocol's `measures` list is unchanged
- **AND** the markers still appear in the user's inherited markers once the protocol is `Active`

#### Scenario: A product ingredient brings its markers
- **WHEN** an active intervention uses a product whose label declares an ingredient that has a live safety rule
- **THEN** the markers of that rule are inherited, with the product and ingredient named as the reason

#### Scenario: No reviewed rule is said, not hidden
- **WHEN** an active substance has no live safety rule, or an active item is not resolved to a substance
- **THEN** the page says that the platform has no reviewed monitoring information for it
- **AND** it is listed under "not checked", never as needing no monitoring

#### Scenario: Pausing shows the markers as paused
- **WHEN** the protocol that brings a marker is `Paused`
- **THEN** the marker is shown as paused with that protocol, not as active

### Requirement: Dose sanity check
The system SHALL compare an entered dose against tolerable upper limit, usual therapeutic dose, and maximum reported-in-literature dose, and flag it on three levels: outside-common-use / above-upper-limit / potentially-toxic. This is numeric plausibility validation, not clinical advice.

The comparison SHALL use only stored, cited limit rows of the resolved substance and SHALL compare like with like: the same unit, or a unit with a stored direct conversion; the same basis (absolute, or per body weight); the same period (one administration, one day, one week); and a route, sex and age that the row covers. A limit is exceeded only when the entered amount is greater than it. The level SHALL be the highest kind exceeded (usual therapeutic dose gives outside-common-use, tolerable upper limit gives above-upper-limit, maximum reported gives potentially-toxic). When several cited rows of one kind apply, the lowest SHALL decide the level and every row SHALL be shown with its source (M08-Q12). Where no comparison can be made, the result SHALL be `not_checked` with each reason stated; `not_checked` SHALL never be shown as a pass.

A per-day or per-week comparison SHALL be made only when the frequency is typed (M08-Q14); the system SHALL NOT read a number of administrations out of free text. The system SHALL NOT multiply a per-body-weight amount by a body weight. The sum per day of one substance across products and items (`interventions-and-catalog`, "Multi-ingredient products list their declared ingredients") SHALL be checked in the same way, and a contribution that cannot be added SHALL be listed as left out. The check SHALL never block saving a draft. A level of above-upper-limit or potentially-toxic SHALL need an explicit, logged confirmation naming the item, the amount and the limits compared, before the item is accepted in an `Active` protocol (M08-Q11).

#### Scenario: The extra zero
- **WHEN** a user enters vitamin D3 at 100,000 IU/day
- **THEN** the system flags it as potentially toxic and asks for confirmation
- **AND** the same applies to e.g. selenium 2000 mcg or rapamycin 30 mg/day

#### Scenario: The lowest cited limit decides and all are shown
- **WHEN** two cited rows of the same kind apply to an entered dose and the amount exceeds only the lower one
- **THEN** the level of that kind is flagged
- **AND** both rows are shown with their values, units and sources, and the page says that the sources differ

#### Scenario: No stored limit is said as not checked
- **WHEN** a dose is entered for a substance with no live limit row, or for a name that is not resolved
- **THEN** the result is `not_checked` with the reason in words
- **AND** no level and no reassuring message is shown

#### Scenario: A different unit is not compared without a stored conversion
- **WHEN** the entered unit differs from the unit of every limit row and no direct conversion between them is stored
- **THEN** that comparison is `not_checked` with the reason "unit not comparable"
- **AND** nothing is converted by an inverse, a chain or a guess

#### Scenario: A per-day limit needs a typed frequency
- **WHEN** the only limit rows are per day and the schedule of the item is free text that names no typed frequency
- **THEN** the per-day comparison is `not_checked` with the reason "frequency not typed"
- **AND** a per-administration limit, if one is stored, is still compared

#### Scenario: A per-weight dose is never multiplied
- **WHEN** an item is entered per body weight
- **THEN** it is compared only with limit rows that are themselves per body weight in a comparable unit
- **AND** no absolute amount is computed from a body weight

#### Scenario: The sum across products is checked
- **WHEN** two products and one typed item give the same substance per day in the same unit
- **THEN** the check runs on their sum and names each contribution
- **AND** an ingredient with no label amount, or an item whose amount per day cannot be computed, is listed as left out of the sum

#### Scenario: A draft is flagged and not blocked
- **WHEN** a dose in a draft is flagged at any level
- **THEN** the draft is saved and the flag is shown next to the item

#### Scenario: A flagged dose needs a logged confirmation to become active
- **WHEN** a protocol holding a dose flagged above-upper-limit or potentially-toxic is moved to `Active`
- **THEN** a statement naming the item, the amount and the limits compared must be accepted
- **AND** the acceptance is part of the gate record

#### Scenario: A dose equal to the limit is not flagged
- **WHEN** the entered amount equals a limit on the same basis, unit and period
- **THEN** that limit is not exceeded

### Requirement: Interaction and critical-value alerts
The system SHALL raise interaction warnings between active substances and alerts on critical out-of-range measured values, with declared confidence where interaction data is uncertain.

An interaction warning SHALL be raised for every pair of substances that has a live interaction row, among all substances of all the user's `Active` protocol versions (interventions and product ingredients), and SHALL be shown before activation for the protocol about to become active. Each warning SHALL state what the source says in words, the source, the source's own severity and grading words when it gives them, and an evidence level taken from the project's evidence hierarchy (`scientific-method-and-evidence`, "Evidence hierarchy") or "not determinable" (M08-Q15).

A critical-value alert SHALL be evaluated when a result is stored, changed or changes validation state. The value compared SHALL be the one the three-ranges view uses (`biomarkers-and-labs`, "Three ranges per analyte"): the reported value when it is in the analyte's unit, else the stored normalised value; no conversion is made for the alert. Every live threshold of the analyte, and the alert bounds of the live rules of the user's active substances, SHALL be evaluated; a value below a low bound or above a high bound of any of them SHALL raise one alert that lists every threshold with its source (M08-Q13). A result that cannot be compared SHALL be shown as "not checked" with the reason.

An alert SHALL be a stored record with a life cycle `open`, `acknowledged`, `closed`. A user SHALL be able to acknowledge an alert, which is logged; no user SHALL be able to delete or hide one. An alert SHALL be closed by code, with the reason, when its result is retracted or deleted, when a newer result of the same analyte is inside every threshold, when the rule or threshold it rests on is withdrawn, or when the substances are no longer active. A change of the knowledge base SHALL re-evaluate the users it can affect.

#### Scenario: Interaction warned with confidence
- **WHEN** two active substances have a known interaction
- **THEN** the system warns and states the confidence/source of the interaction claim

#### Scenario: Interaction across two active protocols
- **WHEN** a user has two `Active` protocols and one substance of each forms a pair with a live interaction row
- **THEN** one warning names both substances and both protocols

#### Scenario: An interaction is shown before activation
- **WHEN** a draft about to become `Active` holds a substance that interacts with a substance the user already takes
- **THEN** the gate shows the warning with its source and evidence level
- **AND** the hash of the acknowledged check covers it

#### Scenario: A critical value raises one alert
- **WHEN** a stored result is above the high bound of a live threshold of its analyte
- **THEN** one open alert is created for that result, with the value, the unit, the threshold and its source
- **AND** storing the same result again, or evaluating again, creates no second alert

#### Scenario: Any of several cited thresholds raises the alert
- **WHEN** an analyte has two live thresholds from different sources and the value crosses only one
- **THEN** the alert is raised and lists both thresholds, saying which one is crossed

#### Scenario: A value that cannot be compared is said, not skipped
- **WHEN** a result has no value in the analyte's unit and thresholds exist for the analyte
- **THEN** no alert is raised
- **AND** the result is shown as "not checked: unit not comparable" where its ranges are shown

#### Scenario: A retracted result closes its alert
- **WHEN** the owner retracts a result that has an open or acknowledged alert
- **THEN** the alert is closed with the reason "result retracted"
- **AND** it stays in the history

#### Scenario: An alert is acknowledged, never deleted
- **WHEN** a user acknowledges an open alert
- **THEN** the alert shows who acknowledged it and when
- **AND** no route deletes an alert

#### Scenario: A withdrawn threshold closes its alerts
- **WHEN** a curator withdraws the only threshold an alert rests on
- **THEN** the alert is closed with the reason "knowledge withdrawn" by a queued re-evaluation
- **AND** the withdrawn row is still readable from the alert

#### Scenario: An unconfirmed AI-read value says so
- **WHEN** an alert rests on a result flagged as read, or possibly read, by an AI model and not confirmed by the user
- **THEN** the alert says so and asks the user to check the value against the report first

### Requirement: Escalation with a ready sheet
The system SHALL provide an explicit "consult a physician" escalation that produces the protocol sheet ready to hand over (see `dashboards-and-doctor-view`). An escalation SHALL be created by code for every critical-value alert, and SHALL be available on request from every alert and from the safety page without an alert. Its text SHALL be fixed and SHALL give no dosage, no diagnosis and no instruction about what to take or stop. The sheet SHALL be prepared privately for the owner; sharing it SHALL remain the owner's own explicit act (M08-Q18). When the sheet cannot be prepared, the escalation SHALL say so and SHALL still show the alert with its values and sources.

#### Scenario: Critical value escalates
- **WHEN** a measured value crosses a safety threshold
- **THEN** the system escalates with the protocol sheet pre-generated
- **AND** it never issues a personalised dosage or diagnosis

#### Scenario: The sheet is prepared privately
- **WHEN** an escalation is created
- **THEN** the sheet is reachable only by the owner
- **AND** no public link exists until the owner chooses to share it

#### Scenario: Escalation on request
- **WHEN** a user chooses "consult a physician" on the safety page with no open alert
- **THEN** an escalation is created and the sheet is prepared

#### Scenario: A sheet that cannot be prepared is said
- **WHEN** the sheet generator is not available or fails
- **THEN** the escalation shows "the sheet could not be prepared" in words and keeps the alert, its values and its sources on screen

### Requirement: Heightened acknowledgment for research-level or animal-derived dosing
The system SHALL require an explicit, logged risk acknowledgment — accepting the risk knowingly — before activating a protocol that is `research` level or whose posology is `animal-derived`, in addition to the mandatory baseline. The heightened statement SHALL be a statement of its own, shown and accepted separately from the standard statement, and SHALL be part of the same gate record. Resuming from `Paused` SHALL ask for it again (M08-Q17).

#### Scenario: Accepting the risk of a research protocol
- **WHEN** a user activates a research-level or animal-derived-dose protocol
- **THEN** the system requires an explicit acknowledgment naming the level and dose provenance (see `protocols`, `interventions-and-catalog`)
- **AND** this is on top of the mandatory baseline and safety-marker inheritance

#### Scenario: The heightened statement is separate
- **WHEN** the gate of a research-level protocol is shown
- **THEN** the standard statement and the heightened statement are two items, each accepted by its own control
- **AND** accepting only one leaves activation refused

#### Scenario: Resuming asks again
- **WHEN** a paused research-level protocol is resumed
- **THEN** the heightened statement must be accepted again and a new gate record is written

## ADDED Requirements

### Requirement: Safety knowledge is cited, reviewed and versioned
The system SHALL keep its safety knowledge — safety rules (substance, marker, reason, baseline need, cadence and alert bounds as the source states them), dose limits, interactions and analyte thresholds — as rows that each carry a source, a locator in that source, the curator who approved the row and the date. A row that holds a number SHALL also hold the text of the source that states that number, quoted verbatim. A row without these SHALL NOT be stored, and no row SHALL be shipped or seeded without them. A live row SHALL NOT be edited: a change SHALL create a new revision that supersedes it, and a withdrawn or superseded row SHALL stay readable, so that every gate record and alert can show the exact row it used. (Source: `docs/ROADMAP.md`, criterion 2; `docs/hackingbiology-project-spec.md` § 5 SafetyRule.)

#### Scenario: A row without a source is refused
- **WHEN** a rule, limit, interaction or threshold is written without a source and locator, or with a number and no quoted text
- **THEN** the write is refused with the missing field named
- **AND** nothing is stored

#### Scenario: A changed limit is a new revision
- **WHEN** a curator corrects the value of a live dose limit
- **THEN** a new revision becomes live and the old one is marked superseded
- **AND** a gate record made with the old revision still shows the old value and source

#### Scenario: Nothing is seeded without a citation
- **WHEN** the system is installed and no reviewed seed file is present
- **THEN** it holds no rule, limit, interaction or threshold
- **AND** every check reports "not checked" instead of a pass

#### Scenario: A seed file row without a quote stops the load
- **WHEN** a seed file holds a row with a number and no quoted source text
- **THEN** the loader stops, names the file and the row, and writes nothing from that file

### Requirement: Safety proposals are stored apart and approved by a named curator
The system SHALL store every proposed safety row — from a curator, from the community or from an offline AI batch — in a proposal store that no check reads. Code SHALL write the typed row only when a curator who holds the curation permission approves the proposal; the approver SHALL NOT be the person who proposed it (M08-Q5). The live row SHALL keep its origin (curator, community or AI, with the model and run of an AI proposal) and the name of the approver. A rejected proposal SHALL be kept with the reason. The system SHALL NOT call an AI model to produce a proposal while serving a request; AI proposals enter only as an imported file. (Builds on the s01 requirement "LLM-assisted curation requires human review".)

#### Scenario: Approval needs the permission
- **WHEN** a signed-in user without the curation permission tries to approve or reject a proposal
- **THEN** the request is refused and the proposal is unchanged

#### Scenario: A proposer cannot approve their own proposal
- **WHEN** a curator tries to approve a proposal they submitted
- **THEN** the request is refused and says that a second curator is needed

#### Scenario: A proposal is not used by any check
- **WHEN** an open proposal names a marker for a substance a user takes
- **THEN** no inherited marker, gate, dose check or alert of that user uses it

#### Scenario: AI origin stays visible on the live row
- **WHEN** a proposal imported from an AI batch is approved
- **THEN** the live row shows that it was proposed by an AI model, with the model and run recorded, and who approved it
- **AND** every number of the row has its quoted source text, checked by the approver

#### Scenario: A rejected proposal is kept
- **WHEN** a curator rejects a proposal with a reason
- **THEN** the proposal stays readable with the reason, the curator and the date
- **AND** no typed row is created

### Requirement: Substances are resolved for safety without guessing
The system SHALL use, for the safety checks, the catalog substance an intervention is linked to when it carries such a link. For an intervention without a link it SHALL resolve the name only by an exact match after case and whitespace normalisation: on a reviewed synonym that points to exactly one substance, or on the catalog name of exactly one substance (M08-Q10). The safety checks SHALL NOT write a link into a stored intervention. A near match, an unreviewed synonym or a name matching several substances SHALL NOT resolve. Reading a check SHALL NOT change the review queue; the names that did not resolve SHALL be queued for review when the protocol leaves `Draft`. An item that is not resolved, and a resolved substance with no live safety row, SHALL be listed as "not checked" with the reason wherever a check result is shown, SHALL be named in a statement the user accepts at the gate, and SHALL NOT by itself block activation (M08-Q9). The check record SHALL keep which substance each item resolved to.

#### Scenario: An unrecognised name is not checked and says so
- **WHEN** a protocol holds an item whose name resolves to no substance
- **THEN** every check lists that item as "not checked: not recognised in the catalog"
- **AND** the gate asks the user to accept a statement that names the item

#### Scenario: A recognised substance without a reviewed row says so
- **WHEN** an item resolves to a substance that has no live rule, limit or interaction
- **THEN** it is listed as "not checked: no reviewed safety information yet"

#### Scenario: A later review brings the checks
- **WHEN** staff resolve a queued name to a substance that has live rules, while the protocol is `Active`
- **THEN** a queued re-evaluation adds its inherited markers and findings for that user
- **AND** a marker whose baseline is not recorded is listed as an open finding, without stopping the protocol

#### Scenario: Reading a check queues nothing
- **WHEN** a user opens the safety panel of a draft that holds an unrecognised name
- **THEN** no review item is created by that read

### Requirement: Safety checks are deterministic and reproducible
The system SHALL compute every gate, marker, dose level, interaction warning and critical-value alert by code from stored data, with exact decimal arithmetic and no AI model. The same protocol content, results and knowledge rows SHALL give the same check, the same hash and the same alerts. The AI surfaces map SHALL list each of these checks as deterministic, and SHALL list the offline proposal of safety rows as the only AI surface of this capability.

#### Scenario: Same data, same check
- **WHEN** the gate check is computed twice with no change to the protocol, the results or the knowledge rows
- **THEN** both runs give the same content and the same hash

#### Scenario: Re-evaluating creates no duplicate
- **WHEN** the alerts of a user are re-evaluated with no change in the data
- **THEN** no alert is created, closed or changed

#### Scenario: The map lists the safety checks as not AI
- **WHEN** the AI surfaces map is published
- **THEN** the gate, inherited markers, dose check, interaction warnings and critical-value alerts are listed as deterministic
- **AND** the offline proposal of safety rows is listed as AI, with human approval

### Requirement: Safety messages use fixed, translated wording
The system SHALL build every safety message, statement and alert from a fixed template identified by a key, with values filled in by code, and SHALL NOT generate such text freely. A message SHALL say what was compared with what and where the limit or threshold comes from, and SHALL NOT name a substance or an amount to take, change or stop. Every statement a user accepts SHALL be available in English, Italian and Chinese; the record SHALL keep the key, the values, the language shown and the English text. Numbers SHALL be shown exactly as stored, with their unit, and without a locale-dependent grouping or decimal separator (M08-Q27). Text taken from a source or written by a curator SHALL be shown in its own language and marked with that language. (Builds on the s01 requirement "Platform describes and never prescribes".)

#### Scenario: A statement is logged in the language shown
- **WHEN** a user accepts the gate statements in Italian
- **THEN** the gate record holds each statement's key and values, the language `it`, and the English text

#### Scenario: A message never names a dose to take
- **WHEN** any safety message is rendered, for any level or alert
- **THEN** it states the entered or measured value, the cited limit or threshold and its source
- **AND** it holds no recommended amount, no instruction to change or stop a substance, and no diagnosis

#### Scenario: A large number reads the same in every language
- **WHEN** an amount with six digits is shown in English and in Italian
- **THEN** the digits and separators are identical in both

### Requirement: Guardrails cannot be switched off
The system SHALL NOT offer any user setting, role or route that disables the gate, the inherited markers, the dose check or the alerts. Every path that makes a protocol `Active` — the API, the already-running import and the demo loader — SHALL pass through the gate. (Source: `docs/foundation.md` § 3; `docs/hackingbiology-project-spec.md` § 10.)

#### Scenario: No route skips the gate
- **WHEN** a protocol is moved to `Active` by any API route or by a management command of the application
- **THEN** a gate record exists for the version that became active

#### Scenario: No setting disables a check
- **WHEN** a user or a staff member looks for a setting to turn off a safety check for an account
- **THEN** none exists in the pages or in the API

### Requirement: Safety pages for the owner
The system SHALL give a signed-in user a page `/safety` that lists their open and acknowledged alerts (most urgent first), their inherited markers with the reason and the baseline state of each, the items not checked with the reason, and their gate records; a page for one alert; a safety panel on the detail page of each of their protocols; the gate in the state control and in the versioned edit form of that page; and a dose note in the protocol builder. The pages SHALL use only the routes of the M08 contract and the existing protocol routes, SHALL compute no value, and SHALL show the API's numbers as given. An urgent alert SHALL be announced on the Today page. A refusal SHALL be shown in plain language: a `400` as the API gave it, and a fixed sentence for `401`, `403`, `404`, `409` and `429` and for a failed call. Status SHALL never be shown by colour alone. Text SHALL be English, Italian and Chinese for statements, with other text falling back to English, and the pages SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: The gate shows what is missing and what is accepted
- **WHEN** a user opens the state control of a draft to make it active
- **THEN** each required marker is listed with its reason and either the value used with its date or "missing" with a link to enter it
- **AND** each statement has its own checkbox, and the request is sent only when all are ticked, with the hash of the check shown

#### Scenario: A changed check is shown again
- **WHEN** the API answers `409` with the code `check_changed`
- **THEN** the page loads the new check, clears every tick, moves focus to the summary of what changed and sends nothing by itself

#### Scenario: The safety page lists alerts, markers and items not checked
- **WHEN** a user with one open critical-value alert and two inherited markers opens `/safety`
- **THEN** the alert is first, with its level in words and an icon, the markers follow with their reasons and sources, and items not checked are listed with their reasons

#### Scenario: An alert page explains and escalates
- **WHEN** a user opens a critical-value alert
- **THEN** the page shows the value, each threshold with its source, what the check is and is not, the "consult a physician" text and the state of the prepared sheet
- **AND** acknowledging updates the page from the API's answer and announces it once

#### Scenario: A dose note appears without blocking the form
- **WHEN** a user leaves the amount field of the builder with a name, an amount and a unit filled in
- **THEN** the note under the field shows the level or "not checked" with the reason, linked to the field
- **AND** saving the draft is never prevented by the note

#### Scenario: Safety pages refuse and fail in plain language
- **WHEN** a call answers `400`, `401`, `403`, `404`, `409` or `429`, or fails
- **THEN** the message is the API's own for a `400` and a fixed sentence otherwise, announced once
- **AND** a failed action says that nothing was changed

### Requirement: Safety curation pages for curators
The system SHALL give a signed-in user a read-only page `/safety/kb` that shows, per substance, the live rules, dose limits and interactions with their values, units, sources, locators, quoted text, origin and approver; and SHALL give a curator a page `/safety/curation` that lists open proposals and lets the curator approve one (only after a source, a locator and the quoted text for every number are filled in), reject one with a reason, and withdraw a live row with a reason after a confirm step. A user without the permission SHALL see a plain sentence that the page is for curators and no list. The pages SHALL invent or pre-fill no value. Text SHALL be English, with Italian and Chinese falling back to English, and the pages SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: A knowledge row shows where it comes from
- **WHEN** a signed-in user opens `/safety/kb` and picks a substance with a live dose limit
- **THEN** the row shows its kind, value, unit, period, who it applies to, source, locator, quoted text, origin and approver, exactly as the API returned them

#### Scenario: A curator approves only with a quoted source
- **WHEN** a curator opens a proposal that holds a number and tries to approve it with no quoted text
- **THEN** no request is sent and the missing field is named and focused
- **AND** with source, locator and quote filled in, the approval is sent and the proposal leaves the open list

#### Scenario: Withdrawing a live row needs a reason and a confirm step
- **WHEN** a curator withdraws a live row
- **THEN** the request is sent only after a reason is given and the confirm step is accepted
- **AND** the row is then shown as withdrawn, not removed

#### Scenario: The curation page is for curators only
- **WHEN** a signed-in user without the permission opens `/safety/curation`
- **THEN** a plain sentence says the page is for curators and no proposal is listed

### Requirement: Safety records are private to their owner
The system SHALL show a user's alerts, gate records, acknowledgments, dose findings and escalations only to that user. They SHALL NOT appear in any public view of a profile or protocol, and another signed-in user SHALL get "not found" for them. A prepared sheet SHALL be shared only by the owner's explicit act. The safety knowledge base holds no personal data and MAY be read by any signed-in user. Job payloads and logs SHALL hold identifiers only, no health value. Erasing an account SHALL delete that user's safety records (M08-Q19).

#### Scenario: Another user gets not found
- **WHEN** a signed-in user requests an alert, a gate record or an activation check of another user's protocol
- **THEN** the answer is `404`

#### Scenario: The public protocol view carries no safety record
- **WHEN** a published protocol is read anonymously
- **THEN** the answer holds no alert, acknowledgment or gate record of its owner

#### Scenario: Erasure removes the safety records
- **WHEN** a user erases their account
- **THEN** their alerts, gate records and escalations are deleted with it
- **AND** the knowledge rows a curator of that name approved stay live and keep the curator's name

### Requirement: Safety demo records come from real inputs
The demo SHALL show every feature of this capability on the same three personas and one timeline, with records produced by running the real checks on the persona data and on the cited knowledge rows; no threshold, limit, interaction, alert or gate record SHALL be typed by hand or recorded as a fixed result. The demo check SHALL report, per feature, the records that show it, and SHALL fail and name a feature that no record shows (M08-Q21). (Builds on the x05 requirement "Every feature is shown by coherent demo data".)

#### Scenario: A demo alert is produced by the real check
- **WHEN** the demo dataset is loaded
- **THEN** every demo alert, marker and gate record is the output of the same code a real account runs
- **AND** each refers to a persona, a protocol, a lab result and knowledge rows that exist in the demo database, dated inside that persona's timeline

#### Scenario: A feature without a triggering record is reported
- **WHEN** no persona record triggers a critical-value alert, an interaction warning or a dose level under the live knowledge rows
- **THEN** the demo check fails and names that feature
- **AND** no record is invented to make it pass
