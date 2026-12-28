# [review] A sig value with a non-ASCII character crashes the callback

Labels: review
Parent: #401

Part of #401

Finding `c005-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug
- Severity: low
- Evidence: `backend/accounts/providers/discourse_connect/views.py:25-33` — only `InvalidPayloadError` is caught; `backend/accounts/providers/discourse_connect/protocol.py:42` — `hmac.compare_digest` is called with two `str` values, and Python raises `TypeError` when one of them holds a non-ASCII character.
- Failure scenario: on an instance with the forum configured, `GET /accounts/discourse_connect/callback/?sso=x&sig=%C3%A9` gives a 500 instead of the "sign-in failed" answer. No sign-in is needed to send it.
- Suggested fix: compare bytes (`sign(...).encode()` and `sig.encode()`), or refuse a `sig` that is not 64 hexadecimal characters before comparing. Add the case to the tests.

Source: docs/audit/2026-12-27/files/c005.md
