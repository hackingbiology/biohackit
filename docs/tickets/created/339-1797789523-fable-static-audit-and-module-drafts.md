# Fable static audit of M00–M04/x03–x05 and OpenSpec drafts for M05–M12 (20 Dec)

Labels: review, openspec

**What:** a multi-agent run on Fable (max reasoning), read-only on the code, with no tests, CI or builds on the server:
1. Audit of every implemented area (accounts, terminology, labs, substances, protocols and daily log, self-contained runtime, demo, frontend shell) through five lenses: spec conformance, security, accessibility and i18n, demo-data coverage (definition of done), and provenance and integrity (no invented numbers, units, licences). Each finding report gets an adversarial verification pass.
2. OpenSpec change drafts for the modules still to do (M05–M12), each with a critique and a revision.

Outputs: docs/audit/2026-12-20/ and docs/drafts/2026-12-20/, one file per agent, so a hard stop loses nothing.

**Why:** Fabio, 20 Dec 2026: use the unused Fable allowance before the weekly reset, with many subagents, without loading the server.

**Plan**
- [ ] audit + verification files
- [ ] module drafts + critiques
- [ ] index README with ranked verified findings
- [ ] follow-up tickets for the confirmed findings (after Fabio's review); drafts become openspec changes only through the planner

**Done when** the outputs are committed and summarised to Fabio.

Note: this does not replace module 13b (Fable re-analysis after full functionality) or module 14 (Superpowers review).

**Outcome (20 Dec, 23:50):** interrupted at 19:11, when the account reached 100% of the weekly limit. Fable usage counts toward the overall weekly limit: in 15 minutes the total went 95% → 100% while the Fable counter went 0% → 10.5%. The whole account was then blocked until the 23:00 reset. 0 audit reports were finished; 6 module drafts exist only as partial skeletons (docs/drafts/2026-12-20/, M05 the most complete), committed as raw material and not reviewed. Rerunning the workflow needs Fabio's OK (17 Dec consumption pause).
