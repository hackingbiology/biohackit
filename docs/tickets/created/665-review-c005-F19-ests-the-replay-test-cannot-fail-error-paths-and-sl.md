# [review] Tests: the replay test cannot fail; error paths and slug rules are untested

Labels: review
Parent: #401

Part of #401

Finding `c005-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: test
- Severity: medium
- Evidence and reasons:
  - `backend/tests/test_login_providers.py:88-97` — the replay test signs out between the two callbacks. Signing out empties the session and with it the stored nonces, so the second callback is refused whether or not the nonce is single-use. Read by hand, the test still passes if `nonces.pop` in `backend/accounts/providers/discourse_connect/protocol.py:50` is replaced by `nonces.get`. The scenario "a reused nonce is rejected" (`openspec/specs/accounts-and-profiles/spec.md:85`) has no test that can fail.
  - `backend/tests/test_login_providers.py:77-84` — for a bad signature the answer itself is not checked (status, where the user ends).
  - No test calls the callback without `sso` or `sig`, with a non-ASCII `sig` (c005-F2), with no forum configured (c005-F1), with a missing or expired state, or a second time for the same member (the update of the handle). `LoginView` is never requested.
  - `backend/tests/test_username_social_sync.py:17-66` calls the private handlers directly with unsaved objects. Nothing tests the slug rules of `ensure_profile` (hint, cut at 40 characters, `-2` suffix, a hint that looks like an e-mail address) or a disconnect (c005-F5).
  - `backend/tests/test_accounts.py:69-78`, `:81-90` are the tests that `openspec/changes/m00-foundations/tasks.md:105-106` lists for the biological attributes and the handles; they write the values with the ORM (c005-F8). `backend/tests/test_accounts.py:93-96` is named `test_private_write_requires_auth` and tests a read.
  - No test registers the same address in another case, an over-long address, or a password with surrounding spaces (c005-F10 to c005-F12). `backend/tests/test_username.py:93-99` is named "prefills and is made unique" and only asserts that the adapter leaves the username empty.
- Suggested fix: test the single use at the protocol level (two calls of `verify_response` on the same session, the second must raise) and through the view without signing out (the second callback must answer the error page and must not touch the social account); add the negative cases listed above; rename the two tests.

Source: docs/audit/2026-12-27/files/c005.md
