# [review] The handle sync is tied to one provider id and one forum by constants; the slug hint is not checked like a username

Labels: review
Parent: #401

Part of #401

Finding `c005-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability (with two latent bugs)
- Severity: low
- Evidence: `backend/accounts/social.py:25` (text constant `"discourse_connect"`), `backend/accounts/social.py:34` (always the platform `RAPAMYCIN_NEWS`), `backend/accounts/providers/discourse_connect/provider.py:2-7` (the provider is described as generic, the forum is one configured instance); `backend/accounts/social.py:15`, `:24` against `backend/accounts/usernames.py:47-48` and `backend/tests/test_username.py:198-209`.
- Failure scenarios:
  - allauth stores `SocialAccount.provider` as the app's `provider_id` when one is set (`Provider.sub_id`). If the forum app is saved in the admin with a `provider_id`, line 25 no longer matches and no handle is written, with no error.
  - If a second Discourse forum is configured, its members get a handle labelled "Rapamycin News".
  - The hint for the public slug is `extra_data["username"]` of any provider. A provider that puts an e-mail address there gives a slug made of the letters of that address. `unique_username` refuses such a handle "even in part", and a test promises the slug never comes from the e-mail. Among the six providers built from the environment only the forum stores `username` (`backend/accounts/providers/discourse_connect/provider.py:64-71`), so this cannot happen today.
- Suggested fix: compare with `DiscourseConnectProvider.id` through the account's provider class, take the platform from the app settings, and use one cleaning helper for the slug and for the username suggestion (no hint that contains `@`). Name the function for what it does: it also creates the profile.

Source: docs/audit/2026-12-27/files/c005.md
