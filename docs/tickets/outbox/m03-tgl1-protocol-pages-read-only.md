# [M03] TG-l part 1: read-only protocol pages (list, detail, version history, comparison)
Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: a signed-in user sees their protocols in the browser: a list, a detail page for the current version, its version history, and a comparison of two versions. Read-only, on the existing `/api/protocols/` owner endpoints.

Spec refs: `openspec/changes/m03-interventions-protocols/specs/protocols/spec.md` requirement "Protocol pages for the owner"; tasks.md TG-l part 1; Q1870–Q1872.

Acceptance:
- `python3 tools/trace/matrix.py --json` lists the five new protocols scenarios as covered.
- Frontend tests, lint and typecheck pass; the mobile gate covers `/protocols`, `/protocols/[id]`, `/protocols/[id]/diff`.
- No backend change, no new dependency; every field shown comes from an API response.
