# [review] Sign-up can be closed only by turning demo mode on

Labels: review
Parent: #401

Part of #401

Finding `c003-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: low
- Evidence: `backend/accounts/adapters.py:11`, `:20`; `backend/accounts/views.py:24`;
  `openspec/specs/accounts-and-profiles/spec.md:70`.
- Why it matters: a private or invitation-only instance (the invited alpha cohort of the spec, or
  a self-hosted instance listening on a network address) has no setting that stops strangers from
  registering. The only switch also turns on the banner, the demo page and the demo-only rule.
- Fix: a separate setting (for example `BIOHACKIT_SIGNUP_OPEN`, default on) read by both adapters
  and by `RegisterView`; demo mode implies closed.

Source: docs/audit/2026-12-27/files/c003.md
