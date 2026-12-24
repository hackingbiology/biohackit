# [M02] TG-o part 4: unit conversion and calculated markers on the lab report page
Labels: autodev, feature
Milestone: M02 Blood Layer
Parent: unknown (Q60)

Goal: on `/labs/reports/<id>` a signed-in owner views each result in another UCUM unit (converted value with its unit next to the reported value and unit, or "no conversion known, shown as reported") and sees the report's calculated markers (labelled calculated, inputs and dates listed, "not computable" with no value when an input is missing), on `GET /api/labs/results/<id>/convert/` and `GET /api/labs/reports/<id>/calculated/` only. Also closes review ticket 1798123552 on `/substances/check`.

Spec refs: m02-blood-layer "Unit conversion and calculated markers on the lab report page"; s01 "Unit conversion between unit systems" and "Deterministic calculated markers"; Q2220-Q2223.

Acceptance: scenarios `biomarkers-and-labs::a-us-unit-result-is-shown-in-si`, `no-conversion-known`, `a-ratio-is-computed-from-its-inputs` and `a-missing-input-yields-no-value` tested in `frontend/src/__tests__/lab-report-conversion.test.tsx`; no conversion factor or ratio formula in `frontend/src`; axe clean; mobile gate passes; backend untouched.
