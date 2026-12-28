# [review] Lab import: raw original kept by default with no expiry and no choice in the UI; file names stored; redaction not offered in the UI

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- Without redaction terms the uploaded CSV is stored byte for byte, with no expiry (`backend/core/lab_import.py:330-339`, `:377-379`; Q76, `docs/QUESTIONS.md:240`; Q57 answer, `:226`).
- The import page says "Nothing is stored until you save" (`frontend/src/lib/i18n.ts:530-531`) and tells the user only afterwards that "The original file was kept privately" (`frontend/src/lib/i18n.ts:564`; `frontend/src/app/labs/import/page.tsx:286`). There is no question before saving and no way to keep the results but drop the file: the only removal is rolling back the whole import (`backend/core/views.py:351-362`).
- The owner cannot download the retained file (F4).
- Redaction exists in the API but the page never sends terms: `previewCsv(file)` and `confirmCsv(file)` (`frontend/src/app/labs/import/page.tsx:64`, `:84`); `confirmCsv` has no parameter for them (`frontend/src/lib/labs.ts:115-121`). So the "optional PII obfuscation ... with a reviewable diff" of the spec (`openspec/specs/biomarkers-and-labs/spec.md:110-116`) is not reachable by a normal user. Redaction also removes only strings the user types exactly; there are no patterns (`backend/core/redaction.py:1-5`; Q72, `docs/QUESTIONS.md:213`).
- The file's name is stored as `import_name` (`backend/core/lab_import.py:73-77`, `:291-302`; `backend/core/models.py:231`), while the code states that "the user's file name can hold PII" and for that reason uses a generated name on disk (`backend/core/models.py:221-223`).
- The same inconsistency in the get-based import: the upload name is replaced by a fixed one "because it can carry the client's name" (`backend/core/getbased_import.py:479-480`; `docs/api-labs.md:291`), but the report file name recorded per marker inside the archive is stored verbatim, unbounded, and returned by the API (`backend/core/getbased_import.py:508`; `backend/core/models.py:469`; `backend/core/views.py:158-163`; field meaning at `docs/ecosystem/getbased-archive-format.md:82`).
- A get-based "all-clients bundle" holds several people's data; the user picks one profile and it is stored as their own (`backend/core/getbased_import.py:202-215`; `frontend/src/lib/i18n.ts:644`). Nothing asks whether the chosen profile is the account holder.
- Good: the get-based archive itself is never kept (`backend/core/getbased_views.py:27-29`), and its identity fields are never read (`backend/core/getbased_import.py:1-7`, `:162-199`).

**Why it matters**
A lab export often carries the name, date of birth and an identifier in its content or file name. Today these are private; the specs plan to make originals public (F15), a full export and a clonable snapshot. File names and raw files stored now are what those features will publish later.

**Suggested fix**
1. Ask on the save step whether to keep the original, and say for how long. Add "delete the original, keep the results".
2. Store a generated label instead of the uploaded file name, or run the redaction over it by default.
3. For get-based: store whether a value came from a file (yes or no), not the file name; or store a hash.
4. Put the redaction terms and the diff in the import page.
5. On choosing a profile from a bundle, ask the user to confirm it is their own data.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
