# [review] A blank forum address is not refused as a configuration error

Labels: review
Parent: #401

Part of #401

Finding `c004-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness. Severity: low.
- Evidence: `backend/accounts/providers/discourse_connect/provider.py:39-41` returns an empty
  string when the app has no `url`; `:56` then builds `/session/sso_provider?...`.
  `backend/biohackit/settings.py:226` guards the environment configuration, not an app created
  in the admin.
- Failure scenario: an app row without `url` makes "Continue with ..." redirect to a path on
  this site, which answers not found; nothing names the missing setting.
- Suggested fix: raise `ImproperlyConfigured` naming the setting when `url` is blank or has no
  scheme and host.

Source: docs/audit/2026-12-27/files/c004.md
