# [M04] TG-g: therapy catalog with typed parameters and session log
Labels: autodev, feature
Milestone: unknown (Q208)
Parent: unknown (Q208)

Goal: a therapy catalog that grows by adding rows, not by changing the model. Each therapy type lists its parameters by name and unit; no parameter has a default value or a permitted range. An owner configures a therapy with parameter values and a typed cadence; a value without a unit is refused. Each due session is logged as done, partial, skipped or missed, or has no state. Nothing is seeded (Q148). No new dependency; one migration (`protocols` 0008).

Spec refs: openspec/specs/therapeutics-management/spec.md "Model periodic therapy sessions", "Typed parameters per therapy", "Extensible therapy catalog", "Log sessions done or not"; openspec/changes/m04-pills-therapeutics-nutrition-exercise therapeutics delta "Therapy parameters have a unit and no unsourced default" (TG-g).

Acceptance: `backend/.venv/bin/pytest backend/tests/test_therapy_catalog.py` passes with a test for each of `therapeutics-management::no-default-dose-or-range`, `::value-stored-with-its-unit`, `::hbot-protocol-captured`, `::parameters-differ-by-therapy`, `::add-a-new-therapy`, `::session-logged`; the parameter model has only `therapy_type`, `name`, `unit`; a pending session has state `null`; a second user gets `404`; the catalog tables are empty after migrate; `backend/pyproject.toml` and `uv.lock` unchanged.

Not in this group: reminders and calendar for sessions (TG-e part 2), export (Q147), any screen (M05). Open choices: Q201–Q208.
