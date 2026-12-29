## MODIFIED Requirements

### Requirement: Publish with per-facet visibility
A protocol SHALL be public, whole, from the moment it leaves `Draft`, with every later version. The system SHALL NOT offer to hide an intervention, a measure or any other part (Fabio 2026-12-29). A draft SHALL be visible to its owner only, because it is not finished. Genomic elements SHALL stay out until the heightened consent of `genomics` exists. This replaces per-item withholding.

#### Scenario: Public by default, withhold one marker
- **WHEN** a user makes a protocol public
- **THEN** the page offers no choice to withhold a marker, and every marker is public

#### Scenario: No item can be hidden
- **WHEN** a protocol is public
- **THEN** every intervention and measure of its current version is in the public view
- **AND** a request that asks to withhold an item is refused

#### Scenario: Leaving draft makes the protocol public
- **WHEN** the owner takes a protocol out of `Draft`, after a sentence that says everybody will read it
- **THEN** the public library shows it, and shows each later version as soon as it is saved
