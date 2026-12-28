# [review] unique_username: the end of the loop and the cleaning depend on unstated limits

Labels: review
Parent: #401

Part of #401

Finding `c005-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness
- Severity: low
- Evidence: `backend/accounts/usernames.py:48-56`; callers `backend/accounts/views.py:91-97`, `:103-110`; `frontend/src/components/RequireSignIn.tsx:45-47`.
- Failure scenarios:
  - The loop goes on for any problem, not only `taken` (line 53). A base may be 26 characters long (line 49), which leaves room for four digits. If `base` and `base2` to `base9999` are all taken, `base10000` has 31 characters; `username_problem` answers `length` for it and for every later number, and the loop never ends. The request `GET /api/me/username` then hangs with one query per turn. With the forum's short handles this is far away, but nothing in the code says so.
  - The cost is one query per taken variant, on every page load of a user who has not chosen a username yet.
  - Line 48 deletes accented letters (`José` becomes `Jos`), while `ensure_profile` turns the same handle into `jose` with `slugify` (`backend/accounts/social.py:15`): two cleanings for one handle.
  - `not base[0].isalnum()` on line 50 can never be true after the `strip` on line 49. The docstring says "padded", but nothing is padded: a base shorter than three characters becomes `member`.
- Suggested fix: loop only while the problem is `taken`; shorten the base so that the number fits; stop after a fixed number of tries and fall back to a random suffix; share one cleaning helper with `ensure_profile`; correct the docstring; tests for a 26-character base and for a two-character handle.

Source: docs/audit/2026-12-27/files/c005.md
