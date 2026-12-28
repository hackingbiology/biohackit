# [review] Erasure tests cover the lab tree only; latent cascade side effects on other users

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low.

**Evidence**
- The erasure test creates a profile, lab reports, results, measurements and one retained file, and checks those (`backend/tests/test_account_erasure.py:113-146`). It creates no protocol, version, publication, intake event, therapy, nutrition or exercise row, product, extraction or sign-in link.
- The untested part is where the delicate rules are: models whose `delete()` raises on purpose (`backend/protocols/models.py:15-47`) and `RESTRICT` relations (`backend/protocols/models.py:162-164`, `:381-383`, `:398-400`). By reading, the cascade passes; nothing proves it, and a later `PROTECT` or `RESTRICT` would turn erasure into a server error without a failing test.
- Some relations delete *another person's* rows when an actor is erased: `IntakeEvent.state_set_by` (`backend/protocols/models.py:223-229`), `TherapySessionEvent.state_set_by` (`:431-437`), `ProtocolVersion.actor` (`:123-125`), `ChangeEvent.actor` (`:145-147`), `IntakeConstraint.created_by` (`:293-295`). Today the actor is always the owner. With managers acting for users (`openspec/specs/management-and-delegation/spec.md:25-39`), erasing a manager would delete the managed user's history.

**Why it matters**
Erasure is the one operation that must never half-work. It is also the one most likely to break quietly as modules are added.

**Suggested fix**
1. A test that builds one row of every model reachable from a user, erases, and asserts that nothing of that user is left and nothing of a second user is touched.
2. Before delegation is built, change the actor relations to `SET_NULL` with a kept label, as was done for reviewers (Q119, `docs/QUESTIONS.md:328`).

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
