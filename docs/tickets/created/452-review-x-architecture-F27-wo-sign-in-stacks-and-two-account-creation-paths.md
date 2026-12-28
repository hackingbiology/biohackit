# [review] Two sign-in stacks and two account-creation paths

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F27` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: the API accepts two credential types (`backend/biohackit/settings.py:243-246`);
  accounts are created by a DRF serializer and by the allauth flows, with different profile
  naming (`backend/accounts/serializers.py:53-57`, `backend/accounts/social.py:11-20`). The web app
  uses the browser session only; the token helpers are imported by tests alone
  (`frontend/src/lib/auth.ts:19-47`). The written requirement says the opposite, tokens and no
  session cookies (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:62-63`).
- Why it matters: every account policy has to be kept identical in two stacks, and M11 adds a
  third credential type (agent tokens).
- Suggested fix: one stack for people; a separate, scoped and revocable credential type for
  agents. The security-relevant consequences are described in the private audit folder (S1).

Source: docs/audit/2026-12-27/cross/architecture.md
