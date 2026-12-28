# [review] Logs and operational copies hold e-mail addresses, sign-in codes and an age, with no retention rule

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low.

**Evidence**
- Default mail backend: one file per message, kept for ever, under `<data dir>/mail` (`backend/biohackit/settings.py:28`, `:40-46`; `backend/biohackit/dboptions.py:42-47`). Good: the folder is owner-only.
- Staging: the console backend writes address and code to the container log (`docker-compose.staging.yml:23`; `docs/STAGING.md:28-34`).
- The PhenoAge route says "nothing is stored" (`backend/core/views.py:453-455`) but takes the person's age in the query string (`backend/core/views.py:441-450`), so the age travels in the URL with the report id and is recorded by any server or proxy that logs request lines (which servers do so in a given deployment was not checked).
- There is no logging configuration and no retention statement (`backend/biohackit/settings.py` has no `LOGGING`).
- Finished jobs and their error text (up to 2000 characters of an exception message) are kept with no purge (`backend/jobs/models.py:28-39`; `backend/jobs/worker.py:26`, `:88-98`). The registry asks for small payloads, "identifiers, not the data itself" (`backend/jobs/registry.py:7-9`), which is the right rule; nothing enforces it.
- Good: the import code and the get-based reader log nothing (`backend/core/getbased_import.py:2-7`); the only `logger` calls in the backend are in the jobs worker; the frontend writes nothing to the console and keeps only an install-prompt flag in local storage (`frontend/src/components/InstallPrompt.tsx:20`, `:28`).

**Why it matters**
Logs are where personal data outlive the record they came from. They are also the copies that erasure (F5) does not reach.

**Suggested fix**
1. Delete a mail file once its code is used or after a fixed number of days. On a host that listens beyond the local machine, require a real mail service.
2. Send the age in a request body, or read it from the stored profile once that exists.
3. Add a logging configuration with a retention period and the rule "no health values and no e-mail addresses in logs".
4. Purge finished jobs after a fixed period.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
