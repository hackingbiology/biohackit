## ADDED Requirements

### Requirement: One deterministic statistics engine
The system SHALL compute every statistic it shows or exports (a difference, an interval, a noise judgement, a correction for multiplicity, a lab-relative value, an expected regression to the mean) in one engine of pure functions that carries a version string, uses no AI, and uses no random number that is not seeded and recorded. The same inputs and engine version SHALL give the same output. Every formula and numeric constant of the engine SHALL be cited from a source recorded in `docs/research/nof1-statistics-methods.md`, and the engine SHALL reproduce the worked examples recorded there. The engine SHALL use only the Python standard library until a dependency is approved.

#### Scenario: Same input, same statistic
- **WHEN** a function of the engine is called twice with the same inputs
- **THEN** it returns the same output, with the same engine version

#### Scenario: Engine reproduces the cited worked examples
- **WHEN** the engine is run on the worked examples recorded with their source in the research document
- **THEN** it returns the recorded results

#### Scenario: Constant without a citation fails the check
- **WHEN** the engine holds a numeric constant whose source id is not in the research document
- **THEN** the check of the engine's constants fails and names the constant

### Requirement: Estimates are complete or not determinable
The engine SHALL represent an estimate only together with its unit, the bounds of its uncertainty interval, the level of that interval, the method and the number of observations on each side. When any of them cannot be produced, the engine SHALL return "not determinable" with the list of what is missing, and SHALL return no partial estimate.

#### Scenario: Estimate without an interval cannot be built
- **WHEN** code tries to create an estimate without interval bounds
- **THEN** the creation fails and no estimate object exists

#### Scenario: Not determinable names what is missing
- **WHEN** a comparison lacks an input the method needs
- **THEN** the result is "not determinable" and lists each missing input by name

### Requirement: Change between results is judged against sourced variation
For lab analytes the engine SHALL judge the change between two timepoints against the analytical variation and the within-subject biological variation of the analyte. Each SHALL be read from a stored row that carries a Source and, for biological variation, the population it was measured in. For analytical variation the row specific to the result's laboratory and method SHALL be preferred; a general sourced specification MAY be used when no specific row is stored, and SHALL then be declared in the result as an assumption. With either variation missing, the comparison SHALL be "not determinable". When a timepoint has several usable results their mean SHALL be used and the interval SHALL reflect their number. The system SHALL ship no variation value.

#### Scenario: Change beyond the expected variation
- **WHEN** both variation rows are stored and the observed change lies outside the interval that variation alone would give at the declared level
- **THEN** the change is reported as larger than noise, with the interval, the level and the Source of each variation row

#### Scenario: Replicates narrow the interval
- **WHEN** a timepoint has more than one usable result of the analyte
- **THEN** the mean of those results is used
- **AND** the result states how many results each side had

#### Scenario: General analytical specification is declared
- **WHEN** no analytical variation row matches the laboratory and method of the results and a general sourced specification is stored
- **THEN** the comparison uses it
- **AND** the result says that the laboratory's own analytical variation is not known and names the Source used

#### Scenario: No variation row, no verdict
- **WHEN** no within-subject biological variation row is stored for the analyte
- **THEN** the comparison is "not determinable" and names biological variation as missing

#### Scenario: No variation value is seeded
- **WHEN** the system is installed
- **THEN** it holds no analytical or biological variation row until one is loaded with its Source

### Requirement: Declared parameters are data with a decision reference
Interval levels, minimum counts, the adherence floor and the minimum cohort size SHALL be stored as dated parameter rows that name who decided the value and where the decision is recorded, and SHALL NOT be constants in code. A computation that needs a parameter with no row SHALL return "not determinable" or "not evaluable" and SHALL NOT use a fallback value. A new value SHALL be a new row; a result already stored SHALL keep the value it was computed with.

#### Scenario: Unset parameter blocks, never defaults
- **WHEN** a computation needs a parameter for which no row is stored
- **THEN** its result is "not determinable" or "not evaluable" and names the parameter

#### Scenario: Parameter change does not rewrite history
- **WHEN** a new value of a parameter is stored
- **THEN** read-outs and evaluations stored before keep the earlier value, which stays readable with them

### Requirement: Threats to validity are attached to every result
The system SHALL keep a registry of named threats: the seven of "Named threats to validity" and, for a comparison in one person, the absence of a control condition, expectation effects, carry-over from an earlier intervention, and trends over time unrelated to the intervention. Each threat SHALL have a plain-language sentence and a rule saying when it applies. Every read-out and every aggregate SHALL list each threat that applies as `declared` or as `mitigated` with the mitigation named, and SHALL omit none that applies.

#### Scenario: Single-person read-out names its threats
- **WHEN** a study read-out is produced
- **THEN** it lists the absence of a control condition and every other threat whose rule applies, each with its sentence

#### Scenario: A mitigation is named, not implied
- **WHEN** a threat is listed as `mitigated`
- **THEN** the result names what mitigates it

### Requirement: Multiplicity inside a study
A read-out SHALL declare the number of endpoint comparisons it makes. The primary endpoint SHALL be evaluated at the level declared in the plan. Secondary endpoints SHALL be evaluated with the level adjusted for their number when the plan declares the correction, or SHALL be labelled uncorrected and exploratory when the plan declares none.

#### Scenario: Secondary endpoints corrected
- **WHEN** a plan with several secondary endpoints declares the correction
- **THEN** each secondary endpoint is evaluated at the adjusted level
- **AND** the read-out states the number of comparisons and the adjusted level

#### Scenario: Absence of correction is stated
- **WHEN** a plan declares no correction
- **THEN** the read-out says so and labels every secondary endpoint as exploratory

### Requirement: Regression to the mean is declared for an extreme baseline in a study
A read-out SHALL declare regression to the mean as applying to an endpoint when the owner stated at registration that the endpoint was chosen because of an unusually high or low earlier value, or when the baseline value lies outside the applicable stored reference range. It SHALL give the expected size of that component only when sourced within-subject variation, between-subject variation and a sourced population centre are stored, and SHALL otherwise say that the expected component is not determinable.

#### Scenario: Extreme baseline in a study
- **WHEN** the baseline value of an endpoint lies outside the applicable stored reference range
- **THEN** the read-out declares regression to the mean for that endpoint
- **AND** it gives the expected component, or says that it is not determinable and what is missing

#### Scenario: Endpoint chosen on an unusual value
- **WHEN** the owner stated at registration that the endpoint was chosen because of an unusual earlier value
- **THEN** the read-out declares regression to the mean for that endpoint, also when no reference range is stored

### Requirement: Raw values from different laboratories or methods are not compared
When the results compared come from different laboratories or methods, the engine SHALL flag the change point and SHALL compare only lab-relative normalised values, which need a stored reference range of each laboratory for that analyte. When one of those ranges is missing, the comparison SHALL be "not determinable" and the values SHALL be shown side by side with their laboratories and methods.

#### Scenario: Cross-laboratory comparison without ranges
- **WHEN** baseline and follow-up come from different laboratories and no reference range of one of them is stored
- **THEN** the change point is flagged and the comparison is "not determinable", naming the missing range
- **AND** no difference of the raw values is shown as an effect

#### Scenario: Cross-laboratory comparison with ranges
- **WHEN** baseline and follow-up come from different laboratories and a reference range of each is stored
- **THEN** the comparison is made on lab-relative values and says so
- **AND** the read-out lists the laboratory change among the threats

### Requirement: Missing timepoints are declared and nothing is imputed
A read-out SHALL list every declared timepoint with the number of results used at it. The engine SHALL contain no function that creates a value for a missing observation.

#### Scenario: Missed timepoint in a read-out
- **WHEN** a declared timepoint has no usable result
- **THEN** the read-out lists it with zero results
- **AND** no value is filled in for it and every endpoint that needs it is "not determinable"

### Requirement: Minimum data before a trend or a dispersion estimate
The engine SHALL refuse a trend from fewer points than the published minimum, which SHALL be greater than two, and SHALL refuse an estimate based on a person's own dispersion below the published minimum number of observations per period. A refusal SHALL be "not determinable" naming the number present and the number needed. While a minimum is not published, the refusal SHALL name the unset parameter.

#### Scenario: Trend below the minimum
- **WHEN** a trend is asked for a series with fewer points than the published minimum
- **THEN** the result is "not determinable" with the number of points present and needed

#### Scenario: Minimum not published
- **WHEN** a trend is asked for and no minimum is published
- **THEN** the result is "not determinable" and names the unset parameter

### Requirement: Computed numbers keep the precision of their inputs
The system SHALL return every computed value as a decimal string and SHALL NOT send one as a floating-point number. A computed value in the analyte's unit SHALL be rounded half-even to the largest number of decimal places among the results it was computed from; a computed percentage SHALL be rounded half-even to the largest number of decimal places among the variation rows it was computed from. An outcome SHALL be decided on the rounded values that are shown, so that a reader can check it from them.

> DECISION (default taken, M06-Q14): the rule avoids false precision without choosing a number of digits; Fabio may prefer another rule.

#### Scenario: No false precision
- **WHEN** a mean is computed from results stored with one decimal place
- **THEN** the mean, the change and the interval bounds are returned as decimal strings with one decimal place

#### Scenario: Outcome agrees with the shown interval
- **WHEN** the rounded interval of an observed change contains zero
- **THEN** the outcome is `no_detectable_change`

### Requirement: Personal analyte series
The system SHALL give an owner, per analyte, the dated results with their eligibility, the change points of laboratory or method, and for each consecutive pair of usable results the same noise judgement as in a read-out, made at the published default level. While that level is not published the judgement SHALL be "not determinable" and SHALL name the unset parameter. The system SHALL give no trend while the trend minimum is not met or not published, and SHALL say why.

#### Scenario: Series with a laboratory change
- **WHEN** an owner opens the series of an analyte measured at two laboratories
- **THEN** the point where the laboratory changes is flagged
- **AND** the pair across the change is judged only on lab-relative values, or is "not determinable"

#### Scenario: Consecutive change inside expected variation
- **WHEN** two consecutive usable results differ by less than the variation stored for the analyte would give at the published level
- **THEN** the pair is shown as indistinguishable from noise

#### Scenario: Series too short for a trend
- **WHEN** the series has two usable results
- **THEN** no trend is shown and the page says that two results are not enough for a trend
