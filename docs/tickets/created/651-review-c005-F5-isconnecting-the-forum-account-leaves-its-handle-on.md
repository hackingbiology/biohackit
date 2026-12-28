# [review] Disconnecting the forum account leaves its handle on the public profile

Labels: review
Parent: #401

Part of #401

Finding `c005-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap
- Severity: low (medium once the web app offers "disconnect")
- Evidence: `backend/accounts/social.py:50-53` — only `user_signed_up`, `social_account_added` and `social_account_updated` are connected. allauth sends `social_account_removed` when an account is disconnected (`allauth/socialaccount/internal/flows/connect.py`, function `disconnect`), which the headless API offers at `/_allauth/browser/v1/account/providers` (`backend/biohackit/urls.py:15`).
- Failure scenario: a member with a second way to sign in disconnects the forum account through the API (or staff delete the social account in the admin). The public profile keeps showing the forum handle and its link, and the member has no way to remove them.
- Suggested fix: connect `social_account_removed` and delete the handle that the sync created. To tell it apart from a handle typed by the user, link the row to its social account (or mark its origin). Test: connect, disconnect, the handle is gone.

Source: docs/audit/2026-12-27/files/c005.md
