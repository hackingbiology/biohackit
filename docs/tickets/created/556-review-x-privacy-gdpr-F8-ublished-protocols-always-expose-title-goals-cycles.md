# [review] Published protocols always expose title, goals, cycles and live state; the publish form does not say so and can make earlier withheld items public

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- Only interventions and measures can be withheld: `backend/protocols/publication.py:17`, `:47-56`.
- The public view always includes `title`, `cycles`, `goals`, `level` and the *live* `state`: `backend/protocols/publication.py:156-176`. This is a recorded default, not a decision (Q135, `docs/QUESTIONS.md:360`), and it is documented (`docs/api-protocols.md:54`).
- Goals and cycle labels are free text (`backend/protocols/facets.py:204-211`, `:231-232`). A goal can name a condition. A cycle has no link to an intervention, so its label is the only place to say which substance it is for; withholding an intervention does not withhold a cycle whose label names it.
- The live state means that a pause or a completion after publication is visible at once, although the content of later versions stays private until the owner publishes again (`backend/protocols/publication.py:1-5`, `:164`).
- The publish form explains withholding of items only: `frontend/src/lib/i18n.ts:1786-1791`. It does not say that title, goals, cycles and state are public, and it shows no preview of the public view.
- The owner cannot see which items are withheld now. The owner's protocol answer carries only `published: true/false` (`backend/protocols/views.py:57-84`), and the page reads nothing else (`frontend/src/lib/protocols.ts:59-60`). When the owner ticks "change which items are kept private", the list starts with every box empty (`frontend/src/components/ProtocolActions.tsx:113`), and what is sent replaces the earlier choice (`frontend/src/components/ProtocolActions.tsx:146`; `frontend/src/lib/i18n.ts:1789-1790`). An owner who only wants to hide one more item, and does not tick the earlier ones again, publishes them. The server-side carry-over is careful (`backend/protocols/publication.py:28-44`); the form undoes that care.
- The genomic rule depends on a flag the owner sets by hand (`backend/protocols/facets.py:153-161`); an unflagged genomic item is published like any other (Q134, `docs/QUESTIONS.md:358`).
- There is no way to report a published protocol, and no moderation policy, although the requirement exists (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:62-71`; `openspec/changes/s01-spec-discovery/tasks.md:27`). Free text can name third parties (a clinician, a clinic).
- In favour of the design: publishing is an explicit act with a mandatory reason (`backend/protocols/publication.py:92-116`), the public view carries no owner identifier, and product details are removed (`backend/protocols/publication.py:18`, `:136-139`).

**Why it matters**
"Withhold" only protects the person if it covers what they think it covers. Someone who ticks an intervention as private and sees it gone from the list will not expect its name to remain in a cycle label.

**Suggested fix**
1. Show the exact public view before the publish button, and name the fields that are always public. Return the current withheld items to the owner, tick them in the form, and list "these items will become public" when a box is cleared.
2. Let goals and cycles be withheld, or attach each cycle to an intervention so it follows that intervention's choice.
3. Decide whether the public state should be the pinned version's state; if it stays live, say so in the form.
4. Add a report link and the policy page before public protocols are indexed.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
