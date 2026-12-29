## MODIFIED Requirements

### Requirement: Public-by-default profile
The system SHALL make a user's profile, protocols, daily log, plans and biomarker outcomes public, and SHALL NOT offer to hide a single item. It SHALL store no personal health datum of a person who has not accepted this at onboarding (Q2611).

#### Scenario: Onboarding invites sharing
- **WHEN** a user completes onboarding
- **THEN** the UI explains that everything recorded is public, why, and the collective benefit
- **AND** one explicit acceptance is asked, not preselected

#### Scenario: Nothing is recorded before the acceptance
- **WHEN** a signed-in user who has not accepted tries to record a protocol, a result or a mark
- **THEN** nothing is stored and the acceptance page is offered
- **AND** the public parts of the site stay readable
