# [X05] b1b2: profile-settings page to edit the username

Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent:

Goal: a signed-in user can change their username later from a profile-settings page (EN/IT/ZH, mobile-first, axe clean).

Spec refs: x05-product-walkthrough, accounts-and-profiles "Every user has a chosen username", scenario `override-later`.

Acceptance:
- the page reads `GET /api/me/username` and saves with `PATCH /api/me/username`
- a taken or e-mail-shaped name shows the translated reason
- the page is in the mobile gate route list
