# [review] Takedown list: a public list of objectors, effective only on the next build, keyed by pseudonym only

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium (the list is empty today: `backend/demo/removals.txt:1-4` holds only comments).

**Evidence**
- The list is a committed text file, "One forum pseudonym per line, exactly as published" (`backend/demo/removals.txt:1`), in a public repository. A person who objects is therefore named, permanently, in the file and its history, next to the earlier dataset versions that still hold their values.
- It acts at build time only: extraction skips the pseudonym (`backend/demo/extract.py:418-420`, `:440-442`), the persona builder filters again (`backend/demo/personas.py:35-37`, `:186-195`), the check fails if the name is still in `data/demo/` (`tools/demo/check_dataset.py:178-184`).
- The procedure stops at "Commit the rebuilt file together with `removals.txt`" and adds "The raw snapshots stay" (`docs/DEMO-DATA.md:144-155`). Nothing covers rows already loaded in a running demo database (`backend/demo/models.py:52-55`), earlier commits and clones of the dataset, or the raw snapshots, which still hold the full posts.
- Matching is on the exact pseudonym (`backend/demo/extract.py:100-105`). It does not cover a forum account that was renamed after the crawl, a request to remove one post, or the same person on a second site. The three places that compare names fold case differently (`backend/demo/extract.py:105` lower-case; `backend/demo/personas.py:36` casefold; `tools/demo/check_dataset.py:161-162` normalisation plus casefold); the final check is the strictest, so a mismatch fails the build rather than leaking, but the rule should be one function.
- No contact address, response time or private log of requests is defined anywhere in the repository.

**Why it matters**
An objection must take the data out of every place the controller holds it, and must not create a new public record about the person. A public "removals" file does the opposite of what the person asked.

**Suggested fix**
1. Keep the list outside the repository (operator configuration), or store keyed hashes of a stable identifier (the site plus the forum's own user id, if the snapshot carries one; the snapshots were not opened in this review).
2. Define the procedure end to end: rebuild, reload every demo instance, delete or redact the person's posts in the raw snapshots, and, if an attributed dataset was ever committed, state what happens to history and forks.
3. Publish how to ask (address, what is needed, response time) on the demo banner or page.
4. One shared matching function, with removal by post URL as well as by person.
5. F9 fix 1 removes most of the need for this list.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
