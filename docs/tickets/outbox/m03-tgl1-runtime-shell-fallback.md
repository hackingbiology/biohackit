# [M03] TG-l part 1 follow-up: serve /protocols/<id> and /protocols/<id>/diff on the single-process runtime
Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: `backend/biohackit/frontend_views.py` has a shell fallback only for `labs/reports/<id>`. Add the same for `protocols/<id>` and `protocols/<id>/diff` (preferably one generalised rule), so the protocol list links work on the x04 runtime. Then tick TG-l part 1 in tasks.md.

Spec refs: x04 self-contained runtime; M03 "Protocol pages for the owner"; Q1873.

Acceptance:
- A request for `/protocols/123` and `/protocols/123/diff` returns the exported shell page, with a backend test; unknown paths still answer 404.
- No new dependency.
