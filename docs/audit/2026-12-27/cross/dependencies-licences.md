# Cross-cutting review — Dependencies and licences

Date: 2026-12-27
Scope: `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `frontend/pnpm-lock.yaml`, `tools/licence/`, AGPL obligations, third-party data (LOINC, UCUM, Evipedia, forum content, other reused data), attribution texts shown in the app.

Method: read-only inspection of the working tree. No test, build, linter, package manager, container, server, network call or git command was run. Evidence is `path:line`, relative to the repository root. Two kinds of evidence are not committed files and are marked "(build host)": the installed packages under `backend/.venv/` and `frontend/node_modules/`, and the user-supplied LOINC release under the git-ignored `data/vendor/loinc/`. Statements about support dates and about the terms of well-known licences come from the reviewer's memory and are marked where they matter.

Security: details that describe a way to attack an instance are not in this file. They are in the private note of this review (S1 to S3). This file only says which dependency is concerned.

## Summary

What holds today:

- No licence that conflicts with AGPL-3.0 was found among the dependencies. Of the 37 third-party Python packages of `backend/uv.lock`, the 35 that are installed on the build host carry MIT, BSD, Apache-2.0, PSF-2.0, ZPL-2.1, MPL-2.0 (certifi), MIT-0 (cffi) or LGPL-3.0-only (psycopg) in their metadata or licence files; the other two (`tzdata`, `colorama`) are locked for Windows only and were not looked at (F6). The 574 packages of `frontend/node_modules` (build host) carry MIT, ISC, Apache-2.0, BSD, MPL-2.0 (axe-core, lightningcss), 0BSD, CC0-1.0 or CC-BY-4.0 (caniuse-lite, data only).
- Every locked package comes from the public registry with a hash: `backend/uv.lock` has 37 `registry = "https://pypi.org/simple"` sources and one `virtual` (the project); `frontend/pnpm-lock.yaml` has 689 `resolution: {integrity: ...}` entries and no tarball or git source.
- No LOINC content is in the working tree outside the git-ignored `data/vendor/` (`.gitignore:38`), and the index file lists no path under that folder (see "Not checked" for the limits of this check). Test fixtures are synthetic and say so (`backend/tests/fixtures/loinc_synthetic/README.md:3`). Three real LOINC code strings appear in tests, without any LOINC name (`backend/tests/test_domain.py:51`, `backend/tests/test_demo_stubs.py:200-201`, `frontend/src/__tests__/lab-getbased-import.test.tsx:19`).
- No reference data is seeded: `backend/terminology/seed/` holds only its README (`backend/terminology/seed/README.md:3-5`), no migration creates rows, and the seed loader refuses LOINC and SNOMED release file names (`backend/terminology/seed_loader.py:54`). The LOINC importer keeps field values as given: it only trims surrounding spaces and refuses, instead of cutting, a value that is too long (`backend/terminology/loinc_importer.py:229-233`, `:250-256`).
- get-based (AGPL-3.0) is recorded as "learn-from only" in every scan (`docs/ecosystem/m00-foundations.md:148-153`, `docs/ecosystem/m02-blood-layer.md:129-137`, `:179-186`); the importer reads the file format and matches markers only through a stored mapping (`backend/core/getbased_import.py:2-7`).
- The app loads no font, script or style from another host (`frontend/src/app/globals.css:1-24`, `frontend/src/app/layout.tsx:6-11`).
- 416 files carry `SPDX-License-Identifier: AGPL-3.0-or-later`.

What needs action first:

1. A second sign-in library is installed and routed but unused by the web app (F1; private note S1).
2. LOINC: the notice the licence requires is nowhere in the product, and the importer drops the third-party copyright notices (F2).
3. The Evipedia content licence is stated in three different ways, one of them on the public site (F3).
4. Forum content was crawled before its terms were recorded, and the planned demo dataset keeps pseudonyms and post addresses (F4).
5. The licence gate and both vulnerability audits run only on the build host, and the licence gate reads installed folders instead of the lockfiles (F5, F6).
6. The running app offers no source link, no licence notice and no third-party notices; the image does not contain the licence text (F7).

## Inventory of direct runtime dependencies

Licence column: installed package metadata (build host). "Used" column: where the code refers to the package.

| Package (locked version) | Licence | Used |
|---|---|---|
| Django 5.2.20 | BSD-3-Clause | everywhere |
| djangorestframework 3.18.3 | BSD-3-Clause | API |
| djangorestframework-simplejwt 5.5.1 | MIT | `backend/biohackit/settings.py:59`, `:244`; `backend/accounts/urls.py:3`. Not used by the web app (F1) |
| django-allauth 65.21.1, extras `mfa`, `socialaccount` | MIT | sign-in, passkeys, forum single sign-on |
| psycopg 3.3.8 with psycopg-binary | LGPL-3.0-only | only when `DATABASE_URL` names PostgreSQL (`backend/biohackit/settings.py:113-114`) (F8) |
| django-environ 0.14.0 | MIT | `backend/biohackit/settings.py:11`, `backend/biohackit/cli.py:28` |
| whitenoise 6.12.0 | MIT | `backend/biohackit/settings.py:55`, `:80`, `:287` (F15) |
| gunicorn 27.0.1 | MIT | nowhere (F8) |
| waitress 3.0.2 | ZPL-2.1 | `backend/biohackit/cli.py:117` |
| next 15.5.29, react 19.3.1, react-dom 19.3.1 | MIT | frontend (`frontend/package.json:14-18`) |

Transitive runtime packages: 18 more in Python (27 runtime packages in total), among them fido2, qrcode, cryptography, cffi, pyjwt, oauthlib, requests, certifi.

## Findings

### x-dependencies-licences-F1 — A second sign-in library (djangorestframework-simplejwt) is installed and routed, but the web app does not use it

- **Severity:** high. The security reasons are only in the private note (S1).
- **Evidence:**
  - `backend/pyproject.toml:12`; `backend/biohackit/settings.py:59`, `:243-246`, `:270-276`; `backend/accounts/urls.py:3`, `:8-10`.
  - `frontend/src/lib/auth.ts:19-47` defines `register`, `login` and `refreshToken`; the only importer is `frontend/src/__tests__/auth.test.ts:3`. The sign-in pages use the allauth API (`frontend/src/lib/allauth.ts`, `frontend/src/components/SignInForm.tsx:18`).
  - `openspec/changes/archive/m00b-low-friction-login/proposal.md:20`: "allauth only (+ existing simplejwt if still needed by headless token strategy)". No later document says it is still needed.
- **Why it matters:** two libraries do the same job. Only allauth is exercised by the product and carries the project's sign-in rules. The other one is kept alive by documentation (`docs/api-accounts.md:22-26`) and contract tests, and has to be watched, patched and reasoned about for no user benefit.
- **Suggested fix:** remove the package, its settings, the two token routes and the old `auth/register/` route, the three helper functions, and the matching lines of `docs/api-accounts.md` and `openspec/contracts/m00/api.json`. If scripts or agents need tokens (capability `agent-access`), design tokens that a signed-in user creates and can revoke.

### x-dependencies-licences-F2 — LOINC: the required notice is missing from the product, and the importer drops the third-party copyright notices

- **Severity:** medium today (the public staging image cannot contain LOINC: `.dockerignore:3-5` sends only `backend/` and `frontend/`, and `docker-compose.staging.yml:12-15` does not import it). It becomes blocking before any instance with LOINC loaded is reachable by other people and before the desktop package ships.
- **Evidence:**
  - The licence (build host, git-ignored): `data/vendor/loinc/LoincLicense_5.8.txt:175-203`. A product that incorporates portions of LOINC must include a fixed notice ("This material contains content from LOINC (http://loinc.org). ..."), and for an online resource "this notice must be available in the license or terms of use". Lines `:204-208`: the product must comply with the third-party copyright terms, or the third-party content must be deleted. Lines `:331-334`: for terms with third-party copyright, "the copyright notice contained in the EXTERNAL_COPYRIGHT_NOTICE field must be included in addition to the LOINC copyright notice".
  - The decision already taken: `docs/QUESTIONS.md:558` (the notice text "is stored with the `terminology.Source`"; a non-empty `EXTERNAL_COPYRIGHT_NOTICE` "SHALL travel with the exported term").
  - The code: `backend/terminology/models.py:15-20` (`Source.licence` is at most 200 characters; there is no notice field). `backend/terminology/loinc_importer.py:43-46` stores a paraphrase with an internal question number ("LOINC licence 5.8 (verified, Q10): free use and distribution with the notice (s9, s10); ..."), not the notice. `backend/terminology/loinc_importer.py:48-60` lists the columns read from `Loinc.csv`: `EXTERNAL_COPYRIGHT_NOTICE` and `EXTERNAL_COPYRIGHT_LINK` are not among them, and `backend/terminology/models.py:198-218` has no field for them. `backend/terminology/loinc_importer.py:96-105`: the answer file is read without `ExtCodeSystemCopyrightNotice`.
  - The API returns that paraphrase as `source.licence` with every search result (`backend/terminology/serializers.py:23-44`, `docs/api-terminology.md:11`).
  - The interface: no text in `frontend/src` contains "Regenstrief" or "loinc.org" (text search), and the app has no terms, about or notices page (no such folder under `frontend/src/app/`; the section menu is `frontend/src/lib/i18n.ts:2106-2121`).
  - Size of the gap (build host): the header of `data/vendor/loinc/LoincTable/Loinc.csv` has both copyright columns (positions 24 and 34), and about 7,500 of its 112,405 rows contain "copyright" or "©" (whole-row text count, so approximate).
  - The same licence file says that the Part file and the Answer file, both imported (`backend/terminology/loinc_importer.py:79-105`), include SNOMED CT and RadLex content under separate terms (`data/vendor/loinc/LoincLicense_5.8.txt:345-394`, build host). The importer reads a subset of columns; no document records a check that these columns are free of that content, although the project decided not to bundle SNOMED (`openspec/changes/m01-terminology-reference-data/proposal.md:34`).
- **Why it matters:** the permission to use LOINC is conditional on the notice and on carrying or deleting third-party content. Every operator who runs `import_loinc` inherits the gap, because the software gives them no notice to show.
- **Suggested fix:**
  1. Add a text field for the notice to `Source` (or a table of notices per source), filled by the importer with the exact text of section 10 of the licence file that came with the release, plus the release version.
  2. Import `EXTERNAL_COPYRIGHT_NOTICE` and `EXTERNAL_COPYRIGHT_LINK`, return them with each term, and show them wherever a term name is shown. Until then, skip the rows where the field is not empty (the licence allows deleting records and names deletion as the alternative: `data/vendor/loinc/LoincLicense_5.8.txt:64-65`, `:204-208`, build host).
  3. Add a "Notices" page in the app (see F7) that prints the notice of every loaded source, and return the notice once per API response instead of the paraphrase.
  4. Record, in `docs/ecosystem/m01-terminology.md`, which columns of the Part and Answer files are imported and why attributions A, B, C and E of the licence file do or do not apply. Record in the same place why the columns left out are not needed "to preserve the meaning of the contents and relationships between records" (`data/vendor/loinc/LoincLicense_5.8.txt:232-234`, build host); for example the answer file is read without its "externally defined" columns (`backend/terminology/loinc_importer.py:98-105`).
  5. Keep the rule that LOINC names in Italian and Chinese come only from the official variant files (`backend/terminology/loinc_importer.py:67-77`): section 12 of the licence (`data/vendor/loinc/LoincLicense_5.8.txt:242-268`, build host) makes any other translation a notifiable derivative work, so AI narration must not translate LOINC names.

### x-dependencies-licences-F3 — The Evipedia content licence is stated in three different ways

- **Severity:** medium
- **Evidence:**
  - "CC BY 4.0": `openspec/project.md:25`, `:74`; `openspec/specs/ai-uses-and-attribution/spec.md:36`, `:41`, `:55`; `openspec/REVIEW-GUIDE.md:28`; the public landing page `docs/index.html:311` (with a link to the Creative Commons deed; the folder is served at the project domain, `docs/CNAME:1`).
  - "unknown, store identifiers only": `docs/ecosystem/integrations.md:34-35`; `docs/ecosystem/m03-interventions-protocols.md:97-98`; the public page data `frontend/src/content/ecosystem.json:152-153`, `:971-972`; `openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md:41`; `openspec/changes/m03-interventions-protocols/tasks.md:35`.
  - "MIT, with attribution and the MIT notice": `docs/QUESTIONS.md:647` (answer of 2026-12-09). Its stated basis is the licence of the AI4L repository, read from the GitHub API. `docs/QUESTIONS.md:568` (2026-12-03) had said that no licence name is shown as verified until the rights holder states it in writing; line 647 closes that request without quoting a statement.
- **Why it matters:**
  - The three versions carry different duties. CC BY 4.0 needs credit, a licence link and a note of changes. MIT needs the copyright line and the permission text with every copy. "Unknown" forbids storing review text.
  - The licence of a code repository does not by itself cover the content of a separate site. The repository holds no statement from the rights holder about the content, and no MIT notice text to display.
  - A wrong licence claim is already public on the landing page.
- **Suggested fix:** record the rights holder's statement in `docs/ecosystem/` (date, medium, exact wording, no contact data) and the exact notice to show. Then make every place above say the same thing and regenerate `frontend/src/content/ecosystem.json`. Until the statement is on file, keep the M03 rule (identifiers and links only) and remove the licence name from `docs/index.html:311`.

### x-dependencies-licences-F4 — Forum content: crawled before the terms were recorded; the planned dataset keeps pseudonyms and post addresses

- **Severity:** medium (nothing from the crawl is committed yet: `docs/DEMO-DATA.md:8-13`)
- **Evidence:**
  - `openspec/changes/x05-product-walkthrough/tasks.md:6`: task a1 (robots.txt and terms of use of both sites, "what may be stored", to be recorded in `docs/analysis/crawl-sources.md`) is unchecked, and that file does not exist (`docs/analysis/` holds `competitive-landscape.html` and `loinc-import-sqlite.md` only).
  - `docs/QUESTIONS.md:632`: default "each new source needs its terms checked first". `docs/QUESTIONS.md:639`: decision to proceed "regardless of what their terms say"; the owners' agreement is reported in that one sentence and nowhere else.
  - The crawl ran on 2026-12-09 and 2026-12-10 (`docs/DEMO-DATA.md:54-55`; 117 snapshots, `docs/QUESTIONS.md:667`).
  - `docs/QUESTIONS.md:641`: demo records keep the forum pseudonym and the post address as attribution. The model stores them per value (`backend/demo/models.py:52-56`); a takedown list exists (`docs/DEMO-DATA.md:144-153`, `backend/demo/removals.txt:1-4`).
  - The crawler's agent string carries no project name and no contact, by requirement (`tools/crawl/crawl.py:26`; `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:110`). In its favour: it reads robots.txt before every fetch, never follows a redirect unchecked and waits between requests (`tools/crawl/README.md:11-12`), and the raw snapshots are git-ignored (`tools/crawl/README.md:14`).
- **Why it matters:**
  - Whether posts may be copied and republished depends on each site's terms and on the people who wrote them. An oral agreement with a site owner is not evidence, and it cannot give away the authors' rights.
  - When `data/demo/personas.json` is committed, it is published under the repository licence, on staging and in every clone, with pseudonyms and addresses. It cannot be recalled.
  - A crawler that does not say who runs it gives site operators and posters no way to object. This contradicts both "polite" and "the owners agreed".
- **Suggested fix:** finish task a1 before task b3a2 (commit of the dataset). Record the terms and robots.txt status of both sites with fetch dates. Get the owners' agreement in writing and keep a redacted reference in the repository. Write a licence statement for the derived dataset that says the posts remain their authors'. Publish distributions without pseudonym and address unless there is written consent. Put a contact address of the project in the agent string. Set a retention limit for the raw snapshots. The personal-data side is outside this review.

### x-dependencies-licences-F5 — The licence gate and both vulnerability audits run only on the build host, not in GitHub CI

- **Severity:** medium
- **Evidence:** `.github/workflows/ci.yml:9-181` (jobs: backend, backend-postgres, frontend, mobile, portability; no licence, pip-audit or pnpm-audit step); `tools/autodev2/gates.sh:38-39`, `:44-45`, `:59-60`; `docs/ecosystem/README.md:78`.
- **Why it matters:** a change that does not pass through the orchestrator (a human pull request, a direct push, a dependency bot) is never checked for licence or known vulnerabilities. The spec scenario "the gates fail" for an incompatible dependency (`openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:18-19`) holds on one machine only.
- **Suggested fix:** one small CI job that runs the three scripts. To keep CI load low, trigger it only when `backend/uv.lock`, `backend/pyproject.toml`, `frontend/pnpm-lock.yaml`, `frontend/package.json` or `tools/licence/**` change, plus a weekly schedule for new advisories.

### x-dependencies-licences-F6 — The licence gate inspects installed folders, not the lockfiles

- **Severity:** medium
- **Evidence:**
  - `tools/licence/check_licences.py:174-179`: the backend list is whatever is installed in `backend/.venv`. `:182-204`: the frontend list is `pnpm licenses list --prod`. `:213-221`: the gate fails closed only when the backend list is empty; a frontend list of zero packages passes.
  - `tools/autodev2/gates.sh:20-39`: no step installs from the lockfiles before the gate. `tools/autodev2/orchestrator.py:319-325`: every work tree gets `backend/.venv` as a link to one shared environment, and falls back to the shared `frontend/node_modules` when its own install fails.
  - A locked package can therefore be absent from the gate: `docs/ecosystem/x04-wsgi-server.md:28` says waitress was deliberately not installed into the shared environment while it was already locked.
  - Packages for other systems are never seen on the Linux host: `tzdata` and `colorama` are locked for Windows only (`backend/uv.lock:491`, `:653`, `:781`) and are not installed (build host). The desktop target includes Windows and macOS (`docs/ecosystem/x04-wsgi-server.md:7`; `backend/biohackit/cli.py:101`).
  - Build host, 2026-12-27: the shared `frontend/node_modules` holds postcss 8.4.31 and axe-core 4.14.0 and has no `sharp` and no Playwright, while the lockfile resolves postcss 8.5.32 (`frontend/pnpm-lock.yaml:2545`), the manifest pins axe-core 4.13.0 (`frontend/package.json:30`) and the lockfile lists sharp (`frontend/pnpm-lock.yaml:5814`).
  - Code that packages carry inside themselves is invisible to the gate: 145 entries under `next/dist/compiled` (126 of them state a licence) and 15 native libraries inside `psycopg_binary.libs` (build host; see "Not checked").
- **Why it matters:** the gate answers "is what happens to be installed here acceptable", not "is what we ship acceptable". The two differ whenever the shared environment drifts, and they always differ for other operating systems.
- **Suggested fix:** take the package list from the lockfiles (`uv export --frozen --no-dev` without a platform filter; the importer section of `pnpm-lock.yaml`), and fail when a locked package has no licence verdict. As a first step, fail when `backend/.venv` and the lockfile disagree on names and versions, and fail on zero frontend packages. Write the result to a file (name, version, licence, source of the verdict): the same file feeds the third-party notices of F7.

### x-dependencies-licences-F7 — The running app offers no source link, no licence notice and no third-party notices; the image does not contain the licence text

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

### x-dependencies-licences-F8 — Dependencies that are not needed, or needed only in one optional setup

- **Severity:** medium
- **Evidence and fix, per item:**
  - **gunicorn** (`backend/pyproject.toml:17`, `backend/uv.lock:594-596`): no command, compose file or image starts it. Staging runs `biohackit serve` (`docker-compose.staging.yml:12-15`), a test forbids the word in the staging file and in the image file (`backend/tests/test_staging_container.py:209-214`), and `docs/ecosystem/x04-wsgi-server.md:8` left the removal "for task e2". Fix: remove it with x04 e2 part 2 (`openspec/changes/x04-self-contained-runtime/tasks.md:30`).
  - **psycopg[binary]** (`backend/pyproject.toml:14`): mandatory although PostgreSQL is optional (`openspec/project.md:74`). The binary wheel carries 15 native libraries (libpq, OpenSSL, Kerberos, LDAP, SASL and others; build host, `backend/.venv/lib/python3.12/site-packages/psycopg_binary.libs/`). Their licences are not in the package metadata, and their security fixes arrive only with a new wheel. They are in the SQLite-only image (`Dockerfile:38`). Fix: an extra `postgres` in `pyproject.toml`, installed in the PostgreSQL CI job and documented for hosted instances.
  - **The `socialaccount` extra of django-allauth** (`backend/pyproject.toml:13`): the settings prepare five OAuth providers (`backend/biohackit/settings.py:208-223`), but none of their provider apps is in `INSTALLED_APPS` (`backend/biohackit/settings.py:49-74`), so they cannot be offered: allauth registers only the providers of installed apps (build host, `backend/.venv/lib/python3.12/site-packages/allauth/socialaccount/providers/__init__.py:39-48`). The only installed provider is the project's own forum single sign-on, which uses the standard library only (`backend/accounts/providers/discourse_connect/protocol.py:4-10`). The packages the extra brings (`requests`, `oauthlib` and four dependencies; `backend/uv.lock:516-520`, `:792-797`) are imported by allauth only inside its OAuth provider modules (build host), so no code path of the product reaches them today. Fix: decide. Either install the provider apps that are wanted (then the extra is needed and the providers need tests), or remove the five settings blocks and the extra until they are built.
  - **factory-boy** and its dependency **faker** (`backend/pyproject.toml:29`, `:38`): no file imports `factory` or `faker` (text search of `backend/`). Fix: remove.
  - **ts-jest** (`frontend/package.json:36`): no configuration or source file refers to it; Jest is set up through `next/jest` (`frontend/jest.config.js:8-12`). Fix: remove.
  - **sharp** (`frontend/package.json:41-43` allows its build script; `frontend/pnpm-lock.yaml:5814`): an optional dependency of Next.js for image optimisation. No page imports `next/image` (text search), and the static export cannot optimise images. A fresh install downloads its prebuilt native image libraries (`frontend/pnpm-lock.yaml:6145-6170`); they are not installed on the build host, so their licence was not read here (LGPL, as far as the reviewer remembers). Fix: `pnpm.ignoredOptionalDependencies`.
  - **A dependency that was never added:** `.env.example:19-20` says `CORS_ALLOWED_ORIGINS` is read by django-cors-headers. The setting is declared (`backend/biohackit/settings.py:25`) and set (`docker-compose.yml:31`, `docker-compose.staging.yml:26`, `tools/staging/smoke.py:74`), but nothing reads it and the package is not installed. Fix: delete the variable; the interface and the API share one origin since x04.
  - **Old stack still in the repository:** `docker-compose.yml:3` pulls a TimescaleDB image although TimescaleDB was dropped (`openspec/project.md:74`) and its licence verdict was never settled (`docs/QUESTIONS.md:76`). `backend/Dockerfile:21` and `frontend/Dockerfile:30-38` describe the three-service stack. `.env.example:15` still says "TimescaleDB / PostgreSQL DSN", and the shared rules of the agents say that `DATABASE_URL` "points to a local TimescaleDB" (`tools/autodev2/prompts/_rules.md:13`), so the build host still tests against it. The portability gate accepts the `db` service as baseline (`tools/portability/compose_services.json`) and does not look at image names. Fix: x04 e2 part 2 as planned; use `postgres:16` (as CI does, `.github/workflows/ci.yml:52`) if a database service stays.
  - **Side scripts with undeclared packages:** `whitepaper/build.py:58`, `openspec/build_document.py:253` and `brand/card/build_card.py:14-15`, `:126` import `pymupdf` and `fontTools` (and Pillow, `brand/card/build_card.py:11`). No manifest lists them, so they are outside the lockfile, the licence gate and the audits. The M02 scan records PyMuPDF as "reject" (`docs/ecosystem/m02-blood-layer.md:25-32`). Fix: a small requirements file for these scripts, or move them out of the product repository.

### x-dependencies-licences-F9 — Parts of the toolchain are past, or near, the end of their support

- **Severity:** medium
- **Evidence:**
  - Node.js 20 in CI (`.github/workflows/ci.yml:113`, `:147`) and in both image builds (`Dockerfile:10`, `frontend/Dockerfile:5`). Node.js 18 on the build host (`docs/ecosystem/m00-foundations.md:200`: "the host runs Node 18.19.1"). `frontend/package.json:51-53` allows `>=18`, while the type definitions are for Node 22 (`frontend/package.json:27`). By the Node.js release schedule, as the reviewer remembers it (not fetched), version 18 ended on 2025-04-30 and version 20 on 2026-04-30.
  - The old Node holds other packages back: Playwright is pinned to 1.61.1 because later releases need Node 20, and axe-core to 4.13.0 because 4.14 needs Node 22.12 (`docs/ecosystem/m00-foundations.md:200`, `:210`; `frontend/package.json:20`, `:22`, `:30`).
  - Next.js: `frontend/package.json:15` pins 15.5.29, and the upgrade rule looks only at 15.x (`docs/security/frontend-advisories.md:8`, `:14-17`). The pinned release is the 29th patch of 15.5, and 15 high or critical advisories against earlier 15.x releases are listed in `docs/security/frontend-advisories.md:23-37`. Whether 15.x still receives fixes on the review date was not verified; the reviewer's memory of the Next.js support policy (two years from the first release of a major version) would put its end in October 2026. `frontend/package.json:9` uses `next lint`, which Next.js 15.5 deprecated and the next major removes (from memory), so the move needs work.
  - uv: CI installs `0.4.x` (`.github/workflows/ci.yml:24`, `:77`), the image copies `latest` (`Dockerfile:32`), and the lockfile is at `revision = 5` (`backend/uv.lock:1-2`). Three different versions of the tool touch the same lockfile. pnpm is in the same position: `version: 9` in CI (`.github/workflows/ci.yml:108`, `:142`), 9.15.9 in the image (`frontend/package.json:39`) and a host-specific installation in `Makefile:3`.
  - waitress: the project's own scan records that 3.0.2 was uploaded on 2024-11-16 and that no release followed (`docs/ecosystem/x04-wsgi-server.md:23`). It is the only server process, also on staging (`docker-compose.staging.yml:12-15`). See the private note (S3).
  - Jest 29 with jsdom (`frontend/package.json:21`, `:33-34`) is one major version behind and pulls in deprecated packages (for example `abab`, present in `frontend/node_modules`, build host). Development only.
- **Why it matters:** an unsupported runtime gets no security fixes, and it silently freezes the versions of everything that needs a newer one. A pin rule that only looks inside one major version stops reporting when that version is retired.
- **Suggested fix:** move the build host, CI and the image to one supported Node.js version, set `engines` to it, and add `.nvmrc` or `engines-strict`. Plan the Next.js major upgrade as a ticket, replacing `next lint` with the ESLint command first. Use one pinned uv version in CI and in the image. Add a yearly "support dates" check to the ecosystem method, with dates fetched from the publishers.

### x-dependencies-licences-F10 — Lockfile entries written by hand, and CI does not check that the lockfile matches the manifest

- **Severity:** low
- **Evidence:** `docs/ecosystem/x04-wsgi-server.md:25` ("`backend/uv.lock` was edited by hand from the PyPI JSON ... because this lane may not run `uv lock`"); `docs/AUTODEV-LOG.md:18` (gunicorn entry written the same way); `.github/workflows/ci.yml:32`, `:85` and `Dockerfile:38` use `uv sync --frozen`, which installs the lockfile as it is without comparing it with `pyproject.toml`; `backend/tests/test_lockfile_sync.py:28-51` compares package names only (not version ranges, extras or the development group).
- **Why it matters:** hashes protect against a wrong file, but not against a wrong graph: a missing transitive dependency, a wrong marker, or a version outside the declared range would pass.
- **Suggested fix:** run `uv lock --check` (or `uv sync --locked`) in the CI job of F5, and let one trusted step regenerate the lockfile instead of agents typing entries.

### x-dependencies-licences-F11 — Licence overrides: one is stale, one under-declares, nothing detects unused entries

- **Severity:** low
- **Evidence:**
  - `tools/licence/overrides.toml:5-10`: override for `django-timescaledb` 0.2.13, a package that is no longer locked or installed.
  - `tools/licence/overrides.toml:40-45`: fido2 2.2.1 is recorded as `BSD-2-Clause` only, and `docs/QUESTIONS.md:99` (Q13) asks whether any part is Apache or MPL. The installed package answers it (build host, `backend/.venv/lib/python3.12/site-packages/fido2-2.2.1.dist-info/METADATA:84-99`): the files under `fido2/hid/` are Apache-2.0 and `fido2/public_suffix_list.dat` is MPL-2.0, each with its licence file in the package.
  - `tools/licence/overrides.toml:19-24`: qrcode 8.2 is recorded as `BSD-3-Clause`; its licence file also carries an MIT-licensed part, and its metadata also carries the classifier "Other/Proprietary License" (build host, `qrcode-8.2.dist-info/LICENSE`, `METADATA:14`). The comment says "Metadata says BSD only".
  - `tools/licence/overrides.toml:10`, `:17`: two `source_url` values point to a branch (`master`, `main`), not to the release that was read.
  - `tools/licence/check_licences.py:129-146`: an override replaces the package's own metadata completely, and no code reports an override that matches no package.
- **Why it matters:** the override file is the project's licence evidence for the packages whose metadata is unclear. An incomplete entry gives a wrong third-party notice (Apache-2.0 and MPL-2.0 have their own notice duties), even though the verdict "allowed" stays right.
- **Suggested fix:** correct fido2 to `BSD-2-Clause AND Apache-2.0 AND MPL-2.0` and close Q13; note the MIT part of qrcode; remove the stale entry; pin `source_url` to a tag or commit; make the gate fail on an override that matches no installed or locked package.

### x-dependencies-licences-F12 — The public ecosystem register contradicts the current state

- **Severity:** medium
- **Evidence:** the page `/ecosystem` prints `frontend/src/content/ecosystem.json`, a copy of the scans (`docs/ecosystem/README.md:72-74`). Today it says:
  - LOINC: licence "unknown", verified "unknown", "nothing from LOINC is committed until Q10 is answered" (`frontend/src/content/ecosystem.json:537-547`; `docs/ecosystem/m01-terminology.md:48-56`). The licence was read and Q10 answered on 2026-11-30 (`docs/QUESTIONS.md:558-559`).
  - UCUM: "unknown" (`frontend/src/content/ecosystem.json:488-498`); the terms were read on 2026-11-29 (`docs/QUESTIONS.md:462`). The landscape dataset says the same for LOINC (`data/landscape/entries/register-reference-data/loinc.json:10`).
  - Evipedia content: "unknown (Q15)" (`frontend/src/content/ecosystem.json:152-153`); see F3.
  - django-timescaledb and gunicorn: "adopt as dependency" (`frontend/src/content/ecosystem.json:293-302`, `:316-324`; `docs/ecosystem/m00-foundations.md:66-72`, `:82-88`); the first was removed, the second is unused (F8).
  - PostgreSQL and TimescaleDB entries cite `docker-compose.staging.yml:5` and `.github/workflows/ci.yml:14` for images that are no longer there (`frontend/src/content/ecosystem.json:333`, `:346`).
  - Playwright entry: "the host runs Node 18.19.1" (`frontend/src/content/ecosystem.json:465`).
  - "adopt as dependency" does not mean "in use": six entries with that decision are in no manifest (evipedia-mcp at `docs/ecosystem/integrations.md:27`, ucumvert at `docs/ecosystem/m01-terminology.md:19`, pdfplumber, Tesseract OCR and pytesseract at `docs/ecosystem/m02-blood-layer.md:7`, `:36`, `:45`, OR-Tools at `docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:26`). The page cannot tell an intention from an installed package.
- **Why it matters:** this page is the only place where the app shows licences and reuse decisions, and the spec makes it the register that answers "whose work is reused, under which terms" (`openspec/specs/ai-uses-and-attribution/spec.md:51-62`). It is exact about the day of each scan and wrong about today.
- **Suggested fix:** give each entry a status that can change (`current`, `removed on <date>`, `superseded by <question or answer>`), update the entries above, and add a check that every direct dependency of the two manifests has a current entry and that no entry marked "adopt as dependency" is missing from the manifests.

### x-dependencies-licences-F13 — Source lines in the interface show a name and a version, never the licence

- **Severity:** low
- **Evidence:** the API sends the licence of every source (`backend/core/views.py:86-94`; `frontend/src/lib/labs.ts:15-21`). The components print the name, the version and a link only (`frontend/src/components/RangeCheck.tsx:31-38`, `frontend/src/components/ResultRanges.tsx:27-30`, `:52-70`, `frontend/src/components/CalculatedMarkers.tsx:23-25`, `:88`). Substance codes store a free-text source and no licence at all (`backend/substances/models.py:44-53`), unlike the lab side. The PhenoAge answer names its method as a repository path and an internal label (`backend/core/views.py:438`, `:475`, `:486`; `backend/core/phenoage.py:18`), although the constants come from a paper recorded as CC BY 3.0 and from its supplement (`docs/research/phenoage-coefficients.md:19`); it has no `Source` row, no DOI and no licence.
- **Why it matters:** the spec says the licence and the required attribution are "recorded and shown" (`openspec/specs/ai-uses-and-attribution/spec.md:54-57`). For sources under an attribution licence the licence name is part of the credit. A file path is not a citation a user can follow.
- **Suggested fix:** show the licence next to the source name where a source is displayed, or link each source line to its entry on the Notices page (F7). Give substance codes the same `Source` reference as lab data. Give the PhenoAge method a `Source` row (authors, title, DOI, licence) before the computation is switched on for users.

### x-dependencies-licences-F14 — Open data-licence questions block publication, and no data model field says "may be republished"

- **Severity:** medium for the open-data module (M12); no effect on today's code
- **Evidence:**
  - Unanswered in `docs/QUESTIONS.md` (text search for an answer): Q16 at `:47` (licences of content and of the public dataset), Q9 at `:70` and Q354 at `:462` (UCUM: a revocable licence that forbids modification and derivative works and asks for notices), Q105 at `:300` (RxNorm, PubChem, UNII), Q106 at `:302` (WHO ATC), Q165 at `:421` (licence of `data/landscape/`), Q355 at `:463` (SNOMED Global Patient Set), Q142 at `:374` (Open Food Facts).
  - ATC is recorded as "AGPL-compatible: no" because the publisher forbids commercial copying and any change (`docs/ecosystem/m03-interventions-protocols.md:19-27`), yet `atc` is one of four code systems of the model (`backend/substances/models.py:12-16`). The only marker is a boolean `provisional` (`backend/substances/models.py:52-53`).
  - `data/landscape/README.md:205-207`: the dataset licence is a default "not yet confirmed" and the licence file "comes with task d4"; until then the repository-wide AGPL text is the only licence file. The entries hold word-for-word quotations of third-party pages (`data/landscape/README.md:109`).
  - Data derived from an AGPL source would sit in the same snapshot: mapping rows for the get-based import must cite the get-based catalogue file at a pinned commit (`backend/terminology/seed/README.md:30-34`). Whether such rows may leave under a data licence is not recorded anywhere.
  - The product promise is a clonable public snapshot (`openspec/project.md:18`) with a stated licence (`openspec/changes/s01-spec-discovery/specs/analytics-and-open-data/spec.md:16-25`).
- **Why it matters:** an open snapshot can only contain what its sources allow to be republished, and it needs a licence of its own and a grant from the users whose data it contains. None of the three exists yet. The data model cannot tell an exporter which rows must stay out.
- **Suggested fix:** answer Q16 first (dataset and content licence, and the grant users give at sign-up). Add to `Source` a field for the republication rule (`open`, `notice required`, `not for redistribution`, `unknown`) and make every export and public endpoint filter on it, with `unknown` treated as "stays out". Add the licence file and a sentence about quotations to `data/landscape/`.

### x-dependencies-licences-F15 — WhiteNoise is configured through a Django setting that the installed Django no longer reads

- **Severity:** low
- **Evidence:** `backend/biohackit/settings.py:287` sets `STATICFILES_STORAGE`. The locked Django is 5.2.20 (`backend/uv.lock:485-486`); its `django/conf/global_settings.py` has only `STORAGES` with the plain `StaticFilesStorage` as default, and no code path reads `STATICFILES_STORAGE` (build host, `backend/.venv/lib/python3.12/site-packages/django/conf/global_settings.py:278-285`). The settings file defines no `STORAGES`. `Dockerfile:51-52` runs `collectstatic`.
- **Why it matters:** the compressed, hashed static files that the setting asks for are not produced, and nothing fails. The manifest range `Django>=5.0,<6.0` (`backend/pyproject.toml:10`) allowed the upgrade that removed the setting.
- **Suggested fix:** replace the line with `STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}, ...}` and add a test that reads the effective storage class.

### x-dependencies-licences-F16 — Package metadata and licence headers: small gaps

- **Severity:** low
- **Evidence:**
  - `backend/pyproject.toml:5` names `README.md`; `backend/` has no such file. The file has no `[build-system]` table, so the project is not installable as a package (`backend/uv.lock:17`: `source = { virtual = "." }`) and the `biohackit` command of `backend/pyproject.toml:21-22` is not created (`openspec/changes/x04-self-contained-runtime/tasks.md:23`: "until then `python -m biohackit.cli serve`").
  - `backend/pyproject.toml:24-40`: the development packages are listed twice, as an extra and as a dependency group. In a published package the extra becomes public.
  - `backend/pyproject.toml:7` uses the table form of `license`; the current form is a licence expression plus `license-files`.
  - `frontend/package.json:2-4` has no `license` field.
  - The licence is written as "AGPL-3.0" in `README.md:5`, `openspec/project.md:7` and `docs/foundation.md:17`, and as "AGPL-3.0-or-later" in the file headers and in `backend/pyproject.toml:7`. The two differ on whether later versions apply.
  - Files without a licence header: `backend/core/phenoage.py:1`, `backend/demo/patterns.py:1`, `frontend/src/app/globals.css:1`, 16 of the 27 Python files under `tools/` (for example `tools/licence/check_licences.py:1`, `tools/crawl/crawl.py:1`, `tools/autodev2/orchestrator.py:1`), `tools/autodev2/gates.sh:1`, and the build scripts under `brand/`, `whitepaper/` and `openspec/`.
  - `frontend/eslint.config.mjs:8` imports `@eslint/eslintrc`, which is not declared in `frontend/package.json:19-38`.
- **Why it matters:** these gaps surface when the package of x04 e1 is built and when someone reuses a single file.
- **Suggested fix:** settle them in the packaging task (x04 e1): build system, readme, one place for development packages, licence expression and licence files, the missing headers, one spelling of the licence everywhere, and the undeclared import.

### x-dependencies-licences-F17 — Fonts, brand files and figures of other people in the repository, without a licence record

- **Severity:** low
- **Evidence:**
  - The Jost typeface is embedded as three base64 font files in the public pages (`docs/index.html`, three `@font-face` blocks; reused by `whitepaper/build.py:26-34`, `brand/build_kit.py:13-19`, `brand/card/build_card.py:22-26`). No file in the repository records its licence or copyright notice (text search for "Jost" outside the embedded data), and no ecosystem scan lists it.
  - `brand/card/build_card.py:27-37` and `brand/card/README.md:18-20`: the Chinese text of the committed card artwork is drawn as outlines of a proprietary system font of the build machine.
  - `docs/spec-discovery/slides.md:14`, `:50`: the committed deck `docs/slides/hacking-biology-project-presentation.pdf` contains scientific figures taken from external sources.
  - No statement separates the brand files and the documents from the code: the only licence file is `LICENSE` (AGPL), while `docs/foundation.md:17` says the Foundation owns the brand and the trademark.
- **Why it matters:** the licence of the typeface was not verified here; if it is an open font licence, as the reviewer believes, its notice has to travel with the font files. Outlines of a proprietary font and figures of other authors cannot be relicensed by this repository, and a reader will assume that the root licence covers every file.
- **Suggested fix:** add a `NOTICE` section for the fonts with the notice copied from the font's own licence file; use an openly licensed CJK font for the card; record source and permission for each third-party figure or replace it; add a short statement on which licence covers documents and brand files (part of Q16).

### x-dependencies-licences-F18 — No contribution terms, while the Foundation document promises copyright ownership

- **Severity:** low
- **Evidence:** `docs/foundation.md:17`, `:30` (the Foundation "owns the BIOHACK.IT software and its brand, trademark and copyright" and "cannot relicense the software away from AGPL"); `docs/foundation.md:32` (an open contributor community). No `CONTRIBUTING`, sign-off rule or contributor agreement exists (file search). Every file header names one copyright holder (`backend/biohackit/settings.py:3`).
- **Why it matters:** without stated terms, an outside contribution stays the contributor's copyright under the project licence. The header line is then inaccurate, and the ownership promise cannot be kept for that code. Much of the code is written by AI agents; who holds the copyright in such code is not settled in every country, so the header is the project's own claim, not a certainty.
- **Suggested fix:** a short `CONTRIBUTING.md` with the chosen rule (sign-off with inbound = outbound, or an assignment to the Foundation) and a header wording that fits it (for example "Copyright (C) HackingBiology and contributors").

### x-dependencies-licences-F19 — Two open licence questions can be closed from files that are already at hand

- **Severity:** low
- **Evidence:**
  - Q8 (`docs/QUESTIONS.md:76`) and the table row `docs/ecosystem/README.md:55` mark GPL-3.0 as "unknown" because "the combining rule lives in the licence text, which was not fetched". The text is the repository's own licence file: `LICENSE:553-559` gives permission to combine a covered work with a work under version 3 of the GNU General Public License.
  - Q13 (`docs/QUESTIONS.md:99`): answered by the installed fido2 package, see F11.
  - Still open and not answerable from the repository: Q12 at `docs/QUESTIONS.md:78` (MIT-0), Q14 at `:82` (use of the forum software's API), Q40 at `:123` (the Semgrep registry rules are under terms that allow "internal business purposes" only; the gate downloads them at every scan, `tools/semgrep/semgrep_gate.py:23-26`).
- **Why it matters:** "unknown" rows make the gate refuse licences that are fine, and they hide the questions that really need the product owner.
- **Suggested fix:** update the README row for GPL-3.0 with the quotation and add `GPL-3.0-only` and `GPL-3.0-or-later` to the allow-list only if a dependency needs them. Close Q13. For Q40, the cheap way out is the alternative the question itself names: own rules with the open engine.

### x-dependencies-licences-F20 — Build inputs referenced by a name that can change

- **Severity:** medium (see the private note, S2)
- **Evidence:** `Dockerfile:32` and `backend/Dockerfile:8` (`ghcr.io/astral-sh/uv:latest`); `Dockerfile:10`, `:30` (base images by tag); `.github/workflows/ci.yml:17`, `:22`, `:106`, `:111` and `.github/workflows/tickets.yml:17` (actions by major tag); `tools/semgrep/semgrep_gate.py:23-26` (rule sets fetched at scan time).
- **Why it matters:** two builds of the same commit can differ, and the verdict of a gate can change without a commit.
- **Suggested fix:** pin by version and digest (or commit), and let a scheduled job propose the updates.

## Not checked

- **Nothing was executed.** The licence gate, pip-audit, pnpm audit, the builds and the tests were not run, so today's real output of each gate is unknown. The built interface was not inspected for licence banners.
- **No git command.** "LOINC is not committed" was checked from `.gitignore`, from a search of the working tree and from a text search of the index file (`.git/index` lists no path under `data/vendor/` or `data/demo/`, no `.zip` file, and only the synthetic LOINC fixtures). The history was not examined: a file that was committed once and removed later would not have been seen.
- **No network.** No licence text was fetched from a publisher. Package licences are those of the installed metadata on the build host; they were not compared with the upstream licence files. Support dates of Node.js and Next.js are from the reviewer's memory and are marked as such.
- **Terms of the two crawled sites, the Evipedia site and the AI4L licence file** were not read. The UCUM and WHO terms are known here only through the quotations in `docs/QUESTIONS.md` and `docs/ecosystem/`.
- **Content of the raw crawl snapshots** under `data/vendor/crawl/` was not opened (file names and counts only).
- **Vendored code inside packages:** the 145 entries under `next/dist/compiled` (126 state a licence on the build host: MIT, ISC, Apache-2.0, BSD, CC0-1.0 and one MPL-2.0; the other 19 were not looked at), the 15 native libraries inside `psycopg_binary.libs`, and the OpenSSL copy inside `cryptography` were not reviewed one by one.
- **Embedded fonts:** the font files inside the HTML pages are compressed; whether their internal copyright and licence fields survive was not checked.
- **Binary documents:** the PDF and PPTX decks, the card PDFs and the images under `brand/` and `docs/` were not opened; third-party material in them is known only through `docs/spec-discovery/slides.md`.
- **get-based:** no file-by-file comparison with the get-based source was made to confirm that no code was copied.
- **Hosting settings:** GitHub branch protection, default workflow token rights and Pages settings are outside the repository.
- **Parallel work of today:** the drafts under `docs/drafts/2026-12-27/` and the other files of this audit were not reviewed.
- **Personal-data questions** raised by the crawl and by the demo dataset belong to the privacy review; F4 only covers the licence side.
- **AI model and provider terms:** no AI provider is integrated in the code, so none was reviewed.
