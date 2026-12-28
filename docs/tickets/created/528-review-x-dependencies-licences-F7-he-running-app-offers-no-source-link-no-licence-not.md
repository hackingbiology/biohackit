# [review] The running app offers no source link, no licence notice and no third-party notices; the image does not contain the licence text

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium
- **Evidence:**
  - The licence asks for it: `LICENSE:542-551` (a modified version must offer its source to the people who use it over a network) and `LICENSE:650-656` ("its interface could display a 'Source' link"). The project relies on this for self-hosting (`openspec/project.md:17`) and for reuse of get-based (`docs/getbased-reuse-analysis.md:14`).
  - The interface: `frontend/src/app/layout.tsx:26-41` has no footer; `frontend/src/app/page.tsx:27-31` says "open-source" without naming the licence or linking the code; the repository address appears nowhere in `frontend/src` or `backend/` (text search; it is only on the marketing page, `docs/index.html:176`). The changelog page prints commit ids without links (`frontend/src/content/changelog.json`).
  - The image: `.dockerignore:3-5` keeps only `backend/` and `frontend/` in the build context, and the `Dockerfile` copies nothing else (`Dockerfile:18-21`, `:37-41`), so `LICENSE` is not in the image. `LICENSE:183-191` asks that every recipient gets a copy.
  - Third-party notices: no `NOTICE` or third-party licence file exists in the repository (file search). The image ships the exported interface (`Dockerfile:41`), which contains minified React and Next.js code under the MIT licence.
  - Planned next: one Python package that contains the built interface (`openspec/changes/x04-self-contained-runtime/tasks.md:28`), with the same gap.
  - Specified but not built: an About section that states the AGPL-3.0 licence (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:28-34`).
- **Why it matters:** the copyright holder is not bound by its own licence, but every self-hoster who changes the code is, and the software gives them no built-in way to comply. The project itself becomes bound on the day it ports AGPL code of others, which `README.md:42` ("Codice da riusare", code to reuse) and `docs/getbased-reuse-analysis.md:14` foresee. The MIT and BSD notices of bundled libraries must travel with copies. A project whose promise is "open by code" should show the code from inside the app.
- **Suggested fix:** a footer or a "Notices" page reachable from every screen with: licence name and text, a "Source" link whose address and commit come from build settings (so a fork points to its own code), the generated third-party list (from F6), and the data notices (F2, F3). Copy `LICENSE` and the third-party list into the image and into the future package (`license-files`).

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
