## ADDED Requirements

### Requirement: Scientific method page
The first-class page required by "Publicly declared nature and limits" SHALL be one public page, readable without sign-in, that states: the declared nature and limits of the data; the comparison against unstructured practice; the evidence hierarchy and when an N-of-1 is informative; the criteria of a distributed trial, each with the current value of its published parameter or the words "not set yet"; the rule that results are phrased as observation; how to read value, uncertainty, provenance and evidence level; the standing of negative results; the named threats to validity; and the statistical methods in use, each with its sources. Every page, export and API response that carries a study read-out or another computed comparison SHALL link to that page.

#### Scenario: Method page is public and complete
- **WHEN** a signed-out visitor opens the scientific method page
- **THEN** every section listed in this requirement is present

#### Scenario: Read-out links to the method page
- **WHEN** a study read-out is shown on a page or returned by the API
- **THEN** it carries a link to the scientific method page

#### Scenario: Unset parameter is shown as not set
- **WHEN** the minimum cohort size has no published value
- **THEN** the page shows that criterion with the words "not set yet" and no number

### Requirement: Evidence level has one closed vocabulary per kind of number
The evidence level of a number SHALL be expressed in exactly one of three schemes: for a measured value, its validation state; for a reference value (a range, a threshold, a variation), the grade its cited source gives, as text, or "not graded by the source"; for a statement about a change or an effect, its level in the evidence hierarchy, one of `controlled_trial`, `observational`, `n_of_1`, `anecdote`. The system SHALL NOT convert one scheme into another and SHALL NOT merge them into one score.

> DECISION (default taken, M06-Q12): the hierarchy ranks statements about interventions; a single measured value is not such a statement, so its strength is its validation state.

#### Scenario: Read-out is placed at n-of-1
- **WHEN** a study read-out states an observed change
- **THEN** its evidence level is `n_of_1` in the evidence hierarchy
- **AND** the results it lists each carry their validation state

#### Scenario: Schemes are not merged
- **WHEN** a page shows a measured value, a reference range and an observed change together
- **THEN** each carries the evidence level of its own scheme and no combined score is shown

### Requirement: Informativeness of an N-of-1 is a published checklist
The system SHALL publish the checks that make a study in one person informative and SHALL evaluate them for every read-out, showing each check that fails: the endpoints were registered before the data; a baseline lies in its window; the compared timepoint lies in its window; the same laboratory and method at both timepoints, or a lab-relative comparison; only confirmed results; adherence recorded and at or above the published floor; no protocol deviation in the compared period; an uncertainty interval that could be computed. A read-out SHALL be shown as informative only when every check passes, and SHALL say, also then, that it shows whether a change larger than noise was observed and not why it happened.

#### Scenario: A limited read-out lists its failed checks
- **WHEN** a read-out fails one or more checks
- **THEN** it is shown as limited and each failed check is named

#### Scenario: Informative never means caused
- **WHEN** a read-out passes every check
- **THEN** it is shown as informative together with the sentence that it shows a change, not its cause

#### Scenario: Unset adherence floor fails closed
- **WHEN** the adherence floor has no published value
- **THEN** the adherence check is not passed and the read-out says the floor is not set

### Requirement: The distributed-trial bar is six evaluated criteria
The system SHALL evaluate each of the six published criteria (pre-registered endpoint, shared protocol version, declared timepoints, adherence floor, minimum cohort size, published analysis plan) for each Study as `met`, `not_met` or `not_evaluable`, with the reason, and SHALL keep with each evaluation the parameter values it used. A criterion whose published parameter is not set SHALL be `not_evaluable`. Only a Study for which all six are `met` SHALL be labelled a distributed trial; a Study that has comparable Studies and does not meet all six SHALL be labelled a cohort observation; every other Study SHALL be labelled a self-experiment. The label SHALL be produced only by this evaluation.

#### Scenario: Bar with an unset parameter
- **WHEN** the minimum cohort size is not published and a Study is evaluated
- **THEN** that criterion is `not_evaluable` and the Study is not labelled a distributed trial

#### Scenario: Comparable studies below the minimum
- **WHEN** a Study has comparable Studies but fewer than the published minimum
- **THEN** it is labelled a cohort observation
- **AND** the unmet criterion and both numbers are shown

#### Scenario: Label comes only from the evaluation
- **WHEN** a page or an API response shows a Study's label
- **THEN** the label is the output of the evaluation stored for that Study

### Requirement: Result sentences are observational templates
Every sentence the system writes about a result SHALL come from a fixed set of templates, filled with numbers by deterministic code and translated per supported language, each phrased as an observation in one person or in a self-selected group. Before any generated text about a result is stored or shown, including AI-written narration (see `ai-uses-and-attribution`), the system SHALL check it against a published list of causal expressions for its language and SHALL refuse it on a match. Text written by the user (a title, a question, a note) SHALL NOT be changed or refused by this check.

#### Scenario: Template set holds no causal wording
- **WHEN** the result templates of every supported language are checked against the published list
- **THEN** no template matches

#### Scenario: Causal narration is refused
- **WHEN** a generated sentence about a result says that an intervention caused, lowered or raised an outcome
- **THEN** the sentence is refused and is neither stored nor shown

#### Scenario: The user's own question is kept
- **WHEN** an owner writes a research question that asks whether an intervention lowers a marker
- **THEN** the question is stored and shown as written

### Requirement: Null and unpublished results stay visible
The system SHALL show a null outcome with the same components, the same prominence and the same position rules in lists as any other outcome, SHALL invite the publication of a read-out with identical wording for every outcome, and SHALL show in the public registry which registered Studies have no published result.

#### Scenario: Null outcome has the same card
- **WHEN** a read-out with the outcome `no_detectable_change` is shown next to one with another outcome
- **THEN** both use the same components and neither is hidden, collapsed or ranked lower because of its outcome

#### Scenario: Same invitation to publish
- **WHEN** an owner is invited to publish a read-out
- **THEN** the wording of the invitation does not depend on the outcome

## MODIFIED Requirements

### Requirement: Evidence confidence on every displayed number
The system SHALL accompany every meaningful number it displays or exports with four things — **value, uncertainty, provenance and evidence level** — and SHALL suppress or mark as not-determinable any number that cannot carry them. A measured value (a result as reported by a laboratory, a device or the person, and a conversion of it by a stored factor) SHALL always be shown as reported, with each of the other three attributes either given or stated as not available with the reason. A computed value that says more than the record does (an effect, a trend, a percentile, an index, a biological-age figure, a cohort aggregate) SHALL be replaced by "not determinable", with what is missing, when its uncertainty, its provenance or its evidence level cannot be produced. Every number SHALL travel in one structure shared by the API, the pages and the exports.

> DECISION (default taken, M06-Q11): the original text does not say what happens to a lab value whose laboratory states no uncertainty. Hiding it would hide every result, so a measured value is kept and its missing attribute is said; a computed statement is withheld.

#### Scenario: A number without its confidence is not shown
- **WHEN** a computed or measured value is rendered anywhere in the product, the doctor sheet, or an export
- **THEN** it carries its uncertainty, where it came from, and the strength of evidence behind it
- **AND** if any of those is unavailable, a computed value is replaced by "not determinable" and a measured value says which attribute is not available, rather than being displayed bare

#### Scenario: Evidence confidence travels into exports
- **WHEN** data leaves the platform through open data or the research API
- **THEN** the same four attributes travel with each value (see `analytics-and-open-data`)

#### Scenario: Measured value without a stated uncertainty
- **WHEN** a lab result is shown and no measurement uncertainty is stored for it
- **THEN** the value is shown as reported, with its provenance and validation state
- **AND** its uncertainty is shown as "not stated"

#### Scenario: Computed value without uncertainty is withheld
- **WHEN** an observed change cannot be given an uncertainty interval
- **THEN** no change is shown as an effect and the place says "not determinable" with what is missing
