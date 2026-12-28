# [review] Context and image carry files the runtime does not need; no build cache for next build

Labels: review
Parent: #401

Part of #401

Finding `c001-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** maintainability / low.
- **Evidence:** `Dockerfile:21` and `.dockerignore:19-23` (`frontend/e2e`, `frontend/src/__tests__` (45 test files), `frontend/.swc`, `frontend/tsconfig.tsbuildinfo`, `frontend/next-env.d.ts` and the Playwright output folders are not excluded;
  `.swc`, `tsconfig.tsbuildinfo` and `next-env.d.ts` are local artefacts that exist in the working tree today);
  `Dockerfile:40` (`backend/tests`, 5.6 MB, `backend/Dockerfile` and `backend/.dockerignore` go into the image);
  `Dockerfile:27` (no cache mount for `.next/cache`, although `:19` shows the technique); `Dockerfile:32` (uv stays in the final image; `CMD` uses the Python of the virtual environment);
  `backend/pyproject.toml:17` (gunicorn installed, never started: `docs/QUESTIONS.md:610`, Q1551); no `NEXT_TELEMETRY_DISABLED` (Next.js sends anonymous build telemetry by default; reviewer's knowledge, not observed).
- **Why it matters:** a commit that changes only tests changes the input of `COPY frontend ./` or `COPY backend ./`. The next deploy then runs a full `next build` and produces a new image,
  so the staging container is recreated (migrate, seed, restart) for a change that cannot alter behaviour. On the shared server each avoidable `next build` competes with the development lanes for CPU and memory.
- **Suggested fix:** extend `.dockerignore` (`backend/tests`, `backend/**/tests`, `backend/Dockerfile`, `frontend/e2e`, `frontend/src/__tests__`, `frontend/.swc`, `frontend/*.tsbuildinfo`, `frontend/next-env.d.ts`, `frontend/test-results`, `frontend/playwright-report`);
  `RUN --mount=type=cache,target=/app/frontend/.next/cache pnpm build`; use uv through a bind mount from its image (`RUN --mount=from=ghcr.io/astral-sh/uv:<version>,source=/uv,target=/bin/uv uv sync ...`) so it is not kept;
  `ENV NEXT_TELEMETRY_DISABLED=1`; drop gunicorn with Q1551.

Source: docs/audit/2026-12-27/files/c001.md
