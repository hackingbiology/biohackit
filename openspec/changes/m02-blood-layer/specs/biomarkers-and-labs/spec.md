## ADDED Requirements

### Requirement: Lab result provenance and OMOP MEASUREMENT alignment
The system SHALL store each lab result as a `LabResult` row, separate from `core.Measurement`, with its source (its `LabReport` and the report's origin: manual entry or a named import), a validation state, its laboratory, method, device (when reported), collected and reported timestamps, the value and unit as reported and the normalised value and unit, linked to a LOINC-coded analyte. A `LabResult` SHALL accept a reported unit for which no conversion exists (it is not rejected as `Measurement` rejects it). The system SHALL keep these fields mappable to the columns of the OMOP MEASUREMENT table. A normalised value and unit SHALL be stored when the reported unit equals the analyte's unit or a stored conversion factor exists for the result's analyte and unit pair, as in `s01-spec-discovery` "Unit conversion between unit systems". A blood-analyte `LabResult` persisted without a laboratory or method SHALL be stored and flagged as not aggregation-eligible, as domain-model "Measurement provenance" requires of `Measurement`. For a `LabResult` whose analyte is a body-composition (DEXA) or microbiome analyte, the system SHALL ask for the missing laboratory or method before storing it, as in `s01-spec-discovery` "Body composition and microbiome results are accepted as measurements", scenario "Result without provenance" (Q66). The validation state SHALL be one of: `entered` (typed or imported, not yet checked), `user_confirmed` (the user checked it against their own report), `source_verified` (the original document is attached and the value matches it, checked by deterministic extraction or by a second person), `disputed` (flagged as possibly wrong), `retracted` (withdrawn by the user, excluded from statistics, kept for audit) (Q63, Fabio 2026-11-26). A blood-analyte `LabResult` SHALL be aggregation-eligible only when it has a laboratory and a method AND its state is `user_confirmed` or `source_verified`. The owner of a result SHALL be able to set its state to `user_confirmed`, `disputed` or `retracted`; the system SHALL NOT let the owner declare `source_verified` until an attached-original check exists, and SHALL keep a retracted result retracted. The owner SHALL be able to export a stored lab report as OMOP MEASUREMENT-shaped rows, one per result and with the columns in the documented order; retracted results are not exported (Q80), and another user's report is a 404 that discloses nothing.

#### Scenario: A result records its source
- **WHEN** a lab result is persisted
- **THEN** it references its `LabReport` and the report's origin (manual entry or a named import)
- **AND** it carries a validation state

#### Scenario: A new result starts as entered
- **WHEN** a result is entered manually
- **THEN** it is stored with validation state `entered`

#### Scenario: Only confirmed results are aggregation-eligible
- **WHEN** a result has a laboratory and a method and its state is `entered`, `disputed` or `retracted`
- **THEN** it is not aggregation-eligible
- **AND** in `user_confirmed` or `source_verified` it is aggregation-eligible

#### Scenario: A retracted result is kept but excluded
- **WHEN** the owner retracts a result
- **THEN** the row still exists with its values
- **AND** it is not aggregation-eligible

#### Scenario: The owner confirms a result
- **WHEN** the owner sets `user_confirmed` on a result that has a laboratory and a method
- **THEN** the result becomes aggregation-eligible
- **AND** when another user makes the same request they get 404 and nothing changes

#### Scenario: Source verification cannot be self-declared
- **WHEN** a request to the owner endpoint sets `source_verified`
- **THEN** the system answers 400 naming `validation_state`
- **AND** nothing changes, because no attached-original check exists yet

#### Scenario: A result without laboratory or method is not aggregation-eligible
- **WHEN** a blood-analyte `LabResult` is persisted without a laboratory or method
- **THEN** it is still stored
- **AND** it is flagged as not aggregation-eligible

#### Scenario: A DEXA or microbiome result without provenance is not stored
- **WHEN** a user submits a DEXA or microbiome `LabResult` without a laboratory or method
- **THEN** the system asks for the missing provenance before it is stored
- **AND** no `LabResult` row is created until it is supplied

#### Scenario: A stored result keeps the reported value
- **WHEN** a lab result is persisted
- **THEN** the as-reported value and unit are stored on the result

#### Scenario: Reported unit equals the analyte unit
- **WHEN** a result's reported unit equals the analyte's unit
- **THEN** the normalised value equals the reported value, with no conversion factor needed

#### Scenario: A stored factor yields the normalised value
- **WHEN** a result's unit differs from the analyte's unit and a conversion factor is stored for the result's analyte and unit pair
- **THEN** the normalised value and unit are stored using that factor

#### Scenario: No conversion factor leaves the normalised value empty
- **WHEN** a result's unit differs from the analyte's unit and no conversion factor is stored for the result's analyte and unit pair
- **THEN** the normalised value and unit are left empty
- **AND** the result is still persisted with the as-reported value and unit

#### Scenario: Collected and reported times are distinct
- **WHEN** a report states both a collection time and a report time
- **THEN** both are stored separately on the result
- **AND** a missing one is stored as empty, never filled with the other

#### Scenario: A result maps to OMOP MEASUREMENT
- **WHEN** a stored result is exported in OMOP MEASUREMENT shape
- **THEN** every exported column has a documented source field
- **AND** a column with no source field is left empty

#### Scenario: An owner exports a report as OMOP MEASUREMENT rows
- **WHEN** the owner requests the OMOP export of a stored report
- **THEN** the response lists the MEASUREMENT columns in the documented order and one row per result, in result id order
- **AND** every concept id and person_id is empty

#### Scenario: A retracted result is not exported
- **WHEN** a report has a retracted result and the owner exports it
- **THEN** that result has no row

#### Scenario: Another user cannot export a report
- **WHEN** a user requests the OMOP export of a report they do not own
- **THEN** the response is 404
- **AND** nothing about the report is disclosed

### Requirement: FHIR representation of a stored lab result
The system SHALL represent a stored lab report as a FHIR DiagnosticReport and each of its results as a FHIR Observation, carrying the LOINC code, the value with its unit as reported (as UCUM system `http://unitsofmeasure.org` and code only when the reported unit is valid UCUM, otherwise as text only), and the laboratory and method when known. In this requirement a reported unit is valid UCUM if and only if the reported unit string exactly equals the `ucum_code` of a stored terminology `Unit` row.

#### Scenario: A report exports as DiagnosticReport with Observations
- **WHEN** a lab report with results is exported as FHIR
- **THEN** one DiagnosticReport references one Observation per result
- **AND** each Observation carries the LOINC code and the as-reported value and unit

#### Scenario: Observation carries laboratory and method when known
- **WHEN** a result has a laboratory and a method and is exported as FHIR
- **THEN** the Observation carries the laboratory and the method

#### Scenario: Missing provenance is omitted, not invented
- **WHEN** a result has no method or laboratory
- **THEN** the Observation omits those elements

#### Scenario: Reported unit matches a stored UCUM unit
- **WHEN** a result's reported unit string exactly equals the `ucum_code` of a stored terminology `Unit`
- **THEN** the Observation carries system `http://unitsofmeasure.org` and that code

#### Scenario: Non-UCUM reported unit
- **WHEN** a result's reported unit string equals no stored terminology `Unit.ucum_code`
- **THEN** the Observation carries the reported unit as text only, with no UCUM system or code

### Requirement: Lab report import can be rolled back
The system SHALL let a user roll back a lab report import. Rolling back SHALL remove every `LabResult`, the `LabReport` and the retained original report file stored with it, all created by that import, and SHALL leave `LabResult` rows from other imports and from manual entry untouched. This applies `s01-spec-discovery` "Import can be rolled back" to `LabResult`.

#### Scenario: Rollback removes the import's results and report
- **WHEN** a user rolls back an import that created a `LabReport` with results
- **THEN** that `LabReport` and all its `LabResult` rows are removed

#### Scenario: Rollback leaves other results untouched
- **WHEN** a user rolls back one import
- **THEN** `LabResult` rows from other imports and from manual entry remain unchanged

#### Scenario: Rollback removes the retained original
- **WHEN** a user rolls back an import whose original report file was retained
- **THEN** that stored file is removed together with the `LabReport`, so no uploaded document is left behind

### Requirement: Unit conversion and calculated markers on the lab report page
The system SHALL let a signed-in owner, on `/labs/reports/<id>`, view each result in another UCUM unit typed by the user, through `GET /api/labs/results/<id>/convert/` only, and see the report's calculated markers through `GET /api/labs/reports/<id>/calculated/` only. The page SHALL keep the reported value and unit on screen after a conversion, SHALL show a conversion as the API returns it with its source, and SHALL say in plain words when no conversion is known and show the value as reported. It SHALL label each marker as calculated, list its inputs with their dates, and show a marker that is not computable with its reasons and no value. The client SHALL hold no conversion factor, ratio definition or unit list. A refusal (400, 401, 404, 429) SHALL be said in plain words. This applies `s01-spec-discovery` "Unit conversion between unit systems" and "Deterministic calculated markers" to the report page.

#### Scenario: A converted result keeps its reported value on the report page
- **WHEN** the owner asks for a result in a unit for which the API returns a conversion
- **THEN** the converted value is shown with its unit and its source
- **AND** the reported value and unit remain on screen

#### Scenario: No conversion known is said in plain words on the report page
- **WHEN** the API answers that the result was not converted
- **THEN** the page says that no conversion is known and shows the value as reported

#### Scenario: A calculated marker lists inputs and dates on the report page
- **WHEN** the API returns a computed marker
- **THEN** the page shows its name, its value, the label calculated, and each input with its collected and reported dates

#### Scenario: A not computable marker shows no value on the report page
- **WHEN** the API returns a marker that is not computable
- **THEN** the page shows no number for it and names the missing input

### Requirement: Owner lists their own lab reports
The system SHALL let a signed-in user list their own lab reports through `GET /api/labs/reports/`, newest first by collected date (the latest `collected_at` among the report's results; reports without one come last) and then by id, one page at a time with the total count. Each entry SHALL carry the id, the collected date, the laboratory, the origin and the number of results, and the list SHALL cost a fixed number of database queries. The system SHALL never list another user's report. A static `/labs` page SHALL show the list with links to `/labs/reports/<id>`, `/labs/import`, `/labs/new` and `/labs/completeness`, and SHALL say in plain words when there is no report.

#### Scenario: Owner lists own lab reports newest first
- **WHEN** a signed-in user asks for their lab reports
- **THEN** only their own reports are returned, newest collected date first and then highest id first
- **AND** each entry has its id, collected date, laboratory, origin and result count

#### Scenario: Anonymous cannot list lab reports
- **WHEN** a request without a session asks for the list
- **THEN** the answer is 401 and no report is returned

#### Scenario: Lab report list is paged
- **WHEN** the owner has more reports than one page holds
- **THEN** the answer holds one page with the total count and the page parameter selects the next one

#### Scenario: Empty lab report list in plain words
- **WHEN** the owner has no lab report
- **THEN** the `/labs` page says so in plain words and offers import and manual entry
