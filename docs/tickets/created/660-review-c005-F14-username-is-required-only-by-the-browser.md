# [review] A username is required only by the browser

Labels: review
Parent: #401

Part of #401

Finding `c005-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift
- Severity: low
- Evidence: spec delta `openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4`, `:6-8` ("SHALL choose it before continuing", "before any other page"); `frontend/src/components/RequireSignIn.tsx:20-22`, `:45-53` (the redirect, and "Failing to read the username never blocks the page"); no check in the backend (`backend/accounts/views.py:86-88`; `backend/accounts/serializers.py:54-57` creates accounts without a username; the contract allows `username: null`, `openspec/contracts/m00/api.json:434-437`).
- Why it matters: an API client, or a browser in which the username read fails, uses every feature without a username, and public answers then show `username: null`.
- Suggested fix: either write in the spec that the rule is a rule of the web app only, or enforce it in the API (a permission that refuses writes until a username exists, with the username and erasure routes exempt).

Source: docs/audit/2026-12-27/files/c005.md
