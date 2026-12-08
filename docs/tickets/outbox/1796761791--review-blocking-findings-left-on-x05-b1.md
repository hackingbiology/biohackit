# [review] Blocking findings left on x05-b1-demo-mode-entry-page-banner

Labels: autodev

[
 {
  "file": "backend/accounts/demo.py",
  "line": 33,
  "severity": "high",
  "claim": "The real-database guard only runs at startup. Sign-up stays open in demo mode, so a visitor can add a non-demo user and the next restart refuses to start.",
  "fix": "In demo mode, reject sign-up on all three paths. RegisterView returns 403/404. An allauth account adapter and a social adapter return `not settings.BIOHACKIT_DEMO_MODE` from `is_open_for_signup`. Add a test that registering in demo mode is rejected.",
  "confirmed": true,
  "reason": "The check is called only from AccountsConfig.ready() (apps.py). views.py has no BIOHACKIT_DEMO_MODE check outside DemoPersonasView, which is at line 119. RegisterView and allauth signup are not gated, so a new non-demo user can be created while the instance runs."
 }
]
