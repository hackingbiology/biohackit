# [review] Process runs as root; /data is not prepared for another user

Labels: review
Parent: #401

Part of #401

Finding `c001-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness (hardening) / medium. Known: `docs/QUESTIONS.md:607` (Q1548, default taken "root").
- **Evidence:** `Dockerfile:30-59` (no `USER`, no `RUN mkdir /data`, no `--chown`); `dboptions.py:35-39` (`mkdir` then `chmod(0o700)` on the data directory itself);
  `cli.py:73-76` (key file `0600`).
- **Failure scenarios:**
  1. Bind mount on Linux with the default (rootful) Docker: `-v ~/biohackit-data:/data`. The process, as root, sets the host folder to `0700` and fills it with root-owned files.
     If Docker created the folder (the `-v` form does when it is missing), the person cannot even list "their data folder"; in every case they cannot read `secret_key` or `mail/`
     (where the sign-up code is written, `settings.py:43-46`), nor back up or reuse the folder with a desktop `biohackit serve` without `sudo chown` — the opposite of `spec.md:59-61` ("Backup is a copy of the directory").
  2. `--user 1000:1000` with a named volume: Docker creates the volume root-owned, `data_dir.chmod(0o700)` raises `PermissionError`, the container exits with a traceback. With a named volume the image cannot be run unprivileged.
  3. Defence in depth: the process that parses uploaded files and serves the published port has full rights inside the container.
- **Suggested fix:** create a fixed non-root user; `RUN mkdir /data && chown <user> /data` before `VOLUME /data` (a new named volume inherits that ownership); `USER <user>`;
  keep the application tree root-owned and read-only. For the existing staging volume (root-owned files) plan a one-time `chown -R` and write it in `docs/STAGING.md`.
  Add `("USER", ...)` to the file test next to `EXPOSE`/`VOLUME` (`test_staging_container.py:261-263`).

Source: docs/audit/2026-12-27/files/c001.md
