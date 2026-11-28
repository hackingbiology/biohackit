## ADDED Requirements

### Requirement: Landscape entries carry evidence for every claim
The landscape dataset SHALL store each product, library, database, standard, initiative or model as one entry validated by a published JSON Schema. Every feature or facet value other than `unknown` SHALL carry a source URL, a fetch date and a verbatim quotation from that source. A value SHALL be `unknown` when no evidence was read, and SHALL never be inferred.

#### Scenario: A claim without evidence is refused
- **WHEN** an entry states `yes`, `partial` or `no` for a feature without a source URL, fetch date and quotation
- **THEN** the validator fails and names the entry and the feature

#### Scenario: Unknown is allowed without evidence
- **WHEN** an entry states `unknown` for a feature with no source
- **THEN** the validator accepts it

### Requirement: Hierarchical feature taxonomy mapped to biohack.it requirements
The dataset SHALL include a feature taxonomy of domains, capabilities and features, each with a stable id, definition and inclusion criteria. Each node SHALL list the biohack.it requirements it maps to, possibly none. Entries SHALL reference only taxonomy ids that exist.

#### Scenario: Unknown taxonomy id is refused
- **WHEN** an entry references a feature id not present in the taxonomy
- **THEN** the validator fails and names the id

#### Scenario: Gap report in both directions
- **WHEN** the gap report is generated
- **THEN** it lists taxonomy features that no biohack.it requirement maps to, and biohack.it requirements that no other entry offers

### Requirement: The landscape is published as a citable dataset
The system SHALL publish the landscape as a browsable docs page and as downloadable JSON and CSV releases, with a methodology document, a citation file, a changelog and the dataset licence. Every evidence link SHALL be visible from the page.

#### Scenario: Release files match the dataset
- **WHEN** the export runs
- **THEN** the JSON and CSV releases contain every entry and every cell of the dataset, with their evidence

#### Scenario: Evidence visible on the page
- **WHEN** a visitor opens a cell of the matrix
- **THEN** the page shows the value, source link, fetch date and quotation

### Requirement: Stale evidence is re-verified
Entries whose newest evidence is older than 90 days SHALL be listed for re-verification, and each re-verification SHALL record what changed in the changelog.

#### Scenario: Stale entries listed
- **WHEN** the freshness check runs on a dataset with an entry whose evidence is 120 days old
- **THEN** that entry is listed as due for re-verification
