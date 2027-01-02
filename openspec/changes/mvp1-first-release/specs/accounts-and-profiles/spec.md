## ADDED Requirements

### Requirement: Trial data are visible to the person, or to the initial group by choice
While the trial of the first release lasts, the system SHALL show the data of a person to that person only, unless the person chose to share them with the whole initial group. It SHALL show them to nobody else, and SHALL publish none of them: no public page, public API answer, search engine entry, statistic or open data export. The choice SHALL be off at the start, SHALL cover all the data together and not single items, SHALL be stored with its time, and SHALL be reversible at any moment with immediate effect. E-mail address, credentials, sessions, date of birth (the age is shown), drafts and genetic data, including every protocol item marked `genomic`, SHALL NOT be shared with the group. The initial group SHALL be the accounts that accepted an invitation to the trial. This requirement SHALL take precedence, during the trial, over every requirement that makes data of a person public (Fabio 2026-12-30, exception to Q2608 and to the change `s02-radical-openness`). Reference data and the evidence catalog are not data of a person.

#### Scenario: Trial data are not shown to others
- **WHEN** a person has not chosen to share, and another member of the group, or a visitor, asks for their profile, what they take, their results or their plan
- **THEN** the answer is "not found", the same as for a person who does not exist

#### Scenario: Only an accepted invitation makes a member
- **WHEN** a signed-in account has no invitation to the trial, or has one that it did not accept
- **THEN** it is not a member of the initial group, and it cannot read the data of a person who shares

#### Scenario: Sharing with the whole group
- **WHEN** a person chooses to share with the initial group
- **THEN** every member of the group can read the data of that person, and cannot change them
- **AND** a visitor, and a signed-in account outside the group, still get "not found"

#### Scenario: Sharing never includes account data
- **WHEN** a member of the group reads the data of a person who shares
- **THEN** the answer holds no e-mail address, credential, session, date of birth, draft or genetic data
- **AND** a protocol item marked `genomic` is left out

#### Scenario: Sharing stops at once
- **WHEN** a person who shares turns the choice off
- **THEN** the next request of any other member gets "not found"
- **AND** the page says that what others already read or copied cannot be taken back

#### Scenario: Nothing is public during the trial
- **WHEN** a visitor without an account opens each public route of the site while the trial lasts
- **THEN** no answer holds data of a person, also when a protocol left `Draft` or the profile is marked as public

#### Scenario: An agent sees no more than its person
- **WHEN** an agent that acts for a member asks for the data of another person
- **THEN** it gets what that member may read on the site, and nothing else

#### Scenario: The end of the trial publishes nothing
- **WHEN** the trial ends
- **THEN** the data recorded during it stay as visible as they were
- **AND** they become public only after a new, explicit acceptance of that person

### Requirement: About me holds date of birth, sex and height
The system SHALL let a signed-in person give, change and clear their date of birth, sex and height in centimetres. Each of the three SHALL be optional, and the page SHALL state beside each one what it is used for. What the person did not give SHALL stay unknown and SHALL NOT be guessed; "Prefer not to say" SHALL be a different answer from "not given". A value that cannot be stored SHALL be refused with a code and the name of its field, and a refused request SHALL change nothing. The system SHALL NOT set a limit of age or height that has no source. The plan and the ranges SHALL use what is stored at the time they are read. Each person SHALL read and change only their own data through this route and page (#715, #654).

#### Scenario: A person gives birth date, sex and height
- **WHEN** a signed-in person saves one or more of the three fields
- **THEN** the fields that were sent are stored and shown again, and the others do not change

#### Scenario: A field left empty stays unknown
- **WHEN** a person leaves a field empty, or clears one that had a value
- **THEN** the field is stored as not given, without a guessed value
- **AND** "Prefer not to say" is kept and shown as an answer, not as an empty field

#### Scenario: A value that cannot be stored is refused beside its field
- **WHEN** a person sends an impossible or future date, a sex that is not in the list, or a height that is not a positive number with at most four digits and one decimal
- **THEN** nothing is changed, and the answer holds a code and the name of the field
- **AND** the page shows the reason beside that field and keeps what the person typed

#### Scenario: The plan and the ranges use the saved profile
- **WHEN** a rule and a range depend on age and sex, and the person saves their date of birth and sex
- **THEN** the plan no longer says that these data are missing and applies the rule, and the range applies to the result
- **AND** when the person clears them, the plan says again that they are missing

#### Scenario: Only the owner reads and changes About me
- **WHEN** a visitor, or another signed-in person, uses the route of About me
- **THEN** the visitor is refused, and the other person reads and changes only their own data
