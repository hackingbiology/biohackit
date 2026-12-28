# [review] Public staging and demo: "demo data only" is a sentence in the docs, not a configuration

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium. Technical details are in the private file (x-privacy-gdpr-F21).

**Evidence**
- The policy: "demo data only ... Never put real health data here" (`docs/STAGING.md:5-6`).
- The switch that would enforce it exists (`backend/biohackit/settings.py:159-160`; `backend/accounts/demo.py:9-24`) but the staging compose file does not set it (`docker-compose.staging.yml:16-31`), and the task that turns it on is open (b3b, `openspec/changes/x05-product-walkthrough/tasks.md:27`).
- The demo banner, the only on-screen warning, is shown in demo mode only (`frontend/src/components/DemoBanner.tsx:12-19`).
- Demo accounts are shared and writable; the nightly reset is not built (a4c, `openspec/changes/x05-product-walkthrough/tasks.md:18`). What one visitor types into a demo account is shown to the next. A known ticket adds that a demo account can be erased by any visitor (`docs/tickets/created/271-1796785630--review-residual-medium-findings-on-x05-.md`).

**Why it matters**
A visitor who tries the product with a real lab report on staging has no on-screen sign that this instance is not meant for it.

**Suggested fix**
Finish b3b (demo mode on for the public instance) and a4c (nightly reset); add a visible "test instance, do not enter real data" line for any instance that is not production.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
