# [review] Two copies of the uv install steps that already differ; the purpose of this image is not stated

Labels: review
Parent: #401

Part of #401

Finding `c002-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability
- Severity: low
- Evidence:
  - The same three steps exist twice: `backend/Dockerfile:8,13-14` and `Dockerfile:32,37-38`.
  - They already differ: the root image sets PATH and `PYTHONUNBUFFERED` (`Dockerfile:43-44`), this
    one does not (cause of c002-F1; without unbuffered output, lines printed by management commands
    can arrive late or be lost when the container is killed). The root image names the lock exactly
    (`Dockerfile:37`), this one copies `uv.lock*` (`backend/Dockerfile:13`), which makes the lock
    optional for `COPY` although `--frozen` on the next line needs it. The root image collects the
    admin styles when it is built (`Dockerfile:51-52`), this one does not: with `DEBUG` off (the
    default, `backend/biohackit/settings.py:23,35`) nothing serves `/static/`
    (`backend/biohackit/settings.py:55,285-286`), so the admin and the HTML account pages have no
    styles. The development compose file hides this with `DEBUG` on (`docker-compose.yml:29`).
  - The root file says what it is for (`Dockerfile:5-7`). This file has no such comment. Its default
    command is Django's development server (`backend/Dockerfile:21`), but it installs without the dev
    group (`backend/Dockerfile:14`), so the tests and the linter cannot run inside the container
    (`Makefile:26-27,34-36` run them on the host).
- Why it matters: a fix made in one file is not made in the other, and a reader cannot tell whether
  this image is meant for development, for hosting, or for both.
- Suggested fix: delete the file (c002-F3). If it stays: a header that says "development only, never
  deploy", the dev group installed on purpose, the lock named exactly, and the shared steps kept
  equal to the root file by a test.

Source: docs/audit/2026-12-27/files/c002.md
