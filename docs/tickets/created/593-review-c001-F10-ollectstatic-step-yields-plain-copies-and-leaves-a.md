# [review] collectstatic step yields plain copies and leaves a stray folder

Labels: review
Parent: #401

Part of #401

Finding `c001-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** spec-drift (code differs from stated intent) / low.
- **Evidence:** `Dockerfile:49-52`; `settings.py:285-287` (`STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"`);
  `backend/uv.lock:485-486` (Django 5.2.20). Django removed the `STATICFILES_STORAGE` setting in 5.1; the installed 5.2.20 under `backend/.venv` has no reader for it and defaults `STORAGES["staticfiles"]` to the plain storage (checked in the installed package, which is not a repository file).
  `settings.py:43-46` and `:113-120` with `dboptions.py:35-47`, `:58`: importing settings creates `<data dir>` (for the SQLite entry) and `<data dir>/mail` (default mail backend), here `/tmp/collectstatic` and `/tmp/collectstatic/mail`, which stay in the image layer.
  `test_staging.py:39` checks the step with a substring that a comment line also satisfies.
- **Why it matters:** the admin and API-browser assets are served without content hashes and without compression, with WhiteNoise's short default cache lifetime; harmless today.
  The trap is later: when someone corrects the setting to `STORAGES`, the manifest storage makes this build step mandatory and a missing manifest entry becomes a 500 on `/admin/` — which no test would see (F1) and no log would show (F7).
- **Suggested fix:** in `settings.py` replace the dead line with `STORAGES = {"default": ..., "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}}`;
  in the Dockerfile end the step with `&& rm -rf /tmp/collectstatic`; assert the parsed `RUN` instruction instead of a substring.

Source: docs/audit/2026-12-27/files/c001.md
