# [review] No contribution terms, while the Foundation document promises copyright ownership

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:** `docs/foundation.md:17`, `:30` (the Foundation "owns the BIOHACK.IT software and its brand, trademark and copyright" and "cannot relicense the software away from AGPL"); `docs/foundation.md:32` (an open contributor community). No `CONTRIBUTING`, sign-off rule or contributor agreement exists (file search). Every file header names one copyright holder (`backend/biohackit/settings.py:3`).
- **Why it matters:** without stated terms, an outside contribution stays the contributor's copyright under the project licence. The header line is then inaccurate, and the ownership promise cannot be kept for that code. Much of the code is written by AI agents; who holds the copyright in such code is not settled in every country, so the header is the project's own claim, not a certainty.
- **Suggested fix:** a short `CONTRIBUTING.md` with the chosen rule (sign-off with inbound = outbound, or an assignment to the Foundation) and a header wording that fits it (for example "Copyright (C) HackingBiology and contributors").

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
