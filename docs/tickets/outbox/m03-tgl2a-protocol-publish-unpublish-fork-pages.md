# [M03] TG-l part 2a: publish, unpublish and fork actions on the protocol detail page
Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: on the detail page of their own protocol a signed-in user publishes it (reason required, optional per-item withholds), unpublishes it (reason required) and copies a published protocol as their own draft. Uses only the existing `/api/protocols/<id>/publish|unpublish|fork` endpoints.

Spec refs: `openspec/changes/m03-interventions-protocols/specs/protocols/spec.md` requirement "Protocol publishing actions for the owner"; tasks.md TG-l part 2a; Q1920-Q1921.

Acceptance:
- `python3 tools/trace/matrix.py --json` lists the four new protocols scenarios as covered.
- Frontend lint, typecheck, test and the Playwright axe specs pass; the mobile gate passes for `/protocols/[id]`.
- No request is sent without a reason; no backend change, no new dependency.
