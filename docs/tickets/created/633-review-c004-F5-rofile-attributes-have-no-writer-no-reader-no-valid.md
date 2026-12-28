# [review] Profile attributes have no writer, no reader, no validation and no demo data

Labels: review
Parent: #401

Part of #401

Finding `c004-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap. Severity: medium.
- Evidence:
  - `backend/accounts/models.py:69-74`: `date_of_birth`, `sex`, `ethnicity`, `height_cm`.
  - `backend/accounts/urls.py:7-17`: no route writes a profile;
    `backend/accounts/serializers.py:15-30` is used for reading only. The web app has no form
    for these fields.
  - `backend/core/views.py:562` and `:578`: ranges are selected with an empty `Subject()`,
    "no profile data stored".
  - `backend/protocols/nutrition.py:49`, `:221-227`, `:253-261`: the same four fields are
    reported to the user as empty parts of the biological profile.
  - `backend/demo/load.py:208`: a demo persona gets a profile with a slug and nothing else.
  - `openspec/specs/accounts-and-profiles/spec.md:37-43`: the system SHALL require these
    attributes, and they feed sex- and age-normalised views.
- Why it matters. The requirement exists as columns only. The nutrition page tells the user
  that date of birth, sex, ethnicity and height are empty, and nothing lets the user enter
  them. No demo data show the feature, which the project's own rule requires.
- Validation to add with the writer: the model accepts a date of birth in the future and a
  zero or negative height. A height with more than one decimal written through the ORM comes
  back rounded, with no error (`models.py:72-74`): PostgreSQL rounds it when storing, SQLite
  keeps the digits and Django rounds when reading; SQLite also accepts more than five digits.
  "Not given" is encoded twice (`sex` empty or `N`, `ethnicity` NULL or empty,
  `models.py:70-71`). The coding of sex and ethnicity is already open as Q1596
  (`docs/QUESTIONS.md:716`).
- Suggested fix: an owner-only profile PATCH with a serializer that refuses instead of
  rounding; check constraints (date not in the future, height above zero); a real `Subject`
  passed to `result_ranges`; one encoding for "not given"; demo personas that carry the
  attributes their source states.

Source: docs/audit/2026-12-27/files/c004.md
