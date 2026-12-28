# [review] Three Dockerfiles and two compose stacks coexist

Labels: review
Parent: #401

Part of #401

Finding `c001-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** maintainability / low. Known and planned: `openspec/changes/x04-self-contained-runtime/tasks.md:30` (part 2 removes the old files).
- **Evidence:** `backend/Dockerfile:1-21`, `frontend/Dockerfile:1-38`, `docker-compose.yml:2-3`, `:19-22`, `:40-43` (the development stack still builds the two old images on a TimescaleDB service);
  `Dockerfile:10-15` repeats `frontend/Dockerfile:5-10` (only the stage name differs); the two files disagree on `NOINDEX` (`frontend/Dockerfile:25-27` build argument, default 0; `Dockerfile:23` fixed 1) and on the API address (`frontend/Dockerfile:22-23` vs `Dockerfile:26`).
- **Why it matters:** `docker compose up` gives a developer a stack the spec says no longer exists (`spec.md:14-16`), not the image staging runs, and guard tests are split between the files (F13 item 1).
- **Suggested fix:** finish part 2. Until then put one comment line at the top of the two old Dockerfiles ("development stack only; staging builds /Dockerfile").

Source: docs/audit/2026-12-27/files/c001.md
