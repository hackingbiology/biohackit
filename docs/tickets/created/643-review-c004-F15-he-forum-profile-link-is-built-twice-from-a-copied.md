# [review] The forum profile link is built twice, from a copied address, unquoted

Labels: review
Parent: #401

Part of #401

Finding `c004-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability. Severity: low.
- Evidence: `backend/accounts/providers/discourse_connect/provider.py:18-21` and
  `backend/accounts/social.py:31-35` build the same `<base>/u/<username>` link separately.
  `provider.py:70` copies the configured base address into every account's `extra_data`.
- Why it matters: a change of the forum address leaves old links on public profiles until each
  person signs in through the forum again; a fix to one builder misses the other; the username
  goes into the path as received, without percent-encoding.
- Suggested fix: one helper on the provider that reads the configured address at the time of
  use and quotes the username; `social.py` calls it.

Source: docs/audit/2026-12-27/files/c004.md
