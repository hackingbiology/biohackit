# [X04] c1 part 1: export-ready frontend (client locale, client sign-in guard, one report shell)
Labels: autodev, feature
Milestone: X04
Parent: unknown

Goal: the frontend builds as a static export when BIOHACKIT_STATIC_EXPORT=1 while the default build stays standalone with rewrites (staging unchanged).

Spec refs: openspec/changes/x04-self-contained-runtime (task c1, split into part 1 / part 2).

Acceptance:
- BIOHACKIT_STATIC_EXPORT=1 pnpm --dir frontend build writes frontend/out/ including the labs/reports placeholder shell.
- No next/headers and no middleware.ts in frontend/src.
- RequireSignIn sends signed-out users to /sign-in?next=<path>.
- Part 2 (flip default, Django serves out/, staging compose) is not in this ticket.
