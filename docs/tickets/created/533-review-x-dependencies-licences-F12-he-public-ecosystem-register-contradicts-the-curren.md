# [review] The public ecosystem register contradicts the current state

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium
- **Evidence:** the page `/ecosystem` prints `frontend/src/content/ecosystem.json`, a copy of the scans (`docs/ecosystem/README.md:72-74`). Today it says:
  - LOINC: licence "unknown", verified "unknown", "nothing from LOINC is committed until Q10 is answered" (`frontend/src/content/ecosystem.json:537-547`; `docs/ecosystem/m01-terminology.md:48-56`). The licence was read and Q10 answered on 2026-11-30 (`docs/QUESTIONS.md:558-559`).
  - UCUM: "unknown" (`frontend/src/content/ecosystem.json:488-498`); the terms were read on 2026-11-29 (`docs/QUESTIONS.md:462`). The landscape dataset says the same for LOINC (`data/landscape/entries/register-reference-data/loinc.json:10`).
  - Evipedia content: "unknown (Q15)" (`frontend/src/content/ecosystem.json:152-153`); see F3.
  - django-timescaledb and gunicorn: "adopt as dependency" (`frontend/src/content/ecosystem.json:293-302`, `:316-324`; `docs/ecosystem/m00-foundations.md:66-72`, `:82-88`); the first was removed, the second is unused (F8).
  - PostgreSQL and TimescaleDB entries cite `docker-compose.staging.yml:5` and `.github/workflows/ci.yml:14` for images that are no longer there (`frontend/src/content/ecosystem.json:333`, `:346`).
  - Playwright entry: "the host runs Node 18.19.1" (`frontend/src/content/ecosystem.json:465`).
  - "adopt as dependency" does not mean "in use": six entries with that decision are in no manifest (evipedia-mcp at `docs/ecosystem/integrations.md:27`, ucumvert at `docs/ecosystem/m01-terminology.md:19`, pdfplumber, Tesseract OCR and pytesseract at `docs/ecosystem/m02-blood-layer.md:7`, `:36`, `:45`, OR-Tools at `docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:26`). The page cannot tell an intention from an installed package.
- **Why it matters:** this page is the only place where the app shows licences and reuse decisions, and the spec makes it the register that answers "whose work is reused, under which terms" (`openspec/specs/ai-uses-and-attribution/spec.md:51-62`). It is exact about the day of each scan and wrong about today.
- **Suggested fix:** give each entry a status that can change (`current`, `removed on <date>`, `superseded by <question or answer>`), update the entries above, and add a check that every direct dependency of the two manifests has a current entry and that no entry marked "adopt as dependency" is missing from the manifests.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
