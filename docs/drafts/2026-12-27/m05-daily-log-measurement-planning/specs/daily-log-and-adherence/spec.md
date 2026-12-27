## MODIFIED Requirements

### Requirement: Daily check-off with dose and slot pre-resolved
The system SHALL present a daily check-off of intakes with dose and time-slot already resolved from the plan. The intakes due on a day SHALL be computed from the protocol version in effect on that day (see `measurement-planning`, "One protocol timeline serves the log, the planner and the binding of measurements") and from the typed cadence of each intervention of that version. Nothing SHALL be due before the first tracked day of the protocol, or on a day on which the version in effect is not `Active`. An intervention of an active version that has no typed cadence SHALL be listed as having no typed schedule and SHALL NOT be shown as due. The same day and the same stored versions SHALL always give the same list.

#### Scenario: One-tap logging
- **WHEN** a user opens the daily log
- **THEN** each due intake shows its resolved dose and slot
- **AND** the user marks it without re-entering dose

#### Scenario: Due intakes follow the version in effect
- **WHEN** the owner changed the dose of an intervention on a day, which created a new protocol version
- **THEN** the check-off of a later day shows the dose of the new version
- **AND** the check-off of an earlier day still shows the dose of the version that was in effect then

#### Scenario: An intervention without a typed schedule is listed, not dropped
- **WHEN** an active protocol version holds an intervention that has only a free-text schedule
- **THEN** the daily log lists it as having no typed schedule, with a link to the protocol
- **AND** it is not shown as due and is not counted in adherence

#### Scenario: Nothing is due while the protocol is not active
- **WHEN** the version in effect on a day is `Paused` or `Completed`, or the protocol is a `Draft`
- **THEN** no intake of that protocol is due on that day

#### Scenario: Same day, same list
- **WHEN** the check-off of a past day is read twice, any time apart, with no change to the protocol versions
- **THEN** both reads list the same intakes in the same order
- **AND** the list does not depend on whether the application was running on that day

### Requirement: Four-state adherence
The system SHALL record adherence in four states: taken-as-planned | partial-dose | intentionally-skipped | forgotten (stored as `done`, `partial`, `skipped`, `missed`, Q150), and compute daily and cumulative adherence. For a day or a period and for one kind of event, adherence SHALL be given as the number of due events, the number in each state and the number not marked, together with one fraction: the events marked `done` over all marked events. An event that is not marked SHALL NOT be counted in the fraction and SHALL be reported apart. When no event is marked, no fraction and no percentage SHALL be given. Counts of different kinds of event (intakes, therapy sessions, exercise sessions, nutrition days) SHALL NOT be added into one figure. This requirement sets no threshold, no weight and no minimum count (M05-Q5).

#### Scenario: Intentional skip is distinct from forgotten
- **WHEN** a user marks a dose intentionally-skipped
- **THEN** it is stored distinctly from "forgotten"
- **AND** both feed the adherence percentage that qualifies results

#### Scenario: Daily adherence shows its counts
- **WHEN** a day has ten due intakes, of which seven are marked done, one partial, one skipped, none missed, and one is not marked
- **THEN** the adherence of that day gives ten due, seven done, one partial, one skipped, none missed and one not marked
- **AND** the fraction is seven of nine, shown together with those counts

#### Scenario: An intake that is not marked is not counted
- **WHEN** a due intake has no mark
- **THEN** it is counted neither as taken nor as missed
- **AND** it is in the number of intakes not marked

#### Scenario: No marked intake, no percentage
- **WHEN** no intake of a period is marked
- **THEN** no fraction and no percentage is given, and the page says that nothing was marked
- **AND** neither zero nor one hundred is shown in its place

#### Scenario: Cumulative adherence over a period
- **WHEN** adherence is asked for one protocol from one date to another
- **THEN** the counts are those of the intakes of that protocol due in the period, under the version in effect on each day
- **AND** the answer names the protocol and the period

#### Scenario: Kinds are never mixed into one figure
- **WHEN** a day has due intakes and a due exercise session
- **THEN** adherence is given separately for the intakes and for the exercise sessions
- **AND** no figure combines them

### Requirement: Wellness check
The system SHALL capture a daily subjective wellness check — mood 1–5, energy 1–5, sleep hours, sleep quality 1–5, free notes. There SHALL be at most one check for a person and a day. Every part is optional, and a check with no part SHALL NOT be stored. Sleep hours SHALL be entered as the hours and minutes slept in the night that ended on that day and SHALL be stored without rounding. A value outside its scale SHALL be refused. Nothing SHALL be filled in for a part or a day that the person left empty. The person can change or remove a check. The free note SHALL be readable by its owner only (M05-Q7).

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
- **AND** the day still has one check

#### Scenario: A day without a check has no values
- **WHEN** the series is read over a period that holds days with no check
- **THEN** those days hold no value
- **AND** no value is carried over from another day or averaged in

### Requirement: Adherence qualifies data downstream
The system SHALL make adherence available to analytics so a low-adherence contribution can be down-weighted or excluded. For a protocol and a period the system SHALL give the counts and the fraction of "Four-state adherence" through a service that other modules call and through the owner's API. The figure SHALL be computed, when it is asked for, from the stored protocol versions and the stored marks, so that it is the same whenever it is asked. This capability SHALL NOT set the rule for down-weighting or exclusion; that rule is declared in `analytics-and-open-data`.

#### Scenario: 35% adherence flagged
- **WHEN** a contribution has 35% adherence
- **THEN** analytics can exclude or down-weight it versus a 95% contribution (see `analytics-and-open-data`)

#### Scenario: Adherence of a period is reproducible
- **WHEN** the adherence of a protocol over a past period is computed twice, with no change to its versions or its marks
- **THEN** both results hold the same counts
- **AND** each count can be traced to the due intakes and the marks it was made from

## ADDED Requirements

### Requirement: Only marks are stored and what is due is computed
The system SHALL store an intake event only when its owner marks it. A due intake that is not marked SHALL have no state and SHALL need no stored row; this takes the place of "the event is stored without a state" in the M04 scenario "A pending event has no state" (M05-Q1). An intake SHALL be named by its protocol, the version in effect, the intervention, the day and the occurrence within the day. Only an intake that is due on that day, or one that is already marked, can be marked. The owner can change a mark or clear it, and a cleared intake is pending again. A mark made under a version that is no longer the version in effect on that day SHALL be kept and SHALL be shown as made before the plan changed (M05-Q19).

#### Scenario: First mark stores the event
- **WHEN** the owner marks a due intake that has no stored event
- **THEN** one event is stored with that state, the owner as the person who set it, and the time
- **AND** marking the same intake again changes that event and stores no second one

#### Scenario: Clearing a mark makes the intake pending again
- **WHEN** the owner clears the mark of an intake
- **THEN** the intake has no state
- **AND** it is counted as not marked

#### Scenario: An intake that is not due cannot be marked
- **WHEN** a mark is sent for a day on which the plan does not make that intake due
- **THEN** the mark is refused
- **AND** nothing is stored

#### Scenario: A mark made before a plan change is kept
- **WHEN** the owner marked an intake in the morning and changed the protocol later on the same day
- **THEN** the mark is still stored and is listed for that day as made before the plan changed
- **AND** the intakes of the new version are listed as not marked

### Requirement: A protocol intervention carries its typed cadence
The system SHALL let the owner give each intervention of a protocol a typed cadence, in the form of `pills-management`, "Intake cadence is typed", with an optional first day from which an interval counts. The cadence SHALL be stored in the protocol and in each version snapshot. It is optional, and nothing SHALL be derived from the free-text schedule. After `Draft`, a change of cadence SHALL create a new version with a reason, like any other change (M05-Q4).

#### Scenario: Cadence saved with the protocol
- **WHEN** the owner sets "every second day" on an intervention and saves
- **THEN** the protocol returns that cadence as a typed value
- **AND** the free-text schedule is left as it was

#### Scenario: A wrong cadence is refused
- **WHEN** a cadence with an unknown mode or an unknown key is sent
- **THEN** the save is refused with a message that names the intervention and the field
- **AND** nothing is stored

#### Scenario: A cadence change is a new version
- **WHEN** the owner changes the cadence of an intervention of an active protocol
- **THEN** a new version is created with the reason given
- **AND** the days before the change keep the earlier cadence

### Requirement: Marks are bounded in time
The system SHALL accept a mark only for a day that is not before the first tracked day of the protocol, not more than the stated number of days back, and not later than one day after the server's date. The bounds SHALL be the ones already used for nutrition days and exercise sessions (Q454, Q478); they are engineering defaults (M05-Q20).

#### Scenario: A day that has not come cannot be marked
- **WHEN** a mark is sent for a day later than one day after the server's date
- **THEN** it is refused with a plain message
- **AND** nothing is stored

#### Scenario: A day before tracking began cannot be marked
- **WHEN** a mark is sent for a day before the first tracked day of the protocol
- **THEN** it is refused
- **AND** nothing is stored

### Requirement: Adherence of each kind states where its counts come from
The system SHALL say, with each adherence figure, what its counts are built from. For intakes, the due events SHALL come from the protocol versions. For therapy sessions, the due events SHALL be the stored sessions (Q377). For exercise sessions, the due events SHALL come from the exercise profile as it is now, because no earlier profile is kept (Q476). For nutrition days, only the days the person logged SHALL be counted and no number of days due SHALL be given, because no earlier plan is kept (Q453) (M05-Q15, M05-Q16).

#### Scenario: Therapy adherence counts stored sessions
- **WHEN** a therapy has stored sessions in a period
- **THEN** its adherence counts those sessions by state
- **AND** the answer says that only created sessions are counted

#### Scenario: Nutrition days give counts only
- **WHEN** the nutrition adherence of a period is asked for
- **THEN** it gives the number of days followed and the number of days deviated
- **AND** it gives no number of days not logged

#### Scenario: Exercise counts follow the present plan
- **WHEN** the exercise adherence of a past period is asked for
- **THEN** the due sessions are those of the present exercise profile
- **AND** the answer says so

### Requirement: Daily log history is a table
The system SHALL show the daily log of a period as a table with one row for each day: for each kind of event the counts and the fraction of that day, the nutrition day, and the wellness check. A day with nothing due and nothing logged SHALL be shown as such. No value SHALL be filled in.

#### Scenario: History lists each day
- **WHEN** the owner opens the history of a period
- **THEN** each day of the period has one row with its counts, its fraction where one exists, and its wellness values

#### Scenario: History fills no gap
- **WHEN** a day has no wellness check and no mark
- **THEN** its row says that nothing was logged
- **AND** it shows no value carried over or estimated

### Requirement: Measurement reminders are shown in the app
The system SHALL show on the Today list a measurement that is due, a measurement that is overdue, a measurement coming due within the lead time the owner chose, and an appointment of that day. With no lead time chosen, a measurement SHALL appear on its due day. An overdue measurement SHALL be worded as `measurement-planning` words it. The Today read SHALL also give the number of pending items of each kind. No push message and no e-mail SHALL be sent (Q144).

#### Scenario: Measurement coming due appears on Today
- **WHEN** a planned measurement falls due within the lead time the owner chose
- **THEN** Today lists it with its due date
- **AND** it names the analyte

#### Scenario: Overdue measurement appears as a safety signal on Today
- **WHEN** a safety measurement is overdue
- **THEN** Today lists it with the sentence of `measurement-planning` that names the responsible intervention
- **AND** the item leads to the planner

#### Scenario: Today counts what is pending
- **WHEN** Today is read
- **THEN** it gives the number of intakes, therapy sessions and exercise sessions not marked, and of measurements due and overdue
- **AND** each number equals the number of items listed

#### Scenario: No message leaves the app
- **WHEN** a measurement becomes due or overdue
- **THEN** no push message and no e-mail is sent

### Requirement: Every daily-log number explains itself
The system SHALL show each adherence figure with the counts it is made of, one plain sentence that says what it means, and the statement that it rests on the person's own marks. A figure that cannot carry these SHALL NOT be shown (M05-Q22).

#### Scenario: Adherence figure with its sentence
- **WHEN** an adherence fraction is shown
- **THEN** the numbers of events marked, taken as planned and not marked are shown with it
- **AND** a sentence says that it is the share of marked events taken as planned, as the person reported them

### Requirement: Daily log data stay with their owner
The system SHALL return daily-log data (marks, adherence, wellness checks, notes, history) to their owner only. No route of this change SHALL be public. A wellness note SHALL NOT be part of any public view, public snapshot or export other than the owner's own data export. Erasing the account SHALL remove these data (M05-Q21).

#### Scenario: The log of another user is not readable
- **WHEN** a signed-in user asks for a mark, a wellness check or the history of another user
- **THEN** the answer is "not found"
- **AND** nothing about that user is returned

#### Scenario: A wellness note is never published
- **WHEN** public data are assembled
- **THEN** no wellness note is among them

#### Scenario: Erasure removes the daily log
- **WHEN** the owner erases the account with the choice "delete everything"
- **THEN** the marks, the wellness checks and the notes of that person are removed

### Requirement: Daily log pages work by keyboard, screen reader and phone
The daily-log pages SHALL meet WCAG 2.2 AA and the mobile gate of `mobile-experience`. A wellness scale SHALL be a labelled group of choices that works by keyboard. A state SHALL be shown in words, never by colour alone. A saved or failed action SHALL be announced to assistive technology.

#### Scenario: A wellness scale is a labelled choice
- **WHEN** a person uses the wellness form with a keyboard or a screen reader
- **THEN** each scale is a group with a name and five named choices
- **AND** each choice can be made without a pointer

#### Scenario: A state is not shown by colour alone
- **WHEN** a mark or a count is shown
- **THEN** its state is given in words
- **AND** colour only repeats what the words say

### Requirement: Daily log texts are translatable
Every text of the daily-log pages SHALL come from the language catalogue. Numbers and dates SHALL follow the language of the page. A text that is not yet translated SHALL be shown in English and SHALL be marked as English for assistive technology (Q86).

#### Scenario: A text not yet translated is marked as English
- **WHEN** a page is shown in a language for which a text has no translation
- **THEN** the English text is shown
- **AND** it carries the English language mark
