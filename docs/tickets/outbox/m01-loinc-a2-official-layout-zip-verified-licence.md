# [M01] LOINC release task 1: import_loinc reads the official layout or the zip, with the verified licence
Labels: autodev, feature
Milestone: M01 — Terminology & Reference Data
Parent: #4

Goal: `import_loinc` accepts the release folder in the official layout (LoincTable/Loinc.csv, no symlink) or Loinc_<v>.zip; the Source licence records the terms verified from LoincLicense_5.8.txt (Q10).

Spec: terminology-reference-data, "Full LOINC release is imported from user-supplied files".

Acceptance: new scenarios covered by tests; unsafe zip members refused before extraction; no LOINC content in git; no migration, no new dependency.
