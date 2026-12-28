# [review] The profile is described and read by two routes, but no route writes it

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F23` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium** (same family as F22)
- Evidence: `backend/accounts/urls.py:7-17` has no route that changes a profile; `GET /api/auth/me/`
  is read-only (`backend/accounts/views.py:86-88`) and so is the public profile (`:131-139`). The
  fields of `openspec/contracts/m00/api.json:448-488` (`date_of_birth`, `sex`, `ethnicity`,
  `height_cm`, `display_name`, `is_public`) and the account's `is_public` are written nowhere
  outside the registration default and the admin (`backend/accounts/serializers.py:52-57`,
  `backend/accounts/admin.py:8-23`; the demo loader sets none of the traits either); only
  `username` has its route.
- Why it matters: the contract answers `null` or empty for these fields for every account, for
  ever. Readers already depend on them: `GET /api/protocols/nutrition/tdee/` lists the four
  traits as missing with nothing the user can do (`backend/protocols/nutrition.py:49`, `:221-227`,
  `:253-261`), and the range placement of a result runs with an unknown subject
  (`backend/core/views.py:562`, `:578`). The requirement "Required biological profile" and the
  per-item withholding of "Public-by-default profile"
  (`openspec/specs/accounts-and-profiles/spec.md:37-38`, `:27-28`) have no API to stand on:
  `is_public` is true for everybody and cannot be changed.
- Suggested fix: add `PATCH /api/auth/me/` (or a profile route) for the four traits and the two
  flags, with the units and value lists of the model, describe it in the M00 contract together
  with its 400 shape, and build the settings fields.

Source: docs/audit/2026-12-27/cross/api-contracts.md
