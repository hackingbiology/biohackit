# [review] The password is checked without the user, and is trimmed

Labels: review
Parent: #401

Part of #401

Finding `c005-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug (validation; silent change of a value)
- Severity: low
- Evidence: `backend/accounts/serializers.py:48-50` — `validate_password(value)` without `user`; `backend/biohackit/settings.py:132-135` — `UserAttributeSimilarityValidator` is configured, and it returns at once when no user is given. `backend/accounts/serializers.py:35` — a DRF `CharField` trims surrounding white space by default.
- Failure scenarios:
  - A password equal to the account's own e-mail address is accepted: the similarity check never runs on this route.
  - A password typed with a space at the start or the end is stored without it. The sign-in forms that do not trim (allauth's server-rendered sign-in page and the Django admin, both routed by default) then refuse the password exactly as the user typed it.
- Suggested fix: check the password in `validate()` with `validate_password(password, user=User(email=...))`; set `trim_whitespace=False` on the field; add both cases to the tests.

Source: docs/audit/2026-12-27/files/c005.md
