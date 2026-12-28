# [review] The specification source of truth is fragmented

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F24` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `openspec/README.md:11` names `specs/<capability>/spec.md` as the source of truth, but
  requirements that are implemented exist only in change folders: "Intake cadence is typed", "A
  protocol version is immutable", "Substance codes are stored as cited code strings" and
  "Adherence states have one stored name each" are found under `openspec/changes/` and not under
  `openspec/specs/`. Thirteen change folders with 32 delta files have not been merged into the
  main specs; one change is archived (`openspec/changes/archive/`). Several capabilities have
  deltas from two or three changes (for example `biomarkers-and-labs` from m02, s01 and x01), and
  eight exist only as deltas (for example `self-contained-runtime`,
  `terminology-reference-data`). Unmerged deltas contradict each other: the only architecture
  spec still requires PostgreSQL with a TimescaleDB hypertable and "No session cookies for the
  API" (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:30-31`, `:62-63`,
  `:75-76`), while x04 dropped TimescaleDB (`docs/ROADMAP.md:21`) and every page authenticates
  with the session cookie (`frontend/src/lib/protocols.ts:8`).
- Why it matters: the M05-M13 specifications will be written on top; a reader, or an agent, has
  to assemble the effective requirements of a capability from several folders, and the
  cross-cutting domain model has silently gone stale (F2).
- Suggested fix: merge the deltas of finished task groups into the main specs before x05 TG-c
  starts, and keep architecture decisions (F1-F9) as requirements of a cross-cutting capability.

Source: docs/audit/2026-12-27/cross/architecture.md
