# [review] No shared visibility and consent model; lab data has no visibility at all

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - Four unrelated mechanisms: two `is_public` flags for one person
    (`backend/accounts/models.py:36`, `:75`), both required by the public profile view
    (`backend/accounts/views.py:136-138`) and neither changeable through the API
    (`backend/accounts/urls.py:8-16`); a `Publication` with positional withheld keys
    (`backend/protocols/models.py:154-167`); a `genomic` flag inside items that is never public
    (`backend/protocols/facets.py:153-161`); an English acknowledgment sentence stored per
    activation (`backend/protocols/services.py:40-43`, `:275-284`).
  - `LabReport` and `LabResult` have no visibility field (`backend/core/models.py:226-249`,
    `:293-334`) and every lab route is owner-only (`backend/core/views.py:352`, `:365`, `:375`,
    `:389`, `:413`). Retained originals are private by construction
    (`backend/core/models.py:216-218`, `backend/biohackit/settings.py:289-291`), while the spec
    makes them public raw by default (`openspec/specs/biomarkers-and-labs/spec.md:118-124`).
  - No page reads public data: the two public protocol routes and the public profile route have no
    caller in `frontend/src`.
- Why it matters: "public by default, per-item withhold" is the product posture
  (`openspec/project.md:19-21`). The public dashboard, the genomics consent gate, agent access
  ("withheld items are never returned", `openspec/specs/agent-access/spec.md:24-30`) and the two
  open-data products with "one boundary"
  (`openspec/specs/analytics-and-open-data/spec.md:25-27`) all need one answer to "is this item
  public?". Adding that per module will give five answers. The discovery change adds a recorded,
  revocable consent to the public-by-default posture and an expiring, password-protected sharing
  link (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-43`,
  `openspec/changes/s01-spec-discovery/specs/dashboards-and-doctor-view/spec.md:37-46`); both
  are further readers of the same rule.
- Suggested fix: one visibility service used by every public read, by the snapshot export and by
  the agent gateway; visibility stored per item by item id (F1), never by position; one consent
  record type (statement id, version, language shown, time, actor) used by activation,
  publication of raw files and genomics.

Source: docs/audit/2026-12-27/cross/architecture.md
