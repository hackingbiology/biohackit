# [M02] x01 get-based import, page (part 2e)
Labels: autodev, feature
Milestone: M02
Parent: 

Goal: a static /labs/import/getbased page to upload a get-based export or unencrypted labcharts backup, choose one profile, review each row, confirm only when the API allows it, and undo.

Spec refs: openspec/changes/x01-ecosystem-reuse, biomarkers-and-labs "Import of a get-based archive".

Acceptance: only the existing getbased preview/confirm and DELETE report endpoints are called; no profile preselected; confirm disabled when can_confirm is false; mobile gate and axe clean; Jest tests declare the scenarios.
