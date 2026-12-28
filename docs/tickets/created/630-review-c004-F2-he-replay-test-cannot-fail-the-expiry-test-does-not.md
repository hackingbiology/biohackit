# [review] The replay test cannot fail; the expiry test does not pin its reason

Labels: review
Parent: #401

Part of #401

Finding `c004-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: test. Severity: medium (it is the only test of a "SHALL be rejected" clause,
  `openspec/specs/accounts-and-profiles/spec.md:85`).
- Evidence:
  - `backend/tests/test_login_providers.py:90-97`: the test signs out between the two
    callbacks (`:95`). Sign-out flushes the session (Django `logout`), and the nonces live in
    that session (`backend/accounts/providers/discourse_connect/protocol.py:13`, `:49-51`).
    The second callback is refused as "unknown nonce" whether or not `protocol.py:50` removes
    the nonce. Replace `pop` by `get` and the test still passes.
  - `backend/tests/test_login_providers.py:100-109`: `pytest.raises(InvalidPayloadError)`
    without `match`, and no companion call that succeeds just inside the limit. A wrong
    signature helper or a missing nonce would pass it too.
  - `backend/tests/test_login_providers.py:79-84`: the bad-signature test checks that no user
    and no session exist, not what the visitor receives.
  - `backend/tests/test_login_providers.py:44` and `:58`: the helpers sign and check with
    `protocol.sign` itself. No test holds a signature computed independently or recorded from
    a forum, so a wrong construction in `protocol.py:20-21` (another digest, key and message
    swapped, signing the raw query) would pass every test and fail on the first real
    sign-in. The provider has not yet talked to the forum (`docs/QUESTIONS.md:96`).
- Not covered at all: a nonce presented from another browser session; a signed payload without
  `external_id`; a signed payload that is not valid base64; empty or absent `sso` or `sig`; a
  non-ASCII `sig` (c004-F8); the callback with no forum configured (c004-F9); the `connect`
  process; a second sign-in after the forum username changed; `get_profile_url`, `to_str` and
  `get_login_url` (`provider.py:18-24`, `:43-47`); that only the four listed fields reach
  `extra_data` (`provider.py:64-71`).
- Suggested fix: unit tests on `verify_response` with a plain dict as session: the same
  payload twice (the second call raises "unknown or reused nonce"), a second dict (another
  session), one second inside and one second outside the limit with `match=`; an integration
  test that replays without signing out and asserts the response status; one fixed
  payload-and-signature pair computed in the test with `hmac` and `hashlib` directly, replaced
  by a recorded forum exchange once one exists.

Source: docs/audit/2026-12-27/files/c004.md
