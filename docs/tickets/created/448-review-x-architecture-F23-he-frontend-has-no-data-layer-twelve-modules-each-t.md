# [review] The frontend has no data layer: twelve modules each talk to the network in their own way

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F23` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - The base URL constant is declared twelve times under `frontend/src/lib/`
    (`frontend/src/lib/api.ts:6`, `frontend/src/lib/labs.ts:11`, `frontend/src/lib/today.ts:11`,
    `frontend/src/lib/allauth.ts:9`, `frontend/src/lib/intakes.ts:14`,
    `frontend/src/lib/demo.ts:8`, `frontend/src/lib/protocols.ts:12`,
    `frontend/src/lib/nutrition.ts:13`, `frontend/src/lib/products.ts:14`,
    `frontend/src/lib/username.ts:11`, `frontend/src/lib/therapies.ts:15`,
    `frontend/src/lib/services.ts:9`), with fifteen direct `fetch` calls: ten inside ten separate
    helper functions and five inline.
  - The one shared client, `apiFetch`, is used only by three functions that no page imports
    (`frontend/src/lib/api.ts:20-46`, `frontend/src/lib/auth.ts:19-47`); the comment above them
    describes route handlers that a static export cannot have (`frontend/src/lib/auth.ts:15-17`).
  - Feature modules import helpers from each other (`frontend/src/lib/intakes.ts:11-12`,
    `frontend/src/lib/therapies.ts:11-13`, `frontend/src/lib/exercise.ts:10-11`,
    `frontend/src/lib/substances.ts:9`), and two functions named
    `isObject` have different types (`frontend/src/lib/protocols.ts:137-138`,
    `frontend/src/lib/nutrition.ts:60-61`).
  - Response checking ranges from field-by-field guards (`frontend/src/lib/intakes.ts:54-94`) to
    a cast after "is it an array or an object" (`frontend/src/lib/protocols.ts:119-135`).
  - No session context and no cache: the one reusable loading hook lives in a protocol component
    file (`frontend/src/components/ProtocolBits.tsx:30-52`), the guard asks for the session and
    the username on every route change (`frontend/src/components/RequireSignIn.tsx:35-57`),
    each page fetches in an effect (`frontend/src/app/today/page.tsx:82-98`), and about thirty
    places in pages and components handle the signed-out case themselves (32 lines match
    `status === 401`, `status === 403` or `signedOut`).
  - Every dynamic route needs an entry in a backend table and is served as one pre-rendered shell
    (`backend/biohackit/frontend_views.py:27-31`, `frontend/src/app/protocols/[id]/page.tsx:8-10`),
    so a public page has no per-entity title or preview.
- Why it matters: dashboards read many resources at once; delegation needs an "acting for"
  context on every call; public protocol, profile and doctor-sheet pages are shared as links on
  the forum, and the discovery change requires public profile and protocol pages "that search
  engines can index" (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:51-56`),
  which a shell that fetches its content in the browser does not give by itself.
- Suggested fix: one client module (base URL, credentials, CSRF, the error envelope of F12, a
  typed result) and generated types (F14); a session provider; a small shared read cache. This
  can stay inside the three runtime dependencies the project keeps
  (`frontend/package.json:14-18`). For public pages decide whether Django renders the head of the
  shell per entity.

Source: docs/audit/2026-12-27/cross/architecture.md
