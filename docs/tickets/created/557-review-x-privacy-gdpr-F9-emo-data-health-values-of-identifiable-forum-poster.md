# [review] Demo data: health values of identifiable forum posters re-published with pseudonym and post URL; no lawful-basis record; attribution not shown; banner says "not real measurements"

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High by design; latent today because no dataset is committed (`docs/DEMO-DATA.md:8-13`).

**Evidence**
- The first default recognised the problem: "Lab values and therapies posted publicly are health data of identifiable people (GDPR art. 9; public does not mean free to re-publish)" and kept identities out of the dataset (Q843, `docs/QUESTIONS.md:631`, confirmed at `:634`).
- It was reversed three days later: "Demo records keep the forum pseudonym and post URL as attribution ... a takedown list removes a pseudonym on request" (`docs/QUESTIONS.md:641`), now a requirement (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:21-30`, `:40-49`).
- The pipeline implements it: each record carries pseudonym, site, post URL and post date (`backend/demo/extract.py:356-376`, `:379-406`); a persona prefers the real series of one poster (`backend/demo/personas.py:92-102`, `:117-122`); the loader stores the pseudonym and URL per value (`backend/demo/load.py:215-228`; `backend/demo/models.py:25-57`).
- The dataset is meant to be committed to the repository (`docs/DEMO-DATA.md:135-137`; task b3a2, `openspec/changes/x05-product-walkthrough/tasks.md:26`). The repository is public by design ("ADRs and specs are public from day one (this repository)", `docs/foundation.md:32`) and its licence allows redistribution, so a committed file cannot be recalled.
- The terms-of-use analysis is not done: task a1 is unchecked (`openspec/changes/x05-product-walkthrough/tasks.md:6`) and the file it should produce, `docs/analysis/crawl-sources.md`, does not exist. The instruction was to "proceed ... regardless of what their terms say" (`docs/QUESTIONS.md:639`). The real crawl has already run: 117 snapshots, 1121 posts (`docs/DEMO-DATA.md:24-27`; `docs/QUESTIONS.md:667`).
- The site owners' agreement is cited (`docs/QUESTIONS.md:639`); the posters themselves are not asked or told. No balancing test, no record of why the special-category rule allows it, no notice to the posters is in the repository.
- Raw snapshots are kept with no end date and no access rule (`docs/QUESTIONS.md:634`, `:641`; `docs/DEMO-DATA.md:155`).
- The crawler names no operator and no contact in its user agent (`tools/crawl/crawl.py:26`), so neither the site staff nor a poster can find out who collected the posts.
- The spec's own condition for keeping the pseudonym is not met in code: it "SHALL show them as attribution wherever the record is displayed" (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:22`). No view reads `DemoProvenance` (it appears only in `backend/demo/models.py`, `backend/demo/load.py` and migrations) and no frontend file mentions it. A real poster's series would be shown as the persona's own typed report (`backend/demo/load.py:265-283`).
- The banner on every demo page says the data "are examples, not real measurements" (`frontend/src/lib/i18n.ts:90-91`). With attributed series loaded that sentence is false.
- Attribution at corpus level is also not yet right: the dataset would credit a source that gave no value. The repository already says this must be fixed before a dataset is committed (`docs/DEMO-DATA.md:45-52`).
- The recogniser is context-free: any whole line of the form analyte, number, unit in a post is taken as the poster's own value (`backend/demo/extract.py:431-450`). Quoted text is skipped (`backend/demo/extract.py:72-73`), but a value the poster reports for a relative, or copies from a paper, would be attributed to the poster. The post date is stored as the collection time (`backend/demo/load.py:267-275`).
- "Sampled" values are not always synthetic. A distribution needs one value only (`backend/demo/distributions.py:36-45`; `tools/demo/check_dataset.py:41-42`; `backend/demo/personas.py:40-53`). With one contributor the sampled value *is* that person's value (`backend/demo/personas.py:56-61`, `:123-131`), shown without attribution; the minimum and maximum are always real values. The distributions file also lists the contributing post URLs (`backend/demo/distributions.py:44`).

**Why it matters**
- A forum pseudonym with a link to the post is an identifier. Lab values and drug doses tied to it are health data. That the posts are public may lift the Art. 9 prohibition ("manifestly made public by the data subject"), but a legal basis under Art. 6, a notice to the people concerned (Art. 14) and a working right to object (Art. 21) are still needed, and the purpose here (making a product demo look real) is far from the purpose of the post.
- A demo does not need real identities. The first default delivered the same screens with none of this risk.
- Attaching a wrong value to a named person, in a public repository, is an accuracy problem that cannot be undone.

**Suggested fix** (in order of preference)
1. Return to the first Q843 default before any dataset is committed: no pseudonym and no post URL in `data/demo/`; provenance at corpus level only; all persona values sampled from distributions with a declared minimum number of distinct posters; drop `post_urls` from the distributions file.
2. If attribution is kept: write the balancing test and the Art. 9 reasoning down; finish task a1; get the forum operator's agreement in writing; announce it to the posters (a pinned forum thread) with an opt-out period before the first load; never commit the attributed file (load it from a private path); build the attribution display the spec requires; correct the banner; give raw snapshots a retention period and restricted access.
3. Wherever a single poster's values are used as such, require a check that the line is about the poster, and store the post date as "posted on", not as the sample time.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
