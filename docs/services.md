# Optional services (x04 d3)

Spec: `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md`, requirement "No external service is required to run". Code: `backend/core/services_status.py`, `backend/biohackit/settings.py`. Tests: `backend/tests/test_optional_services.py`.

## Where e-mail goes by default

With no `EMAIL_BACKEND` set, Django's file backend is used: each message (sign-up confirmation, sign-in code) is written as one file under `<data dir>/mail`. The folder is created owner-only (mode 0700); the data directory is `BIOHACKIT_DATA_DIR` or the per-OS default. Open the newest file to read the code. Setting `EMAIL_BACKEND` (for example the console backend on staging, or the SMTP backend plus the usual `EMAIL_HOST*` variables) replaces the default unchanged.

## `GET /api/services/`

Signed-in users only (401 otherwise). Read-only. Returns `{"email": "file|console|smtp|other", "ai": "not_configured", "ocr": "not_configured"}`. It never returns hosts, keys or paths. AI and OCR are always "not configured" until such features exist in the backend.

The `/settings` page shows the same three lines in plain words (IT and ZH fall back to EN).
