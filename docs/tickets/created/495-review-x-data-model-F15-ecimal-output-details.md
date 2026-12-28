# [review] Decimal output details

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/protocols/therapy.py:200` (`v.value.normalize()` in the ambient 28-digit context on a 30-digit column; the risk is named in `backend/core/models.py:391-392`); `backend/protocols/ingredient_totals.py:24-25,54,105-106` (the final sum is normalised after the widened context has ended); `docs/QUESTIONS.md:752` (Q1699, known: the OMOP view writes `value_as_number` as a JSON float).
- Why it matters: values with more than 28 significant digits are rounded in the response while the database holds them exactly. Reachable only with extreme inputs, but the code base elsewhere treats this as a defect.
- Suggested fix: strip trailing zeros on the digit tuple, as `LabResult` and `core/fhir.py:107-120` do, in one shared helper; render OMOP numbers as exact text or JSON numbers through the FHIR renderer.

Source: docs/audit/2026-12-27/cross/data-model.md
