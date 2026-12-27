## ADDED Requirements

### Requirement: Study lifecycle states
The system SHALL keep a Study in exactly one of six states, `draft`, `registered`, `running`, `completed`, `stopped`, `withdrawn`, and SHALL change the state only on an explicit action of its owner. A draft SHALL be private, editable and deletable. From registration on, no study action SHALL delete a Study or any of its registration versions or read-outs; a Study leaves the instance only through account erasure (see `accounts-and-profiles`, "Personal data erasure").

#### Scenario: A draft is private and editable
- **WHEN** an owner saves a Study without registering it
- **THEN** its state is `draft`, only the owner can read it, and the owner can edit or delete it

#### Scenario: A registered study cannot be deleted
- **WHEN** an owner asks to delete a Study that is registered, running, completed, stopped or withdrawn
- **THEN** the request is refused with the reason
- **AND** the Study, its registration versions and its read-outs stay stored

#### Scenario: Withdrawn before start stays listed
- **WHEN** an owner withdraws a registered Study before starting it and gives a reason
- **THEN** the state is `withdrawn` and the reason and time are stored
- **AND** the public registry still lists the Study, as withdrawn

### Requirement: The registered plan is frozen in numbered versions
On registration the system SHALL store the whole plan (research question, planned change, endpoints, timepoints with their windows and batteries, duration, wash-out, stop criteria and analysis plan) together with the content of the protocol it refers to, as an immutable registration version carrying a number, the time, the actor and a SHA-256 of its canonical form. A change after registration SHALL be a new registration version with a mandatory reason; no stored version SHALL be updated or deleted. A version stored when a result of an endpoint's analyte, inside one of that endpoint's two windows, had already been collected SHALL be marked as made after data. Every endpoint that such a version adds or changes SHALL still be computed and SHALL be shown as declared after data in every read-out.

#### Scenario: Registration stores a hash
- **WHEN** an owner registers a Study
- **THEN** registration version 1 is stored with its time, actor and SHA-256
- **AND** reading that version later returns the same content and the same hash

#### Scenario: Amendment is a new version
- **WHEN** an owner changes an endpoint of a registered or running Study and gives a reason
- **THEN** registration version 2 is stored with the reason
- **AND** version 1 is unchanged and still readable

#### Scenario: Amendment without a reason is refused
- **WHEN** an owner sends a changed plan for a registered Study without a reason
- **THEN** nothing is stored and the answer says a reason is required

#### Scenario: Amendment after data is labelled
- **WHEN** a registration version is stored after a result inside one of its endpoint windows was collected
- **THEN** the version is marked as made after data
- **AND** the read-out labels each endpoint that version added or changed as declared after data

### Requirement: Endpoints are coded and exactly one is primary
Each endpoint SHALL name a variable resolved to a stored coded analyte (its LOINC code), the timepoint compared and its reference timepoint, the expected direction (one of `increase`, `decrease`, `no_change`, `any`) and a role (`primary` or `secondary`). An endpoint MAY carry a minimal change that matters to the owner, as an amount with a UCUM unit and a written rationale. A registered plan SHALL have exactly one primary endpoint. The system SHALL NOT propose, pre-fill or compute a minimal change.

#### Scenario: Unknown analyte refused
- **WHEN** an endpoint names a LOINC code for which no analyte is stored
- **THEN** registration is refused and the answer names the endpoint

#### Scenario: Zero or two primary endpoints refused
- **WHEN** a plan has no primary endpoint, or more than one
- **THEN** registration is refused and the answer says exactly one primary endpoint is needed

#### Scenario: Minimal change is the owner's own declaration
- **WHEN** an owner declares a minimal change for an endpoint
- **THEN** it is stored with its unit and rationale exactly as declared
- **AND** the form shows no pre-filled amount

### Requirement: Timepoint windows are declared, never defaulted
Each timepoint SHALL have an offset in whole days from the start date, a window (whole days before and after its due date inside which a result counts for it) and a battery of coded analytes. T0 SHALL have offset zero and a window that ends on the start date. The system SHALL NOT pre-fill a window width. A result collected outside every window SHALL count for no timepoint. The battery of a timepoint SHALL contain the variable of every endpoint that uses that timepoint.

#### Scenario: Result inside the window counts
- **WHEN** a result of a battery analyte is collected inside the window of T1
- **THEN** it is listed under T1

#### Scenario: Result outside every window is not used
- **WHEN** a result of a battery analyte is collected outside every declared window
- **THEN** it is listed as outside the plan and is used by no endpoint

#### Scenario: Battery must cover the endpoints
- **WHEN** an endpoint's variable is missing from the battery of its timepoint or of its reference timepoint
- **THEN** registration is refused and the answer names the timepoint

### Requirement: Baseline is collected after registration
The system SHALL count a result as a T0 baseline only when it was collected after the first registration version of the Study was stored, and inside the T0 window. The start date SHALL NOT be earlier than the date of that first registration version, nor later than the day the start is recorded.

> DECISION (default taken, M06-Q04): this is the strict reading of "endpoints declared before T0" in "Study with pre-declared endpoints". The alternative, to accept an earlier baseline with a visible label, needs Fabio's confirmation.

#### Scenario: Earlier result is not a baseline
- **WHEN** the only result inside the T0 window was collected before the Study was registered
- **THEN** the endpoint has no baseline
- **AND** its read-out is "not determinable" and names the missing baseline

#### Scenario: Start cannot precede registration
- **WHEN** an owner gives a start date earlier than the date of registration
- **THEN** the start is refused with the reason

### Requirement: The study pins the protocol it tests
A Study SHALL refer to one protocol of its owner. Registration SHALL store that protocol's content as it then was, with a SHA-256, and the owner's written planned change. Starting SHALL require the protocol to be `Active` and SHALL record the protocol version in effect on the start date. The wash-out of a plan SHALL be the number of days before the start date during which the owner declares that the protocol does not change. Every protocol version created, and every pause begun, inside those wash-out days or between the start date and the last compared timepoint SHALL be listed in the read-out as a deviation. The system SHALL NOT block a protocol change because a Study is planned or running.

#### Scenario: Start needs an active protocol
- **WHEN** an owner starts a Study whose protocol is still a draft
- **THEN** the start is refused and the answer says the protocol must be active first

#### Scenario: Protocol change during the study is a deviation
- **WHEN** the owner changes a dose in the protocol while the Study is running
- **THEN** the protocol change is saved as usual and the Study keeps running
- **AND** the read-out lists the new version, its date and the changed fields as a deviation

#### Scenario: Wash-out not kept
- **WHEN** the protocol was changed inside the declared wash-out days before the start date
- **THEN** the read-out lists that change as a deviation
- **AND** the carry-over threat names it

### Requirement: Stop criteria and early stop are recorded
Stop criteria SHALL be stored at registration as the owner's own written statements. The system SHALL let the owner stop a running Study at any time and SHALL record the date, which declared criterion applied or that none did, and a note. The system SHALL NOT evaluate a stop criterion and SHALL NOT stop a Study by itself (alerts on measured values belong to `safety-guardrails`).

#### Scenario: Stopped on a declared criterion
- **WHEN** an owner stops a running Study and names one of its declared stop criteria
- **THEN** the state is `stopped` and the date, the criterion and the note are stored

#### Scenario: A stopped study keeps its place
- **WHEN** a Study is stopped
- **THEN** it stays in the owner's list and in the public registry as stopped
- **AND** a read-out is produced and labelled as stopped early

### Requirement: Timepoint status is derived from results
The system SHALL derive the status of each timepoint from the stored results and the date, as one of `upcoming`, `due`, `measured`, `partly_measured`, `missed`, and SHALL NOT let anyone type a status. A timepoint is `upcoming` before its window opens, `due` while its window is open and no battery analyte has a result inside it, `measured` when every battery analyte has at least one result inside its window, `partly_measured` when some have, and `missed` when the window has closed with none.

#### Scenario: Partly measured timepoint
- **WHEN** the window of T1 holds a result for one battery analyte and none for another
- **THEN** T1 is `partly_measured` and the analyte without a result is named

#### Scenario: Missed timepoint
- **WHEN** the window of a timepoint has closed and no battery analyte has a result inside it
- **THEN** the timepoint is `missed`
- **AND** the read-out lists it as a timepoint without data

### Requirement: Read-out states observation, uncertainty and limits per endpoint
For each endpoint the read-out SHALL state: the results used at each of the two timepoints, with date, value, unit, laboratory, method and validation state; the observed change in the analyte's unit with its uncertainty interval and the declared level; exactly one outcome from the closed list `change_beyond_noise_as_expected`, `change_beyond_noise_against_expectation`, `change_beyond_noise`, `no_detectable_change`, `not_determinable`; whether a declared minimal change was reached; and, when the outcome is `not_determinable`, what is missing. The read-out SHALL also state the registration version it follows, the adherence over the compared period or that adherence was not recorded, the protocol deviations, the timepoints without data, the number of comparisons with the correction used or its absence, the threats to validity that apply and the evidence level (see `statistical-methodology`, `scientific-method-and-evidence`). It SHALL contain no recommendation to continue, change or stop anything.

#### Scenario: Null result reported with the same elements
- **WHEN** the observed change of an endpoint lies inside the interval expected from noise alone
- **THEN** the outcome is `no_detectable_change`
- **AND** the read-out shows it with the same elements as any other outcome

#### Scenario: Change against the expectation is reported as such
- **WHEN** the observed change is larger than noise and opposite to the declared direction
- **THEN** the outcome is `change_beyond_noise_against_expectation`

#### Scenario: Missing variation data gives not determinable
- **WHEN** no sourced variation data is stored for the analyte of an endpoint
- **THEN** the outcome is `not_determinable` and the read-out names what is missing
- **AND** the measured values of both timepoints are still listed as results

#### Scenario: Adherence not recorded is said
- **WHEN** no adherence figure is available for the compared period
- **THEN** the read-out says so and says that the result cannot tell "no change" from "not followed"

#### Scenario: Read-out carries no recommendation
- **WHEN** a read-out is produced, whatever its outcomes
- **THEN** none of its sentences tells the reader to take, continue, change or stop anything

### Requirement: Only confirmed results with laboratory and method enter a read-out
A read-out SHALL use a lab result only when it is aggregation-eligible (laboratory and method stored, validation state `user_confirmed` or `source_verified`) and has a value in the analyte's unit. Every other result inside a window SHALL be listed with the reason it was not used.

#### Scenario: Unconfirmed result is listed, not used
- **WHEN** the only result inside a window is in state `entered`
- **THEN** the endpoint has no usable result at that timepoint
- **AND** the read-out lists the result with the reason "not confirmed"

#### Scenario: Result without a comparable value is listed, not used
- **WHEN** a result inside a window has no value in the analyte's unit
- **THEN** it is listed with that reason and no conversion is attempted by the read-out

### Requirement: Read-out only at completion or stop
The system SHALL compute a read-out when the owner completes a Study, which SHALL be refused before the declared duration has elapsed, or when the owner stops it. While a Study is running the system SHALL show the measured values as results and SHALL NOT present any endpoint comparison.

#### Scenario: Completion before the declared duration is refused
- **WHEN** an owner asks to complete a running Study before its declared duration has elapsed
- **THEN** the request is refused and the answer says the Study can be stopped instead

#### Scenario: Running study shows values, not a comparison
- **WHEN** an owner opens a running Study that already has results at two timepoints
- **THEN** the results are listed under their timepoints
- **AND** no change, interval or outcome is shown

### Requirement: Read-outs are immutable revisions
Each computed read-out SHALL be stored as a numbered revision with the time, the trigger (`completed`, `stopped` or `recomputed`), the engine version, the registration version followed and a SHA-256 of its inputs. The same inputs and engine version SHALL give the same read-out. A recomputation SHALL happen only on the owner's request with a reason, SHALL store a new revision and SHALL leave earlier revisions readable.

#### Scenario: Same inputs, same read-out
- **WHEN** a read-out is computed twice from the same results, plan, reference rows and engine version
- **THEN** the two results are identical

#### Scenario: Recomputed after a retraction
- **WHEN** a result used by a read-out is later retracted and the owner asks for a recomputation with a reason
- **THEN** a new revision is stored that does not use the retracted result and states the reason
- **AND** the earlier revision stays readable

#### Scenario: Recomputation with nothing changed
- **WHEN** the owner asks for a recomputation and no input and no engine version has changed
- **THEN** no revision is stored and the answer says nothing changed

### Requirement: Publication of proposal and read-out needs explicit consent
Registering SHALL publish the proposal (research question, planned change, endpoints, timepoints, batteries, analysis plan, stop criteria, the owner's username and the protocol title) and SHALL require the owner's explicit consent to that publication, stored with the time and the text shown. Measurements and the read-out SHALL become public only by a separate explicit action of the owner, stored the same way, worded identically whatever the outcome, and reversible at any time. No consent choice SHALL be pre-selected.

#### Scenario: Registration without consent is refused
- **WHEN** an owner sends a registration without the consent
- **THEN** nothing is stored and nothing becomes public

#### Scenario: Read-out stays private until published
- **WHEN** a Study is completed and the owner has not published its read-out
- **THEN** only the owner can read the read-out and the results it lists

#### Scenario: Unpublishing withdraws the read-out
- **WHEN** an owner unpublishes a read-out
- **THEN** it is removed from the public pages and the registry shows the result as withdrawn by the author
- **AND** the owner is told that copies already made by others are outside the instance's control

### Requirement: Public registry of studies
The system SHALL list publicly, without sign-in, every Study that is registered, running, completed, stopped or withdrawn, with its proposal, its registration versions (number, time, hash, reason, made after data or not), its state, and whether a read-out is published, not published or withdrawn.

#### Scenario: Completed study without a published result is visible as such
- **WHEN** a visitor opens the registry entry of a completed Study whose read-out is not published
- **THEN** the entry shows the proposal and says that no result has been published

#### Scenario: Registry needs no account
- **WHEN** a signed-out visitor requests the registry or one of its entries
- **THEN** the public content is served and no draft is listed

### Requirement: Proposal page and thread link
For each registration version the system SHALL generate a fixed proposal text from the frozen plan, containing the address of the Study's public proposal page, and SHALL serve that page. The system SHALL store the address of the community thread where the proposal was posted, SHALL accept only an address on the configured community forum, and SHALL show it on the proposal page marked as recorded by the author, until `community-and-social` posts or verifies threads itself.

#### Scenario: Thread on another site refused
- **WHEN** an owner records a thread address that is not on the configured community forum
- **THEN** the address is refused and nothing is stored

#### Scenario: Proposal page and thread point to each other
- **WHEN** an owner has posted the generated proposal text and recorded the thread address
- **THEN** the proposal page shows the link to the thread
- **AND** the posted text holds the address of the proposal page

#### Scenario: Amended registration gets its own proposal text
- **WHEN** a new registration version is stored
- **THEN** a proposal text for that version is generated, naming the version number and the reason
- **AND** the thread link of the earlier version stays shown with that version

### Requirement: Start waits for the community proposal
On an instance with a configured community forum the system SHALL refuse to start a Study whose current registration version has no thread link. On an instance with no forum configured the system SHALL allow the start, SHALL label the Study as registered on this instance only, and SHALL NOT count it as pre-registered when the distributed-trial criteria are evaluated.

> DECISION (default taken, M06-Q05): a self-hosted instance may have no forum (`openspec/changes/x04-self-contained-runtime/`), so the start cannot depend on one there; the label keeps the difference visible.

#### Scenario: Start refused without a thread
- **WHEN** a forum is configured and an owner starts a Study whose current registration version has no thread link
- **THEN** the start is refused and the answer says the proposal must be posted first

#### Scenario: Instance without a forum
- **WHEN** no forum is configured and an owner starts a registered Study
- **THEN** the Study starts and is labelled as registered on this instance only

### Requirement: A registered study design can be copied
The system SHALL let a signed-in user create a draft Study from a public registration version: the same question, endpoints, timepoints, windows and analysis plan, on a protocol of their own, with a stored lineage to the copied version. Two Studies SHALL be comparable when the interventions and cycles of their protocols at start are equal and their primary endpoint, its two timepoints and their analysis plans are equal. The system SHALL show on each public Study the number of comparable Studies and SHALL compute no pooled result from them (see `analytics-and-open-data`).

#### Scenario: Copy keeps the design and the lineage
- **WHEN** a user copies a public registration version
- **THEN** a draft Study with the same plan is created for that user
- **AND** it records which registration version it was copied from

#### Scenario: Edited copy is no longer comparable
- **WHEN** the user changes the primary endpoint of the copied draft and registers it
- **THEN** the two Studies are not counted as comparable

## MODIFIED Requirements

### Requirement: Timepoints drive the planner
The system SHALL feed a Study's timepoints and test battery into the measurement planner and overlay them on the personal calendar. A Study SHALL expose its timepoints as dated plan items, each with its label, due date, window, battery as LOINC codes and a reason naming the Study, through one read limited to a date range, which the planner of `measurement-planning` consumes. For a registered Study that has not started, the due dates SHALL be computed from its planned start date and marked as provisional. Until that planner exists, the same items SHALL be shown on the Study page and returned by the date-range read, and nothing else SHALL schedule them.

#### Scenario: Battery scheduled
- **WHEN** a Study defines T1 at week 8 with a battery
- **THEN** those measures appear as due in the planner at week 8

#### Scenario: Schedule readable before the planner exists
- **WHEN** the measurement planner is not built yet and an owner opens a running Study
- **THEN** the Study page lists each timepoint with its due date, window, battery and status
- **AND** the date-range read returns the same items for the asked range

#### Scenario: Provisional dates before the start
- **WHEN** a registered Study has a planned start date and has not started
- **THEN** its plan items carry due dates computed from the planned start and are marked provisional
