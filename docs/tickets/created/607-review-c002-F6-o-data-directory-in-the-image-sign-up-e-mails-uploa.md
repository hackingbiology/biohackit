# [review] No data directory in the image: sign-up e-mails, uploads and the default database stay in the container layer

Labels: review
Parent: #401

Part of #401

Finding `c002-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap
- Severity: low
- Evidence:
  - `backend/Dockerfile:1-21` — no `BIOHACKIT_DATA_DIR`, no `PRIVATE_MEDIA_ROOT`, no `VOLUME`. The root
    image has all three (`Dockerfile:46-47,54`).
  - `backend/biohackit/settings.py:28,43-46` and `docs/services.md:7` — with no `EMAIL_BACKEND`, each
    message (sign-up confirmation, sign-in code) is a file under `<data dir>/mail`.
    `backend/biohackit/dboptions.py:23-32` — without the variable the data directory is the per-user
    default, in this container `/root/.local/share/biohackit`.
  - `backend/biohackit/settings.py:150-151` — e-mail verification is mandatory.
  - `docker-compose.yml:26-33` — the service sets no `EMAIL_BACKEND` and no data directory, and mounts
    only `./backend`. Staging sets the console backend (`docker-compose.staging.yml:23`).
  - `backend/biohackit/settings.py:113-120,289-291` — without `DATABASE_URL` the database file is in
    the same data directory; uploads default to `/app/private_media`.
- Failure scenario (expected, once c002-F1 is fixed): a developer signs up in the development stack.
  The confirmation code is not in `docker compose logs` and not on the host: it is a file in
  `/root/.local/share/biohackit/mail` inside the container, and it is gone when the container is
  created again (`up --build`). If the image is run without `DATABASE_URL` or without the bind
  mount, the database file and the uploaded originals are lost the same way.
- Suggested fix: `ENV BIOHACKIT_DATA_DIR=/data`, `ENV PRIVATE_MEDIA_ROOT=/data/private_media` and
  `VOLUME /data`, as in the root image; in `docker-compose.yml` a named volume on `/data` and
  `EMAIL_BACKEND` set to the console backend.

Source: docs/audit/2026-12-27/files/c002.md
