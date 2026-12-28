# [review] A private nonce store duplicates allauth's state store and is never pruned

Labels: review
Parent: #401

Part of #401

Finding `c004-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability. Severity: low.
- Evidence:
  - `backend/accounts/providers/discourse_connect/protocol.py:30-35`: every start of a sign-in
    adds an entry; nothing removes an expired one and nothing caps the dictionary.
  - `backend/accounts/providers/discourse_connect/provider.py:50-52`: the same request also
    stashes an allauth state. allauth's `statekit` keeps a random id per attempt in the
    session, expires it after 600 seconds, drops the oldest once more than ten are pending and
    deletes it on use.
  - `protocol.py:12`: a second copy of the 600 seconds.
- Why it matters. An abandoned attempt leaves its entry in the session for the life of the
  session. The two stores can disagree: when allauth has dropped a state and the nonce is
  still there, the callback passes `verify_response` and then `unstash_redirect_state`
  (`views.py:35`) raises `PermissionDenied`, a bare 403 outside the error handling of
  c004-F3. Single use is enforced twice, by the nonce and by the allauth state, and no test
  isolates either (c004-F2).
- Suggested fix: send the allauth state id as the DiscourseConnect nonce and delete
  `issue_nonce` and `SESSION_KEY`. If the separate store stays, prune expired entries and cap
  the dictionary in `issue_nonce`, and write the session at `protocol.py:51` only when an entry
  was removed.

Source: docs/audit/2026-12-27/files/c004.md
