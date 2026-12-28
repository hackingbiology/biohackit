# [review] The container runs as root and writes into the mounted source folder

Labels: review
Parent: #401

Part of #401

Finding `c002-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness
- Severity: low
- Evidence: `backend/Dockerfile:1-21` — no `USER` line and no `PYTHONDONTWRITEBYTECODE`;
  `docker-compose.yml:32-33` — the host source folder is mounted read-write;
  `backend/biohackit/settings.py:291` — uploads go to `/app/private_media`, that is
  `backend/private_media` on the host; `docs/QUESTIONS.md:607` (Q1548) — the same open question for the
  root image.
- Failure scenario (expected, Linux host with a standard Docker install): on a fresh clone Python
  creates the `__pycache__` folders next to the sources, the first upload creates
  `backend/private_media`, and `makemigrations` run in the container writes migration files. All are
  owned by root on the host. The developer then cannot empty the folders that root created (cleaning
  the working tree stops with permission errors) and cannot edit a root-owned migration in place
  without `sudo`.
- Suggested fix: a fixed non-root user in the image (`USER`) with `PYTHONDONTWRITEBYTECODE=1`, or
  `user: "${UID}:${GID}"` on the compose service. Answer Q1548 for both images at once.

Source: docs/audit/2026-12-27/files/c002.md
