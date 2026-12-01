## ADDED Requirements

### Requirement: Every module is specified before its interface is built
Each roadmap module SHALL have an OpenSpec change with proposal, tasks, spec deltas and open questions (each with the default taken) before any page of that module is built on demo data.

#### Scenario: Interface task without a specification
- **WHEN** the planner considers a demo-interface task for a module whose OpenSpec change does not exist
- **THEN** it schedules the module's specification task first and not the interface task

### Requirement: Each module has an API contract
Each module SHALL have an OpenAPI 3.1 contract describing every endpoint its pages use, and the gates SHALL reject a contract that does not parse or that references an undefined schema.

#### Scenario: Broken contract
- **WHEN** a module's `api.yaml` references a schema that is not defined
- **THEN** the contract check fails and names the file and the missing reference

### Requirement: Demo data is marked and isolated
Demo data SHALL live only under `frontend/demo/`, every file SHALL carry `"demo": true`, and no backend code, migration, seed, reference range or export SHALL read a file from that folder.

#### Scenario: Unmarked demo file
- **WHEN** a JSON file under `frontend/demo/` lacks `"demo": true`
- **THEN** the fixture check fails and names the file

#### Scenario: Backend reads demo data
- **WHEN** any file under `backend/` references `frontend/demo`
- **THEN** the fixture check fails and names the file

### Requirement: The mock layer follows the contract
In demo mode the frontend SHALL answer API requests from the demo fixtures, and every fixture response SHALL validate against the module's contract.

#### Scenario: Fixture out of contract
- **WHEN** a fixture response lacks a property that the contract marks as required
- **THEN** the fixture check fails and names the fixture, the endpoint and the property

#### Scenario: Real build has no mock
- **WHEN** the frontend is built without demo mode
- **THEN** the build output contains no demo fixture and no mock code path is reachable

### Requirement: Demo mode is always visible
Every page rendered in demo mode SHALL show a fixed banner stating that the data are examples, not real measurements and not medical advice, translated in every supported language and announced to assistive technology.

#### Scenario: Banner on every page
- **WHEN** any route of the demo build is opened, in any supported locale
- **THEN** the banner is visible, has the translated text and is exposed as a landmark or status region

### Requirement: Each module has a walkthrough for review
Each module SHALL have a walkthrough checklist listing its user journeys, the spec scenarios each screen covers and its open questions, and every scenario of the module's spec SHALL be reachable through at least one listed journey.

#### Scenario: Scenario not reachable
- **WHEN** a spec scenario of the module is not linked to any journey in its walkthrough
- **THEN** the walkthrough check reports it as uncovered
