# [review] CSV import: the client can preview with redaction but cannot confirm with it

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium** (latent: no page passes the option today)
- Evidence: `frontend/src/lib/labs.ts:103-113` (`previewCsv(file, redactTerms)` sends
  `redact_terms`, never `laboratory`) and `:115-134` (`confirmCsv(file, laboratory)` sends
  `laboratory`, never `redact_terms`); the contract and the server want "the same file and options
  as the preview" (`openspec/contracts/m02/api.json:350`, `backend/core/lab_import.py:305-327`,
  `:367-379`). The page passes neither option (`frontend/src/app/labs/import/page.tsx:64`, `:84`).
- Why it matters: the opt-in redaction of `docs/api-labs.md:192` has no way in from the user
  interface, and the first caller that uses the existing preview parameter would see redacted rows
  and then store the unredacted file and keep the original, because the confirm call cannot carry
  the terms. The report-level laboratory has the opposite asymmetry, so a preview can refuse rows
  that the confirm would accept.
- Suggested fix: one options object `{laboratory?, redactTerms?}` used by both functions; a Jest
  test that the two requests carry identical form fields; then build the redaction and laboratory
  inputs of the page.

Source: docs/audit/2026-12-27/cross/api-contracts.md
