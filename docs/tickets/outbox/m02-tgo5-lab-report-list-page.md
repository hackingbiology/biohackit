# [M02] TG-o part 5: lab report list page

Labels: autodev, feature
Milestone: M02 Blood Layer
Parent: 

Goal: a signed-in user finds their own lab reports again: an owner-only paged `GET /api/labs/reports/` and a static `/labs` page.

Spec: `openspec/changes/m02-blood-layer`, requirement "Owner lists their own lab reports".

Acceptance: scenarios owner-lists-own-lab-reports-newest-first, anonymous-cannot-list-lab-reports, lab-report-list-is-paged and empty-lab-report-list-in-plain-words are covered by tests; gates pass.
