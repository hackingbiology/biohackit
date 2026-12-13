# API contracts

Each module gets one hand-written contract of the endpoints its pages use (Q840,
change `x05-product-walkthrough`, requirement "Each module has a contract mapped to
scientific standards"). Two tools keep a contract honest:

- `tools/contracts/check.py` checks the contract file itself.
- `backend/tests/contracts.py` checks a real API response against the contract in pytest.

Both use only the Python standard library. The tools themselves are tested on the
fixture contracts in `backend/tests/fixtures/contracts/` (tests:
`backend/tests/test_contracts.py`).

## Contracts written so far

| Module | Contract | Endpoints | Tests |
|---|---|---|---|
| M00 accounts and profiles | `openspec/contracts/m00/api.json` | the nine routes of `backend/accounts/urls.py` | `backend/tests/test_contract_m00.py` |
| M01 terminology and reference data | `openspec/contracts/m01/api.json` | the two routes of `backend/terminology/urls.py` | `backend/tests/test_contract_m01.py` |
| M02 biomarkers and labs (lab reports only) | `openspec/contracts/m02/api.json` | seven of the fourteen routes of `backend/core/urls.py` | `backend/tests/test_contract_m02.py` |

The other contracts are written by tasks d02 (part 3b: the three result routes and the
four import routes of M02 labs), d03 and d05 to d13.
A module directory is named with the module id in lower case: `m00`, `m01`, ...
(Q1598).

Notes on the M00 contract:

- Every schema states `x-mapping: none`. The repository states no FHIR or OMOP mapping
  for an account or a profile, and none is guessed (Q1595). `sex` is a list of local
  values and is not marked as coded, because no code system is named for it (Q1596).
- The allauth headless routes under `/_allauth/` are out of scope: they are the API of
  the upstream django-allauth project, not of this repository (Q1597).
- Limits the accepted keywords cannot express (length of a username, slug characters)
  are written in the `description` of the schema and are not tested (Q1599).
- Statuses listed: the ones the tests receive. `403` on `POST /api/auth/me/erase/` and
  `PATCH /api/me/username` is the refusal of a browser-session request without a CSRF
  token. `405` (method not allowed) and `415` (a content type the API does not read)
  are not listed (Q1600, Q1602).
- A `400` has two shapes on register, token and token refresh: messages per field, or
  one `detail` message when the body is not parseable JSON. It is written as `oneOf`.
  `PATCH /api/me/username` does the same with its `code` and `detail` body.
- Known defects, not described in the contract. Each has a test that records the `500`
  and fails when the endpoint is fixed. The list holds what the tests found so far; it
  is not a proof that no other request gets a `500`.
  - `PATCH /api/me/username`, `POST /api/auth/me/erase/` and `POST /api/demo/login`
    answer `500` when the JSON body is not an object (a list, a text, a number,
    `null`) (Q1601, ticket `docs/tickets/outbox/m00-non-object-json-body-crashes.md`).
  - `POST /api/auth/token/refresh/` answers `500` when the account of the refresh
    token was erased (Q1603, ticket
    `docs/tickets/outbox/m00-token-refresh-after-erasure-crashes.md`).
- The test file compares the routes and methods of `backend/accounts/urls.py` with the
  contract's paths, so a new account route fails until it is described.

Notes on the M01 contract (`GET /api/terminology/loinc/` and
`GET /api/terminology/biomarkers/{loinc_code}/ranges/`):

- Coded fields and where each system is stated:

  | Field | `x-code-system` | Stated in |
  |---|---|---|
  | `LoincTerm.loinc_num`, `Biomarker.loinc_code`, the path parameter `loinc_code` | `http://loinc.org` | `backend/core/fhir.py:19` |
  | `unit` of `Biomarker`, `ReferenceRange`, `OptimalRange`, `SafetyThreshold` | `http://unitsofmeasure.org` | `backend/core/fhir.py:20` |

  No other field is marked. The LOINC columns `system`, `property`, `scale_type` and
  `status` are returned as the text of the imported file, and `evidence_grade` is free
  text (Q1622). A test compares the two URIs with the constants of
  `backend/core/fhir.py`.
- Mappings: `LoincTerm` states `x-omop: CONCEPT`, as written in the docstring of the
  model (`backend/terminology/models.py:201`: concept_code = `loinc_num`, concept_name
  = `long_common_name`, vocabulary = the source). No FHIR mapping of a LOINC term is
  stated in the repository, so none is written (Q1620). Every other schema states
  `x-mapping: none`: the repository maps a stored lab result to FHIR and OMOP
  (`docs/fhir/lab-report-mapping.md`, `docs/omop/measurement-mapping.md`), not the
  analyte, its ranges or a source, and the FHIR export does not emit
  `Observation.referenceRange` (`docs/fhir/lab-report-mapping.md:52`) (Q1621).
- Statuses listed: the ones the tests receive (Q1623).
  - LOINC search: `200`; `400` (`q` missing, empty or over 200 characters: one message
    under `q`, as text); `401`; `404` (`page` is not a page of the result); `429` (over
    the rate of the scope `loinc_search`; the `Retry-After` header is not checked).
  - Ranges: `200`; `400` (`value` is not a finite decimal: one message under `value`);
    `401`; `404` (unknown `loinc_code`, answered before `value` is read).
  - Not listed: `405` (as for M00, Q1600). `HEAD` answers like `GET` without a body and
    is not a separate operation. There is no `403`: both routes only read, so a
    browser-session request needs no CSRF token.
- Decimals are text: `low`, `high` (six decimal places) and `value`. `low`, `high`,
  `status`, `value` and `optimal` may be null. The four provenance fields of
  `OptimalRange` are declared as text that is never null, because the endpoint only
  returns an optimal range with complete provenance (Q1624).
- Query parameters are described in the contract but not checked: the helper validates
  response bodies only.
- Known defect, not described in the contract: on PostgreSQL a NUL character (`%00`) in
  `q` or in `loinc_code` gets a `500` (Q1625, ticket
  `docs/tickets/outbox/m01-nul-character-crashes-terminology-endpoints.md`). On SQLite
  the same requests get the `200` (empty page) and `404` of the contract. A test
  records both and fails when the endpoints are fixed.
- The test file compares the routes and methods of `backend/terminology/urls.py` with
  the contract's paths in both directions, and shows that a missing route, a missing
  method and a contract path that does not resolve are each named.

Notes on the M02 contract, part 3a (the lab report routes under `/api/labs/`:
completeness, report create, report detail and delete, FHIR export, OMOP export,
calculated values, PhenoAge):

- Not described yet (part 3b): `results/{pk}/convert/`, `results/{pk}/ranges/`,
  `results/{pk}/validation/` and the four `imports/...` routes. The test file keeps
  them in the list `PENDING_PART_3B`. A route of `backend/core/urls.py` that is neither
  in the contract nor in that list fails the test, and so does a pending path that is
  not a route or is already in the contract.
- Mappings, each with the lines of its document cited in the description (Q1695):

  | Schema | Mapping | Stated in |
  |---|---|---|
  | `FhirBundle`, `FhirBundleEntry`, `FhirDiagnosticReport`, `FhirObservation`, `FhirOrganization` | `x-fhir`: `Bundle`, `Bundle.entry`, `DiagnosticReport`, `Observation`, `Organization` | `docs/fhir/lab-report-mapping.md` |
  | `OmopMeasurementRow` | `x-omop: MEASUREMENT` | `docs/omop/measurement-mapping.md` |
  | `LabResult` (a result in the report API) | `x-fhir: Observation`, `x-omop: MEASUREMENT` | both documents |
  | `LabReport` (a report in the report API) | `x-fhir: DiagnosticReport` | `docs/fhir/lab-report-mapping.md` |

  The descriptions of `LabResult` and `LabReport` name the fields that have no stated
  mapping. Every other schema states `x-mapping: none` (Q1696).
- Coded fields (Q1697): with `http://loinc.org`, every `loinc_code`,
  `measurement_source_value` and the code of `Observation.code`; with
  `http://unitsofmeasure.org`, `normalised_unit`, `unit_used` of a calculated input,
  `unit` of a PhenoAge input and the code of `Observation.valueQuantity`. The unit as
  the laboratory wrote it (`reported_unit`, and `unit_source_value` of the OMOP row) is
  free text and is not marked. Lists of local values (`validation_state`, `origin`,
  the get-based `flag`, refusal reasons) are written as `enum`; a test compares each
  with the constants of the code.
- The FHIR export is served as `application/fhir+json`, and the contract says so. The
  helper reads only `application/json`, so the test validates the Bundle through a
  copy of the contract in which that one key is renamed, and checks the `Content-Type`
  header itself. Neither the endpoint, the helper nor the check was changed (Q1698).
- Statuses listed: the ones the tests receive (Q1702). `403` only on the two operations
  that change data (browser session without a CSRF token). Another user's report and a
  missing one get the same `404`. A PhenoAge that cannot be computed is a `200` with a
  `refusal`; today that is every answer, because no LOINC code is written in the code
  (Q79), so the result shape is tested with a code map patched in the test. An id that
  is not digits matches no route and gets the HTML `404` page of the site.
- Decimals are text (`reported_value`, `normalised_value`, `value`, `value_used`,
  `value_source_value`), with two exceptions that the contract states: the FHIR
  `valueQuantity.value` is an exact JSON number, and `value_as_number` of the OMOP row
  is a JSON floating-point number (see the defects below).
- A test checks that every `file:line` written in the contract is a line of that file
  that is not blank. It does not check what the line says.
- Known defects, not described in the contract. Each has a test that records it and
  fails when the endpoint is fixed. The list holds what the tests found; it is not a
  proof that no other request gets a `500`.
  - `POST /api/labs/reports/` answers `500` when a text holds a lone surrogate
    (`\ud800` in the JSON), on both databases; nothing is stored (Q1700, ticket
    `docs/tickets/outbox/m02-lone-surrogate-crashes-report-entry.md`).
  - `POST /api/labs/reports/` answers `500` when `collected_at` or `reported_at` falls
    outside the years 1 to 9999 once converted to UTC. On SQLite nothing is stored. On
    PostgreSQL the report is stored and its detail, FHIR export and OMOP export then
    answer `500` too (Q1701, ticket
    `docs/tickets/outbox/m02-date-at-calendar-edge-crashes-report-entry.md`).
  - The OMOP export writes `value_as_number` as a float: on PostgreSQL a value of 20
    significant digits loses digits (Q1699, ticket
    `docs/tickets/outbox/m02-omop-export-value-as-number-is-a-float.md`). The contract
    declares the field as `number`, as it is today.

## Where a contract lives and its format

`openspec/contracts/<module>/api.json`: one directory per module, one file, an
OpenAPI 3.1 document written as JSON (JSON is a valid OpenAPI serialisation). YAML is
not read, because the project has no YAML parser and adds no dependency for it
(Q1570). The check fails when a module directory has no `api.json`, or when a `.yaml`
or `.yml` file sits anywhere under `openspec/contracts/`.

The file must be a JSON object whose `openapi` value starts with `3.1.`. An object key
written twice is refused, because JSON parsers would silently keep only the last one.

## Mapping keys

Every entry of `components.schemas` is a resource schema and must state its mapping
(Q1571):

| Key | Value | Meaning |
|---|---|---|
| `x-fhir` | text, or a list of texts, not empty | the FHIR R4 resource or element the schema maps to |
| `x-omop` | text, or a list of texts, not empty | the OMOP CDM table or field the schema maps to |
| `x-mapping` | only `"none"` | no FHIR or OMOP mapping applies (an error body, a page wrapper) |

A schema may carry `x-fhir` and `x-omop` together. `x-mapping: none` together with
either of them is refused. The check does not compare the names with the FHIR or OMOP
definitions (Q1571): the author of the contract cites the source of each mapping.

An object schema written inline (under a `schema` key in `paths`, or in
`components.responses`, `parameters`, `headers`, `requestBodies`) is a resource schema
too (Q1575). The check takes the outermost schema that describes an object (`type`
holds `object`, or it has `properties`, `required` or `additionalProperties`), also
when it sits in `items`, `oneOf` or `anyOf`, and requires the same keys on it. Either
state the mapping there or, better, move the schema to `components.schemas` and refer
to it. An inline array of `$ref`, or an inline text or number, needs no mapping.

```
api.json: schema /paths/~1api~1things~1/get/responses/200/content/application~1json/schema/items: inline object schema has none of x-fhir, x-omop, x-mapping: none: state its mapping here or move it to components.schemas
```

A coded field is marked `"x-coded": true` and must carry `"x-code-system"`: the system
of the code as text, or a list when the field accepts several systems (Q1572).
`x-code-system` without `x-coded: true` is refused. The check cannot find a coded
field that nobody marked.

```json
"code": { "type": "string", "x-coded": true, "x-code-system": "http://loinc.org" }
```

## Schema keywords

The check refuses any schema keyword the helper does not validate, so a contract never
promises more than the tests check (Q1573).

- Validated: `$ref` (inside the same file only), `type` (one name or a list),
  `enum`, `const`, `properties`, `required`, `additionalProperties`, `items`, `oneOf`,
  `anyOf`.
- Accepted and not validated (they only describe): `title`, `description`, `format`,
  `examples`, `default`, `deprecated`, `readOnly`, `writeOnly`, and any `x-` key.
- Refused: everything else, for example `allOf`, `pattern`, `minimum`, `maxLength`.
  `nullable` is refused too: OpenAPI 3.1 writes `"type": ["string", "null"]`; for a
  reference that may be null write
  `"oneOf": [{ "$ref": "#/components/schemas/Thing" }, { "type": "null" }]`.

Schemas are checked in `components.schemas` and wherever a `schema` key sits in the
rest of the file: under `paths` and under every other part of `components`
(`responses`, `parameters`, `headers`, `requestBodies`). Values of `example` and
`examples` are data and are not read as schemas.

Rules on `$ref`:

- Every `$ref` in a place that holds a reference must resolve inside the file and
  point to an object. Those places are schemas and the objects outside schemas
  (responses, parameters, request bodies, headers, path items).
- A `$ref` key in data is not a reference and is not checked: a property named `$ref`
  in a `properties` map, and anything under `enum`, `const`, `default`, `example` or
  `examples`. One limit follows: a reference to `components.examples` written under
  an `examples` key is not checked either.
- A `$ref` in a schema must name an entry of `components.schemas`
  (`#/components/schemas/Thing`, nothing deeper and nothing else). A mistyped
  reference to another place would make the tests accept any value.
- A `$ref` in place of a response must name an entry of `components.responses`, and
  that entry must be the response itself, not another `$ref`.
- A schema must not reach itself through `$ref`, `oneOf` and `anyOf` alone. A
  reference to itself inside `properties`, `items` or `additionalProperties` is fine
  (a tree node with a `parent`).

Rule on combinations: a schema that has `$ref`, `oneOf` or `anyOf` must not also have
`type: object`, `properties`, `required` or `additionalProperties`. The helper applies
"a property the schema does not list is drift" to each schema on its own, so the
combination would report drift for a valid response. Write the object keywords in the
referenced schema or in each alternative. To extend a schema, write its properties out
in full in the new one.

## Running the check

```
python3 tools/contracts/check.py                 # every module under openspec/contracts/
python3 tools/contracts/check.py path/to/api.json  # the files given
python3 tools/contracts/check.py --root some/dir   # another contracts directory
```

Exit code 0 when no problem is found, also when `openspec/contracts/` does not exist
yet; 1 otherwise. Each problem is one line naming the file and the schema:

```
backend/tests/fixtures/contracts/unmapped-schema.json: schema Orphan: has none of x-fhir, x-omop, x-mapping: none
backend/tests/fixtures/contracts/undefined-ref.json: schema Sample: at /properties/unit: $ref '#/components/schemas/MissingUnit' is not defined in this file
```

For a problem outside `components.schemas` the schema name is the JSON pointer of the
place (for example `/paths/~1api~1things~1/get/responses/200`). The last line is a
summary: `contract check: 1 contract(s), 0 problem(s)`.

The check runs in CI (`.github/workflows/ci.yml`, job "Portability gate") and in the
autodev gates (`tools/autodev2/gates.sh`, gate "contracts").

## Testing an endpoint against its contract

```python
from pathlib import Path

from tests.contracts import assert_matches_contract, load_contract

CONTRACT = load_contract(Path("openspec/contracts/<module>/api.json"))  # absolute path in real tests


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_things_follow_the_contract(client, db):
    response = client.get("/api/things/")
    assert_matches_contract(
        CONTRACT, "GET", "/api/things/", response.status_code, response.json()
    )
```

`load_contract` runs the check first and raises `AssertionError` with the check's lines
when the contract has a problem. `assert_matches_contract(contract, method, path,
status, response_json)` raises `AssertionError` naming the endpoint and every property
that drifted:

```
GET /api/terminology/loinc/ -> 401: response drifts from the contract:
  $.code: required property is missing
  $.detail: expected integer, got string
```

Rules of the helper (Q1573):

- The path must be a key of `paths`, or match exactly one template such as
  `/api/things/{id}/` (an exact key wins; a query string is ignored). The method and
  the status must be listed: a missing path, method or status is a failure. `default`
  and ranges such as `2XX` are not read, so write each status the tests meet.
- The response needs an `application/json` schema. A status documented without
  `content` means "no body": pass `None` as `response_json`.
- A property the schema does not list is drift, unless the schema sets
  `additionalProperties` to `true` or to a schema. This is stricter than JSON Schema,
  on purpose: an undocumented field is a contract change.
- `integer` accepts whole JSON numbers written without a fraction (`1`, not `1.0`);
  `number` accepts both; `true` and `false` are neither. `enum` and `const` compare
  the JSON type too (`true` is not `1`).
- `oneOf` needs exactly one matching alternative, `anyOf` at least one. When none
  matches, the line gives the first difference of each alternative.
- Property paths start at `$`: `$.results[0].unit.code`.
