# [review] Registration answers 500 instead of 400 in three cases; its messages have no code

Labels: review
Parent: #401

Part of #401

Finding `c005-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness (and i18n)
- Severity: low
- Evidence: `backend/accounts/serializers.py:38-46` (look, then insert), `backend/accounts/serializers.py:52-57` (no handling of `IntegrityError`), `backend/accounts/serializers.py:34` (no `max_length`; the column has 254, `backend/accounts/models.py:35`; Django's e-mail check accepts up to 320 characters), `backend/accounts/serializers.py:40`, `:45` (English sentences without a `code`; compare `backend/accounts/usernames.py:16-25`).
- Failure scenarios:
  - Two requests with the same e-mail, or the same display name, at the same moment both pass the check; the second insert raises `IntegrityError` and the client gets a 500.
  - An address of 255 to 320 characters passes the check. PostgreSQL refuses the insert (500); SQLite stores it longer than the model allows.
  - The two refusals cannot be shown in Italian or Chinese by a client, because there is no stable code to translate.
- Suggested fix: `max_length=254` on the field; catch `IntegrityError` in `create` and answer with a field error; give the refusals codes as `usernames.MESSAGES` does.

Source: docs/audit/2026-12-27/files/c005.md
