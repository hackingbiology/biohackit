# [M03] TG-l part 2b step 1: draft builder pages (create and edit a draft)
Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent:

Goal: a signed-in user creates a draft protocol on `/protocols/new` and edits the draft in place on its detail page (title, level, goals, interventions, measures, cycles), using only `POST /api/protocols/` and `PATCH /api/protocols/<id>/`, with the API's `missing` list shown. Also fixes the publish status live region (review ticket on part 2a).

Spec refs: `openspec/changes/m03-interventions-protocols/specs/protocols/spec.md` requirement "Protocol draft builder for the owner"; tasks.md TG-l part 2b step 1; Q1945-Q1947.

Acceptance:
- `python3 tools/trace/matrix.py --json` lists the five new protocols builder scenarios as covered.
- Frontend lint, typecheck, test, build and the Playwright axe specs pass; the mobile gate passes for `/protocols/new`.
- Amount, unit and LOINC code are sent as typed; no reason is sent on a draft edit; no backend change, no new dependency.

Next (step 2, not in this ticket): leave draft, versioned edits with a reason, acknowledgment, state moves.
