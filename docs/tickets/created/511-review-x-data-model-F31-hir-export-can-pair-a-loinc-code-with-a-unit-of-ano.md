# [review] FHIR export can pair a LOINC code with a unit of another property

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F31` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/core/fhir.py:35-55` (the analyte's code with the value and unit as reported); `backend/terminology/models.py:68-80` (analyte-specific conversions exist for units that differ by more than a scale) and `:208` (`LoincTerm.property` is stored but unused); `backend/core/omop.py:56-63` (OMOP writes the normalised value with the normalised unit, which is consistent).
- Why it matters: a LOINC code fixes the kind of quantity. If a result is reported in a unit of another kind and normalised through an analyte-specific factor, the Observation carries the registry's code with the reported unit, which a strict receiver reads as a miscoded result.
- Suggested fix: when the reported unit differs from the analyte's unit, export the normalised quantity as `valueQuantity` and keep the reported pair in a note or extension; or keep sibling codes per property once F27 links analytes to `LoincTerm`.

Source: docs/audit/2026-12-27/cross/data-model.md
