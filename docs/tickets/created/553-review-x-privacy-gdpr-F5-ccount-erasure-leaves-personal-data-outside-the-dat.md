# [review] Account erasure leaves personal data outside the database cascade, has no page, and its notice is incomplete

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- Erasure is one call, `request.user.delete()`, inside a transaction: `backend/accounts/views.py:202-203`. By reading the models, every table with a foreign key to the user is removed by cascade, and retained lab files are deleted after commit (`backend/core/models.py:277-285`). That part is sound.
- What the cascade does not reach:
  - **Mail files.** By default every sign-in code and confirmation is written as a file under `<data dir>/mail` (`backend/biohackit/settings.py:28`, `:40-46`; `backend/biohackit/dboptions.py:42-47`; `docs/services.md:5-7`). Each file holds the recipient address. Nothing deletes them, on erasure or ever.
  - **Console mail on staging.** The same messages go to the container log (`docker-compose.staging.yml:23`; `docs/STAGING.md:28-34`).
  - **Admin log.** When staff change a user or profile in the admin, Django's admin log keeps the object's text form. For a user that is the e-mail address (`backend/accounts/models.py:52-53`; `backend/accounts/admin.py:8-23`). The log row belongs to the staff member, so it survives the erased person.
  - **Sessions and tokens.** The view does not sign the session out (`backend/accounts/views.py:185-204`); refresh tokens are not revoked (known as Q1603, `docs/QUESTIONS.md:730`).
  - **Review queue.** A substance name the user typed that did not resolve is kept in a staff queue with no link to the user and is "never dropped" (`backend/substances/models.py:132-144`; `backend/substances/synonyms.py:120-133`).
  - **Backups.** "Backup is a copy of the directory" (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:59-61`). No rule says how long a backup lives or how an erased person leaves it.
  - **Files, if a deletion fails.** Each retained file is deleted by its own after-commit callback with no error handling (`backend/core/models.py:277-285`). In Django, when one after-commit callback raises, the later ones of the same transaction do not run. The rows are already gone at that point, so the remaining files stay on disk with nothing pointing to them, and no command sweeps orphaned files.
- The notice shown before erasure lists four things: "account and profile", "lab reports and results", "measurements", "retained original lab files" (`backend/accounts/views.py:171-183`). It does not mention protocols and their published view, intake, therapy, nutrition and exercise logs, products or sign-in links (all deleted), nor copies other users made by forking a published protocol (kept, lineage link removed: `backend/protocols/models.py:97-110`; Q136, `docs/QUESTIONS.md:362`), nor backups and mail files.
- There is no erasure page; the task says "the UI remain[s]" (`openspec/changes/s01-spec-discovery/tasks.md:16-17`). Erasing is possible only for someone who can call the API by hand.
- The research-retention choice is offered and refused (`backend/accounts/views.py:151-160`, `:197-201`). When it is built it needs an answer to a question the spec does not ask: after the account is gone, how does the person withdraw that consent?

**Why it matters**
"Diritto all'export e alla cancellazione implementati davvero" (the right to export and to erasure, really implemented) is the project's own bar (`docs/hackingbiology-project-spec.md:264`). An e-mail address that stays in mail files, logs and an admin log is still personal data of someone who asked to be forgotten, and a notice that is silent about it is not accurate.

**Suggested fix**
1. In the erase transaction: sign out and delete the user's sessions; revoke tokens; delete mail files addressed to the user; blank the admin-log text for the erased objects. Delete files in one callback that catches and records each failure, and add a command that lists files with no row.
2. Give mail files a short life in any case (delete after the code is used or after a fixed number of days).
3. Complete the `deletes` list, and add a `kept` list: forks by others, backups until they rotate (state the period), anything detached such as review-queue text.
4. Build the erasure page in settings.
5. Before building "keep for research", specify how consent is withdrawn after the account is gone (for example a one-time code given at erasure).

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
