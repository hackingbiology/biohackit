# [X05] a3b: lab records with LOINC, UCUM and provenance

Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent: 

Goal: lab lines accepted by the a3a recognizer become demo lab records (`backend/demo/extract.py`, `manage.py extract_demo`), each analyte mapped to exactly one LOINC code and each unit to a UCUM `Unit`, with pseudonym, post URL, post date and snapshot hash. Table rows are accepted only when every cell is clean.

Spec: openspec/changes/x05-product-walkthrough, requirements "Extracted lab values are coded and attributed" and "Lab values are extracted with precision over recall".

Acceptance: `pytest backend/demo` passes; two runs give byte-identical output; ambiguous or unknown analytes yield no record; output passes `tools/demo/check_dataset.py`.
