# [M03] TG-f part 3: public protocol library pages

Labels: autodev, feature
Milestone: M03 Interventions catalog and protocols
Parent: unknown

Goal: a static `/library` page where anyone browses the published protocols (title, curated or community origin, medical or research level, published version), and a static `/library/protocol?id=<id>` page that shows one (goals, cycles, public interventions and measures, forked-from lineage); a signed-in user copies it into their own protocols, a signed-out visitor is offered the sign-in link. Closes one of the gaps of review #409 (the public endpoints had no page). Refs #409, #556.

Spec refs: openspec/changes/m03-interventions-protocols, requirement "Public protocol library pages"; openspec/specs/protocols "Protocol level classification (medical | research)", scenario "Research-level protocol is labelled".

Acceptance:
- the five new scenarios and `protocols::research-level-protocol-is-labelled` are each covered by a test with a `scenario:` comment;
- the pages call only `GET /api/public/protocols/`, `GET /api/public/protocols/<id>/` (no credentials) and `POST /api/protocols/<id>/fork/`; no backend change;
- the mobile gate passes for `/library` and `/library/protocol` at 320, 375 and 768 px, and `e2e/library.spec.ts` reports no axe finding on the detail;
- open questions Q2545-Q2549 (detail address, failed session check, `state` left out, level wording, no demo data).
