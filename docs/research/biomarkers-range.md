# Reference and optimal values

They have their own project since 2026-12-31: **[biomarkers-range](https://github.com/hackingbiology/biomarkers-range)**. Goals, state of the art, inventory of sources, method and catalog are there. Ticket here: [#719](https://github.com/hackingbiology/biohackit/issues/719).

**How this project uses it**
- The version in use is `89b33c8cdeb3b99b4b239fae00783c3580ebd074`. It changes only on purpose, in a commit that says why.
- The file to read is `catalog/catalog.json` at that version:
  `https://raw.githubusercontent.com/hackingbiology/biomarkers-range/89b33c8cdeb3b99b4b239fae00783c3580ebd074/catalog/catalog.json`
- The seed files of ranges and thresholds are written from it by a program, never typed.
- Only rows with the state `reviewed` reach a person. Today there is none.
- Never shown: the voice `commercial`.
