# [review] Username rules leave look-alike and system-like names open

Labels: review
Parent: #401

Part of #401

Finding `c005-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap
- Severity: low
- Evidence: `backend/accounts/usernames.py:12` (only the first character is restricted), `backend/accounts/usernames.py:32-33` (any `@` means "e-mail"), `backend/accounts/usernames.py:36-41` (no reserved names), `backend/accounts/usernames.py:49` (the suggestion strips `.`, `_`, `-` at both ends; the rule does not), `backend/accounts/usernames.py:16-25` with `frontend/src/lib/i18n.ts:146-188` (the texts say "letters"), `backend/accounts/migrations/0003_user_username.py:10` (backfill pattern `member-<id>`), `backend/accounts/views.py:112-128` (no limit on renames).
- Failure scenarios:
  - `bob.`, `bob-`, `a..b`, `report.json`, `12345`, `admin`, `support`, the product name and `member-7` (the pattern the migration gave to existing users) are all accepted. The profile address has no reserved names either (`backend/accounts/serializers.py:43-46`).
  - `@bob`, the usual way to write a handle, is refused with "A username cannot be an e-mail address".
  - A name with an accented letter or in Chinese characters is refused; from three characters on the message is "Use only letters, ..." although the name is made of letters. Italian and Chinese are supported languages; a non-Latin social handle becomes the suggestion `member`.
  - A name freed by a rename can be taken by someone else at once.
- Suggested fix: require a letter or digit at the end and no doubled punctuation; a reserved list (system names, the product name, the backfill pattern); strip a leading `@` or answer `characters`; say "letters a to z without accents" in the three languages, or decide to allow Unicode letters (new question for the project owner); consider a waiting time before a freed name can be reused.

Source: docs/audit/2026-12-27/files/c005.md
