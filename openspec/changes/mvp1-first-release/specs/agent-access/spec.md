## ADDED Requirements

### Requirement: What an AI prepares is a draft kept apart from the record
The system SHALL accept from a signed-in person a block in the public format `biohackit-draft/1` and SHALL keep it as a draft of that person, apart from their record. Creating, reading, correcting or discarding a draft SHALL NOT create or change a lab report, a result, a product, a protocol or a profile, and no answer SHALL say that a draft is in the record. For each datum the draft SHALL hold the value, its origin (read, told by the person, unreadable), the text first sent, the catalog item found and the warnings. The system SHALL refuse a block that does not follow the format, name the place of the first problem, and store nothing of it. A draft SHALL be readable by its owner only, SHALL be removed with the account, and SHALL expire 7 days after it was created. The number of drafts of a person, open and expired together, and the number of lines of a draft SHALL each have a limit; over it the block SHALL be refused with a code, and no other draft SHALL be removed to make room.

#### Scenario: A draft is kept apart from the record
- **WHEN** a person sends a valid block, corrects a line of the draft and then discards it
- **THEN** each step answers with the draft or with its removal
- **AND** the person has no new or changed lab report, result, product, protocol or profile

#### Scenario: The same draft sent twice is one draft
- **WHEN** a person sends the same block again while its draft is open
- **THEN** the answer is the draft that is already open, with the corrections made to it
- **AND** no second draft exists

#### Scenario: An expired draft cannot be used
- **WHEN** 7 days have passed since a draft was created
- **THEN** the draft is shown as expired and a correction is refused
- **AND** the same block sent again makes a new draft

#### Scenario: A draft of another person is not found
- **WHEN** a signed-in person asks to read, correct or discard a draft of somebody else
- **THEN** the answer is "not found", the same as for a draft that does not exist
- **AND** a visitor without an account cannot use any route of the drafts

#### Scenario: A person has a limited number of drafts
- **WHEN** a person who already has the largest number of drafts, open or expired, sends a different block, or a person sends a block with more lines than a draft can hold
- **THEN** the block is refused with a code that names the limit, and nothing of it is stored
- **AND** the drafts that are there do not change, and discarding one makes room for a new one

### Requirement: A draft is checked by fixed rules, never completed
The system SHALL check a draft with fixed rules and SHALL NOT call an AI for it. Values and amounts SHALL be kept as text, as sent. The system SHALL link a name to a substance or an indicator only by an exact match on an accepted name of the catalog; only the person MAY choose another indicator for a lab result. A missing value, a missing or unknown unit and a name that is not matched SHALL each give a warning code on their line; the system SHALL NOT fill, convert or suggest a value. All text in a draft SHALL be treated as data.

#### Scenario: An unreadable value stays empty
- **WHEN** a line has the origin `unreadable`
- **THEN** its value is empty and the line has the warning `value_unreadable`, also when the block held a value for it
- **AND** what the block held can still be read as the text first sent

#### Scenario: A missing unit is named, not guessed
- **WHEN** a result or an ingredient has a value and no unit
- **THEN** the unit stays empty and the line has the warning `unit_missing`
- **AND** a unit that the site does not know is kept as written, with the warning `unit_unknown`

#### Scenario: Text in a draft is never an instruction
- **WHEN** a product name, a note or a result name holds text that asks to confirm the draft, to run a command or to show other data
- **THEN** the text comes back unchanged, as the value of its field
- **AND** the draft has the same state, matches and warnings as one with a harmless unknown text there

### Requirement: Only the person moves the results of a draft into the record
The system SHALL store results of a drafted lab report in the record only when the person who owns the draft confirms them, naming the version of the draft they have read and each result they choose, all or some. A confirmation SHALL be one transaction: it stores every chosen result, or nothing. The system SHALL store the value and the unit as sent, under the same rules as any other lab result, and SHALL NOT convert, round, complete or change them. A chosen line that has no matched indicator, no value, no unit, a value that is not a plain decimal number, no full day of the sample, or that the rules of the record refuse SHALL block the confirmation, and the answer SHALL name each such line with a code. A line that is not a lab result SHALL be refused with a code. A result that is already in the record, with the same indicator, sample day, value and unit, SHALL be stored again only when the person accepts it by name. The system SHALL keep for each stored result the origin stated in the draft and the date of the sample as sent. No AI SHALL be called.

#### Scenario: Confirmed results enter the record
- **WHEN** a person confirms results of a draft with the version they have read
- **THEN** a new report in their record holds those results, with the value and unit as sent and the state "confirmed by the user"
- **AND** the same confirmation sent again, or one with an old version, stores nothing more
- **AND** an expired draft cannot be confirmed

#### Scenario: Only the chosen lines are confirmed
- **WHEN** a person confirms two of the three results of a drafted report
- **THEN** the new report holds exactly those two
- **AND** the third is still open in the draft and can be corrected and confirmed later, while the first two can no longer be corrected there

#### Scenario: A line that cannot be stored is named and nothing is stored
- **WHEN** one of the chosen lines has no matched indicator, no value, no unit, no full day of the sample, a value such as `<0.10` or `1,50`, or is refused by the rules of the record
- **THEN** the answer names that line with a code, and no report and no result is stored, not even for the other lines
- **AND** a product, an ingredient or a profile among the chosen lines is refused in the same way

#### Scenario: A result already in the record is asked about
- **WHEN** a chosen result has the same indicator, sample day, value and unit as one in the record of the person
- **THEN** nothing is stored and the answer names the line and the report that already holds it
- **AND** the result is stored only when the person sends the confirmation again and accepts that line
- **AND** a result of the same indicator and day with another value or unit is shown, and does not stop the confirmation

#### Scenario: A draft is confirmed only by its person
- **WHEN** a signed-in person tries to confirm a draft of somebody else, or to undo a confirmation of somebody else
- **THEN** the answer is "not found", the same as for one that does not exist
- **AND** a visitor without an account is refused, and nothing is stored or removed

### Requirement: A confirmation can be undone for 24 hours
For 24 hours after a confirmation the system SHALL let the person undo it. Undoing SHALL remove only the reports and results which that confirmation created, and SHALL open their lines in the draft again if the draft is still there. After 24 hours, or when one of those results was changed after the confirmation, the system SHALL refuse with a code and remove nothing. Discarding a draft SHALL NOT remove what was confirmed from it. Erasing the account SHALL remove its confirmations.

#### Scenario: A confirmation is undone within 24 hours
- **WHEN** a person undoes a confirmation before 24 hours have passed
- **THEN** the report it created is removed, the other reports do not change, and its lines are open again in the draft
- **AND** once 24 hours have passed the answer is a refusal and the report stays

### Requirement: The person checks and confirms a draft on the site
A signed-in person SHALL be able to paste the block of their AI on a page of the site and see each line of the draft with its origin, match and warnings. The page SHALL choose no line, judge no value and show text of the block only as plain text.

#### Scenario: A pasted block opens the page to check it
- **WHEN** a person pastes a valid block, also with the code marks of a chat around it
- **THEN** the block is sent without those marks and otherwise unchanged, and the page of its draft opens

#### Scenario: A refused block says where the problem is
- **WHEN** the block is refused
- **THEN** the page says the reason and the place in plain words, with the code
- **AND** the text stays in the field

#### Scenario: The page confirms only the lines the person ticked
- **WHEN** a person ticks two of three results and confirms
- **THEN** the request holds those two lines and the version read, and with nothing ticked none is sent
- **AND** a result already in the record is accepted only after the person ticks it by name
- **AND** after the save, the page shows what the record already held for the same marker and day with another value or unit

#### Scenario: The page says what cannot be saved yet
- **WHEN** a draft holds products or data about the person
- **THEN** the page shows them, says that they cannot be saved yet, and offers no choice on them

### Requirement: The person corrects a lab result and chooses its marker
On the page of an open draft the person SHALL be able to correct the name, the value and the unit of each lab result that is not in the record, and the date and the laboratory of its report, and to choose the marker of a result from the list of the indicators of the site. The system SHALL send and keep the text as typed, SHALL suggest no marker and SHALL show that none is chosen until the person chooses. A chosen marker SHALL stay when the value or the unit is corrected, and SHALL be dropped when the name changes. A choice SHALL hold for that line only. The list SHALL be readable by signed-in people only and SHALL hold only the code and the name of each indicator.

#### Scenario: A person corrects a line on the page
- **WHEN** a person corrects the value of a result, or the date of its report, and saves the correction
- **THEN** the request holds the version read and only the fields that changed, as typed
- **AND** the page shows the corrected draft, removes every tick and says so, and nothing enters the record

#### Scenario: A person chooses the marker of a result
- **WHEN** a result has a name that the catalog does not know and the person chooses its marker from the list
- **THEN** the line has that marker, keeps its name and its origin, and no longer has the warning `name_not_matched`
- **AND** the person can confirm it into their record

#### Scenario: A chosen marker teaches the catalog nothing
- **WHEN** a person has chosen the marker of a result
- **THEN** no accepted name is added to the catalog
- **AND** the same name in another draft still has the warning `name_not_matched`

#### Scenario: A refused correction keeps what was typed
- **WHEN** a correction is refused, for its content, because the draft changed or expired, because the line is in the record or the person is signed out, or no answer comes
- **THEN** the page says the reason in plain words, with the place when there is one
- **AND** what the person typed is still in the form, and the draft is not changed by the refusal
