# [review] WhiteNoise is configured through a Django setting that the installed Django no longer reads

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:** `backend/biohackit/settings.py:287` sets `STATICFILES_STORAGE`. The locked Django is 5.2.20 (`backend/uv.lock:485-486`); its `django/conf/global_settings.py` has only `STORAGES` with the plain `StaticFilesStorage` as default, and no code path reads `STATICFILES_STORAGE` (build host, `backend/.venv/lib/python3.12/site-packages/django/conf/global_settings.py:278-285`). The settings file defines no `STORAGES`. `Dockerfile:51-52` runs `collectstatic`.
- **Why it matters:** the compressed, hashed static files that the setting asks for are not produced, and nothing fails. The manifest range `Django>=5.0,<6.0` (`backend/pyproject.toml:10`) allowed the upgrade that removed the setting.
- **Suggested fix:** replace the line with `STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}, ...}` and add a test that reads the effective storage class.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
