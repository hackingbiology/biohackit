# [review] Residual medium findings on x05-d0-v2-contract-check-and-response-validator

Labels: autodev

[
 {
  "file": "backend/tests/contracts.py",
  "line": 213,
  "severity": "medium",
  "claim": "A schema that describes an object or array without writing `type` is skipped entirely for a response of another JSON type, and the contract check accepts such schemas, so drift passes unreported.",
  "fix": "In tools/contracts/check.py `_shape_problems`, refuse a schema that has `properties`/`required`/`additionalProperties` without `type` holding `object`, and one that has `items` without `type` holding `array` (or have the helper report drift when the value is not a dict/list for such schemas). Add a test with a typeless `required` schema and a string body, and add `\"type\": \"object\"` to the typeless fixture schema (backend/tests/fixtures/contracts/inline-unmapped.json:51-52).",
  "confirmed": true,
  "reason": "Confirmed by reading only; my execution attempt was denied, so nothing was run. backend/tests/contracts.py:138-150 `_value_drifts` tests the type only `if \"type\" in schema`; :211 runs `_object_drifts` only when `isinstance(value, dict)`; :213 runs the items check only when `isinstance(value, list)`; `_choice_drifts` (:181) acts only on oneOf/anyOf. So for `{\"required\": [\"detail\"], \"properties\": {...}}` a body of \"oops\", [], 5 or null produces no drift line, and likewise `{\"items\": {...}}` with a non-array body. tools/contracts/check.py:377-391 `_shape_problems` uses `schema.get(\"type\", [])` and never requires `type`, while `describes_object` (:353-356) counts the same typeless schemas as objects via OBJECT_KEYWORDS, so the check accepts them. The typeless shape is in the repo: inline-unmapped.json:51-52 (schema with only `properties`) and test_contracts.py:130, :133, :135 parameters. This contradicts the helper docstring (contracts.py:16 'nothing written in a contract is silently skipped here') and docs/CONTRACTS.md:64 ('promises more than the tests check'). Although plain JSON Schema lets a typeless `required` accept non-objects, the repo's own stated guarantee makes it a real gap. Minor point not verified: I did not search for a test that passes a non-object value to a typeless object schema, so the claim that no such test exists is unchecked."
 }
]
