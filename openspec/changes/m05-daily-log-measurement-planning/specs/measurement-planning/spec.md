## MODIFIED Requirements

### Requirement: The panel is computed, not chosen
The system SHALL derive the required panel from the protocol as `Safety Core + Δ safety-rule markers of active substances + Δ efficacy markers of goals + optional deep-dives`. The Safety Core and the safety rules SHALL be stored, cited rows (see "Safety rules are static, cited and reviewed by AI"). The efficacy markers and the deep-dives SHALL be the measures the owner declared in the protocol. Protocols whose version in effect is `Active` or `Paused` SHALL count. Each analyte SHALL appear once and SHALL carry every reason it is in the panel, each with its source. No Safety Core item and no safety rule SHALL be seeded (Q2624).

#### Scenario: Adding a nephrotoxic compound expands the panel
- **WHEN** a user adds a compound with a renal safety rule
- **THEN** the relevant renal markers are added to the computed panel with a stated reason
- **AND** the panel updates as interventions change

#### Scenario: Every marker states why it is in the panel
- **WHEN** an analyte is in the panel both as a Safety Core item and by a safety rule of an active substance
- **THEN** it is listed once with both reasons, each with its source

#### Scenario: Removing the compound removes its markers
- **WHEN** the owner removes the compound from the protocol, or completes the protocol
- **THEN** the markers that were in the panel only because of that compound are no longer in it

#### Scenario: Declared measures join the panel
- **WHEN** the active version declares an efficacy measure and an optional measure
- **THEN** both are in the panel, each with its purpose, and the second is marked as optional

#### Scenario: No rule is seeded and the plan says so
- **WHEN** the system is installed and a user with an active protocol opens the planner
- **THEN** it holds no Safety Core item and no safety rule
- **AND** the plan says that no safety rule is stored and that it is not a safety check

### Requirement: Phase-dependent cadence
The system SHALL schedule denser measurement during initiation/titration and sparser during maintenance, per intervention phase. The phase SHALL be the one its owner declared (`initiation`, `titration` or `maintenance`), stored in the protocol version, and never derived. The interval SHALL be the one the stored rule gives for that phase. With no stored interval for the phase, the marker SHALL be in the panel without a date. When no phase is declared, the shorter of the stored intervals SHALL be used and the plan SHALL say so (Q2625). A measure the owner declared SHALL use the interval the owner declared, if any.

#### Scenario: Titration cadence
- **WHEN** an intervention is in titration
- **THEN** its safety markers are scheduled at a tighter cadence than in maintenance

#### Scenario: No stored interval, no due date
- **WHEN** the rule gives no interval for the declared phase
- **THEN** the marker is in the panel with the words that its timing is not known
- **AND** no due date and no Overdue is computed for that reason

#### Scenario: Phase not declared
- **WHEN** an intervention with a safety rule has no declared phase
- **THEN** the shorter stored interval is used
- **AND** the plan says that the phase is not declared and links to the protocol

### Requirement: Analyte pooling into one draw
The system SHALL pool analytes due within a near window into a single blood draw (set-cover), respecting pre-analytic requirements (fasting, wash-outs, timing). Only analytes of the same collection type SHALL be pooled. The window SHALL be the number of days the owner chose; with none chosen, only analytes due on the same day SHALL be pooled (Q2628). A proposed draw SHALL be dated on the earliest due date of its analytes, or on the day of the plan when that date is past, so that pooling only brings a test forward. Analytes whose requirements cannot hold together SHALL be put in separate draws, and the plan SHALL name the requirements that caused the split. The method SHALL be deterministic, and a proposed draw SHALL NOT be stored. An analyte SHALL be left out of the proposed draws because of an appointment only while that appointment is open and its day is on or after the day of the plan.

#### Scenario: Fewer needles
- **WHEN** several analytes fall due within the same window
- **THEN** the planner proposes one draw covering them
- **AND** it honours conflicting pre-analytic constraints or splits when it must

#### Scenario: Pooling never makes a test late
- **WHEN** analytes with different due dates are pooled
- **THEN** the draw is dated on the earliest of those dates, or on the day of the plan if that date is past
- **AND** no analyte is moved to a day after its due date unless it was already past

#### Scenario: Conflicting requirements split the draw
- **WHEN** one analyte requires fasting, another requires not fasting, and both fall due in the window
- **THEN** they are put in two draws
- **AND** the plan names the two requirements

#### Scenario: No window chosen
- **WHEN** the owner has chosen no number of days
- **THEN** only analytes due on the same day are pooled
- **AND** the page invites the owner to choose

#### Scenario: The grouping choice is kept
- **WHEN** the owner chooses a number of days
- **THEN** it is stored for that owner only and shown again at the next visit
- **AND** the next plan uses it

#### Scenario: A missed appointment keeps no test out
- **WHEN** the day of an appointment has passed, no report is linked to it, and one of its analytes is still due
- **THEN** that analyte is in a proposed draw again
- **AND** the page names the past appointment and asks to link its report, change its day or delete it

### Requirement: Overdue is a safety signal
The system SHALL compute `Overdue` for due measurements and SHALL express it in safety terms tied to the responsible intervention, not as a generic reminder. The due date for a reason SHALL be the date of the last valid result plus the interval of that reason, and never before the reason began to apply; with no valid result it SHALL be the day the reason began to apply, and the marker SHALL be shown as **to do now**, before every planned test and with its own prominent style, and never as late or Overdue (Fabio 2026-12-29, Q2607). A reason SHALL begin to apply on the latest of: the day its substance entered the protocol, the first tracked day of the protocol, and the day its rule became active; a change of dose, schedule or phase SHALL NOT move that day (Q2626). Overdue SHALL count only days after the due date on which the responsible protocol was `Active`. The sentence SHALL be built by code from a fixed template. When the reason is the safety rule of a substance, it SHALL name the intervention, the analyte, the days active and the days overdue; when the reason is a Safety Core item or a safety measure the owner declared, for which no single intervention is responsible, it SHALL name the analyte, that reason and the days overdue. It SHALL say that the test is overdue by a fixed rule computed by the algorithm and reviewed by AI, with a link to the rule; for a test the owner declared it SHALL say that instead. It SHALL say what is not measured and since when. It may tell the person to do the test and SHALL NOT tell the person what to take, stop or change (Q2627). A declared `efficacy` or optional measure SHALL be shown as past its planned date and never as Overdue. A marker without a result whose protocols are all `Paused` SHALL be shown as paused.

#### Scenario: Overdue framed against the drug
- **WHEN** a liver panel is overdue while a hepatically-relevant compound is active
- **THEN** the system states "rapamycin active for 94 days, liver panel overdue by 34"
- **AND** this links to the corresponding SafetyRule (see `safety-guardrails`)

#### Scenario: Overdue pauses with the protocol
- **WHEN** the protocol is `Paused`
- **THEN** Overdue accrual for its measures pauses

#### Scenario: Overdue goes on after a resume
- **WHEN** a protocol with an overdue measure is paused and later resumed
- **THEN** the days of the pause are not counted
- **AND** the count goes on from where it stood

#### Scenario: Never measured counts from the start of tracking
- **WHEN** a protocol imported as already running holds a substance with a safety rule and no result exists
- **THEN** the marker is shown as to do now, with the intervention and its days active
- **AND** it is not late or Overdue on that day or on any later day until a first result exists

#### Scenario: A dose change does not reset a marker never measured
- **WHEN** the dose of an intervention is changed while a safety marker of its substance has no valid result
- **THEN** the due date of that marker does not move

#### Scenario: Overdue wording gives no advice
- **WHEN** an Overdue sentence is shown for the safety rule of a substance
- **THEN** it names the intervention, the analyte and the two numbers of days
- **AND** it holds no instruction about a compound or a dose, and no AI model was called

#### Scenario: Overdue without a responsible substance
- **WHEN** a Safety Core item or a safety measure declared by the owner is overdue
- **THEN** the sentence names the analyte, that reason and the number of days overdue
- **AND** it names no intervention and holds no instruction about a compound or a dose

#### Scenario: A baseline never measured says since when
- **WHEN** a declared baseline has no result some days after the day it was planned for
- **THEN** it is shown as to do now, with that day, and not as late or Overdue
- **AND** while its protocol is paused it is shown as paused

#### Scenario: An optional measure is late, not a safety signal
- **WHEN** a measure declared as optional is past its planned date
- **THEN** it is shown as past its date
- **AND** it is neither counted nor worded as Overdue

## ADDED Requirements

### Requirement: One protocol timeline
The system SHALL answer "which version of a protocol was in effect on a date" with one function, used by the daily log and by the planner. The first version SHALL be in effect from `in_effect_since` when that date is set and is not later than the day the version was created, otherwise from the day it was created. Each later version SHALL be in effect from the day it was created. Of two versions created on one day, the later SHALL be in effect for that day. A `Draft` has no version in effect. Days are UTC dates (Q2633).

#### Scenario: Version in effect on a date
- **WHEN** a protocol has a version created on one day and a second one created a week later
- **THEN** a date between the two days gives the first version
- **AND** the second day and every later date give the second version

#### Scenario: Two versions on one day
- **WHEN** two versions were created on the same day
- **THEN** that day gives the later version

### Requirement: An intervention is linked to the catalog
The system SHALL let the owner link a protocol intervention to a catalog substance and declare its phase. An intervention SHALL count as linked to the substance chosen and to every ingredient substance of the product it names. No link SHALL be made by matching names. An active intervention that is linked to no substance SHALL be listed by the planner as not checked against safety rules.

#### Scenario: A product links its ingredients
- **WHEN** an intervention names a product that has two ingredients
- **THEN** the safety rules of both substances apply to that intervention

#### Scenario: An unlinked intervention is listed as not checked
- **WHEN** an active intervention is linked to no catalog substance
- **THEN** the plan lists it by name as not checked against safety rules, with a link to the protocol

### Requirement: Safety rules are static, cited and reviewed by AI
The evidence process of the project (Evipedia first, then the project's own reading of labels and literature, `evidence-layer`) SHALL propose the safety rules; no user and no implementer types one. The system SHALL store a safety rule as: a catalog substance (none for a Safety Core item), an analyte of the registry, a stated reason, an optional interval in days for initiation and titration, an optional interval for maintenance, a cited source, the sentence of the source that supports it, its origin (a person, or AI with the name of the model or tool), and its AI review: the tool, the day, the verdict `confirmed` or `contested`, and a sentence that says why (Q2605).

A rule SHALL be static: once stored, the plan applies it by deterministic code, the same for everybody, and no AI model is called to compute a plan. A rule SHALL be active only when (1) deterministic code found the quoted sentence in the stored text of the source, and each interval, converted to days by a fixed table, in that sentence; and (2) a review by a second AI run, which does not see the reasoning of the first, gave the verdict `confirmed`. A `contested` rule SHALL NOT be used until a named person of the core team resolves it, and that name and day SHALL be stored. The AI review SHALL NOT write or change an interval. A review SHALL be repeated when the source, the rule or its quotation changes; until the new verdict the rule in use SHALL stay the last confirmed one. The interval for initiation and titration SHALL NOT be longer than the one for maintenance. Each rule SHALL name the reference area its source comes from (see "Each area keeps its own rule"). There SHALL be at most one active rule for the same substance, analyte, age band, sex and area, and one active Safety Core item for the same analyte, age band, sex and area (Q2856, Q3973).

#### Scenario: A reason shows its source and its review
- **WHEN** anyone opens the reason of a marker that comes from a safety rule
- **THEN** the source with its retrieval date, the quoted sentence, the origin, and the tool, day and verdict of the AI review are shown
- **AND** the words "Fixed rule, computed by the algorithm" and "Reviewed by AI" are shown beside it

#### Scenario: A rule without a source or a review is refused
- **WHEN** a rule is loaded without a source, without the quoted sentence, without its origin or without an AI review
- **THEN** it is refused and nothing is stored

#### Scenario: An interval that is not in the quotation is refused
- **WHEN** a proposal gives an interval that the quoted sentence does not state
- **THEN** it is refused before the AI review, whatever model proposed it

#### Scenario: A contested rule is not used
- **WHEN** the AI review of a rule gives the verdict `contested`
- **THEN** the plan does not use the rule and lists the substance as not checked, with the reason of the review
- **AND** the rule is used only after a named person resolves it

#### Scenario: No model is called to compute a plan
- **WHEN** a plan is computed
- **THEN** no AI model is called and the same inputs give the same plan

#### Scenario: One rule per substance and analyte
- **WHEN** a second active rule is stored for the same substance, analyte, age band, sex and area as an active one
- **THEN** it is refused
- **AND** a rule for another age band, another sex or another area is accepted

### Requirement: Each area keeps its own rule
Every safety rule and Safety Core item SHALL name the reference area its source comes from: the United States, the European Union, China, an international body, or no area (such as a catalog entry). A rule from a national source of another country SHALL be refused. When the areas differ, the plan SHALL show the rule of each area with its name, its interval, its quotation and its source, and SHALL NOT average them or choose one in silence. Each area SHALL choose its interval among its own rules only, by phase and by age and sex, and SHALL NOT lend it to another area. Each rule SHALL give its own date; the date and the status of the analyte SHALL be taken over all its reasons, as for several substances. When the intervals differ, the page SHALL say so and SHALL say which one gives the date shown. For each of the three reference areas without a rule in use for the person, the page SHALL say that none is held, and that this does not mean that the area says nothing. It SHALL say so once for each test, over all its reasons. When rules were left out because the age or the sex of the person is not known, the page SHALL NOT say that no rule applies: it SHALL say that none is shown and that one may depend on age or sex. A contested rule of one area SHALL NOT hide the rule in use of another.

#### Scenario: Rules of two areas stand side by side
- **WHEN** two areas each have a rule in use for the same substance and analyte, with different intervals
- **THEN** both are in the plan, each with its area, interval, quotation and source, and no value is an average
- **AND** the page says that the intervals differ and which one gives the date shown

#### Scenario: An area without a rule is named
- **WHEN** a test has a rule of the United States and none of the European Union or China
- **THEN** the page names the two areas and says that no rule of theirs is in use
- **AND** it says that this does not mean that they say nothing
- **AND** when rules were left out because the person's age or sex is not known, it says that one may depend on them, and not that none applies

#### Scenario: A rule without an area is refused
- **WHEN** a file holds a rule without an area, or with one that is not in the list
- **THEN** the whole file is refused with a message that names the field, and nothing is stored

### Requirement: Results move the plan
The system SHALL take the date of the last valid result of an analyte from the owner's lab results. A `disputed` or `retracted` result SHALL NOT count. The date SHALL be the collection date, else the entry date kept with a get-based import, else the report date. A result with no date SHALL NOT set a due date, and the plan SHALL say that one exists. A result the owner has not confirmed (`entered`) SHALL count. When the last result is an unconfirmed import whose value was, or may have been, read by an AI model, or whose origin is not known, the plan SHALL say so, name the analyte and the date of the result, and link to the report where the owner can check it; the plan SHALL return the validation state and the import flag of every last result (Q2639).

#### Scenario: A new result moves the next due date
- **WHEN** the owner records a result of an overdue analyte that has an interval
- **THEN** its due date is computed from the date of that result, with no other action by the owner

#### Scenario: A disputed or retracted result does not count
- **WHEN** the only result of an analyte is retracted
- **THEN** the plan treats the analyte as having no result

#### Scenario: A result without a date is named
- **WHEN** the only result of an analyte has no date
- **THEN** the due date is computed as if no result existed
- **AND** the plan says that a result without a date exists

#### Scenario: An unconfirmed imported result is named
- **WHEN** a safety marker would be overdue without its last result, that result comes from an import that marks it as read by an AI model, and the owner has not confirmed it
- **THEN** the due date is computed from that result, and the plan says before any status that it rests on a result read by an AI model and not confirmed, with a link to the report
- **AND** the page does not say that everything is on time
- **AND** when the owner disputes that result and no other exists, the marker is to do now

### Requirement: Preparation requirements are cited data
The system SHALL store a pre-analytic requirement of an analyte as a cited row, with its origin and AI review as for a safety rule, of one kind: fasting, not fasting, a time window within the day, a wash-out of a substance, or a plain instruction, with its text as the source states it. Only fasting against not fasting, and time windows that do not overlap, SHALL count as a conflict. Every other requirement SHALL be shown and never evaluated. None SHALL be seeded.

#### Scenario: A requirement is shown with its source
- **WHEN** a proposed draw holds an analyte with a stored fasting requirement
- **THEN** the draw and its lab request show the text of the requirement with its source

#### Scenario: No requirement is stored
- **WHEN** no requirement is stored for the analytes of a draw
- **THEN** the draw says that no preparation is recorded and that the laboratory should be asked
- **AND** it does not say that no preparation is needed

### Requirement: The plan says first what it could not evaluate
The system SHALL list, before any status, what it could not evaluate: no safety rule stored, no Safety Core item stored, each linked substance that has no safety rule (also when it is an ingredient of a linked product), an active intervention linked to no substance, an intervention with a rule and no declared phase, a marker with no interval, a declared measure whose code is not in the analyte registry, a result without a date, and a last result that is an unconfirmed import (see "Results move the plan"). A plan with such entries SHALL NOT say that everything is on time.

#### Scenario: Gaps come first
- **WHEN** the plan has an intervention that is not linked to the catalog
- **THEN** the list of what was not checked is shown before the statuses
- **AND** the page does not say that everything is on time

#### Scenario: A linked substance without a rule is listed
- **WHEN** one linked substance has a safety rule and another linked substance, or an ingredient of a linked product, has none
- **THEN** the plan lists the second by name as not checked, and has no such entry for the first
- **AND** the page does not say that everything is on time

#### Scenario: A measure with an unknown code is listed
- **WHEN** the active version declares a measure whose code is not in the analyte registry
- **THEN** the plan lists that code as not planned
- **AND** the rest of the plan is computed

### Requirement: The plan is computed for a stated day
The system SHALL compute the panel, the due dates, the statuses and the proposed draws on request, for a stated day, by deterministic code and without any AI model, and SHALL store none of them. Every sentence SHALL be returned as a code with its parameters, and the app SHALL build the text in the language of the page.

#### Scenario: Same inputs, same plan
- **WHEN** the plan is computed twice for the same day with no change to its inputs
- **THEN** the two plans are identical and name the day

#### Scenario: A sentence in another language keeps its numbers
- **WHEN** an Overdue sentence is built with the template of another language
- **THEN** the numbers of days are the ones the API gave

### Requirement: The calendar shows the daily schedule
The calendar SHALL show for each day, by month or by week, the number of intakes due, the therapy sessions, the exercise sessions and the declared eating window, next to measurements, proposed draws and appointments. The year view SHALL show measurements and appointments. Later dates obtained by repeating an interval SHALL be marked as projected. They SHALL be counted from the due date or, when that date is past, from the day of the plan, so that none is on or before the day of the plan. The planner table SHALL hold every measurement that the calendar and the year view show, projected dates included, so that it can be used in their place. A filter by type and status SHALL apply to all three views. The calendar SHALL work without a pointer.

#### Scenario: Daily schedule on the calendar
- **WHEN** a day has due intakes, a therapy session, an exercise session and a declared eating window
- **THEN** the calendar day shows the number of intakes, the two sessions and the window
- **AND** each leads to the page where it is marked or declared

#### Scenario: The filter is kept between views
- **WHEN** the owner chooses the type "safety" and the status "overdue" and changes view
- **THEN** the new view shows only the measurements of that type and status

#### Scenario: Projected dates are marked
- **WHEN** the year view shows dates after the next due date of an analyte
- **THEN** each is marked as projected
- **AND** the view says that they assume each test is done on its date, or today if that date has passed

#### Scenario: An overdue test projects no past date
- **WHEN** an analyte is past its due date by more days than its interval
- **THEN** its first projected date is the day of the plan plus the interval
- **AND** no projected date is on or before the day of the plan

#### Scenario: The table holds every measurement of the calendar
- **WHEN** a measurement is shown in the calendar or in the year view
- **THEN** the table lists it with its date, type, status and reason
- **AND** a projected date is listed under its analyte with the word "projected" in place of a status

#### Scenario: The calendar works without a pointer
- **WHEN** a person uses the calendar with a keyboard
- **THEN** each day with content, each item and the change of month can be reached and used

### Requirement: The lab request is a personal list
The lab request of a proposed draw or of an appointment SHALL list the name, the LOINC code and the preparation of each analyte, and the date. It SHALL name no laboratory, test brand or price, and SHALL say that it is the person's own list and not a medical order. It SHALL be printable from the browser (Q20, Q2635).

#### Scenario: The request is not a medical order
- **WHEN** the lab request is shown or printed
- **THEN** it says in plain words that it is a personal list and not a prescription or a referral

### Requirement: An appointment is closed only by a linked report
An appointment SHALL have a day, an optional time and at least one analyte. It SHALL be done when its owner links one of their lab reports to it, and SHALL NOT be closed because a report has the same date (Q2629). When the report is deleted, the appointment SHALL be open again. Due dates SHALL come from results and never from an appointment.

#### Scenario: Linking the report closes the appointment
- **WHEN** the owner records a lab report starting from an appointment, or links a stored one
- **THEN** the appointment is done and linked to that report
- **AND** the page says which of its analytes the report does not hold

#### Scenario: A report alone does not close an appointment
- **WHEN** a lab report is recorded on the day of an appointment without being linked to it
- **THEN** the appointment stays open

#### Scenario: Deleting the report reopens the appointment
- **WHEN** the report linked to an appointment is deleted
- **THEN** the appointment is open again

#### Scenario: An appointment after a due date is flagged
- **WHEN** the owner sets an appointment later than the due date of one of its analytes
- **THEN** the appointment is saved
- **AND** the page names the analytes that will be past their date

### Requirement: The planner is public
The system SHALL publish the plan, the draws and the appointments of a person, read-only and without sign-in, on the same terms as the daily log (`daily-log-and-adherence`, "The daily log is public"). An appointment SHALL hold no place: the site does not collect where a person will be (Q2610). Only the owner SHALL write. Erasing the account SHALL remove the appointments and the setting and SHALL leave the reference rows.

#### Scenario: Anyone reads the plan of a person
- **WHEN** a visitor without an account opens the planner of a person who accepted the public posture
- **THEN** the plan, the draws and the appointments are shown as the owner sees them, without any control to change them

#### Scenario: An appointment of another user cannot be changed
- **WHEN** a signed-in user tries to change or delete an appointment of another user
- **THEN** the answer is "not found" and nothing changes

#### Scenario: Erasure removes the appointments
- **WHEN** the owner erases the account with the choice "delete everything"
- **THEN** the appointments and the planner setting of that person are removed
- **AND** the safety rules stay
