# [review] The signature check raises on a non-ASCII sig (HTTP 500)

Labels: review
Parent: #401

Part of #401

Finding `c004-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug. Severity: low.
- Evidence: `backend/accounts/providers/discourse_connect/protocol.py:42` compares two `str`
  values with `hmac.compare_digest`, which accepts `str` only when both are ASCII and raises
  `TypeError` otherwise. `sig` arrives straight from the query string
  (`backend/accounts/providers/discourse_connect/views.py:29`), and the view catches only
  `InvalidPayloadError` (`views.py:32`).
- Failure scenario: a request to the callback with any non-empty `sso` and a `sig` that holds
  one accented letter ends in an unhandled `TypeError` and status 500, not in the rejection
  page. No sign-in is needed to send it.
- The same class of error sits at `protocol.py:45`: a non-ASCII `sso` makes `b64decode` raise a
  plain `ValueError`, which the `except` clause at `:46` does not name. It needs a valid
  signature first, so only the forum can reach it.
- Suggested fix: compare bytes (`sign(...).encode()` against `sig.encode()`), or refuse a `sig`
  that is not 64 lower-case hex digits before comparing; catch `ValueError` at `:46`; add the
  test cases.

Source: docs/audit/2026-12-27/files/c004.md
