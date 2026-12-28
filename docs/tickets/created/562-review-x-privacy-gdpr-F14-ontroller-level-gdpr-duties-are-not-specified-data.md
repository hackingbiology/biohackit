# [review] Controller-level GDPR duties are not specified; data protection is treated as a hosting-layer matter

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium now, High before the first real user.

**Evidence**
- The project spec names the duties: explicit, granular, revocable consent; "Hosting UE" (hosting in the EU); pseudonymisation in analytics; export and erasure "implementati davvero" (really implemented) (`docs/hackingbiology-project-spec.md:264`).
- The register that maps that section to requirements has rows for consent, pseudonymised analytics, export and erasure, and none for EU hosting; it notes "hosting jurisdiction is open" (`docs/spec-discovery/project-spec.md:110-112`).
- The foundation document says "data-protection duties are met at the hosting/technical layer, independently of the Próspera seat" (`docs/foundation.md:18`, repeated at `:56`), and lists the hosting jurisdiction as "still open" (`:64`). The default taken was "no requirement, no code change" (Q39, `docs/QUESTIONS.md:115`).
- Q21 asks whether erasure plus a clonable public snapshot is acceptable "under your reading of GDPR art. 9" (`docs/QUESTIONS.md:37`). No answer is recorded.
- Nothing in the repository names the controller, a contact for data-protection requests, a representative in the EU, a data-protection officer, an impact assessment, a record of processing, a breach procedure, a retention schedule (for example for accounts that were never verified or are no longer used) or a list of recipients. Recipients already exist in code: six sign-in providers (`backend/biohackit/settings.py:208-236`), and hosted AI is being evaluated (the proposal itself says it needs "explicit consent, ... de-identification, and ... a GDPR transfer assessment", `openspec/changes/ai02-lingsante-evaluation/proposal.md:32`).
- Self-hosting is a supported path (`openspec/specs/accounts-and-profiles/spec.md:19-25`); nothing tells the operator of an instance that they become the controller for its users.

**Why it matters**
Where the servers stand settles only the transfer question. Who decides the purposes, on what basis, who answers a request and who reports a breach are duties of the organisation, wherever it is incorporated. A platform that publishes health and, later, genomic data at scale, run by an entity outside the EU for EU users, will be expected to have an impact assessment (Art. 35) and an EU representative (Art. 27) before launch. The foundation document already plans a "legal review before public launch" for the medical-device question (`docs/foundation.md:55`); the same review should cover this.

**Suggested fix**
1. Add a short requirement set (a new capability or a section of `accounts-and-profiles`): controller identity and contact shown in the product; privacy notice; impact assessment done before public beta; hosting region as a deployment requirement; breach procedure; recipients list kept with the AI surfaces map.
2. Record answers to Q21, Q36 and Q39.
3. Add a page for self-hosters: "you are the controller of your instance".

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
