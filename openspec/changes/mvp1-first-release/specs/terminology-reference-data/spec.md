## ADDED Requirements

### Requirement: A reference number is quoted from its source
The system SHALL store a conversion factor, a reference range, a safety threshold, a text on an indicator, a monitoring rule or a preparation requirement only with its source, the sentence of the source that supports it, and its origin (a person, or AI with the name of the tool). Deterministic code SHALL find the quotation in the text of the source, and each number of the row, as quoted, in the quotation, before any review. An age limit SHALL be kept in the file as quoted, with whether it is included, and code SHALL derive the stored age band from it by a fixed rule. A bound quoted in another unit SHALL be converted only with a stored, sourced factor and without rounding. No AI model SHALL write or change a number.

#### Scenario: A row without a quotation is refused
- **WHEN** a file holds a row without the quoted sentence, its source or its origin
- **THEN** the whole file is refused, with an error that names the row
- **AND** nothing of that file is stored

#### Scenario: A bound that is not in the quotation is refused
- **WHEN** a row gives a bound that its quoted sentence does not hold, or holds only as part of a longer number
- **THEN** it is refused before the review, whatever proposed it

#### Scenario: A factor that is not in the quotation is refused
- **WHEN** a conversion gives a factor that its quoted sentence does not hold
- **THEN** it is refused before the review, also when it is the inverse of the quoted one

#### Scenario: An included age limit excludes nobody
- **WHEN** the source gives an age band whose upper limit is included
- **THEN** the limit is looked for in the quotation as the source writes it
- **AND** the row applies to a person of exactly that age, and not to one a year older

#### Scenario: A quotation that is not in the source is refused
- **WHEN** the quoted sentence is not in the text of the source, word for word
- **THEN** the row is refused before the review

#### Scenario: A quoted unit without a stored factor is refused
- **WHEN** the quoted unit differs from the unit of the analyte and no factor is stored for that analyte
- **THEN** the row is refused and no factor is guessed

### Requirement: A second review decides whether a reference row is used
The system SHALL use a reference row only after a second AI run, separate from the one that proposed it, gave the verdict `confirmed`, or after a named person of the team resolved a `contested` one. The verdict, its reason, the tool and the day SHALL be stored with the row, and the name and the day of the person who resolved it. A change of source, quotation or number SHALL need a new review; until then the last confirmed row SHALL stay in use. When the new version comes into use, the old one SHALL stop being used in the same transaction and SHALL stay stored. Every comparison, conversion, list and check SHALL read only rows in use. One exception: the system SHALL be able to read that a contested row waits for a resolution and, for a rule or a preparation, the reason of the review, only to say so and never to give the numbers of the row. A stored row SHALL be changed only by loading a reviewed file, never by hand in the administration pages, and a source that such a row cites SHALL NOT be changed there either. When a conversion factor is replaced or stops being in use, each value converted with it SHALL, in the same transaction, be computed again from the reported value with the factor in use, or cleared when there is none; the reported value SHALL NOT change.

#### Scenario: A contested range is not used
- **WHEN** the only range of an analyte is contested and nobody resolved it
- **THEN** no value is compared with it
- **AND** the answer says that a range is being checked
- **AND** the public list of ranges of the analyte and the plausibility check leave it out
- **AND** no answer holds its bounds

#### Scenario: A resolved row names who resolved it
- **WHEN** a named person resolves a contested row in its favour
- **THEN** the row is used, and its verdict, the reason, the name and the day can be read

#### Scenario: A changed row waits for its review
- **WHEN** a new version of a confirmed row has not been reviewed yet
- **THEN** the confirmed version is still the one in use

#### Scenario: A confirmed new version replaces the old one
- **WHEN** the new version of a row in use is confirmed and loaded
- **THEN** only the new version is used
- **AND** the old one is still stored, not in use

#### Scenario: A row in use cannot be edited by hand
- **WHEN** a member of the staff tries to change a bound of a range in use, or the source it cites, in the administration pages
- **THEN** the change is refused, and the row, its verdict and its source stay as they were

#### Scenario: A withdrawn factor leaves no converted value
- **WHEN** the factor that converted a stored result is set to contested and no other factor is in use
- **THEN** the converted value is cleared, and the result is "not comparable" with every range and threshold
- **AND** the reported value and its unit are unchanged

#### Scenario: A replaced factor converts again
- **WHEN** a new version of a factor comes into use
- **THEN** each result converted with the old one holds the value computed from its reported value with the new one

### Requirement: Ranges and thresholds in use are never ambiguous
The system SHALL hold at most one safety threshold in use for an analyte, with a low bound, a high bound or both, and SHALL compare a value with each bound it has. When it has one bound, the answer SHALL name the side that is not checked and SHALL NOT say that the value is inside. It SHALL refuse a threshold that its source does not apply to adults in general, and a reference range with a condition that the system cannot check; the published proposals SHALL name each with its condition. It SHALL refuse at loading two ranges in use that can apply to the same person and report when neither is more specific.

#### Scenario: A threshold with a low and a high bound
- **WHEN** the threshold in use for an analyte has both bounds
- **THEN** a value under the low one is "below" and a value over the high one is "above"

#### Scenario: A value beyond the missing side is not called inside
- **WHEN** the threshold in use has only a low bound, and a value is far above it
- **THEN** the status is not "inside"
- **AND** the answer says that high values are not checked

#### Scenario: A value equal to a bound follows the words of the source
- **GIVEN** a threshold in use whose source says that a value of X or higher is critical
- **WHEN** a result is exactly X
- **THEN** its status is `above`, not `inside`
- **AND** with a source that says "above X", the same result is `inside`

#### Scenario: Two thresholds for one analyte are refused
- **WHEN** a file would put two thresholds in use for one analyte
- **THEN** the whole file is refused, with an error that names both rows

#### Scenario: A threshold for one group is refused
- **WHEN** a file holds a threshold without the statement that its source applies it to adults in general
- **THEN** the whole file is refused, with an error that names the row

#### Scenario: Two equally specific ranges are refused
- **WHEN** a file would put in use a range for an age band and a range for a sex, and one person can match both
- **THEN** the whole file is refused, with an error that names both rows

### Requirement: The first set is loaded and what is missing is reported
The system SHALL load the first set of indicators and substances of the first release with an explicit command from reviewed files, and a new installation SHALL hold no reference row before it. The command SHALL report each indicator and each substance of the set that lacks a verified code, a catalog entry, a range, a safety threshold, a text or a rule. It SHALL NOT fill a gap.

#### Scenario: An indicator without a verified code is not loaded
- **WHEN** no single active code of the imported LOINC release fits an analyte of the set
- **THEN** the analyte is not loaded
- **AND** the report names it with the reason

#### Scenario: A substance without a rule is in the report
- **WHEN** a substance of the set has no rule in use
- **THEN** the report names it

#### Scenario: Loading twice changes nothing
- **WHEN** the command runs twice on the same files
- **THEN** the rows after the second run are those after the first

### Requirement: A missing reference is shown as missing
The system SHALL answer with a code for each reference row that is missing for a person, SHALL keep and show the value the person entered, and SHALL NOT replace a missing row with a range or a rule made for other people. It SHALL NOT say or suggest that everything is fine because a row is missing.

#### Scenario: A value without a range is still shown
- **WHEN** an analyte has no range in use
- **THEN** the value is shown with its unit and date, and the answer says that no range with a source is stored
- **AND** no status "inside", "below" or "above" is given

#### Scenario: Critical values that are not checked are named
- **WHEN** an analyte has no safety threshold in use
- **THEN** the answer says that critical values are not checked for it
- **AND** when the only threshold is contested, it says that this threshold is being checked

#### Scenario: A range for other people is not borrowed
- **WHEN** ranges are stored for an analyte and none covers the age or the sex of the person, or the profile does not say them
- **THEN** none is used
- **AND** the answer says why
