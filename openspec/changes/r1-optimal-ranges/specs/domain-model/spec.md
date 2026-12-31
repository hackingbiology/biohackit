## MODIFIED Requirements

### Requirement: Biomarker with role and three ranges
The system SHALL model `Biomarker` with a role (`efficacy` | `safety` | `baseline`), a collection modality, and three distinct ranges per analyte — laboratory reference, longevity-optimal, and safety threshold. An analyte SHALL be able to hold several optimal values, each with who states it, and values that hold only in a situation, apart from the three ranges.

#### Scenario: The three ranges stay distinct
- **WHEN** a biomarker value is displayed
- **THEN** the reference range, the optimal range, and the safety threshold are shown as three different things
- **AND** they are never collapsed into a single band
