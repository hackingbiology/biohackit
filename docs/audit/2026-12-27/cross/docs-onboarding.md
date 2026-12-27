# Cross-cutting review: documentation and onboarding (2026-12-27)

Status: IN PROGRESS (interim save; findings below are confirmed by reading but not yet in their
final form, and more are being added. A stopped run leaves this file usable as it is).

Scope: README, `docs/`, in-app documentation (`frontend/src/content`, `tools/docs`),
self-hosting instructions for `biohackit serve` and the container, the first-run experience,
and the accuracy of the user guide against the real UI. Guiding question: what is wrong, stale
or missing?

Method: static reading only. No test, build, linter, type checker, package manager, container,
server, network call or git command was run. Every statement about behaviour is "by reading".
Evidence is repo-relative `path:line`.

## Findings (interim list, to be expanded)

### x-docs-onboarding-F1 — A new person cannot create an account from the user interface (critical for first run)

- Evidence: the only form on `/sign-up` and `/sign-in` is `SignInForm`
  (`frontend/src/app/(auth)/sign-up/page.tsx:29`), which requests a sign-in code
  (`frontend/src/components/SignInForm.tsx:49-63`, `frontend/src/lib/allauth.ts:68-70`). The
  user guide itself says "An email code does not create a new account" (`docs/user-guide.md:10`)
  and a test pins that behaviour (`backend/tests/test_user_guide_doc.py:140-153`). The page
  title is "Sign in or create your account" (`frontend/src/lib/i18n.ts:27-28`) and an unknown
  address still gets "We sent a code to your email" (`frontend/src/lib/i18n.ts:35`,
  `frontend/src/components/SignInForm.tsx:56`). No frontend route exists for the links the
  server puts into e-mails (`backend/biohackit/settings.py:172-179`; no `frontend/src/app/account`).
- Why it matters: on a fresh `biohackit serve` instance no account exists and no forum
  connection is configured, so the first run ends on a form that cannot let anyone in.
- Suggested fix: build the sign-up step (or document the interim path) before the desktop guide.

### x-docs-onboarding-F2 — README describes the September planning phase, in Italian, with no way to run anything (high)

- Evidence: `README.md:13-27` (documents "da importare" that are not in the repository),
  `README.md:31` (17 capabilities, 85 requirements, 92 scenarios; `openspec/project.md:36-63`
  lists 26), no install, run, test or licence-of-data section anywhere in `README.md:1-42`.

### x-docs-onboarding-F3 — No self-hosting guide; the `biohackit` command the messages name is not installed (high)

- Evidence: `openspec/changes/x04-self-contained-runtime/tasks.md:28,31` (e1 package and e3
  guide open), `backend/pyproject.toml:21-22` (script declared, no `[build-system]`),
  `backend/biohackit/cli.py:185-187,193-196` (messages say "Install biohack.it again" and
  "biohackit serve --port N"), `openspec/changes/x04-self-contained-runtime/tasks.md:23`
  ("until then `python -m biohackit.cli serve`", recorded only there).

### x-docs-onboarding-F4 — `.env.example`, `docker-compose.yml`, `Makefile` still describe the retired three-service stack (high)

- Evidence: `.env.example:15-16` (PostgreSQL DSN), `.env.example:19-20`, `docker-compose.yml:2-17`
  (TimescaleDB service), `Makefile:14,26,53-54,67-68`, against `docs/ROADMAP.md:20-21`.

### x-docs-onboarding-F5 — In-app architecture page is stale (medium)

- Evidence: `docs/architecture.md:17` (TimescaleDB hypertable), `docs/architecture.md:20`
  (page list), `docs/architecture.md:25` (three containers); protocols, jobs, demo, `cli.py`,
  `frontend_views.py` and the root `Dockerfile` are not listed.

### x-docs-onboarding-F6 — User guide is stale against the UI (high)

- Evidence: `docs/user-guide.md:12` and `:39` ("dashboard address"; sign-in goes to `/today`,
  `frontend/src/app/(auth)/sign-in/page.tsx:15`, `frontend/src/components/SignInForm.tsx:108`);
  `docs/user-guide.md:38,41` list as "coming later" features that rows `:13` and `:16` of the
  same file describe as built; about twenty built pages are not in the guide at all.

### x-docs-onboarding-F7 — Changelog stops on 2026-11-28 (medium)

- Evidence: `docs/CHANGELOG.md:5`.

### x-docs-onboarding-F8 — Onboarding page promises privacy controls that do not exist (high)

- Evidence: `frontend/src/app/onboarding/page.tsx:23-26` against `docs/user-guide.md:35`.

## Not checked

(being written)
