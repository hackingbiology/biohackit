# [review] A stored get-based import is shown as "Imported from a CSV file" and its per-value provenance is never shown again

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **high**
- Evidence:
  - The API returns it: `backend/core/views.py:138-165` (`flag`, `flag_text`, `edited_label`,
    `imported_with`), `:186-188`, `:202-204` (`import_source`, `import_format`); contract
    `openspec/contracts/m02/api.json:680` (`GetbasedProvenance`), `:829`, `:895`.
  - The page ignores it: `frontend/src/lib/labs.ts:354-377` (`ReportResult` and `StoredReport` have
    no `getbased_provenance` and no `import_source`), `frontend/src/components/LabReportView.tsx:179-184`
    (every `origin: import` is labelled `originCsv`, text at `frontend/src/lib/i18n.ts:903`),
    `:289-311` (result table without a provenance column), `:341-354` (the "I checked it against
    my report" button is offered for every result). No file under `frontend/src` reads
    `getbased_provenance`, `flag_text` or `import_source`.
  - The requirement: `openspec/changes/x01-ecosystem-reuse/specs/biomarkers-and-labs/spec.md:4`
    ("a value read by an AI model, a calculated value or an edited value is never stored or shown
    as an ordinary measured laboratory result").
- Why it matters: the flag "read by an AI model, check against your report" is visible only in
  the import preview (`frontend/src/app/labs/import/getbased/page.tsx:93-95`). After saving, the
  report page presents the value like a typed or CSV value and invites the owner to confirm it,
  which makes it eligible for aggregation. The contract field exists exactly to prevent this.
- Suggested fix: add both fields to the frontend types; label the origin from `import_source`;
  show `flag_text`, `edited_label` and `imported_with` next to each result and next to the
  validation buttons; add a Jest case with a get-based report body taken from the contract.

Source: docs/audit/2026-12-27/cross/api-contracts.md
