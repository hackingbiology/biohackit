## ADDED Requirements

### Requirement: A monitoring rule can depend on age and sex
The system SHALL let a monitoring rule carry an age band and a sex, where an empty field means everybody. This refines "Safety rules are static, cited and reviewed by AI": there SHALL be at most one active rule for the same substance, analyte, age band, sex and reference area. Of the rules of one substance, analyte and area that apply to a person, each SHALL give its reason, and the interval SHALL be that of the most specific one among those that state an interval usable for the person's phase. An interval for another declared phase SHALL NOT be used, and SHALL NOT hide a usable one. Two equally specific active rules that can apply to the same person SHALL be refused at loading. When the age or the sex is not known, only rules without that condition SHALL apply, and the plan SHALL say what the profile lacks.

#### Scenario: The rule for the person's age gives the interval
- **WHEN** a substance has one rule for everybody and one for an age band that holds the person, both with an interval
- **THEN** the interval of the second is used
- **AND** both reasons are shown, each with its source

#### Scenario: A rule without an interval hides no interval
- **WHEN** the rule for the age band of the person states no interval and the rule for everybody states one
- **THEN** the interval of the rule for everybody is used
- **AND** the sentence of the rule for the age band is shown too

#### Scenario: An interval for another phase hides no interval
- **WHEN** the person declares the phase `maintenance`, the rule for their age band states an interval only for the start, and the rule for everybody states one for maintenance
- **THEN** the interval of the rule for everybody is used
- **AND** both reasons are shown

#### Scenario: A new version of a rule keeps an overdue test overdue
- **GIVEN** a test that is overdue because of a rule in use
- **WHEN** a confirmed new version of that rule, with the same interval, takes its place
- **THEN** the test has the same due day as before and is still overdue
- **AND** the same holds when the new row names the old identity in `replaces`

#### Scenario: Age not known
- **WHEN** a rule depends on the age and the profile has no date of birth
- **THEN** the rule is not applied
- **AND** the plan says that the date of birth is missing
