# [X04] d3: optional services not configured

Labels: autodev, feature
Milestone: X04
Parent: #328

Goal: with no e-mail, AI or OCR settings, sign-up confirmation is written to a mail file in the data directory, core features work offline, and a signed-in-only GET /api/services/ reports e-mail as file/console/smtp and AI and OCR as "not configured"; /settings shows it in plain words.

Spec: x04-self-contained-runtime, scenario "Offline desktop" (self-contained-runtime::offline-desktop).

Acceptance: backend and frontend tests pass; 401 for anonymous users; no secret, host or path in the JSON; ALL GATES PASSED.
