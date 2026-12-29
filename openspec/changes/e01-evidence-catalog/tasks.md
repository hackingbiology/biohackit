# E01 tasks (all core)

Order = dependency. No AI call, no new dependency. No entry, name, code, level or number is typed by an implementer: it comes from the file, or it is absent. The corpus is never committed.

- [x] t1 (Done 2026-12-29.) App `catalog`, tables and constraints (design 2), `Source` row for Evipedia, NOTICE and the previous-work register (CC BY 4.0). Scenarios: `one-permanent-address-per-entry`.
- [x] t2 (Done 2026-12-29.) Import (design 3): fetch or `--dir`, validation, versions, withdrawals, release report, sections, findings, marker rows, citations. After t1. Scenarios: `the-same-file-changes-nothing`, `a-changed-review-keeps-its-old-version`, `a-withdrawn-review-stays-readable`, `a-broken-file-writes-nothing`, `an-unknown-shape-is-kept-whole-and-reported`, `levels-are-those-of-the-source`. Done when: the real file gives as many findings, marker rows and citations as an independent count over the same file.
- [x] t3 (Done 2026-12-29.) `kind` table as a data file, categories and their sentences. After t2. Scenario: `a-kind-is-never-guessed`. Done when: the report lists every entry that is still `unknown`.
- [ ] t4 Substances, codes and names (design 4), resumable, with a polite rate and stored answers. After t3. Scenarios: `a-code-needs-two-names-that-agree`, `a-plant-has-no-compound-code`, `a-shared-name-does-not-resolve`, `a-name-confirmed-by-two-sources-resolves`. M03 TG-h and TG-i are closed by this task.
- [x] t5 (Done 2026-12-29.) API and contract (design 5). After t2. Scenarios: `every-text-carries-its-source`, `one-study-leads-to-every-entry-that-cites-it`.
- [x] t6 (Done 2026-12-29, except the codes, the history and "Add to a protocol": t9.) Pages `/catalog`, category and entry (design 6). After t5. Scenarios: `from-a-category-to-an-entry-and-back`, `a-level-is-readable-without-colour`, `outside-text-cannot-run-code`.
- [x] t7 (Done 2026-12-29.) Pages effects, markers and studies. After t6. Scenarios: `from-an-effect-to-the-interventions`, `from-a-marker-to-the-interventions`.
- [ ] t8 Load on staging, link the substances of the demo personas, scale test of design 7. After t4 and t6. Scenario: `lists-stay-constant-as-the-catalog-grows`. Done when: M05 r1 can start from the marker rows of the personas' substances.
- [ ] t9 On the entry page: codes with their source, the list of stored versions (`/entries/<slug>/versions/`) with the old texts, "Add to a protocol" for a linked substance; `/substances` links each substance to its entry. After t4.
