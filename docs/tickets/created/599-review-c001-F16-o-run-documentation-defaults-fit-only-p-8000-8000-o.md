# [review] No run documentation; defaults fit only -p 8000:8000 on the same machine

Labels: review
Parent: #401

Part of #401

Finding `c001-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** gap / low. Related open task: `openspec/changes/x04-self-contained-runtime/tasks.md:31` (e3 guide, not written).
- **Evidence:** `Dockerfile:54-59`; `docs/STAGING.md` is the only place that shows how to start the image (compose, named volume);
  `settings.py:24` (`ALLOWED_HOSTS` default), `cli.py:53-59`, `:93` (`FRONTEND_URL` becomes `http://127.0.0.1:8000`), `:125-133` (the start message prints the in-container address and `/data`, and "press Ctrl+C").
- **What a first user meets:**
  1. `docker run -p 8000:8000 <image>` without `-v`: all health data is in an anonymous volume. `--rm`, a recreated container for an upgrade, or `docker volume prune`, and the data is gone or orphaned.
  2. Another host port or another machine: "Bad Request (400)" until `ALLOWED_HOSTS` is set (with no log line to say why, F7), and links built from `FRONTEND_URL` (`settings.py:172-179`) point to the wrong address.
  3. `-p 8000:8000` publishes on every interface of the host over plain HTTP; the "this computer only" default of `spec.md:4` holds only with `-p 127.0.0.1:8000:8000`.
  4. The sign-up code is written to `/data/mail` inside the volume (`settings.py:43-46`): reading it needs `docker exec` (and see F4 for bind mounts).
  5. The image speaks plain HTTP only and `serve` has no proxy options (`cli.py:120`). Features that browsers allow only on HTTPS or `localhost` — passkeys (`settings.py:182-185`) and the service worker (`frontend/public/sw.js`) — cannot work on a published plain-HTTP address (browser rule; not tested here).
- **Suggested fix:** with e2 part 2, ship a small self-hosting compose file (named volume, `127.0.0.1:8000:8000`, commented `ALLOWED_HOSTS` / `FRONTEND_URL`) and a README section that names a reverse proxy for anything not on `localhost`;
  print a start line that says the address is the container's own when no desktop is detected.

Source: docs/audit/2026-12-27/files/c001.md
