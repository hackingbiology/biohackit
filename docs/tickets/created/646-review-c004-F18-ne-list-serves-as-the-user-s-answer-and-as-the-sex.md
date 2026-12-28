# [review] One list serves as the user's answer and as the sex stratum of ranges

Labels: review
Parent: #401

Part of #401

Finding `c004-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability. Severity: low.
- Evidence:
  - `backend/accounts/models.py:56-61`: `Sex` holds two answers about the person (`M`, `F`),
    two further categories (`I`, `X`) and a refusal to answer (`N`).
  - `backend/terminology/models.py:11`, `:145`, `:170-171`: reference and optimal ranges take
    their `sex` stratum from the same list.
  - `backend/terminology/selectors.py:46`: a range row applies when its `sex` equals the
    subject's.
  - `backend/accounts/models.py:71` calls the free-text attribute `ethnicity`;
    `backend/terminology/models.py:146` and `backend/terminology/selectors.py:47-50` call the
    stratum `ancestry` and compare free text for equality.
- Why it matters. A range row can be saved for "Prefer not to say", which no source can
  support. When the profile is wired to range selection (c004-F5), a refusal to answer
  has to mean "stratum unknown", and `ethnicity` has no defined relation to `ancestry`. The
  open question on coding is Q1596 (`docs/QUESTIONS.md:716`).
- Suggested fix: a separate list for range strata, limited to the values the cited sources
  use; one function that maps a profile answer to a stratum or to "unknown"; settle
  `ethnicity` against `ancestry` together with Q1596.

Source: docs/audit/2026-12-27/files/c004.md
