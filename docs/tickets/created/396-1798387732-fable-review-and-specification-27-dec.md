# Fable deep review of all code and specification of all remaining work (27 Dec)

Labels: spec

Follow-up of the interrupted run of 20 Dec (ticket "Fable static audit of M00–M04/x03–x05 and OpenSpec drafts for M05–M12").

**What:** a large multi-agent run on Fable (max reasoning), read-only on the code, with no tests, builds, commits or CI during the run:
1. File-by-file deep review of the whole code base (140 groups of files), each report adversarially verified.
2. Area × lens review (8 areas, 8 lenses: spec conformance, security, accessibility and i18n, demo coverage, data integrity, test quality, robustness, maintainability), verified.
3. Analysis and specification of everything still to do: gap analysis for all 26 capabilities, OpenSpec drafts for M05–M13 with critique and revision, open tasks of the changes in progress, cross-cutting reviews.
4. One ticket per confirmed finding (hardening, gaps, bugs), created at the end through the outbox.

Outputs: docs/audit/2026-12-27/ and docs/drafts/2026-12-27/. Exploitable security findings are kept out of the public repository until Fabio decides.

**Why:** Fabio, 27 Dec 2026: use the weekly allowance left before the 23:00 reset for reasoning on robustness, gaps and all remaining work.

**Plan**
- [ ] run the three workflows, stop at 96% of the weekly limit or at 22:45
- [ ] deduplicate and create the tickets
- [ ] commit the reports and drafts in one commit
- [ ] summary to Fabio

**Done when** reports, drafts and tickets are in the repository and summarised.

Note: this does not replace module 13b or module 14.

**Outcome (27 Dec, 18:05):** stopped at 18:02 with Fable at 90% of its cap and the weekly total at 91%. Produced, unverified: 6 complete file-group reviews, 6 complete cross-cutting reviews (architecture, data model, API contracts, CI gates, privacy, dependencies and licences), first OpenSpec drafts for M05–M11 (9 folders), 13 private security notes. Not done: area × lens reviews, gap analyses, verification, tickets. State and resume plan: docs/audit/2026-12-27/STATE.md. Resume after the weekly reset, with a weekly cap set by Fabio.
