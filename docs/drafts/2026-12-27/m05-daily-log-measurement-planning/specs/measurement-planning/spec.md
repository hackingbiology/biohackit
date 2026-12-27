## MODIFIED Requirements

### Requirement: The panel is computed, not chosen
The system SHALL derive the required panel from the protocol as `Safety Core + Δ safety-rule markers of active substances + Δ efficacy markers of goals + optional deep-dives`. The Safety Core SHALL be the approved Safety Core items. The safety-rule markers SHALL be those of the approved safety rules of every catalog substance linked to an intervention of a protocol version in effect that is `Active` or `Paused`. The efficacy markers SHALL be the measures the owner declared in those versions, each with its purpose. The deep-dives SHALL be the measures the owner declared as optional. Each analyte SHALL appear once and SHALL carry every reason it is in the panel, each reason with its source. A rule or item that is only proposed SHALL add nothing. The system SHALL ship no Safety Core item and no safety rule as seeded data (M05-Q8).

#### Scenario: Adding a nephrotoxic compound expands the panel
- **WHEN** a user adds a compound with a renal safety rule
- **THEN** the relevant renal markers are added to the computed panel with a stated reason
- **AND** the panel updates as interventions change

#### Scenario: Every marker states why it is in the panel
- **WHEN** an analyte is in the panel for two reasons, a Safety Core item and a safety rule of an active substance
- **THEN** it is listed once with both reasons
- **AND** each reason shows its source

#### Scenario: Removing the compound removes its markers
- **WHEN** the owner removes the compound from the protocol, or completes the protocol
- **THEN** the markers that were in the panel only because of that compound are no longer in it

#### Scenario: A proposed rule adds nothing
- **WHEN** a safety rule exists only as a proposal
- **THEN** the panel is the same as without that rule

#### Scenario: No rule or core item is seeded
- **WHEN** the system is installed
- **THEN** it holds no Safety Core item and no safety rule
- **AND** the planner says that none is stored yet

#### Scenario: Declared measures and deep-dives join the panel
- **WHEN** the active version declares an efficacy measure and an optional deep-dive
- **THEN** both are in the panel, each with its purpose
- **AND** the deep-dive is marked as optional

### Requirement: Phase-dependent cadence
The system SHALL schedule denser measurement during initiation/titration and sparser during maintenance, per intervention phase. The phase of an intervention SHALL be the one its owner declared (`initiation`, `titration` or `maintenance`), stored in the protocol version. The interval SHALL be the one the approved safety rule gives for that phase, from its cited source. With no cited interval for the phase, the marker SHALL be in the panel without a due date. When no phase is declared, the planner SHALL use the shorter of the stored intervals, SHALL say so, and SHALL ask the owner to declare the phase (M05-Q3). The cadence of a measure the owner declared SHALL be the interval the owner declared, if any.

#### Scenario: Titration cadence
- **WHEN** an intervention is in titration
- **THEN** its safety markers are scheduled at a tighter cadence than in maintenance

#### Scenario: No cited cadence, no due date
- **WHEN** the approved rule gives no interval for the declared phase
- **THEN** the marker is in the panel with the words that its timing is not known
- **AND** no due date and no Overdue is computed for that reason

#### Scenario: Phase not declared
- **WHEN** an intervention with a safety rule has no declared phase
- **THEN** the shorter stored interval is used
- **AND** the plan says that the phase is not declared and links to the protocol

#### Scenario: A phase change is a versioned change
- **WHEN** the owner moves an intervention of an active protocol from titration to maintenance
- **THEN** a new protocol version is created with a reason
- **AND** from that version on the due dates are computed with the maintenance interval

### Requirement: Analyte pooling into one draw
The system SHALL pool analytes due within a near window into a single blood draw (set-cover), respecting pre-analytic requirements (fasting, wash-outs, timing). Only analytes of the same collection type SHALL be pooled. The window SHALL be the horizon the owner chose; with none chosen, only analytes due on the same day SHALL be pooled (M05-Q11). A proposed draw SHALL be dated on the earliest due date of its analytes, or on the day of the plan when that date is past, so that pooling never moves a test after its due date. An analyte that must not be measured before a stated day SHALL NOT be pooled into an earlier draw. Analytes whose requirements cannot hold together SHALL be put in separate draws, and the plan SHALL name the requirements that caused the split. The method SHALL be deterministic: the same analytes, dates, requirements and horizon SHALL give the same draws. A proposed draw SHALL be computed and SHALL NOT be stored.

#### Scenario: Fewer needles
- **WHEN** several analytes fall due within the same window
- **THEN** the planner proposes one draw covering them
- **AND** it honours conflicting pre-analytic constraints or splits when it must

#### Scenario: Pooling never makes a test late
- **WHEN** analytes with different due dates are pooled
- **THEN** the draw is dated on the earliest of those dates
- **AND** no analyte of the draw is due before the date of the draw

#### Scenario: Conflicting requirements split the draw
- **WHEN** one analyte requires fasting and another requires not fasting, and both fall due in the window
- **THEN** they are put in two draws
- **AND** the plan names the two requirements

#### Scenario: Same items, same draws
- **WHEN** the pooling runs twice on the same plan and the same horizon
- **THEN** it gives the same draws in the same order

#### Scenario: Different collection types are not pooled
- **WHEN** a blood analyte and a body-composition analyte are due on the same day
- **THEN** they are in different proposals

#### Scenario: No horizon chosen
- **WHEN** the owner has chosen no horizon
- **THEN** only analytes due on the same day are pooled
- **AND** the page invites the owner to choose a horizon

### Requirement: Overdue is a safety signal
The system SHALL compute `Overdue` for due measurements and SHALL express it in safety terms tied to the responsible intervention, not as a generic reminder. The due date of an analyte for a reason SHALL be the date of its last valid result plus the interval of that reason, and not before the day the reason began to apply. With no valid result it SHALL be the day the reason began to apply. A reason SHALL begin to apply on the latest of: the day its substance entered the protocol, the first tracked day of the protocol, and the day its rule or item was approved; a change of dose, cadence or phase SHALL NOT move that day (M05-Q10). Overdue SHALL count only the days after the due date on which the responsible protocol was `Active`; after a resume the count SHALL go on from where it stood. The sentence SHALL be built by code from a fixed template and the computed numbers. It SHALL say what is not measured and since when, and SHALL NOT tell the person what to take, stop or change (see `safety-guardrails`, "Platform describes and never prescribes"). A measure the owner declared as optional SHALL be shown as past its planned date and never as a safety signal.

#### Scenario: Overdue framed against the drug
- **WHEN** a liver panel is overdue while a hepatically-relevant compound is active
- **THEN** the system states "rapamycin active for 94 days, liver panel overdue by 34"
- **AND** this links to the corresponding SafetyRule (see `safety-guardrails`)

#### Scenario: Overdue pauses with the protocol
- **WHEN** the protocol is `Paused`
- **THEN** Overdue accrual for its measures pauses

#### Scenario: Never measured counts from the start of tracking
- **WHEN** a safety marker of an active substance has no valid result
- **THEN** it is due from the day the rule began to apply to the tracked protocol
- **AND** the sentence says that no result is recorded

#### Scenario: A dose change does not reset a marker never measured
- **WHEN** the dose of an intervention is changed while a safety marker of its substance has no valid result
- **THEN** the due date of that marker does not move

#### Scenario: A newly approved rule is not overdue on its first day
- **WHEN** a rule is approved for a substance that a person has taken for a long time, and no result of its marker exists
- **THEN** the marker is due on the day of approval
- **AND** it is not overdue on that day

#### Scenario: Overdue goes on after a resume
- **WHEN** a protocol with an overdue measure is paused and later resumed
- **THEN** the days of the pause are not counted
- **AND** the count goes on from where it stood

#### Scenario: Overdue wording gives no advice
- **WHEN** an Overdue sentence is shown
- **THEN** it names the intervention, the analyte and the two numbers of days
- **AND** it holds no instruction about a compound or a dose

#### Scenario: An optional deep-dive is late, not a safety signal
- **WHEN** an optional deep-dive is past its planned date
- **THEN** it is shown as past its date
- **AND** it is neither counted nor worded as Overdue

#### Scenario: Overdue sentence is built by code
- **WHEN** the same plan is computed twice
- **THEN** the two sentences are identical
- **AND** no AI model is called

### Requirement: Planner views
The system SHALL provide calendar, year, and table views, filterable by type × status, with any Study timeline overlaid on the personal calendar. The calendar SHALL be shown by month or by week. It SHALL also show, for each day, the number of intakes due, the therapy sessions, the exercise sessions and the declared eating window, next to measurements, proposed draws and appointments. The table SHALL hold everything the calendar and the year view show, so that it can be used in their place. A later date computed by repeating an interval SHALL be marked as projected (M05-Q26).

#### Scenario: Study overlay
- **WHEN** a user has an active N-of-1 Study
- **THEN** its timepoints appear on the personal calendar alongside routine measures

#### Scenario: Filter by type and status
- **WHEN** the owner chooses the type "safety rule" and the status "overdue"
- **THEN** each view shows only the items of that type and that status
- **AND** the choice is kept when the owner changes view

#### Scenario: The table holds everything the calendar shows
- **WHEN** an item is shown in the calendar or in the year view
- **THEN** the table lists the same item with its date, type, status and reason

#### Scenario: Daily schedule on the calendar
- **WHEN** a day has due intakes, a therapy session, an exercise session and a declared eating window
- **THEN** the calendar day shows the number of intakes, the two sessions and the window
- **AND** each of them leads to the page where it is marked or declared

#### Scenario: Projected dates are marked as projections
- **WHEN** the year view shows the dates that follow the next due date of an analyte
- **THEN** each of those dates is marked as projected
- **AND** the view says that they assume each test is done on its date

## ADDED Requirements

### Requirement: One protocol timeline serves the log, the planner and the binding of measurements
The system SHALL answer "which version of a protocol was in effect on a date" with one deterministic function, used by the daily log, by the planner and by the binding of a measurement to a protocol version (see `protocols`, "Versioning and change tracking"). The first version SHALL be in effect from the `in_effect_since` date of the protocol when that date is set and is not later than the day the version was created, and otherwise from the day it was created. Each later version SHALL be in effect from the day it was created. When two versions were created on one day, the later one SHALL be in effect for that day. A `Draft` has no version in effect (M05-Q6).

#### Scenario: Version in effect on a date
- **WHEN** a protocol has a version created on one day and a second version created a week later
- **THEN** a date between the two days gives the first version
- **AND** a date on or after the second day gives the second version

#### Scenario: Two versions on one day
- **WHEN** two versions were created on the same day
- **THEN** that day gives the later version

### Requirement: An intervention is linked to the catalog and has a declared phase
The system SHALL let the owner link a protocol intervention to a catalog substance and declare its phase. An intervention SHALL count as linked to the substance it names by that link, and to every substance of the product it names. No link SHALL be made by matching names (M05-Q2). An intervention of a version in effect that is linked to no substance SHALL be listed by the planner as not checked against safety rules.

#### Scenario: A product links its ingredients
- **WHEN** an intervention names a product that has two ingredients
- **THEN** the safety rules of both substances apply to that intervention

#### Scenario: An unlinked intervention is listed as not checked
- **WHEN** an active intervention is linked to no catalog substance
- **THEN** the plan lists it by name as not checked against safety rules
- **AND** it invites the owner to link it

### Requirement: Safety rules and Safety Core items are cited and approved
The system SHALL store a safety rule as: a catalog substance, an analyte of the registry, a stated reason, an interval in days for initiation and titration and one for maintenance (each optional), an optional number of days before which a measurement is not yet useful, and a cited source. It SHALL store a Safety Core item as an analyte, a stated reason, an optional interval and a cited source. A row SHALL be used only after a named curator approved it; the row SHALL keep who approved it and when, and whether an AI model first proposed it (see `safety-guardrails`, "LLM-assisted curation requires human review"). A row without a source SHALL be refused. An interval SHALL be stored only with the source that states it. The interval for initiation and titration SHALL NOT be longer than the interval for maintenance. There SHALL be at most one rule for a substance and an analyte (M05-Q9, M05-Q17).

#### Scenario: An approved rule shows its source and curator
- **WHEN** the owner opens the reason of a marker that comes from a safety rule
- **THEN** the source of the rule, the day it was retrieved, the curator who approved the rule and the day of approval are shown

#### Scenario: A cadence without a source is refused
- **WHEN** a rule or an item is saved without a source
- **THEN** it is refused
- **AND** nothing is stored

#### Scenario: One rule per substance and analyte
- **WHEN** a second rule is entered for a substance and an analyte that already have one
- **THEN** it is refused with a message that names the existing rule

### Requirement: Results move the plan
The system SHALL take the date of the last valid result of an analyte from the owner's lab results. A result that is `disputed` or `retracted` SHALL NOT count. The date SHALL be the collection date, else the entry date kept with a get-based import, else the report date. A result with no date SHALL NOT set a due date, and the plan SHALL say that an undated result exists (M05-Q23). Recording a result SHALL move the next due date with no other action by the owner.

#### Scenario: A new result moves the next due date
- **WHEN** the owner records a result of an analyte that was due
- **THEN** the plan gives the analyte a later due date computed from the date of that result
- **AND** its Overdue ends

#### Scenario: A retracted or disputed result does not count
- **WHEN** the only result of an analyte is retracted
- **THEN** the plan treats the analyte as having no result

#### Scenario: A result without a date does not set a due date
- **WHEN** the only result of an analyte has no date
- **THEN** the plan computes the due date as if no result existed
- **AND** it says that an undated result exists

### Requirement: Pre-analytic requirements are cited data
The system SHALL store a pre-analytic requirement of an analyte as cited reference data of one of these kinds: fasting (required, or must not be fasting, with an optional minimum number of hours), time of day (a window), wash-out (a substance and an optional number of days), or a plain instruction. A requirement SHALL be used only after approval, as a safety rule is. The system SHALL ship none as seeded data. Two requirements SHALL be treated as conflicting only when one requires fasting and the other requires not fasting, or when their time windows do not overlap. A plain instruction SHALL be shown and SHALL never be evaluated. A requirement SHALL be shown as what its source states and never as advice of the platform.

#### Scenario: A fasting requirement is shown with its source
- **WHEN** a proposed draw holds an analyte with an approved fasting requirement
- **THEN** the draw and its lab request show the requirement in plain words with its source

#### Scenario: No pre-analytic requirement is seeded
- **WHEN** the system is installed
- **THEN** it holds no pre-analytic requirement
- **AND** a proposed draw says that none is stored

#### Scenario: A wash-out names the intervention it concerns
- **WHEN** an analyte of a draw has a wash-out requirement for a substance that is linked to one of the owner's active interventions
- **THEN** the draw says that the requirement concerns that intervention
- **AND** it gives the requirement as its source states it and adds no instruction

### Requirement: The planner says what it could not evaluate
The system SHALL list, at the top of the plan and before any status, everything it could not evaluate: an active intervention linked to no catalog substance, a marker with no cited or declared interval, a declared measure whose LOINC code is not in the analyte registry, an intervention with no declared phase, and an undated result. When no Safety Core item and no safety rule is stored, the plan SHALL say so and SHALL NOT present itself as a safety check.

#### Scenario: A measure with an unknown code is listed
- **WHEN** the active version declares a measure whose code is not in the analyte registry
- **THEN** the plan lists that code as not planned
- **AND** the rest of the plan is computed

#### Scenario: The plan states its gaps first
- **WHEN** the plan has an intervention that is not linked to the catalog
- **THEN** the list of what was not evaluated is shown before the statuses
- **AND** the plan does not say that everything is on time

### Requirement: The plan is computed, reproducible and dated
The system SHALL compute the panel, the due dates, the statuses and the proposed draws when they are asked for, for a stated day, from the stored protocol versions, the approved reference rows, the lab results, the appointments and the settings, and SHALL store none of them. The same inputs and the same day SHALL give the same plan. The day SHALL be the one the app sends, within one day of the server's date (M05-Q6).

#### Scenario: Same inputs, same plan
- **WHEN** the plan is computed twice for the same day with no change to its inputs
- **THEN** the two plans are identical

#### Scenario: The plan is given for a stated day
- **WHEN** the plan is asked for a day
- **THEN** every status and every number of days is computed for that day
- **AND** the answer names the day

### Requirement: Planner settings belong to the owner
The system SHALL let the owner choose the pooling horizon and the lead time of measurement reminders, each as a whole number of days. With nothing chosen both SHALL be zero. This capability SHALL ship no other default (M05-Q11).

#### Scenario: A chosen horizon widens pooling
- **WHEN** the owner sets a horizon and two analytes fall due within it
- **THEN** they are proposed as one draw on the earlier date

#### Scenario: A lead time shows a test before it is due
- **WHEN** the owner sets a lead time
- **THEN** a test due within that many days is shown as coming due

### Requirement: Lab request is a plain printable list
The lab request of a proposed draw or of an appointment SHALL list, for each analyte, its name, its LOINC code and its approved pre-analytic requirements, with the date of the draw. It SHALL name no laboratory, no test brand and no price. It SHALL say that it is the person's own list and not a medical order. It SHALL be printable from the browser without sending data anywhere (Q20, M05-Q18).

#### Scenario: The request shows codes and preparation
- **WHEN** the owner opens the lab request of a proposed draw
- **THEN** each analyte is listed with its name, its LOINC code and its preparation
- **AND** the page can be printed

#### Scenario: The request is not a medical order
- **WHEN** the lab request is shown or printed
- **THEN** it says in plain words that it is a personal list and not a prescription or a referral

### Requirement: Appointments are closed by a recorded report, never by a guess
The system SHALL let the owner record an appointment with a date, an optional time, an optional place and the analytes it is for, and SHALL warn when its date is later than the due date of one of those analytes. An appointment SHALL be closed when the owner records a lab report for it or links a stored report to it. The system SHALL NOT close an appointment because a report has the same date. When the linked report is deleted, the appointment SHALL be open again. The due dates of the plan SHALL always come from results and never from the state of an appointment.

#### Scenario: Recording the report from the appointment closes it
- **WHEN** the owner records a lab report starting from an appointment
- **THEN** the appointment is marked done and linked to that report
- **AND** the page says which of its analytes the report holds

#### Scenario: A report alone does not close an appointment
- **WHEN** a lab report is recorded on the day of an appointment without being linked to it
- **THEN** the appointment stays open
- **AND** the app offers to link the report

#### Scenario: An appointment after a due date is flagged
- **WHEN** the owner sets an appointment later than the due date of one of its analytes
- **THEN** the appointment is saved
- **AND** the page says which analytes will be past their date

#### Scenario: Deleting the report reopens the appointment
- **WHEN** the report linked to an appointment is deleted
- **THEN** the appointment is open again

### Requirement: Plan sources can be added by other modules
The system SHALL offer one interface through which another module registers a source of dated plan items: a label, a date, the analytes and a link. Items of a registered source SHALL appear in the table, the calendar and the year view with the name of their source, and SHALL be pooled like other items. Study timepoints of `studies-nof1` SHALL enter this way (M05-Q27).

#### Scenario: A registered source adds dated items
- **WHEN** a module registers a source that gives an item on a date
- **THEN** the item appears in the table and in the calendar on that date
- **AND** it carries the name of its source

### Requirement: Planner sentences are code and parameters
The system SHALL return every sentence of the plan (a reason, a status, an Overdue sentence, a gap) as a code with its parameters, next to an English text. The app SHALL build the shown sentence from the code in the language of the page, with the numbers unchanged.

#### Scenario: A sentence in another language keeps its numbers
- **WHEN** an Overdue sentence is shown in Italian
- **THEN** it is built from the Italian template of its code
- **AND** the two numbers of days are the ones the API gave

### Requirement: Planner data stay with their owner
The system SHALL return the plan, the proposed draws, the lab requests, the appointments and the settings to their owner only. No route of this change SHALL be public. The place of an appointment SHALL NOT be part of any public view, public snapshot or export other than the owner's own data export. Erasing the account SHALL remove the appointments and the settings. Approved reference rows (safety rules, Safety Core items, pre-analytic requirements) are not personal data and SHALL be readable by any signed-in user (M05-Q21).

#### Scenario: The plan of another user is not readable
- **WHEN** a signed-in user asks for an appointment of another user
- **THEN** the answer is "not found"

#### Scenario: Erasure removes appointments and settings
- **WHEN** the owner erases the account with the choice "delete everything"
- **THEN** the appointments and the planner settings of that person are removed
- **AND** the reference rows stay

### Requirement: Planner pages work by keyboard, screen reader and phone
The planner pages SHALL meet WCAG 2.2 AA and the mobile gate of `mobile-experience`. The calendar SHALL be usable without a pointer and without dragging. A status SHALL be shown in words, never by colour alone. Every text SHALL come from the language catalogue, with numbers and dates in the language of the page.

#### Scenario: The calendar can be used without a pointer
- **WHEN** a person moves through the calendar with a keyboard
- **THEN** each day and each item can be reached and opened
- **AND** the month can be changed

#### Scenario: A status is not shown by colour alone
- **WHEN** an item is overdue
- **THEN** the word for that status is shown
- **AND** colour only repeats it
