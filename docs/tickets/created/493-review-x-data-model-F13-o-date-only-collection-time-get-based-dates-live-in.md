# [review] No date-only collection time; get-based dates live in a side table

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:303` (`collected_at` is a nullable `DateTimeField`); `backend/core/views.py:72-83` (a typed value must be a full date and time with a UTC offset, or absent); `backend/demo/load.py:267,273` (the demo loader turns a date into midnight UTC to fit the column); `backend/core/models.py:457-477` and `backend/core/getbased_import.py:520-550` (a get-based import stores every entry of a profile, of any date, in one `LabReport`, leaves `collected_at` empty and keeps the date in `LabResultGetbasedProvenance.entry_date`; Q101, `docs/QUESTIONS.md:292`); `backend/core/calculated_markers.py:60-74` (ratio inputs are bound per report, one result per analyte); `backend/core/completeness.py:30`; `backend/core/views.py:301-308`; `backend/core/omop.py:50-55`; `docs/omop/measurement-mapping.md:17`; `backend/core/fhir.py:56-57`.
- Why it matters: a lab report normally gives a collection date, often without a time and practically never with a UTC offset. The model offers two bad choices: invent a time and an offset (the demo loader does), or store no date. For get-based imports the date is known but sits where no other code looks: the FHIR Observation has no effective date, the OMOP row has an empty `measurement_date` (NOT NULL in the DDL), freshness is unknown, the report sorts last, and one "report" can span years. The ratio code then refuses an analyte that appears on two dates, and, worse, can compute a ratio from a numerator of one date and a denominator of another when each appears once, with both dates shown as null. No ratio definition or mapping is seeded yet, so this is latent, but the stored rows already have this shape.
- Suggested fix: store the collection moment with its precision: a `collected_on` date plus an optional time and offset, or `collected_at` plus a precision field (day, minute). Fill it from `entry_date` for existing get-based rows. Split a get-based import into one report per sampling date, or bind ratio inputs by date. Emit a date-only `effectiveDateTime` (FHIR allows it; standard, not in the repository) and `measurement_date`.

Source: docs/audit/2026-12-27/cross/data-model.md
