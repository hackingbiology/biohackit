# [M03] TG-l part 5: substance list check page

Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent: unknown

Goal: a static `/substances/check` page where a signed-in user pastes substance names, sees the API's submitted/recognised/not-understood counts, corrects each not-understood name to a catalog substance or leaves it out, and saves the list when every name is decided. Also fixes review ticket 1798102142 (a failed reload after a save on `/products`).

Spec refs: openspec/changes/m03-interventions-protocols, requirement "Substance list check page for signed-in users".

Acceptance:
- the three scenarios of the requirement are each covered by a test with a `scenario:` comment;
- the page calls only `/api/substances/extractions/*` and `GET /api/substances/`; no backend change;
- no number is computed in the browser; the counts come from the API;
- `/products` keeps its list and says the list could not be refreshed when the reload after a save fails.
