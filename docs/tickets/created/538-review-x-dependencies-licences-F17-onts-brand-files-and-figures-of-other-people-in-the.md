# [review] Fonts, brand files and figures of other people in the repository, without a licence record

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:**
  - The Jost typeface is embedded as three base64 font files in the public pages (`docs/index.html`, three `@font-face` blocks; reused by `whitepaper/build.py:26-34`, `brand/build_kit.py:13-19`, `brand/card/build_card.py:22-26`). No file in the repository records its licence or copyright notice (text search for "Jost" outside the embedded data), and no ecosystem scan lists it.
  - `brand/card/build_card.py:27-37` and `brand/card/README.md:18-20`: the Chinese text of the committed card artwork is drawn as outlines of a proprietary system font of the build machine.
  - `docs/spec-discovery/slides.md:14`, `:50`: the committed deck `docs/slides/hacking-biology-project-presentation.pdf` contains scientific figures taken from external sources.
  - No statement separates the brand files and the documents from the code: the only licence file is `LICENSE` (AGPL), while `docs/foundation.md:17` says the Foundation owns the brand and the trademark.
- **Why it matters:** the licence of the typeface was not verified here; if it is an open font licence, as the reviewer believes, its notice has to travel with the font files. Outlines of a proprietary font and figures of other authors cannot be relicensed by this repository, and a reader will assume that the root licence covers every file.
- **Suggested fix:** add a `NOTICE` section for the fonts with the notice copied from the font's own licence file; use an openly licensed CJK font for the card; record source and permission for each third-party figure or replace it; add a short statement on which licence covers documents and brand files (part of Q16).

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
