# [review] Residual medium findings on x05-b1b-usernames-choose-after-signin

Labels: autodev

[
 {
  "file": "openspec/changes/x05-product-walkthrough/tasks.md",
  "line": 15,
  "severity": "medium",
  "claim": "b1b is ticked although its line still promises \"editable in profile settings\", which does not exist yet (that is b1b2). The override-later scenario is marked covered by an API-only test.",
  "fix": "Remove \"editable in profile settings\" from the ticked b1b line. Add a comment to the override-later test saying it covers only the API part until b1b2 is done.",
  "confirmed": true,
  "reason": "tasks.md:15 is `[x]` and still says \"editable in profile settings\". Line 16 says b1b2 is open and no settings page exists. The test at backend/tests/test_username.py:127 declares the override-later scenario but only calls PATCH /api/me/username. The inconsistency is real. The task text itself allows recording the settings page as a follow-up b1b2, so the ticked line should drop the claim. Medium severity is a fair rating, and arguably generous given that the task explicitly allows this follow-up."
 }
]
