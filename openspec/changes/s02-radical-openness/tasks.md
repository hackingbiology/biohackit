# S02 tasks (all core)

- [ ] t1 Backend: remove `withheld` (model, migration, `publication.py`, `forking.py`, `withheld_items` in the views; an unknown key is a 400). Existing publications lose their withheld list. M03 contract, `docs/api-protocols.md` and the M03 delta say the same. Scenarios: `protocols::no-item-can-be-hidden`. Done when: no source file holds the word "withheld" except migrations.
- [ ] t2 Page: remove the fieldset "Keep these items private" and its strings. With t1, in the same commit.
- [ ] t3 Acceptance at onboarding: the page, the stored time and text version, `is_public(user)`, the refusal to store personal data without it, revocation in the settings with export and erasure offered. Scenarios: `accounts-and-profiles::onboarding-consent-is-recorded`, `accounts-and-profiles::nothing-is-recorded-before-the-acceptance`, `accounts-and-profiles::revocation-withdraws-the-item`. Done when: every route that writes a personal datum answers 403 with one code to a person who has not accepted.
- [ ] t4 Leaving `Draft` publishes; each new version is the public one; publish and unpublish routes and forms removed. After t1. Scenario: `protocols::leaving-draft-makes-the-protocol-public`.
- [ ] t5 The page that explains why everything is public, linked from the acceptance. After t3.
