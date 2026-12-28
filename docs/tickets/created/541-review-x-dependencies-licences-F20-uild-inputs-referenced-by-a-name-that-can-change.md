# [review] Build inputs referenced by a name that can change

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F20` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium (see the private note, S2)
- **Evidence:** `Dockerfile:32` and `backend/Dockerfile:8` (`ghcr.io/astral-sh/uv:latest`); `Dockerfile:10`, `:30` (base images by tag); `.github/workflows/ci.yml:17`, `:22`, `:106`, `:111` and `.github/workflows/tickets.yml:17` (actions by major tag); `tools/semgrep/semgrep_gate.py:23-26` (rule sets fetched at scan time).
- **Why it matters:** two builds of the same commit can differ, and the verdict of a gate can change without a commit.
- **Suggested fix:** pin by version and digest (or commit), and let a scheduled job propose the updates.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
