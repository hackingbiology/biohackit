# [X05] a3a strict whole-line lab recognizer

Labels: autodev, feature
Milestone: X05
Parent: 

Goal: pure recognizer `backend/demo/patterns.py` keeping only lines that fully match `<analyte> [:=]? <number> <unit>`; everything else is dropped with a reason.
Spec: openspec/changes/x05-product-walkthrough, requirement "Lab values are extracted with precision over recall".
Acceptance: `backend/demo/tests/test_patterns.py` passes; 3 scenarios covered in the trace matrix.
