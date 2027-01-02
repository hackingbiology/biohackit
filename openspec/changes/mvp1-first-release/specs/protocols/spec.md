## ADDED Requirements

### Requirement: What a person takes is on one page
The system SHALL show a signed-in person, on one page, every intervention of the protocol versions in effect on the day, with its dose as stored, its rhythm and its first day. Interventions of a paused protocol SHALL be listed apart. Drafts, completed protocols and the records of other people SHALL NOT appear. A dose per body weight SHALL NOT be given an absolute amount.

#### Scenario: Everything in use is on one page
- **GIVEN** a person with two active protocols, a draft and a completed protocol
- **WHEN** they open "What I take"
- **THEN** each intervention of the two active protocols is listed with its dose, its rhythm and its first day
- **AND** nothing of the draft, of the completed protocol or of another person is listed
- **AND** a new version that changes the dose does not move the first day

#### Scenario: A paused item is listed apart and not counted
- **WHEN** a protocol is paused
- **THEN** its interventions are listed as paused, apart from those in use
- **AND** their products add nothing to the total a day

### Requirement: Total a day from the product labels
The system SHALL add up, for each substance, what the labels of the products in use declare for a day: the amount in one unit of the product multiplied by the units a day. It SHALL add only amounts with the same unit, SHALL convert nothing, and SHALL show each part of a total. It SHALL say that the total is what the labels declare and not a recommended dose. Whatever in use is not counted SHALL be named with its reason.

#### Scenario: The total a day adds only equal units
- **WHEN** one substance is in the products of two protocols in use, with the same unit
- **THEN** there is one total, with both parts
- **AND** when the units differ there are two amounts, and nothing is converted

#### Scenario: What the total leaves out is named
- **WHEN** something in use has not reached its first day, has no product, no units a day or no amount on the label, or is taken only when needed
- **THEN** it adds nothing to the total
- **AND** it is named with the reason
