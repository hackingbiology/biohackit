# [review] "Full personal data export" is not implemented; existing exports cover single lab reports only

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High (a founding promise and a legal right, GDPR Art. 15 and Art. 20).

**Evidence**
- The promise: "Il biohacker è il proprietario del dato. Export completo sempre, senza attriti." (the biohacker owns the data; full export always, without friction; `docs/hackingbiology-project-spec.md:119`); "Data belongs to the person. Full export always" (`docs/foundation.md:26`); requirement `openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:3-13`; task open at `openspec/changes/s01-spec-discovery/tasks.md:15`.
- The only export routes are per lab report: FHIR and OMOP (`backend/core/urls.py:10-11`).
- The intake export says of itself "no HTTP route" (`backend/protocols/intake_export.py:4`). The protocol OMOP mapping is a pure function with no route (`backend/protocols/omop.py:1-7`; routes in `backend/protocols/urls.py:6-37`).
- Nothing exports the profile, protocols with their versions and change events, publications, intake events, therapies and sessions, the nutrition plan and log, the exercise profile and sessions, products, or staged extractions.
- The retained original file cannot be downloaded by its owner: "no route serves it" (`backend/biohackit/settings.py:290-291`; `backend/core/models.py:216-218`).
- The per-report FHIR export is not a full copy of the stored record: "The stored `device`, normalised value and validation state have no mapping yet" (`docs/fhir/lab-report-mapping.md:51-53`). A withdrawn result is written like any other (`backend/core/fhir.py:45-64`, `:70-74`), while the OMOP export leaves it out (`backend/core/views.py:390-395`). The get-based provenance and the import metadata are in neither.
- No page offers an export (`frontend/src/app/settings/page.tsx:14-90`).

**Why it matters**
Export is the right that makes the others credible: a person who cannot take the data out cannot leave, and cannot check what is held. The project uses it as a selling point against "walled gardens" (`docs/hackingbiology-project-spec.md:41`).

**Suggested fix**
1. One owner-only endpoint that returns an archive: a JSON document per record type plus the retained originals. Offer it in settings whenever the user has data (scenario "Export is always available").
2. Build it from a registry of "models that belong to a user", and add a test that walks every model with a foreign key to the user model and fails when one is missing from the registry. The same registry can drive the erasure test of F7.
3. State the validation state in every export so a withdrawn value is never read as a valid one.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
