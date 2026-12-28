# [review] Image carries no licence text and no provenance labels

Labels: review
Parent: #401

Part of #401

Finding `c001-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** gap / low.
- **Evidence:** `.dockerignore:3-5` (the root `LICENSE` is not sent); `Dockerfile` has no `LABEL` and no `COPY` of a licence file; there is no licence file under `backend/` or `frontend/`;
  `Dockerfile:41` (the user interface is present only in built form).
- **Why it matters:** the project is AGPL-3.0-or-later and the image is a form it plans to hand out (`openspec/changes/x04-self-contained-runtime/proposal.md:18`).
  Someone who receives the image gets neither the licence text nor a pointer to the corresponding source, and a running instance cannot say which commit it was built from.
  Third-party notices of the libraries bundled into the exported JavaScript were not checked (no build output here).
- **Suggested fix:** `!LICENSE` in `.dockerignore`, `COPY LICENSE /app/LICENSE`, static labels (`org.opencontainers.image.licenses`, `.source`, `.title`),
  and the commit as `--label org.opencontainers.image.revision=...` at build time (a label needs no `ARG`, so `test_staging_container.py:328` stays valid). Show the version or commit somewhere in the interface or API.

Source: docs/audit/2026-12-27/files/c001.md
