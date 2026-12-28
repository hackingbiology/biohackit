# [review] Source lines in the interface show a name and a version, never the licence

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:** the API sends the licence of every source (`backend/core/views.py:86-94`; `frontend/src/lib/labs.ts:15-21`). The components print the name, the version and a link only (`frontend/src/components/RangeCheck.tsx:31-38`, `frontend/src/components/ResultRanges.tsx:27-30`, `:52-70`, `frontend/src/components/CalculatedMarkers.tsx:23-25`, `:88`). Substance codes store a free-text source and no licence at all (`backend/substances/models.py:44-53`), unlike the lab side. The PhenoAge answer names its method as a repository path and an internal label (`backend/core/views.py:438`, `:475`, `:486`; `backend/core/phenoage.py:18`), although the constants come from a paper recorded as CC BY 3.0 and from its supplement (`docs/research/phenoage-coefficients.md:19`); it has no `Source` row, no DOI and no licence.
- **Why it matters:** the spec says the licence and the required attribution are "recorded and shown" (`openspec/specs/ai-uses-and-attribution/spec.md:54-57`). For sources under an attribution licence the licence name is part of the credit. A file path is not a citation a user can follow.
- **Suggested fix:** show the licence next to the source name where a source is displayed, or link each source line to its entry on the Notices page (F7). Give substance codes the same `Source` reference as lab data. Give the PhenoAge method a `Source` row (authors, title, DOI, licence) before the computation is switched on for users.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
