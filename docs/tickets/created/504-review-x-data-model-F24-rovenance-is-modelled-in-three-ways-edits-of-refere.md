# [review] Provenance is modelled in three ways; edits of reference data and of validation states leave no trace

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F24` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: a `Source` row with licence, version, URL and date for analytes, units and ranges (`backend/terminology/models.py:15-30`); free text plus a date for substance class, codes, synonyms and labels (`backend/substances/models.py:23-24,50-51,84,269-270,295`); free text only for spacing rules, dose provenance and `Measurement.source` (`backend/protocols/models.py:291-292`, `backend/protocols/facets.py:94-116`, `backend/core/models.py:163`). `LabResult` has no creation time, and a change of validation state records neither who nor when (`backend/core/models.py:293-334,354-359`). `LabReport` has an owner but no actor (`backend/core/models.py:229-233`). Units, conversions, ranges, substances and codes can be edited in place with no history (`backend/terminology/admin.py:6`, `backend/substances/services.py:127-187`). `Source` has no field for a citation identifier, and `OptimalRange` has a review date but no reviewer (`backend/terminology/models.py:183-191`), while `docs/ROADMAP.md:74` requires a human check before a number is shown. An intake or session mark can be overwritten any number of times and only the last state and time are kept (`backend/protocols/intake.py:104-109`, `backend/protocols/therapy.py:274-277`).
- Why it matters: frozen criterion 2 asks for provenance on every value. A substance code cannot state the release or licence of the terminology it came from. Nobody can tell who changed a safety threshold or a conversion factor, or when a result was confirmed or retracted. The planned `source_verified` state and manager-entered measurements need an actor that the tables cannot hold.
- Suggested fix: use `Source` everywhere (add kind, citation identifier and publication date; keep a per-row fetch date). Add an append-only event table for validation-state changes (state, actor, time, reason) and `created_at` on `LabResult`; add `created_by` to `LabReport`. Record edits of reference tables in an audit table. Add reviewer and approval state to `OptimalRange` before the R1 programme loads data.

Source: docs/audit/2026-12-27/cross/data-model.md
