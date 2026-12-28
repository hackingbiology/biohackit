## MODIFIED Requirements

### Requirement: Versioning and change tracking
The system SHALL version every protocol facet, and SHALL record each change as a tracked, timestamped, attributable event with a **mandatory reason**. A protocol in state `Draft` SHALL be edited in place, SHALL create no version and needs no reason; versioning with a mandatory reason SHALL start when the protocol leaves `Draft`.

#### Scenario: A dose change is a tracked event
- **WHEN** a user changes rapamycin from 6 mg/week to 8 mg/week
- **THEN** a new version is created with a change event {field, old, new, timestamp, actor, reason}
- **AND** the change cannot be saved without a reason
- **AND** the prior version remains retrievable and referenceable by measurements taken under it

#### Scenario: Diff between versions
- **WHEN** a user or viewer compares two versions of a protocol
- **THEN** the system SHALL render a field-level diff of interventions, doses, cycles, and measures

#### Scenario: Measurements bind to the version in effect
- **WHEN** a measurement is recorded on a date
- **THEN** it is associated with the protocol version active on that date
- **AND** later edits to the protocol never silently reinterpret past measurements

#### Scenario: A saved draft is editable in place
- **WHEN** a user edits a saved protocol that is still in state `Draft`
- **THEN** the draft is updated in place
- **AND** no version is created and no reason is required

#### Scenario: A measurement dated during Draft is bound to no version
- **WHEN** a measurement is dated while its protocol is in state `Draft`
- **THEN** it is bound to no protocol version
- **AND** it is not re-bound to version 1 when the protocol later leaves `Draft`

## ADDED Requirements

### Requirement: A protocol version is immutable
The system SHALL keep every created `ProtocolVersion` unchanged, including the latest one, so that measurements bound to it keep their meaning. Any change to a created version, including a correction to the latest version, SHALL create a new version with a change event and a mandatory reason. (Source: docs/ecosystem/m03-interventions-protocols.md (f); builds on "Versioning and change tracking", which defines the `Draft` exception.)

#### Scenario: An older version cannot be edited
- **WHEN** a protocol has versions 1 and 2 and a user tries to edit version 1
- **THEN** the edit is refused
- **AND** version 1 is returned unchanged

#### Scenario: Editing the latest version creates a new version
- **WHEN** a protocol has versions 1 and 2 and a user corrects a dose recorded in version 2
- **THEN** version 3 is created with the change event and a reason
- **AND** version 2 is unchanged

#### Scenario: A change without a reason is refused
- **WHEN** a user changes a created version and gives no reason
- **THEN** no new version is created
- **AND** the saved version is unchanged

### Requirement: A fork copies only what the source shows publicly
The system SHALL let a logged-in user copy a protocol that has an active publication into a new `Draft` owned by that user, with origin `community` and the source's level. The copy SHALL record the source protocol and the exact published version it came from, and that reference SHALL NOT change when the source later publishes another version. The copy SHALL take interventions and measures from that published version only, without any item the owner withheld and without any genomic item, and SHALL keep each copied item's posology basis, provenance and provenance source, route, formulation and substance links. A product reference SHALL be kept only if the product belongs to the user who forks. A protocol that is a draft, not published, or no longer published SHALL answer as not found, so its existence is not revealed. Safety markers and the mandatory baseline of `safety-guardrails` do not exist yet; until they do, only the stored safety-relevant fields (level and posology provenance) travel with the copy (Q138).

#### Scenario: Fork copies only public items
- **WHEN** a user forks a published protocol that withholds one measure and has one genomic intervention
- **THEN** the withheld measure and the genomic intervention are absent from the copy
- **AND** a product that is not the forking user's is not referenced by the copy

#### Scenario: Only a published protocol can be forked
- **WHEN** a user forks a draft protocol, an unpublished protocol, or without being logged in
- **THEN** no copy is created
- **AND** the answer for a protocol that is not published is not found

### Requirement: Protocol export mappings cite their target schema
The system SHALL document the mapping of a tracked intervention to FHIR MedicationStatement and to OMOP DRUG_EXPOSURE, and of a protocol to FHIR PlanDefinition, as export targets and not as storage schemas. OMOP concept ids SHALL stay empty until the OHDSI vocabularies are loaded. (Source: docs/ecosystem/m03-interventions-protocols.md (c).)

#### Scenario: An exported intervention has no invented concept id
- **WHEN** a tracked intervention is exported as an OMOP DRUG_EXPOSURE row
- **THEN** `drug_concept_id` is empty when no vocabulary is loaded
- **AND** the source value is exported as stored

### Requirement: Protocol pages for the owner
The system SHALL give a signed-in user read-only browser pages for their own protocols, using only the owner endpoints under `/api/protocols/`. A list page SHALL link each protocol to a detail page. The detail page SHALL show the protocol's `origin` and `level`, and each intervention with its name, amount, unit, schedule, route, posology basis and provenance exactly as the API returns them, and SHALL list the versions with a link to compare two of them. A comparison page SHALL show the facet comparisons and field changes the diff endpoint returns. No page SHALL compute, convert or infer a value; an empty `level` SHALL be shown as not chosen. The unit and schedule are shown as entered, because the API stores neither as a UCUM code nor as a FHIR Timing (Q1870). Text SHALL be English, with Italian and Chinese falling back to English, and the pages SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: The list shows the user's protocols
- **WHEN** a signed-in user opens the protocol list and the API returns two protocols
- **THEN** each protocol is shown with its title, state, origin and level
- **AND** each title links to its detail page

#### Scenario: The detail shows the current version
- **WHEN** a user opens a protocol that has interventions and a latest version
- **THEN** each intervention shows name, amount, unit, schedule, route, posology basis and provenance as the API returned them
- **AND** the origin and level of the protocol are shown, and an empty level reads as not chosen

#### Scenario: The detail lists the version history
- **WHEN** a protocol has versions 1 and 2
- **THEN** both versions are listed with number, date, origin, level and reason
- **AND** a link opens the comparison of version 1 with version 2

#### Scenario: The comparison shows two versions
- **WHEN** a user opens the comparison of version 1 with version 2
- **THEN** each facet the API marks as changed shows its unified lines, and each field change shows its old and new value
- **AND** a facet that is not changed is stated as unchanged

#### Scenario: Empty, missing and failing states are stated in plain language
- **WHEN** the list is empty, the protocol is not found, the comparison is refused, or the API fails
- **THEN** a plain-language message says which of these happened
- **AND** a signed-out user is offered the sign-in link

### Requirement: Protocol publishing actions for the owner
The system SHALL give a signed-in user, on the detail page of their own protocol, forms to publish it, to unpublish it and to copy it, using only `POST /api/protocols/<id>/publish/`, `/unpublish/` and `/fork/`. Publishing and unpublishing SHALL each need a reason; the page SHALL send no request while the reason is empty and SHALL link its message to the field. Publishing SHALL offer each intervention and measure as an item that can be withheld, and SHALL send `withheld_items` (the ticked items, an empty list when none is ticked) only when the owner chooses to change the withheld items; otherwise the key is left out so the API keeps the earlier choice, as stated beside the choices. The copy action SHALL be offered only while the protocol is published, and a successful copy SHALL open the new draft. A refusal of the API SHALL be shown in plain language: the message of a 400 as the API gave it, and a fixed sentence for a signed-out, a not found or a failed call. Status and error messages SHALL be announced to assistive technology. No page SHALL compute a value. Text SHALL be English, with Italian and Chinese falling back to English, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: Publishing needs a reason
- **WHEN** a user submits the publish form with an empty reason
- **THEN** no request is sent and a message linked to the reason field asks for a reason
- **AND** a reason is sent in the publish request when it is given, with `withheld_items` only when the owner chose to change the withheld items

#### Scenario: Unpublishing needs a reason
- **WHEN** a user submits the unpublish form with an empty reason
- **THEN** no request is sent and a message linked to the reason field asks for a reason
- **AND** a given reason is sent in the unpublish request, and the page then shows the protocol as not published

#### Scenario: A published protocol can be forked
- **WHEN** a user copies a published protocol and the API answers with the new draft
- **THEN** the page opens the new draft
- **AND** the copy action is not offered while the protocol is not published

#### Scenario: An API refusal is shown in plain language
- **WHEN** the API refuses a publish, unpublish or copy with a 400, 401, 403 or 404
- **THEN** the message of a 400 is shown as the API gave it, and a fixed sentence is shown for the other statuses
- **AND** the message is announced as an alert

### Requirement: Protocol draft builder for the owner
The system SHALL give a signed-in user a static page `/protocols/new` that creates a draft protocol, and, on the detail page of their own protocol, a form that edits the draft in place while its state is `draft`, using only `POST /api/protocols/` and `PATCH /api/protocols/<id>/`. The forms SHALL cover the title (required), the level (medical, research or not chosen), goals, interventions (name, amount, unit, schedule, dose basis, provenance with its source, route, formulation), measures (LOINC code and purpose) and cycles. Amount, unit and LOINC code SHALL be sent exactly as typed, with no conversion or lookup; route and purpose SHALL be closed choices using the values of the API; a provenance SHALL need a source before any request is sent. A create with an empty title SHALL send no request and show a message linked to the field. A successful create SHALL open the new draft. A draft edit SHALL send only the changed fields and no reason, and SHALL show the `missing` list of the response. The edit form SHALL NOT be offered once the protocol has left `draft`. A refusal of the API SHALL be shown in plain language: the message of a 400 as the API gave it, and a fixed sentence for a signed-out, a not found or a failed call. Messages SHALL be announced to assistive technology. No page SHALL compute or infer a value. Text SHALL be English, with Italian and Chinese falling back to English, and the pages SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: A new draft is created from the builder
- **WHEN** a user submits `/protocols/new` with an empty title
- **THEN** no request is sent and a message linked to the title field asks for a title
- **AND** with a title, the request carries the amount, unit and LOINC code exactly as typed, and the page then opens the new draft

#### Scenario: A draft is edited in place without a reason
- **WHEN** a user changes a field of a draft on its detail page and saves
- **THEN** a `PATCH` carries only the changed fields and no `reason`, and the page shows the saved draft
- **AND** a save with no change sends no request

#### Scenario: Builder shows what is still missing
- **WHEN** the API answers a save with a `missing` list
- **THEN** each item of the list is shown in plain words

#### Scenario: Builder shows an API refusal in plain language
- **WHEN** the API refuses a create or an edit with a 400, 401, 403 or 404
- **THEN** the message of a 400 is shown as the API gave it, and a fixed sentence is shown for the other statuses
- **AND** the message is announced as an alert and nothing is opened

#### Scenario: A saved draft is editable in place
- **WHEN** the detail page shows a protocol whose state is `draft`
- **THEN** the edit form is offered, filled with the saved values
- **AND** it is not offered when the state is not `draft`

### Requirement: Protocol state and versioned edit actions for the owner
The system SHALL give a signed-in user, on the detail page of their own protocol, a control to change its state and a form to edit it as a new version, using only `PATCH /api/protocols/<id>/`. The state control SHALL be offered unless the protocol is `completed` and SHALL offer only the moves the API allows: draft to active, active to paused or completed, paused to active or completed. The edit form SHALL be offered while the protocol is `active` or `paused`. Both SHALL need a reason; the page SHALL send no request while the reason is empty and SHALL link its message to the reason field. Leaving draft SHALL need a level already saved on the protocol; the page SHALL send no request without one. When the API answers a 400 about `acknowledge`, or when moving to `active` a protocol at level `research` or with an animal-derived item, the page SHALL first show a fixed sentence saying that a confirmation is needed (without a checkbox) while the API has not yet given its statement, SHALL show the acknowledgment checkbox only once the statement of the API is on screen, and SHALL send `acknowledge: true` only after the user has ticked it for that statement and for the content (level, interventions, changed fields) it was given for, never otherwise; a change of that content or of the target state SHALL clear the statement and the tick. The alert for such a refusal SHALL be a fixed sentence, not the raw `acknowledge:` field prefix of the API. A non-draft edit SHALL send only the changed fields plus the reason. After a success the new version SHALL appear in the history. A refusal of the API SHALL be shown in plain language: the message of a 400 as the API gave it, and a fixed sentence for a signed-out, a not found or a failed call, announced as an alert. The save-failed sentence SHALL say that nothing was saved. Once a level has been saved, the level field SHALL NOT offer "not chosen". No page SHALL compute or infer a value. Text SHALL be English, with Italian and Chinese falling back to English, and the page SHALL meet WCAG 2.2 AA at 320, 375 and 768 px.

#### Scenario: Leaving draft needs a reason and a level
- **WHEN** a user submits the state control of a draft with an empty reason, or the draft has no level
- **THEN** no request is sent and a message linked to the reason field (or, for a missing level, an alert) says what is needed
- **AND** with a reason and a level, the request carries `state: active` and the reason, and the new version appears in the history

#### Scenario: State moves offer only the allowed transitions
- **WHEN** the detail page shows a protocol in state draft, active, paused or completed
- **THEN** the state control offers active, paused or completed, active or completed, and nothing (it is absent) respectively

#### Scenario: The acknowledgment is asked for and sent only when ticked
- **WHEN** the API answers a state move or an edit with a 400 about `acknowledge`
- **THEN** the statement of the API and an acknowledgment checkbox are shown, and the request is not repeated by itself
- **AND** a resend with the box ticked carries `acknowledge: true`, while a request sent with the box unticked carries no `acknowledge` key

#### Scenario: A non-draft edit sends the changed fields and a reason
- **WHEN** a user changes a field of an active or paused protocol and saves with a reason
- **THEN** a `PATCH` carries only the changed fields and the reason, with no `acknowledge` unless ticked
- **AND** a save with an empty reason sends no request and shows a message linked to the reason field

#### Scenario: State and edit refusals are shown in plain language
- **WHEN** the API refuses a state move or a versioned edit with a 400, 401, 403 or 404, or the call fails
- **THEN** the message of a 400 is shown as the API gave it, and a fixed sentence is shown for the other statuses, the failed call saying that nothing was saved
- **AND** the message is announced as an alert

#### Scenario: A saved level cannot silently go back to not chosen
- **WHEN** a level has been saved on a draft
- **THEN** the level field no longer offers "not chosen" and the saved values become the baseline for the next save

### Requirement: Public protocol library pages
The system SHALL give anyone, signed in or not, a static page `/library` that lists the published protocols and a static page `/library/protocol?id=<id>` that shows one, using only `GET /api/public/protocols/` and `GET /api/public/protocols/<id>/`, sent without credentials. Wherever a protocol appears, the pages SHALL show its title, its origin (`curated` or `community`) and its level; the `research` level SHALL be labelled as experimental, in words and a style distinct from `medical`, and an empty level SHALL be shown as not chosen. The detail SHALL show the published version number, goals, cycles, interventions and measures exactly as the public API returns them and, when the API gives one, the protocol and version it was copied from, linked to its library page; it SHALL show nothing the API does not return. A visitor SHALL be offered a button that copies the protocol with `POST /api/protocols/<id>/fork/`, and a successful copy SHALL open the new draft at `/protocols/<new id>`; when the session check says the visitor is signed out, the sign-in link (returning to the same page) SHALL be offered instead of the button. Problems SHALL be shown in plain language with a fixed sentence for an empty library, a not found (404), a signed-out (401 or 403), a too many requests (429) and a failed call, announced to assistive technology. No page SHALL compute, convert or infer a value. Text SHALL be English, with Italian and Chinese falling back to English, and the pages SHALL meet WCAG 2.2 AA at 320, 375 and 768 px. The detail is a query-string page, not an `[id]` route, because the dynamic route table of the single-process runtime is backend code and this slice changes no backend file (Q2545).

#### Scenario: The library lists published protocols with origin and level
- **WHEN** anyone opens `/library` and the public API returns two published protocols
- **THEN** each is shown with its title, origin, level and published version, and its title links to its library page
- **AND** the list request is sent without credentials

#### Scenario: The library detail shows only public items and lineage
- **WHEN** a visitor opens the library page of a published protocol that was copied from another published protocol
- **THEN** the goals, cycles, interventions and measures are shown exactly as the public API returned them, and nothing else about the owner
- **AND** the protocol and version it was copied from are shown, linked to the library page of that protocol

#### Scenario: A signed-in user forks from the library
- **WHEN** a signed-in user presses the copy button on a library page and the API answers 201 with the new draft
- **THEN** the page announces the copy and opens `/protocols/<new id>`
- **AND** a 401, 403, 404 or 429 answer is shown as a fixed plain-language sentence and nothing is opened

#### Scenario: An anonymous visitor is asked to sign in to fork
- **WHEN** a visitor whose session check says they are signed out opens a library page
- **THEN** no copy button is offered and no copy request is sent
- **AND** a sign-in link is offered that returns to the same library page

#### Scenario: Library empty, missing and failing states are plain language
- **WHEN** the library is empty, the protocol is not found or not given, the public API answers 429, or the call fails
- **THEN** a plain-language sentence says which of these happened, announced to assistive technology
- **AND** a link leads back to the library
