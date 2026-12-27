## ADDED Requirements

### Requirement: Dashboard values are computed from stored data and say what could not be determined
The system SHALL compute every dashboard view (personal dashboard, biomarker series, clocks, public dashboard) from stored rows at request time, by deterministic code and without any AI model, so that the same stored data give the same payload apart from the generation time and ages counted in days. Every derived element SHALL carry a status `ok`, `not_determinable` or `unavailable`, and, unless `ok`, a reason from a closed list. `not_determinable` SHALL mean that the data or the cited reference needed is missing; `unavailable` SHALL mean that the module that supplies the element is not present on this instance. The system SHALL NOT show a missing element as zero, as an estimate or as a number without its words, and SHALL NOT leave it out silently.

#### Scenario: Same data, same dashboard
- **WHEN** the personal dashboard is read twice and no stored row changed in between
- **THEN** the two payloads are equal apart from the generation time and the ages in days
- **AND** no AI model was called

#### Scenario: A missing reference is named, not hidden
- **WHEN** an analyte has results but no stored range and no stored trend rule
- **THEN** its tile shows the latest value with its unit, date and validation state
- **AND** the range status and the trend each say `not_determinable` with their reason, and no number is shown in their place

#### Scenario: A module that is not present is reported as not available
- **WHEN** no module supplies the cohort comparison on this instance
- **THEN** the cohort element of every tile is `unavailable` with the reason `module_not_available`
- **AND** the page says in words that this part is not available on this instance

### Requirement: One analyte is readable across all reports
The system SHALL return, for the signed-in owner only, every result of one analyte across all their lab reports in date order, each with its result and report identifiers, its date and whether the date is the collection or the report date, the value and unit as reported, the value in the analyte's unit when one is stored, laboratory, method and validation state. Results in state `retracted` or `disputed` SHALL be listed with their state and SHALL be left out of the latest value, the range status, the trend and every signal. A result with no date, or with no value in the analyte's unit, SHALL be listed with the reason and SHALL NOT be plotted or fitted. The system SHALL record a change point between two consecutive results that count whose laboratory or method differ.

#### Scenario: Series across reports
- **WHEN** the owner has results of one analyte in three reports
- **THEN** the series lists the three results in date order, each with its report, laboratory, method and validation state
- **AND** another signed-in user who reads the same analyte sees only their own results

#### Scenario: Retracted and disputed results are left out of the computations
- **WHEN** the newest result of an analyte is retracted
- **THEN** the latest value of the tile is the newest result that is neither retracted nor disputed
- **AND** the retracted result is still listed on the biomarker page with its state

#### Scenario: A change of laboratory is flagged
- **WHEN** two consecutive results of an analyte come from different laboratories or methods
- **THEN** a change point is recorded between them and the page names what changed
- **AND** the chart does not join the two results with a line

#### Scenario: A result in another unit is listed, not plotted
- **WHEN** a result was reported in a unit for which no conversion to the analyte's unit is stored
- **THEN** it is listed with the value and unit as reported and the reason `no_value_in_analyte_unit`
- **AND** it is not plotted and is not used for a trend

### Requirement: Range status uses the owner's age and sex at the date of the result
The system SHALL compare each result that counts with the laboratory reference range, the optimal range and the safety threshold, kept as three separate answers, using the rows that apply to the owner's sex and to the owner's age in completed years at the date of that result, taken from the stored profile. When the date of birth or the sex is not stored, only rows without that stratum SHALL apply and the payload SHALL name what is missing. The three answers SHALL never be merged into one.

#### Scenario: Stratified range applies when the profile is complete
- **WHEN** a reference range is stored for one sex and one age band, and the owner's profile holds a matching sex and date of birth
- **THEN** a result dated inside that age band is compared with that range and the range's source is shown

#### Scenario: Missing birth date is named
- **WHEN** the owner's profile has no date of birth and only age-banded ranges are stored for an analyte
- **THEN** the range status is `not_determinable` and the page says that the date of birth is missing

### Requirement: Intervention spans come from the protocol history
The system SHALL derive the spans drawn over a biomarker chart from the versions of the owner's protocols: a span SHALL start by the rule already used for the export start date (`docs/omop/drug-exposure-mapping.md`), SHALL end on the date of the first later version in which the item is absent or the protocol is not active, and SHALL stay open while the item is active. A span SHALL carry the protocol title, the first and the last version number of the run and the item's stored name, amount, unit and schedule. A protocol in Draft has no version and SHALL give no span. A configured therapy SHALL give one open span from its start date. The system SHALL NOT infer a span from intake events or from the text of a schedule. This requirement states how the spans of "Intervention timeline overlaid on biomarker chart" are obtained.

#### Scenario: A dose change ends one span and starts another
- **WHEN** version 2 of an active protocol changes the amount of one intervention
- **THEN** the chart shows one span for the earlier amount labelled with version 1, ending on the date of version 2, and one open span for the new amount labelled with version 2

#### Scenario: A paused protocol closes its spans
- **WHEN** a version sets the protocol to paused
- **THEN** every open span of that protocol ends on the date of that version
- **AND** a later version that sets it to active starts new spans from the date of that later version

#### Scenario: A draft gives no span
- **WHEN** the owner has only a Draft protocol
- **THEN** no span is drawn and the table lists no active intervention for any measurement

### Requirement: Trend rules are stored with a cited source
The system SHALL evaluate a sustained trend and a sudden jump only with a stored rule that carries a cited source and states the minimum number of points, the slope threshold and the goodness-of-fit threshold, and the jump criterion (M09-Q6). The system SHALL ship no rule. It SHALL never fit fewer than three results, whatever a rule says, and a rule asking for fewer than three SHALL be refused when it is stored. Without a rule for the analyte and without a generic rule, the system SHALL draw no fitted line, raise no trend alert and say that no rule is stored. The evaluation SHALL use only the most recent run of results that share laboratory and method. A raised alert SHALL state the slope per 365 days in the analyte's unit, the coefficient of determination, the standard error of the slope, the results used, and the rule with its source. This requirement states where the thresholds of "Trend alerts" come from.

#### Scenario: No rule, no trend
- **WHEN** an analyte has eight results and no trend rule is stored
- **THEN** the trend is `not_determinable` with the reason `no_rule`, no line is fitted and no alert is raised

#### Scenario: Fewer than three results is always insufficient
- **WHEN** an analyte has two results that count
- **THEN** the trend is `not_determinable` with the reason `insufficient_points`, whether or not a rule is stored

#### Scenario: A rule below the floor is refused
- **WHEN** a trend rule with a minimum of two points is saved
- **THEN** it is refused and nothing is stored

#### Scenario: A trend is not fitted across a change of laboratory
- **WHEN** a series has results from one laboratory followed by results from another, the whole series has as many results as the stored rule asks for, and the newer laboratory alone has fewer
- **THEN** only the results of the newer laboratory are considered and the trend is `not_determinable` with the reason `insufficient_points`
- **AND** the page says that earlier results come from another laboratory and are not fitted together with the newer ones

#### Scenario: A raised trend names its rule and its source
- **WHEN** a sustained-trend alert is raised
- **THEN** it states the slope per 365 days, the coefficient of determination, the standard error, the results used with their dates, and the name, version and address of the rule's source

#### Scenario: No trend rule is seeded
- **WHEN** the system is installed
- **THEN** it holds no trend rule until one is entered with a source

### Requirement: Critical-value signal uses the stored safety threshold only
The system SHALL show a critical-value signal on a tile, on the biomarker page and on the doctor sheet when the latest result that counts lies below or above the single safety threshold stored for the analyte, and SHALL name the bounds of that threshold and its source. With no stored threshold, or with several, it SHALL show no such signal. The signal SHALL offer the way to "prepare for my doctor" and SHALL NOT name a compound to take or stop, or a dose.

#### Scenario: Latest value beyond the stored threshold
- **WHEN** the latest result of an analyte is above its stored safety threshold
- **THEN** the tile shows the signal with the threshold bounds and source, in words and not by colour alone
- **AND** the signal links to "prepare for my doctor" and contains no advice about a compound or a dose

#### Scenario: No threshold, no signal
- **WHEN** no safety threshold is stored for an analyte, or more than one is
- **THEN** no critical-value signal is shown and the safety status says why

### Requirement: Unmeasured safety markers are stated as facts
The system SHALL state, on the tile of an analyte that has a safety reason (a `safety` purpose in the owner's protocol, or a stored safety rule), either that it was never measured or how many days ago it was last measured, together with the start date of the intervention that gives the reason. The system SHALL use the word "overdue" only when a stored cadence rule of `measurement-planning` says so.

#### Scenario: Safety marker never measured
- **WHEN** an active protocol version lists an analyte with the purpose `safety` and the owner has no result of it that counts
- **THEN** the tile says that the marker is monitored for safety, since when the intervention has been active, and that it was never measured

#### Scenario: Overdue needs a cadence rule
- **WHEN** the last result of a safety marker is old and no cadence rule is available
- **THEN** the tile states the number of days since the last result and does not say "overdue"

### Requirement: A computed clock names its inputs, constants and age
The system SHALL show each computed biological-clock reading with the name of the method, the version of the constants used, the results it was computed from, the laboratories of those results, the date, and the chronological age in completed years that was used. When a clock cannot be computed, the clocks group SHALL say why with the reason the computation returned. Readings of different clocks SHALL NOT be averaged, subtracted or drawn on one axis.

#### Scenario: A computed clock names its inputs and constants
- **WHEN** a report holds every input of the computed clock and the profile holds a date of birth
- **THEN** the reading is listed with the constants version, the identifiers and dates of the inputs, their laboratories and the age used

#### Scenario: A clock that cannot be computed says why
- **WHEN** an input of the computed clock is missing from every report
- **THEN** the clocks group lists no reading for that clock and names the missing input

### Requirement: The public dashboard shows only what the owner published
The system SHALL serve a public dashboard of a user only when the user and the profile are marked public and the owner has stored the explicit choice to publish their results; the choice SHALL be recorded with its time and the version of the statement shown, SHALL be changeable at any time, and every change SHALL be kept in an append-only log. With no stored choice nothing SHALL be public. The public dashboard SHALL show only results in state `user_confirmed` or `source_verified`, SHALL leave out every marker the owner withholds, SHALL show interventions and reasons only from published protocols, and SHALL never contain the date of birth, the e-mail address, a retained original file or a genomic item. A user who is unknown, not public or has not published SHALL get one and the same answer. The delta SHALL never be a way to order or filter people.

#### Scenario: Nothing is public before the owner chooses
- **WHEN** a user has results and has never stored a publication choice
- **THEN** the public dashboard address of that user answers "not found"
- **AND** the owner's dashboard invites the owner to choose, with publishing as the proposed answer

#### Scenario: A withheld marker is absent
- **WHEN** the owner has published and withholds one marker
- **THEN** that marker is in no public payload and its public biomarker address answers "not found"
- **AND** the other markers stay public

#### Scenario: Unconfirmed results are not public
- **WHEN** a published owner has two confirmed results and one result still in state `entered` for an analyte
- **THEN** the public series holds the two confirmed results and says that one result is not shown because it is not confirmed

#### Scenario: The date of birth is never public
- **WHEN** the public dashboard of a user with a stored date of birth is read
- **THEN** no field of the payload holds the date of birth

#### Scenario: Switching to private takes effect at once
- **WHEN** an owner who had published stores the choice `private`
- **THEN** the next request to the public dashboard answers "not found" and the change is in the log with its time

#### Scenario: Private and unknown users look the same
- **WHEN** the public dashboard of a private user and of a name that does not exist are requested
- **THEN** both answers have the same status and the same body

### Requirement: The doctor sheet is an immutable snapshot of selected items
The system SHALL let the owner choose which interventions, therapies, markers and sections go on a doctor sheet, SHALL show the composed sheet before anything is stored, and SHALL store on confirmation a snapshot that the server composes again from stored data, with its selection, its generation time and a hash of its content. A stored sheet SHALL never change; new data need a new sheet. When a stored sheet is opened, by the owner or through a link, the system SHALL mark every value that the owner has retracted or disputed since, or that no longer exists, without rewriting the snapshot. Deleting a sheet SHALL delete its links. A part of the sheet whose module is not present on the instance SHALL be named as not available and SHALL NOT be left out silently.

#### Scenario: Preview equals the stored sheet
- **WHEN** the owner previews a selection and stores it without any data changing in between
- **THEN** the stored content equals the previewed content apart from the generation time

#### Scenario: A stored sheet does not change
- **WHEN** the owner adds a lab report after a sheet was stored
- **THEN** the stored sheet and its hash are unchanged and the new results are not on it

#### Scenario: A value withdrawn later is marked
- **WHEN** the owner retracts a result that is on a stored sheet and the sheet is opened through a link
- **THEN** the value is shown as withdrawn by the owner after the sheet was generated

#### Scenario: Deleting a sheet removes its links
- **WHEN** the owner deletes a sheet that has an active link
- **THEN** the link answers like a link that never existed

#### Scenario: A part that is not available is named on the sheet
- **WHEN** no module supplies open alerts on this instance
- **THEN** the alerts section of the sheet says that alerts are not available on this instance, and still lists the signals computed from the stored data

### Requirement: Sharing link secrets and life cycle
The system SHALL create a sharing link as a random token and a password generated by the system, SHALL show both to the owner once, and SHALL store only a hash of each. A link SHALL have an expiry within the lifetimes the instance allows and SHALL NOT be created without one. The token SHALL travel in the fragment of the address and in the body of the opening request, never in a requested address. The system SHALL count consecutive wrong passwords per link, SHALL refuse every attempt, including a correct one, while the link is locked after the configured number of failures, and SHALL show the owner the number of failures, the time of the last one, the lock, the number of openings and the time of the last opening. It SHALL store no address or other trace of the person who opens a link. An unknown, expired, revoked or deleted link SHALL get one and the same answer, and no refusal SHALL contain shared data. Lifetimes, the number of failures and the lock time are settings and are not fixed by this requirement (M09-Q8, M09-Q9). This requirement states how "Time-limited password-protected sharing link" keeps its secrets.

#### Scenario: Secrets are shown once and stored only as hashes
- **WHEN** the owner creates a link
- **THEN** the answer holds the token and the password, and no later read of the link returns either
- **AND** the stored row holds a hash of each and neither in clear

#### Scenario: A link without an expiry cannot be created
- **WHEN** a link is requested without a lifetime, or with one the instance does not allow
- **THEN** the request is refused naming the lifetime and no link is stored

#### Scenario: Refusals reveal nothing
- **WHEN** an unknown token, an expired link and a revoked link are opened with any password
- **THEN** the three answers have the same status and the same body, and none holds shared data

#### Scenario: A locked link refuses even the right password
- **WHEN** the configured number of consecutive wrong passwords has been entered for a link
- **THEN** every attempt during the lock time is refused, the correct password included, and the answer says when to try again
- **AND** the owner sees the number of failures and the lock on the link

#### Scenario: No trace of the recipient is stored
- **WHEN** a link is opened
- **THEN** only the count of openings and the time of the last one change on the link, and no address or browser description is stored

### Requirement: Shared and public pages work without an account
The system SHALL show a shared sheet and a public dashboard to a person who has no account, without the application's navigation bar, sign-in prompt or install prompt, with the demo banner in demo mode, and with a print layout that holds the whole sheet as text. The shared-sheet answers SHALL ask search engines not to index them and browsers not to store them.

#### Scenario: The shared sheet prints without navigation
- **WHEN** a recipient who opened a sheet chooses "Print or save as PDF"
- **THEN** the printed pages hold the sheet with its generation date and no navigation, banner or button

#### Scenario: The link token never reaches the server in an address
- **WHEN** a recipient opens a sharing link and enters the password
- **THEN** the token is sent only in the body of the opening request, and no requested address contains it

### Requirement: Literature and cohort numbers arrive with their sources and are phrased as observation
The system SHALL show a literature value only together with its review, the attribution of that review and its retrieval date, its effect in the outcome's own units with its uncertainty, and the counts of favourable, null and unfavourable studies; and a cohort value only together with the number of people, the stratum, the adherence weighting rule and the threats to validity that apply. Sentences about a cohort SHALL be fixed templates that describe what was observed in a self-selected group and SHALL NOT state or imply a cause. When one of the two columns has nothing to show, the view SHALL say which one and why and SHALL NOT fill it. The numbers of both columns are supplied by `evidence-layer` and `analytics-and-open-data`; this capability SHALL NOT compute them.

#### Scenario: The observed column never claims a cause
- **WHEN** the cohort column is rendered in any supported language
- **THEN** its sentence has the form "among the {n} people on this protocol who qualify, the observed change was {value}" with the threats to validity listed
- **AND** no sentence says that the intervention caused the change

#### Scenario: One column missing is said, not filled
- **WHEN** an intervention has a literature review but no cohort large enough
- **THEN** the literature column is shown with its attribution and the cohort column says "not determinable" with what is missing

#### Scenario: Evidence content is attributed
- **WHEN** content of an evidence review is shown or printed
- **THEN** the name of the knowledge base, the review identifier or address and the retrieval date are shown with it

### Requirement: Percentile and age-dependent views name the missing profile field
The system SHALL show a sex- and age-normalised percentile only when the owner's profile holds the sex and the date of birth that the reference needs, and SHALL otherwise say `not_determinable` naming the missing field, as it does when the published reference does not cover the owner's stratum.

#### Scenario: Missing sex is named
- **WHEN** a percentile is requested for an owner whose profile has no sex
- **THEN** the percentile is `not_determinable` with the reason `no_sex` and the page says that the sex is missing from the profile

### Requirement: Charts have a table and a text alternative
The system SHALL give every chart a short text summary built from its data and a table that holds every value of the chart, with the interventions active on each date. The reference range, the optimal range and the safety threshold SHALL be drawn as three separately labelled bands and never as one. Range status, validation state, signals and the state of a sharing link SHALL be readable as words, not by colour alone. Every number a person reads SHALL be the text the API returned.

#### Scenario: The table says what the chart says
- **WHEN** a biomarker page shows a chart with five results and two spans
- **THEN** the table lists the five results with value, unit, date, laboratory, method and state, and for each the interventions active on that date
- **AND** the summary sentence gives the number of results, the first and last date and the latest value

#### Scenario: The three ranges stay three bands
- **WHEN** a reference range and an optimal range are stored for an analyte
- **THEN** the chart draws two bands with two labels and two sources, and the table states the status against each separately

#### Scenario: Status is readable without colour
- **WHEN** a page with tiles, signals and link states is rendered without colour
- **THEN** every status is still stated by a word

### Requirement: Dashboard words are fixed translated templates
The system SHALL return codes, numbers as text, stored names and sources from the dashboard, sheet and sharing endpoints, and no sentence. Every sentence on these pages SHALL be a translated template with values inserted by code; every status, reason, signal and quick-action code SHALL have a sentence in English, and text that falls back to English in another language SHALL be marked as English. No AI model SHALL write, select or reorder any word or number of these pages.

#### Scenario: Every code has a sentence
- **WHEN** the contract lists a status, reason, signal or quick-action code
- **THEN** the English string table holds a sentence for it, and a test fails for a code without one

#### Scenario: No AI on the dashboard
- **WHEN** any dashboard, sheet, sharing or public page is loaded
- **THEN** no request is made to an AI model, and the AI surfaces map lists these surfaces as deterministic

### Requirement: Quick actions follow the owner's state
The system SHALL choose the quick actions shown on the dashboard from a fixed list by rules on the owner's stored data, and SHALL NOT offer an action that does not apply.

#### Scenario: An action that no longer applies is not offered
- **WHEN** the owner has stored a publication choice
- **THEN** the action that asks for that choice is no longer listed, and every action listed still has a title and a subtitle

### Requirement: Dashboard contract states mappings only where the repository does
The system SHALL describe every dashboard, sheet, sharing and public endpoint in the module contract. A result in a series SHALL state the FHIR Observation and OMOP MEASUREMENT mappings of `docs/fhir/lab-report-mapping.md` and `docs/omop/measurement-mapping.md`; an intervention span SHALL state the OMOP DRUG_EXPOSURE mapping of `docs/omop/drug-exposure-mapping.md` for its name, unit, route and start date and SHALL map its end to no column; every other schema SHALL state that no mapping applies. Every LOINC code and every stored UCUM unit SHALL carry its code system.

#### Scenario: Series result is mapped, view models are not
- **WHEN** the contract check runs on the module contract
- **THEN** the series result schema carries the Observation and MEASUREMENT mappings, the span schema the DRUG_EXPOSURE mapping, and every other schema `x-mapping: none`
- **AND** every `loinc_code` and stored unit field is marked as coded with its system

## MODIFIED Requirements

### Requirement: Public dashboard grouped by biomarker family
The system SHALL present dashboards grouped by biomarker family (lipids, glucose, kidney, liver, inflammation, hormones, body composition, biological age), each stating why the group is monitored. A group SHALL be a stored row that names its expected analytes and cites its source; the system SHALL ship no group and SHALL NOT assign an analyte to a group in code (M09-Q1). The system SHALL add a group for biological clocks and a group for analytes that belong to no stored group, so that no result is hidden. The reason a marker is monitored SHALL be derived from stored data only — the purpose the owner's protocol gives the analyte, and a stored safety rule that links an active compound to it — and SHALL NOT be written by an AI model.

#### Scenario: Group shows its rationale
- **WHEN** a viewer opens the kidney group
- **THEN** it shows the markers and the reason they are monitored (which active compound requires them)

#### Scenario: No grouping is stored
- **WHEN** no group row exists
- **THEN** every analyte with a result appears under "Not in a group" and the page says that no grouping is defined yet
- **AND** nothing is reported as an error

#### Scenario: A marker without a recorded reason says so
- **WHEN** an analyte has results but is in no protocol of the owner and no safety rule names it
- **THEN** its tile says that no reason is recorded and invents none

### Requirement: Headline metric first, then organ-system grid
The system SHALL lead the personal dashboard with a single headline metric — the biological-vs-chronological age delta — shown with its uncertainty interval and the clock and laboratory declared, followed by the organ-system grid. It SHALL NOT use this metric as a reputation or ranking metric. The delta SHALL be shown only when a reading of the declared headline clock, the owner's date of birth and an uncertainty interval with a cited source are all available; otherwise the headline SHALL fall back to the data-coverage summary and SHALL state the reason (M09-Q3). Chronological age SHALL be the completed years at the date of the reading.

> RESOLVED (2026-08-04): headline number first, then the organ-system grid.

#### Scenario: Headline then grid
- **WHEN** the dashboard loads and a biological age is available
- **THEN** the biological-age delta is shown first as the headline, with its uncertainty interval, clock, and lab
- **AND** the organ-system grid follows below

#### Scenario: Graceful fallback when the clock is missing
- **WHEN** no biological age is available
- **THEN** the headline falls back to a data-coverage summary (systems covered / freshness)
- **AND** the organ-system grid still renders in full

#### Scenario: No uncertainty source, no headline delta
- **WHEN** a clock reading exists and no uncertainty interval with a cited source is available for it
- **THEN** the headline is the data-coverage summary with the reason `no_uncertainty_source`
- **AND** the clocks group still lists the reading and says that no interval is stored for it

#### Scenario: The delta orders nothing
- **WHEN** any list of people or protocols is requested
- **THEN** no endpoint accepts the delta as a sort or filter key and no page ranks by it

### Requirement: Doctor protocol sheet
The system SHALL generate a "protocol sheet" for a physician: everything taken, doses, timing, since when, markers monitored with rationale, trends, and open alerts — as a link that needs no account and as a PDF. The link SHALL be a sharing link (see "Time-limited password-protected sharing link"). Until a PDF library is approved, the PDF SHALL be produced from the print layout of the sheet through the browser's print function, and the sheet page SHALL offer that action (M09-Q12). A dose recorded per body weight SHALL be printed per body weight; the sheet SHALL NOT derive an absolute dose from it.

#### Scenario: Handover artifact
- **WHEN** a user chooses "prepare for my doctor"
- **THEN** the system generates the sheet as link + PDF
- **AND** it is legible without a platform account

#### Scenario: Everything taken is listed with its start date
- **WHEN** the owner stores a sheet with every item selected
- **THEN** it lists each intervention of the active protocols with amount, unit, schedule, route and the date it started, and each configured therapy with its parameters and start date

#### Scenario: A per-weight dose stays per weight
- **WHEN** an intervention on the sheet is recorded per body weight
- **THEN** the sheet prints the per-weight amount and unit with its provenance tag and no absolute dose
