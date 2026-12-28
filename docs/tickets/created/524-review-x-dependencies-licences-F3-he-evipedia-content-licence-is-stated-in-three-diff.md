# [review] The Evipedia content licence is stated in three different ways

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium
- **Evidence:**
  - "CC BY 4.0": `openspec/project.md:25`, `:74`; `openspec/specs/ai-uses-and-attribution/spec.md:36`, `:41`, `:55`; `openspec/REVIEW-GUIDE.md:28`; the public landing page `docs/index.html:311` (with a link to the Creative Commons deed; the folder is served at the project domain, `docs/CNAME:1`).
  - "unknown, store identifiers only": `docs/ecosystem/integrations.md:34-35`; `docs/ecosystem/m03-interventions-protocols.md:97-98`; the public page data `frontend/src/content/ecosystem.json:152-153`, `:971-972`; `openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:41`; `openspec/changes/m03-interventions-protocols/tasks.md:35`.
  - "MIT, with attribution and the MIT notice": `docs/QUESTIONS.md:647` (answer of 2026-12-09). Its stated basis is the licence of the AI4L repository, read from the GitHub API. `docs/QUESTIONS.md:568` (2026-12-03) had said that no licence name is shown as verified until the rights holder states it in writing; line 647 closes that request without quoting a statement.
- **Why it matters:**
  - The three versions carry different duties. CC BY 4.0 needs credit, a licence link and a note of changes. MIT needs the copyright line and the permission text with every copy. "Unknown" forbids storing review text.
  - The licence of a code repository does not by itself cover the content of a separate site. The repository holds no statement from the rights holder about the content, and no MIT notice text to display.
  - A wrong licence claim is already public on the landing page.
- **Suggested fix:** record the rights holder's statement in `docs/ecosystem/` (date, medium, exact wording, no contact data) and the exact notice to show. Then make every place above say the same thing and regenerate `frontend/src/content/ecosystem.json`. Until the statement is on file, keep the M03 rule (identifiers and links only) and remove the licence name from `docs/index.html:311`.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
