# [review] Cascade rules on curated reference data are inconsistent

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F22` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: deleting a `Biomarker` cascades to its reference ranges, optimal ranges, safety thresholds and analyte-specific conversions (`backend/terminology/models.py:78-80,100-102`), while results, ratio definitions and mappings protect it (`backend/core/models.py:159,299,513-516,593-595`); deleting a `Substance` cascades to users' spacing rules (`backend/protocols/models.py:279-288`), protects product ingredients (`backend/substances/models.py:290`) and nulls extraction rows (`backend/substances/models.py:208-224`).
- Why it matters: an analyte with no result yet can be removed together with its cited thresholds; a substance can be removed together with users' rules. Curated rows with a source should not disappear as a side effect.
- Suggested fix: use `PROTECT` for every reference from curated data to `Biomarker` and from user rules to `Substance`; delete explicitly.

Source: docs/audit/2026-12-27/cross/data-model.md
