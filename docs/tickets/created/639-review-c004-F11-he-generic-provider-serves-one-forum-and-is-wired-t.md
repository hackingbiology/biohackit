# [review] The "generic" provider serves one forum and is wired to one name

Labels: review
Parent: #401

Part of #401

Finding `c004-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability. Severity: low.
- Evidence:
  - `backend/accounts/providers/discourse_connect/provider.py:2-7`: "Generic DiscourseConnect
    (SSO) provider", "client_id = instance slug".
  - `provider.py:34-35`: a fixed id and the fixed name "Discourse", which is the name the
    headless `/config` endpoint returns.
  - `backend/accounts/providers/discourse_connect/urls.py:7-12`: one callback path with no
    instance in it; `views.py:24` looks the provider up by id only, so two configured forums
    raise `MultipleObjectsReturned`.
  - `backend/biohackit/settings.py:230`: the slug `rapamycin_news` is read by nothing.
  - `backend/accounts/social.py:25`, `:34`: every `discourse_connect` account becomes a
    `rapamycin_news` handle.
  - `frontend/src/components/SignInForm.tsx:113`: the button says "rapamycin.news" for any
    `discourse_connect` provider.
- Why it matters. A self-hosted instance that connects its own Discourse forum
  (`openspec/specs/accounts-and-profiles/spec.md:19-25`) shows "Continue with rapamycin.news"
  and publishes "Rapamycin News" handles for another forum. A second forum breaks sign-in.
- Suggested fix: either say plainly that the provider serves exactly one forum and take its
  name, button text and handle platform from configuration (`name` from the app's `name`), or
  make it per instance (allauth `provider_id`, the instance in the callback path). The
  identity side of this is in the private report.

Source: docs/audit/2026-12-27/files/c004.md
