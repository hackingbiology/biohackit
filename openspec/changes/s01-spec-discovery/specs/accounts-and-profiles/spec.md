## ADDED Requirements

### Requirement: Full personal data export
The system SHALL let a person export their complete record at any time, because the individual, not the platform, owns it. (Source: docs/foundation.md § 3, "Data belongs to the person".)

#### Scenario: Export everything I stored
- **WHEN** a signed-in user requests an export of their data
- **THEN** the system provides all of that user's stored records in a machine-readable form
- **AND** the export does not depend on the user's records being public

#### Scenario: Export is always available
- **WHEN** a user has any stored data
- **THEN** the export action is offered

### Requirement: Personal data erasure
The system SHALL let a user delete their account and personal data, and SHALL state what cannot be recalled once public data has been cloned by a third party. (Source: docs/hackingbiology-project-spec.md § 7; whitepaper § 11 on clonable snapshots. See QUESTIONS.md Q21.)

#### Scenario: Erasure on request
- **WHEN** a user requests deletion
- **THEN** their data is removed from the instance and from later public snapshots

#### Scenario: Clones are disclosed
- **WHEN** the user starts a deletion
- **THEN** the system states that copies already cloned by others are outside its control

#### Scenario: Erasure offers a research-retention choice
- **WHEN** a user starts a deletion
- **THEN** the system offers "delete everything" or "keep de-identified data and reports public for research" (Q57, Fabio 2026-11-26)
- **AND** the system links the choice to the consent model in analytics-and-open-data

### Requirement: Consent to public-by-default is explicit and revocable
The system SHALL record one explicit consent to the public posture at onboarding, before any personal datum is stored, SHALL offer no option to hide a single item (Fabio 2026-12-29, Q2608), and SHALL let the user revoke that consent, which closes the public pages at once and offers export and erasure of the data (Q2611). This refines, and does not replace, the public-by-default requirement. (Source: docs/hackingbiology-project-spec.md § 7 Dati, privacy; the default-private part of that source is superseded, see QUESTIONS.md Q21.)

#### Scenario: Onboarding consent is recorded
- **WHEN** a user completes onboarding
- **THEN** the system stores the user's consent to public-by-default sharing with the time it was given
- **AND** the system explains in plain language that everything recorded is public and that a single item cannot be hidden

#### Scenario: Revocation withdraws the item
- **WHEN** a user revokes consent or deletes an item
- **THEN** the person's pages, or the item, are removed from the instance's public pages and from later public snapshots
- **AND** the system states that copies already cloned by others are outside its control (see Q21)

### Requirement: Lifestyle context cards
The system SHALL let a person describe nine contexts — diet, sleep, exercise, stress, light and circadian rhythm, environment, medical history, goals and EMF — and SHALL show whether each is coherent with the declared goals, as AI-written words only, labelled and cached. (Source: docs/getbased-reuse-analysis.md § B5.)

#### Scenario: A context card is filled in
- **WHEN** a user fills in a context card
- **THEN** it is stored on their profile with its visibility

#### Scenario: Coherence note
- **WHEN** a coherence note is shown for a card
- **THEN** it is labelled as AI-written and carries no number
- **AND** it is regenerated only when the card or the goals changed
