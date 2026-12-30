## MODIFIED Requirements

### Requirement: Seed and enrich the catalog from Evipedia
The system SHALL seed and enrich its substance/intervention catalog from the published files of Evipedia (see `ai-uses-and-attribution` and the change `e01-evidence-catalog`), to bootstrap coverage and multilingual entity resolution. Evipedia names SHALL enter the synonym table as unreviewed candidates with the Evipedia identifier as source, and SHALL resolve a submitted name only after a reviewer has approved them or after the rule of `evidence-catalog` "Codes and names need agreement" has accepted them.

#### Scenario: Alternate names aid resolution
- **WHEN** the catalog is seeded or enriched from Evipedia
- **THEN** Evipedia intervention names and synonyms enter the synonym table as unreviewed candidates with the Evipedia identifier as source
- **AND** a candidate resolves a submitted name only after review, or after the agreement rule has accepted it
- **AND** Forever Healthy is attributed under CC BY 4.0

## ADDED Requirements

### Requirement: Substance codes are stored as cited code strings
The system SHALL store each external substance identifier (RxCUI, PubChem CID, UNII, ATC) as a code string together with its source and fetch date, and SHALL NOT store a bulk RxNorm, ATC/DDD, UNII or PubChem release, nor PubChem synonym or depositor text, until the licence questions Q105 and Q106 are answered. An identifier without a cited source SHALL NOT be stored. (Source: docs/ecosystem/m03-interventions-protocols.md (a).)

#### Scenario: A code is stored with its source and fetch date
- **WHEN** an RxCUI is recorded for a substance
- **THEN** the row holds the code string, the source it came from and the date it was fetched
- **AND** a code without a source is refused

#### Scenario: No bulk terminology file is stored
- **WHEN** the catalog is seeded
- **THEN** only identifier code strings with source and date are written
- **AND** no RxNorm release file, ATC tree, DDD table or UNII file is stored

### Requirement: Synonyms carry provenance and resolve only by exact match
The system SHALL store each synonym with its language, source and reviewer, and SHALL resolve a submitted name only by exact match (after case and whitespace normalisation) on a reviewed synonym, or on one accepted by the agreement rule of `evidence-catalog`. Fuzzy or trigram matching, if used, SHALL only propose a candidate to the review queue and SHALL NOT resolve. (Source: docs/ecosystem/m03-interventions-protocols.md (b).)

#### Scenario: A synonym without a reviewer does not resolve
- **WHEN** a synonym exists with no reviewer
- **THEN** a name matching it is marked `ambiguous` and queued for review
- **AND** it is not resolved to the substance

#### Scenario: A near-match is proposed, not resolved
- **WHEN** a submitted name is close to, but not equal to, a reviewed synonym
- **THEN** the name is marked `ambiguous` and the candidate is shown to the reviewer
- **AND** the entry is not attached to the candidate substance

### Requirement: Evipedia content is stored as identifiers
The substance tables SHALL store, for Evipedia-derived data, the review identifier only. The review text, its findings and its citations SHALL live in the evidence catalog (`e01-evidence-catalog`), under CC BY 4.0 with attribution, and SHALL NOT be copied into the substance tables.

#### Scenario: An Evipedia link keeps no review text
- **WHEN** a substance is linked to an Evipedia review
- **THEN** the substance row holds the link to the catalog entry
- **AND** no review text is stored in the substance tables

### Requirement: Substance catalog page for signed-in users
The system SHALL give a signed-in user a static page `/substances` that lists the substance catalog from `GET /api/substances/` and looks up a name with `POST /api/substances/resolve/`, with no other endpoint and no route with a parameter. The list SHALL show, for each substance, its name, its class with that class's source and fetch date when the API gave them, and each code exactly as stored with its system, source and fetch date; a code the API marks provisional SHALL be marked as provisional in words. A name filter SHALL be a case-insensitive substring test on the names as returned, without fuzzy ranking. The lookup SHALL show the API's answer as given: a resolved substance with its codes, or a statement that the name was not understood and has been queued for review; a candidate or near match SHALL NOT be shown as resolved. A 400 SHALL be shown as the API gave it, a 429 as a fixed sentence asking to wait and try again, and a signed-out, failed or empty state in plain language announced once. The page SHALL compute or infer no value, and SHALL seed or invent no substance, code or synonym. Text SHALL be English, with Italian and Chinese falling back to English, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: The catalog list shows each code with its source and fetch date
- **WHEN** the API returns substances with codes, one of them provisional
- **THEN** each substance shows its name, class and codes with system, source and fetch date exactly as stored
- **AND** the provisional code is marked as provisional in words, and typing in the name filter keeps only the substances whose name contains the text, ignoring case

#### Scenario: A name lookup shows the resolved substance or says it was queued
- **WHEN** a signed-in user submits a name and the API answers `resolved` with a substance
- **THEN** that substance and its codes are shown as the API gave them
- **AND** when the API answers `ambiguous`, the page says that the name was not understood and has been queued for review, and shows no substance as resolved even if the answer lists candidates

#### Scenario: The lookup and the list refuse and fail in plain language
- **WHEN** the lookup is submitted empty, or the API answers 400, 429, 401 or 403, or a call fails, or the list is empty
- **THEN** an empty name sends no request and a message linked to the field says what is needed, a 400 is shown as the API gave it, a 429 asks the user to wait and try again, and a signed-out answer links to sign-in
- **AND** the lookup message is announced once in one live region and focus moves to it, the filter count or "no match" sentence is a separate polite status message, and an empty catalog says so in words

### Requirement: Substance review pages for staff
The system SHALL give a signed-in staff reviewer a static page `/substances/review` that works the review queue and the unreviewed synonyms on the existing staff endpoints only (`GET /api/substances/review-queue/`, `POST .../review-queue/<id>/resolve/` with `{substance}`, `POST .../review-queue/<id>/reject/`, `GET /api/substances/synonyms/`, `POST .../synonyms/<id>/approve/`), on `GET /api/catalog/code-review/` for the read-only list of `evidence-catalog` "Staff see the codes that did not agree", and on `GET /api/substances/` for names, with no new route with a parameter. Each queue item SHALL show the submitted name, its language, the reason and the suggested substances by name. A suggested substance SHALL be offered only as a choice: no choice is preselected, none is shown as resolved, and a resolve request SHALL be sent only after the reviewer chose a substance, carrying exactly that substance. A reject SHALL need a confirm step and SHALL send no body. The synonym list SHALL show only synonyms with no reviewer and not accepted by the rule of `evidence-catalog`, at most 50 more at a time with the total stated, each with its name, language, source and target substance name, and an approval SHALL update the row from the API's answer. A non-staff user (403) SHALL see a plain sentence that the page is for reviewers only and no list; a 400 SHALL be shown as the API gave it, a 404 and a 429 as fixed sentences, a 401 with a link to sign-in, and a failed fetch, a failed action or an empty list in plain language. Each action SHALL have one polite live region to which focus moves. The page SHALL seed or invent no substance, synonym or choice. Text SHALL be in English, Italian and Chinese, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: A staff reviewer resolves or rejects a queued name
- **WHEN** the queue lists an open item with a suggested substance, and the reviewer chooses a substance and resolves it, or rejects it and confirms
- **THEN** the item shows the submitted name, language, reason and the suggested substance by name, with nothing preselected or shown as resolved
- **AND** resolving without a choice sends no request and says so, resolving sends `{substance: <chosen id>}` only, and rejecting sends no body and only after the confirm step

#### Scenario: A staff reviewer approves an unreviewed synonym
- **WHEN** the synonym list holds rows with and without a reviewer, and the reviewer approves one
- **THEN** only the rows without a reviewer are listed, each with name, language, source and target substance name
- **AND** the approved row is updated from the API's answer and announced once

#### Scenario: The review pages refuse and fail in plain language
- **WHEN** the lists answer 403, 401 or fail, or an action answers 400, 404, 429, 401 or fails, or a list is empty
- **THEN** a 403 shows a plain reviewers-only sentence and no list, a 401 links to sign-in, a 400 is shown as given, a 404 and a 429 get fixed sentences, and an empty queue or synonym list says so in words
- **AND** a failed action says that nothing was changed

### Requirement: Product label pages for the owner
The system SHALL give a signed-in user a static page `/products`, with no route with a parameter, that works their own products on the existing owner endpoints only (`GET` and `POST /api/substances/products/`, `POST .../products/<id>/ingredients/`, `PATCH` and `DELETE .../products/<id>/ingredients/<ingredient id>/`) and `GET /api/substances/` for substance names only, with no backend change. The list SHALL show, for each product, its name, label source and label fetch date, and for each ingredient its substance name, its amount per unit exactly as the API returned the text, its unit, and its label source; an ingredient with no amount SHALL say "no amount on the label". The add-product form SHALL require a name, a label source and a fetch date and SHALL fill in no default date. An ingredient form SHALL offer the catalog substances with none preselected; an amount SHALL need a unit, and an amount without a unit SHALL be blocked in the form with an invalid mark and focus, and SHALL send no request. The substance of an ingredient SHALL NOT be changeable on edit, and removing an ingredient SHALL need a confirm step before any `DELETE` is sent. The page SHALL compute, round, sum, convert or seed no amount, unit, product or ingredient. A 400 SHALL be shown field by field as the API gave it, a 404 and a 429 as fixed sentences, a 401 with a link to sign-in, and a failed call or an empty list in plain language. Each action SHALL have one polite live region to which focus moves. Text SHALL be English, with Italian and Chinese falling back to English, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: A product is added with its label source and fetch date
- **WHEN** a signed-in user fills in a name, a label source and a fetch date and adds the product
- **THEN** the form has no default date and sends nothing while one of the three is empty, and says which is missing
- **AND** the request carries exactly those three values, and the new product is listed with its label source and fetch date

#### Scenario: An ingredient is declared, edited or removed with a unit or no amount
- **WHEN** a user declares an ingredient by choosing a catalog substance, with an amount and a unit or with no amount, then edits it, then removes it
- **THEN** no substance is preselected, an amount without a unit is blocked in the form and sends no request, and the API's amount text is shown as is, with no rounding or sum
- **AND** the substance cannot be changed on edit, and the `DELETE` is sent only after the user confirms

#### Scenario: The product pages refuse and fail in plain language
- **WHEN** a call answers 400, 404, 429 or 401, or fails, or the product list is empty
- **THEN** a 400 is shown field by field as the API gave it, a 404 and a 429 get fixed sentences, a 401 links to sign-in, and an empty list says so in words
- **AND** each action is announced once in one polite live region to which focus moves, and a failed action says that nothing was changed

### Requirement: Substance list check page for signed-in users
The system SHALL give a signed-in user a static page `/substances/check`, linked from `/substances` and with no route with a parameter, that checks a pasted list of substance names on the existing extraction endpoints only (`POST /api/substances/extractions/`, `GET .../extractions/<id>/`, `POST .../extractions/<id>/items/<item id>/decide/`, `POST .../extractions/<id>/commit/`) and `GET /api/substances/` for substance names only, with no backend change. The page SHALL take one name per line and an optional language, SHALL send nothing for an empty list, and SHALL show the counts "submitted", "recognised" and "not understood" exactly as the API returned them, in one polite live region, with the status of each name. Each name that was not understood SHALL be corrected to a catalog substance, with none preselected, or confirmed as left out after a confirm step before any request is sent; a name decided once SHALL show the decision the API applied to the same normalised name elsewhere in the list. The page SHALL offer Save only when no name is left undecided, and a saved list SHALL be read-only. The page SHALL match, count, compute or invent nothing, SHALL create no synonym, and SHALL offer no editing of proposed fields. A refusal SHALL be shown as the API's sentence without its field name, a 404 and a 429 as fixed sentences, a 401 with a link to sign-in, and a failed call in plain language saying that nothing was changed. Each action SHALL be announced in one polite live region to which focus moves. Text SHALL be English, with Italian and Chinese falling back to English, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: The list check shows submitted, recognised and not understood
- **WHEN** a signed-in user pastes names, one per line, with or without a language, and checks the list
- **THEN** nothing is sent for an empty list, the request carries one entry per non-blank line, and the counts are the API's own
- **AND** each name is listed with its status, a recognised name with its substance name

#### Scenario: A not-understood name is corrected or left out
- **WHEN** a user corrects a name that was not understood to a catalog substance, or leaves it out after the confirm step, and then saves the list
- **THEN** no substance is preselected, a correction without a chosen substance sends nothing, and no request leaves the page before the confirm step
- **AND** the same normalised name elsewhere in the list shows the same decision, Save is offered only when nothing is undecided, and a saved list cannot be changed

#### Scenario: The list check refuses and fails in plain language
- **WHEN** a call answers 400, 404, 429 or 401, or fails, or the catalog cannot be read
- **THEN** a 400 such as "Decide the 1 name(s) not understood before saving." is shown as the API gave it, a 404 and a 429 get fixed sentences, a 401 links to sign-in, and a failed call says that nothing was changed
- **AND** each action is announced once in one polite live region to which focus moves, and without the catalog a name can still be left out
