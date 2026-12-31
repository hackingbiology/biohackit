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
