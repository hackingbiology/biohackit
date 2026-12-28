# [review] The licence gate inspects installed folders, not the lockfiles

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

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

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
