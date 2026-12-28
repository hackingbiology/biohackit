# [review] Parts of the toolchain are past, or near, the end of their support

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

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

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
