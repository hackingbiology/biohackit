# [review] Header lines are recognised anywhere in the file and removed from the body

Labels: review
Parent: #401

Part of #401

Finding `c000-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug · Severity: low
- Evidence: `.github/workflows/tickets.yml:24-27`.
- Failure scenario: a ticket whose text has a line starting with `Parent:`, `Labels:` or `Milestone:` (a quoted ticket, a YAML sample) loses that line in the issue; if the header lacks the key, the first such body line is used as metadata. No file in `created/` or `outbox/` has such a line after line 7 today.
- Suggested fix: read the keys only from the header block (the lines between the title and the first line that is neither blank nor a key).

Source: docs/audit/2026-12-27/files/c000.md
