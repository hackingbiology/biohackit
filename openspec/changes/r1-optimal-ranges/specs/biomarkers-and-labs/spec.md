## MODIFIED Requirements

### Requirement: Optimal-range governance
The system SHALL attach to every optimal value its **source, who states it, voice, quotation and last-reviewed date**, and SHALL make them inspectable in one interaction from wherever the value is shown. A value stated by an official body or a study SHALL also carry its reference population, endpoint and evidence grade. A value stated by a named person SHALL be shown as the opinion of that person, with the name, and never as an evidence-based range. An optimal value without this provenance SHALL NOT be displayed. When several optimal values exist for one analyte and one person, the system SHALL show them all and SHALL NOT choose or average.

> RESOLVED (2026-08-19): reference range and safety threshold are relatively defined; "optimal" is not. Without visible derivation it is wellness numerology — and it is the most exposed number on the platform.

#### Scenario: Inspecting an optimal range
- **WHEN** a user opens the optimal range shown for an analyte
- **THEN** they see its source, the population it derives from, the endpoint it optimises, its evidence grade and when it was last reviewed
- **AND** a range lacking any of these is not shown as optimal

#### Scenario: Contested optimal range
- **WHEN** an optimal range is disputed
- **THEN** the dispute is visible on the range itself and handled as a public contested claim (see `community-and-social`)

#### Scenario: Several optimal values stand side by side
- **WHEN** two sources state different optimal values for the same analyte, sex and age
- **THEN** both are shown, each with who states it
- **AND** no single value and no average is presented as the optimal one

#### Scenario: The opinion of a person is named as an opinion
- **WHEN** an optimal value is stated by a named person and not by a body or a study
- **THEN** the person reads "according to" and the name, and that it is an opinion
- **AND** it is not shown with an evidence grade

## ADDED Requirements

### Requirement: Values come from the open catalog at a fixed version
The system SHALL take reference ranges, limits, optimal values and distributions from the project `biomarkers-range` at a version stated in the repository, through a program that changes no number. It SHALL use only rows that a person has reviewed there, and SHALL NOT use rows marked as commercial. Each value shown SHALL lead to its row, with quotation and rules.

#### Scenario: A row that nobody reviewed is not used
- **WHEN** the catalog holds a row in the state draft, imported or contested
- **THEN** the system does not show it to a person
- **AND** the loading report names it among the rows left out

#### Scenario: The same version gives the same values
- **WHEN** the values are loaded twice from the same version of the catalog
- **THEN** the stored values are identical
- **AND** a change of version is a change in the repository, with its reason

### Requirement: Values that hold in a situation
The system SHALL keep a value that depends on a medicine, a supplement or a condition apart from the three ranges. It SHALL show it only when the person has recorded that situation, with the situation written beside it, and SHALL keep the general ranges visible.

#### Scenario: A limit during a therapy adds to the ranges
- **WHEN** a person has recorded a medicine for which the catalog holds a limit on an analyte
- **THEN** the limit is shown with the name of the medicine and its source
- **AND** the reference range of the analyte is still shown

#### Scenario: Without the situation the limit is not shown
- **WHEN** a person has not recorded that medicine or condition
- **THEN** the limit is not shown as theirs
