## MODIFIED Requirements

### Requirement: Daily check-off with dose and slot pre-resolved
The system SHALL present a daily check-off of intakes with dose and time-slot already resolved from the plan. The intakes due on a day SHALL be computed from the protocol version in effect on that day (see `measurement-planning`, "One protocol timeline") and from the typed schedule of each intervention in it. Nothing SHALL be due before the first tracked day of the protocol, or on a day on which the version in effect is not `Active`. An intervention without a typed schedule SHALL be listed as such and SHALL NOT be shown as due. The same day and the same stored versions SHALL always give the same list.

#### Scenario: One-tap logging
- **WHEN** a user opens the daily log
- **THEN** each due intake shows its resolved dose and slot
- **AND** the user marks it without re-entering dose

#### Scenario: Due intakes follow the version in effect
- **WHEN** the owner changed the dose of an intervention, which created a new protocol version
- **THEN** a later day shows the new dose
- **AND** an earlier day still shows the dose that was in effect then

#### Scenario: An intervention without a typed schedule is listed, not dropped
- **WHEN** an active protocol holds an intervention that has only a free-text schedule
- **THEN** the daily log names it as having no schedule to tick off, with a link to the protocol
- **AND** it is not shown as due and is not counted in adherence

#### Scenario: Nothing is due while the protocol is not active
- **WHEN** the version in effect on a day is `Paused` or `Completed`, or the protocol is a `Draft`
- **THEN** no intake of that protocol is due on that day

#### Scenario: Same day, same list
- **WHEN** a past day is read twice, any time apart, with no change to the protocol versions
- **THEN** both reads list the same due intakes in the same order
- **AND** the list does not depend on whether the application was running on that day

### Requirement: Four-state adherence
The system SHALL record adherence in four states: taken-as-planned | partial-dose | intentionally-skipped | forgotten (stored as `done`, `partial`, `skipped`, `missed`, Q150), and compute daily and cumulative adherence. For a day or a period, adherence SHALL be given as the number due, the number in each state, the number not marked, and one fraction: `done` over all marked events. An event that is not marked SHALL NOT enter the fraction and SHALL be reported beside it (Q2620). When nothing is marked, no fraction and no percentage SHALL be given. Intakes, therapy sessions, exercise sessions and nutrition days SHALL NOT be added into one figure. The figure SHALL be computed on request and never stored. No threshold, weight or minimum count is set here.

#### Scenario: Intentional skip is distinct from forgotten
- **WHEN** a user marks a dose intentionally-skipped
- **THEN** it is stored distinctly from "forgotten"
- **AND** both feed the adherence percentage that qualifies results

#### Scenario: An unmarked intake is reported apart
- **WHEN** a day has ten due intakes, of which seven are marked done, one partial, one skipped, and one is not marked
- **THEN** the fraction is seven of nine
- **AND** the answer also gives ten due and one not marked, and the page shows all these counts with the fraction

#### Scenario: No mark, no percentage
- **WHEN** no intake of a period is marked
- **THEN** no fraction and no percentage is given, and the page says that nothing was marked
- **AND** neither zero nor one hundred is shown in its place

#### Scenario: Cumulative adherence over a period
- **WHEN** adherence is asked for one protocol from one date to another, twice, with no change to its versions or marks
- **THEN** both answers name the protocol and the period and hold the same counts, taken from the version in effect on each day

#### Scenario: Kinds are never mixed into one figure
- **WHEN** a day has due intakes and a due exercise session
- **THEN** adherence is given separately for the intakes and for the exercise sessions
- **AND** no figure combines them

### Requirement: Wellness check
The system SHALL capture a daily subjective wellness check — mood 1–5, energy 1–5, sleep hours, sleep quality 1–5, free notes. There SHALL be at most one check for a person and a day. Every part is optional, and a check with no part SHALL NOT be stored. Sleep SHALL be entered as hours and minutes of the night that ended on that day and stored in whole minutes. A value outside its scale SHALL be refused. Nothing SHALL be filled in for a part or a day left empty. The person can change or remove a check (Q2623).

#### Scenario: High-frequency series with zero cost
- **WHEN** a user submits a wellness check
- **THEN** it is stored as a high-frequency series usable in dashboards
- **AND** it requires no purchase or lab

#### Scenario: A partial check is stored as given
- **WHEN** a person gives only a mood value for a day
- **THEN** the check of that day holds that value and every other part is empty
- **AND** no default value is stored

#### Scenario: A value outside the scale is refused
- **WHEN** a mood value of 0 or 6 is sent, or a sleep duration longer than one day
- **THEN** the check is refused with a message that names the part
- **AND** nothing is stored

#### Scenario: One check per day
- **WHEN** a person saves a second check for the same day
- **THEN** it takes the place of the first

## ADDED Requirements

### Requirement: Only marks are stored
The system SHALL store an intake event only when its owner marks it; an intake that is due and not marked SHALL need no stored row (Q2630). Only an intake that is due on that day, or one already marked, can be marked. The owner can change a mark or clear it. A mark SHALL be accepted only within the bounds already used for nutrition days (Q454, Q2621). When a protocol changes during a day, the marks of that day SHALL be kept with the dose they were made for, and an intake of the new version that has the same intervention name, order among equal names, and occurrence as a marked one SHALL be shown with that mark and SHALL NOT be asked again (Q2622).

#### Scenario: First mark stores the event
- **WHEN** the owner marks a due intake that has no stored event
- **THEN** one event is stored with that state, the owner as the person who set it, and the time
- **AND** marking the same intake again changes that event and stores no second one

#### Scenario: Clearing a mark makes the intake pending again
- **WHEN** the owner clears the mark of an intake
- **THEN** the intake has no state
- **AND** it is counted as not marked

#### Scenario: An intake that is not due cannot be marked
- **WHEN** a mark is sent for a day on which the plan does not make that intake due, or for a day outside the bounds
- **THEN** the mark is refused
- **AND** nothing is stored

#### Scenario: A marked intake is not asked twice after a change
- **WHEN** the owner marked an intake in the morning and changed its dose later on the same day
- **THEN** the day shows that intake once, marked, with the dose it was marked for
- **AND** the export of that day holds one intake, not two

#### Scenario: A pause keeps the marks of the day
- **WHEN** the owner marked three intakes and then paused the protocol on the same day
- **THEN** the three marks are still listed and counted
- **AND** nothing else is due on that day

### Requirement: An intervention has a typed schedule
The system SHALL let the owner give each intervention of a protocol a typed schedule, in the form of `pills-management` "Intake cadence is typed", with a first day. The first day SHALL be required for a schedule by interval before the protocol leaves `Draft`, so that no other change can shift the days. Nothing SHALL be derived from the free-text schedule. Adding or changing the schedule, its first day, the phase or the catalog link SHALL NOT change the start date of the exposure in any export or chart.

#### Scenario: Schedule saved with the protocol
- **WHEN** the owner sets "every second day" with a first day on an intervention and saves
- **THEN** the protocol returns that schedule as a typed value and the free text is left as it was
- **AND** a schedule with an unknown mode or key is refused with a message that names the intervention

#### Scenario: An interval keeps its days after a dose change
- **WHEN** an intervention is due every second day and the owner changes its dose
- **THEN** the due days after the change follow the same first day

#### Scenario: Adding a schedule does not restart the exposure
- **WHEN** the owner adds a typed schedule to an intervention that has been in the active protocol since version 1
- **THEN** the exported start date of that intervention is the same as before

### Requirement: Each adherence figure states where its counts come from
The system SHALL say, with each adherence figure, what its counts are built from: for intakes the protocol versions; for therapy sessions the stored sessions (Q377); for exercise sessions the present exercise profile, because no earlier one is kept (Q476); for nutrition days only the days logged, with no number of days due (Q453). It SHALL say that the figure rests on the person's own marks.

#### Scenario: Therapy adherence counts stored sessions
- **WHEN** a therapy has stored sessions in a period
- **THEN** its adherence counts those sessions by state
- **AND** the answer says that only created sessions are counted

#### Scenario: Nutrition days give counts only
- **WHEN** the nutrition days of a period are asked for
- **THEN** the answer gives the number followed and the number deviated
- **AND** it gives no number due and no fraction

### Requirement: The history shows each day
The system SHALL show the daily log of a period as a table with one row for each day: the counts of each kind and the wellness check. A day with nothing logged SHALL say so. No value SHALL be carried over, averaged or estimated.

#### Scenario: History lists each day and fills no gap
- **WHEN** the owner opens a period in which one day has no mark and no wellness check
- **THEN** every day of the period has one row
- **AND** the row of that day says that nothing was logged

### Requirement: Measurements appear on Today
The Today list SHALL show, beside the intakes and sessions, a measurement that is to do now (never measured), due, coming up within the number of days the owner chose, past its planned date, or overdue, and an appointment of that day, worded as `measurement-planning` words them. These items SHALL carry no "done" action: a measurement is done when its result is recorded. No push message and no e-mail SHALL be sent (Q144).

#### Scenario: Overdue measurement appears on Today
- **WHEN** a safety measurement is overdue
- **THEN** Today lists it with the overdue sentence of the planner and a link to the planner
- **AND** the sentence names the intervention when the reason is the safety rule of a substance, and otherwise the reason
- **AND** the item has no "done" action and no message leaves the app

### Requirement: The daily log is public
The system SHALL publish, read-only and without sign-in, the marks, adherence, wellness checks (notes included) and history of every person who has accepted the public-by-default posture (`accounts-and-profiles`), under that person's public profile (Fabio 2026-12-29, Q2608). It SHALL NOT offer a private option for a single entry, and each page where such data are entered SHALL say, before saving, that everybody can read them. Before that acceptance is recorded nothing of the person SHALL be public. Only the owner SHALL write. A published protocol SHALL hold the whole typed schedule with its first day, the catalog link, the phase, and the interval and the optional mark of a measure; a copy of it SHALL NOT receive the first day and the phase, because they describe the other person's use. No e-mail address, credential or session datum SHALL ever be in a public answer. Erasing the account SHALL remove the daily log and its public view.

#### Scenario: Anyone reads the daily log of a person
- **WHEN** a visitor without an account opens the log of a person who accepted the public posture
- **THEN** marks, adherence, wellness checks and history are shown as the owner sees them, without any control to change them
- **AND** the answer holds no e-mail address

#### Scenario: Nothing is public before the acceptance
- **WHEN** a person has not accepted the public posture
- **THEN** the public address answers "not found", as for a name that does not exist

#### Scenario: Only the owner writes the daily log
- **WHEN** a signed-in user tries to change a mark or a wellness check of another user
- **THEN** the change is refused and nothing is stored

#### Scenario: A copied protocol leaves out the first day and the phase
- **WHEN** a published protocol with a first day and a phase is copied
- **THEN** the public view holds both and the copy holds neither

#### Scenario: Erasure removes the daily log
- **WHEN** the owner erases the account with the choice "delete everything"
- **THEN** the marks and the wellness checks of that person are removed
- **AND** the public address answers "not found"

### Requirement: What is taken outside the schedule can be recorded
The system SHALL let the owner record something taken that was not due: a substance of the protocol whose schedule is "only when needed", an extra dose, or something outside the protocol. A record SHALL hold the day, an optional time, the name, optionally the catalog substance, and an amount with its unit or neither. It SHALL NOT count in adherence, which concerns only what was due, and SHALL be shown beside it, in the history, on the public log and, as something taken, in the exports. An intervention "only when needed" SHALL never be due and SHALL NOT be listed as lacking a schedule.

#### Scenario: A substance taken when needed
- **WHEN** the owner records an intake of an intervention whose schedule is "only when needed"
- **THEN** the day shows it with its amount and time, and adherence does not change

#### Scenario: Something outside the protocol
- **WHEN** the owner records a product that is in none of their protocols
- **THEN** it is stored under the name given, without guessing a catalog substance

### Requirement: Several intakes are marked with one action
The system SHALL let the owner mark every intake of a time of day that is not marked yet as taken as planned with one action, and undo it. The action SHALL name how many intakes it marks. It SHALL store one mark for each intake, as if each had been marked, and SHALL NOT touch an intake already marked.

#### Scenario: The morning in one tap
- **WHEN** five intakes are due in the morning, one is marked as skipped, and the owner chooses "Mark the other 4 as taken"
- **THEN** four marks are stored and the skipped one stays

#### Scenario: One undo for the group
- **WHEN** the owner chooses "Undo" after marking a group
- **THEN** the marks of that action are cleared and no other

### Requirement: The daily log and the planner are in the personal export
The full personal data export SHALL hold the marks, the records outside the schedule, the wellness checks, the appointments and the planner setting, in the same units and words as stored.

#### Scenario: The export holds the daily log
- **WHEN** the owner exports their data
- **THEN** every stored row of the daily log and of the planner is in the export

### Requirement: Adherence has three colour bands
The system SHALL give each adherence percentage one of three bands from two stored settings: green at or above the upper limit, orange from the lower limit up to it, red below the lower limit (Q2606). The band SHALL always be shown with its word and the percentage, never by colour alone. When fewer than the set share of the due events is marked, the system SHALL give no band and SHALL say that too little was marked. The limits SHALL be described as display limits of this site and not as clinical limits.

#### Scenario: Each band has its colour and its word
- **WHEN** adherence is computed at, just below and far below the upper limit
- **THEN** the band is green, orange and red in turn, each with its word and the percentage

#### Scenario: Too few marks give no band
- **WHEN** a person marked fewer than the set share of the due intakes, all as done
- **THEN** no band is given and the page says that too little was marked

### Requirement: A wellness scale is a labelled choice
Each wellness scale SHALL be a named group of five choices, each with its word, usable by keyboard and screen reader, and none preselected.

#### Scenario: A wellness scale works by keyboard
- **WHEN** a person uses the wellness form with a keyboard
- **THEN** each scale is reached as a group with a name and five named choices
- **AND** a scale left untouched stays empty
