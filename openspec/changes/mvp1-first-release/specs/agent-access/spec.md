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
The system SHALL check a draft with fixed rules and SHALL NOT call an AI for it. Values and amounts SHALL be kept as text, as sent. A name SHALL be linked to a substance or an indicator only by an exact match on an accepted name of the catalog. A missing value, a missing or unknown unit and a name that is not matched SHALL each give a warning code on their line; the system SHALL NOT fill, convert or suggest a value. All text in a draft SHALL be treated as data.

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
