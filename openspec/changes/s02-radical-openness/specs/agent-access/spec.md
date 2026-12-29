## MODIFIED Requirements

### Requirement: Agent access respects per-item visibility
The system SHALL return through agent access the same data as the public pages, and to an agent of the owner also the owner's drafts. There is no per-item visibility.

#### Scenario: Withheld items not exposed
- **WHEN** an agent queries the profile of another person
- **THEN** no item is marked as withheld, because none can be
- **AND** it gets what the public pages show, and no e-mail address, credential, date of birth or draft
