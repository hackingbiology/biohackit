# [review] 27 contracted operations have no caller in the web app, among them account erasure and the LOINC search

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium** for the user-facing gaps, otherwise informational
- Evidence (searched in `frontend/src`, tests excluded):
  - M00: `GET /api/auth/me/`, `GET` and `POST /api/auth/me/erase/`, `GET /api/profiles/{display_name}/`;
    the three JWT routes are called only by dead code (see F18).
  - M01: both routes (`GET /api/terminology/loinc/`, `GET /api/terminology/biomarkers/{loinc_code}/ranges/`).
  - M02: `fhir/`, `omop/`, `phenoage/`.
  - M03: `POST /api/substances/`, `GET`/`PATCH /api/substances/{pk}/`, both code routes,
    `POST /api/substances/synonyms/`, `GET`/`PATCH /api/substances/products/{pk}/`,
    `GET /api/protocols/{pk}/versions/{number}/`, `GET /api/protocols/{pk}/ingredient-totals/`,
    both public protocol routes.
  - M04: `GET /api/protocols/therapies/{pk}/`, `GET /api/daily-log/therapy-sessions/`,
    `GET /api/protocols/exercise/sessions/{day}/{kind}/{occurrence}/`.
  - Request fields no page sends: `already_running`, `in_effect_since`, `history` and
    `lineage_note` of `POST /api/protocols/` (`backend/protocols/services.py:288-331`;
    `frontend/src/lib/protocol-form.ts:140-163` builds the body without them), so the "imported
    from an already-running regimen" path of `openspec/project.md:28` exists in the API only.
- Why it matters: some of these are the only way to a promised feature. Erasure is specified and
  contracted but `frontend/src/app/settings/page.tsx` has no control for it; manual entry asks for
  a LOINC code by hand (`frontend/src/app/labs/new/page.tsx:27`) while the search exists; a forked
  protocol needs a published source but no page lists `GET /api/public/protocols/`; the FHIR and
  OMOP exports are the portability promise of `openspec/project.md`. The definition of done of
  `docs/ROADMAP.md` (every feature shown in the demo) cannot be met for them.
- Suggested fix: add a column "page that uses it" to the tables of `docs/contracts/*.md` and a
  check that lists contract operations without a caller, so each one is either planned (with its
  module) or marked "API only" on purpose.

Source: docs/audit/2026-12-27/cross/api-contracts.md
