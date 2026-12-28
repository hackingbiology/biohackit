# [review] Internal value lists do not follow FHIR value sets; no place for OMOP concept ids

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F32` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `openspec/project.md:74` ("HL7 FHIR internal vocabulary, OMOP export"); `backend/protocols/models.py:50-54,195-201` (protocol and intake states); `backend/protocols/facets.py:19-29` (routes: "Plain labels, not SNOMED/EDQM/FHIR codes"); `backend/core/models.py:201-207`; `backend/accounts/models.py:56-61`; `backend/terminology/models.py:198-204` (docstrings describe an OMOP CONCEPT mapping, but no table has a concept id column); `docs/omop/measurement-mapping.md:15-16`.
- Why it matters: every export needs a translation table that does not exist yet (intake state, protocol state, sex, route, validation state), and the stated internal vocabulary is not what the code uses. Ethnicity on the profile and ancestry on a range are free text matched by spelling (Q50, `docs/QUESTIONS.md:157`). Therapy sessions, exercise sessions and nutrition days have no export mapping at all (`docs/omop/drug-exposure-mapping.md:55`; no schema in `openspec/contracts/m04/api.json` carries an `x-fhir` or `x-omop` mark, and 43 are marked `"x-mapping": "none"`), so a large part of what the daily log records cannot leave the system in a standard form. OMOP rows cannot be loaded until concept ids come from somewhere, and no structure is ready to receive an operator-supplied vocabulary, as exists for LOINC.
- Suggested fix: write the translation tables in `docs/fhir/` and test them; add a crosswalk table (vocabulary, code, concept id, source) loaded by the operator; or change the sentence in `project.md` to what is intended.

Source: docs/audit/2026-12-27/cross/data-model.md
