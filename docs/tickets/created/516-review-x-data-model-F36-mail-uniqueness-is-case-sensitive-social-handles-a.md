# [review] E-mail uniqueness is case-sensitive; social handles are not unique per platform

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F36` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/accounts/models.py:35` (unique, case-sensitive) and `:13` (only the domain is lower-cased); `backend/accounts/serializers.py:38-41` (a case-insensitive test that is not atomic with the insert); `backend/accounts/models.py:45-50` (the username has a case-insensitive constraint); `backend/accounts/models.py:83-96` (no uniqueness on `SocialHandle`) with `backend/accounts/social.py:32-36` (`update_or_create` by profile and platform) and `backend/accounts/admin.py:23`.
- Why it matters: two accounts can exist for one mailbox written in two cases. A second forum handle on one profile, added by staff or by a race, makes `update_or_create` raise on that user's next sign-in.
- Suggested fix: store addresses lower-cased and add `UniqueConstraint(Lower("email"))`; add `UniqueConstraint(fields=["profile", "platform"])`, leaving `other` out if several are wanted.

Source: docs/audit/2026-12-27/cross/data-model.md
