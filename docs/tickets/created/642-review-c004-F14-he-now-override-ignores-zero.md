# [review] The now override ignores zero

Labels: review
Parent: #401

Part of #401

Finding `c004-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug. Severity: low.
- Evidence: `backend/accounts/providers/discourse_connect/protocol.py:33` and `:54` use
  `now or time.time()`.
- Why it matters: `now=0` (or `0.0`) is replaced by the wall clock without notice. Today only
  tests pass `now` (`backend/tests/test_login_providers.py:104`, `:108`), with 1000.0, so the
  defect is latent.
- Suggested fix: `time.time() if now is None else now` in both places.

Source: docs/audit/2026-12-27/files/c004.md
