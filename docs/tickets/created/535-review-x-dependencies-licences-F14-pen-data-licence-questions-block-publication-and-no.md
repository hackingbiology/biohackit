# [review] Open data-licence questions block publication, and no data model field says "may be republished"

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium for the open-data module (M12); no effect on today's code
- **Evidence:**
  - Unanswered in `docs/QUESTIONS.md` (text search for an answer): Q16 at `:47` (licences of content and of the public dataset), Q9 at `:70` and Q354 at `:462` (UCUM: a revocable licence that forbids modification and derivative works and asks for notices), Q105 at `:300` (RxNorm, PubChem, UNII), Q106 at `:302` (WHO ATC), Q165 at `:421` (licence of `data/landscape/`), Q355 at `:463` (SNOMED Global Patient Set), Q142 at `:374` (Open Food Facts).
  - ATC is recorded as "AGPL-compatible: no" because the publisher forbids commercial copying and any change (`docs/ecosystem/m03-interventions-protocols.md:19-27`), yet `atc` is one of four code systems of the model (`backend/substances/models.py:12-16`). The only marker is a boolean `provisional` (`backend/substances/models.py:52-53`).
  - `data/landscape/README.md:205-207`: the dataset licence is a default "not yet confirmed" and the licence file "comes with task d4"; until then the repository-wide AGPL text is the only licence file. The entries hold word-for-word quotations of third-party pages (`data/landscape/README.md:109`).
  - Data derived from an AGPL source would sit in the same snapshot: mapping rows for the get-based import must cite the get-based catalogue file at a pinned commit (`backend/terminology/seed/README.md:30-34`). Whether such rows may leave under a data licence is not recorded anywhere.
  - The product promise is a clonable public snapshot (`openspec/project.md:18`) with a stated licence (`openspec/changes/s01-spec-discovery/specs/analytics-and-open-data/spec.md:16-25`).
- **Why it matters:** an open snapshot can only contain what its sources allow to be republished, and it needs a licence of its own and a grant from the users whose data it contains. None of the three exists yet. The data model cannot tell an exporter which rows must stay out.
- **Suggested fix:** answer Q16 first (dataset and content licence, and the grant users give at sign-up). Add to `Source` a field for the republication rule (`open`, `notice required`, `not for redistribution`, `unknown`) and make every export and public endpoint filter on it, with `unknown` treated as "stays out". Add the licence file and a sentence about quotations to `data/landscape/`.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
