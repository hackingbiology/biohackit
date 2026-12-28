# [review] Forum content: crawled before the terms were recorded; the planned dataset keeps pseudonyms and post addresses

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium (nothing from the crawl is committed yet: `docs/DEMO-DATA.md:8-13`)
- **Evidence:**
  - `openspec/changes/x05-product-walkthrough/tasks.md:6`: task a1 (robots.txt and terms of use of both sites, "what may be stored", to be recorded in `docs/analysis/crawl-sources.md`) is unchecked, and that file does not exist (`docs/analysis/` holds `competitive-landscape.html` and `loinc-import-sqlite.md` only).
  - `docs/QUESTIONS.md:632`: default "each new source needs its terms checked first". `docs/QUESTIONS.md:639`: decision to proceed "regardless of what their terms say"; the owners' agreement is reported in that one sentence and nowhere else.
  - The crawl ran on 2026-12-09 and 2026-12-10 (`docs/DEMO-DATA.md:54-55`; 117 snapshots, `docs/QUESTIONS.md:667`).
  - `docs/QUESTIONS.md:641`: demo records keep the forum pseudonym and the post address as attribution. The model stores them per value (`backend/demo/models.py:52-56`); a takedown list exists (`docs/DEMO-DATA.md:144-153`, `backend/demo/removals.txt:1-4`).
  - The crawler's agent string carries no project name and no contact, by requirement (`tools/crawl/crawl.py:26`; `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:110`). In its favour: it reads robots.txt before every fetch, never follows a redirect unchecked and waits between requests (`tools/crawl/README.md:11-12`), and the raw snapshots are git-ignored (`tools/crawl/README.md:14`).
- **Why it matters:**
  - Whether posts may be copied and republished depends on each site's terms and on the people who wrote them. An oral agreement with a site owner is not evidence, and it cannot give away the authors' rights.
  - When `data/demo/personas.json` is committed, it is published under the repository licence, on staging and in every clone, with pseudonyms and addresses. It cannot be recalled.
  - A crawler that does not say who runs it gives site operators and posters no way to object. This contradicts both "polite" and "the owners agreed".
- **Suggested fix:** finish task a1 before task b3a2 (commit of the dataset). Record the terms and robots.txt status of both sites with fetch dates. Get the owners' agreement in writing and keep a redacted reference in the repository. Write a licence statement for the derived dataset that says the posts remain their authors'. Publish distributions without pseudonym and address unless there is written consent. Put a contact address of the project in the agent string. Set a retention limit for the raw snapshots. The personal-data side is outside this review.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
