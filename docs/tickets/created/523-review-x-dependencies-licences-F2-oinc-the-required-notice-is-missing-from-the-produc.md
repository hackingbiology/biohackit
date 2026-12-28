# [review] LOINC: the required notice is missing from the product, and the importer drops the third-party copyright notices

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** medium today (the public staging image cannot contain LOINC: `.dockerignore:3-5` sends only `backend/` and `frontend/`, and `docker-compose.staging.yml:12-15` does not import it). It becomes blocking before any instance with LOINC loaded is reachable by other people and before the desktop package ships.
- **Evidence:**
  - The licence (build host, git-ignored): `data/vendor/loinc/LoincLicense_5.8.txt:175-203`. A product that incorporates portions of LOINC must include a fixed notice ("This material contains content from LOINC (http://loinc.org). ..."), and for an online resource "this notice must be available in the license or terms of use". Lines `:204-208`: the product must comply with the third-party copyright terms, or the third-party content must be deleted. Lines `:331-334`: for terms with third-party copyright, "the copyright notice contained in the EXTERNAL_COPYRIGHT_NOTICE field must be included in addition to the LOINC copyright notice".
  - The decision already taken: `docs/QUESTIONS.md:558` (the notice text "is stored with the `terminology.Source`"; a non-empty `EXTERNAL_COPYRIGHT_NOTICE` "SHALL travel with the exported term").
  - The code: `backend/terminology/models.py:15-20` (`Source.licence` is at most 200 characters; there is no notice field). `backend/terminology/loinc_importer.py:43-46` stores a paraphrase with an internal question number ("LOINC licence 5.8 (verified, Q10): free use and distribution with the notice (s9, s10); ..."), not the notice. `backend/terminology/loinc_importer.py:48-60` lists the columns read from `Loinc.csv`: `EXTERNAL_COPYRIGHT_NOTICE` and `EXTERNAL_COPYRIGHT_LINK` are not among them, and `backend/terminology/models.py:198-218` has no field for them. `backend/terminology/loinc_importer.py:96-105`: the answer file is read without `ExtCodeSystemCopyrightNotice`.
  - The API returns that paraphrase as `source.licence` with every search result (`backend/terminology/serializers.py:23-44`, `docs/api-terminology.md:11`).
  - The interface: no text in `frontend/src` contains "Regenstrief" or "loinc.org" (text search), and the app has no terms, about or notices page (no such folder under `frontend/src/app/`; the section menu is `frontend/src/lib/i18n.ts:2106-2121`).
  - Size of the gap (build host): the header of `data/vendor/loinc/LoincTable/Loinc.csv` has both copyright columns (positions 24 and 34), and about 7,500 of its 112,405 rows contain "copyright" or "©" (whole-row text count, so approximate).
  - The same licence file says that the Part file and the Answer file, both imported (`backend/terminology/loinc_importer.py:79-105`), include SNOMED CT and RadLex content under separate terms (`data/vendor/loinc/LoincLicense_5.8.txt:345-394`, build host). The importer reads a subset of columns; no document records a check that these columns are free of that content, although the project decided not to bundle SNOMED (`openspec/changes/m01-terminology-reference-data/proposal.md:34`).
- **Why it matters:** the permission to use LOINC is conditional on the notice and on carrying or deleting third-party content. Every operator who runs `import_loinc` inherits the gap, because the software gives them no notice to show.
- **Suggested fix:**
  1. Add a text field for the notice to `Source` (or a table of notices per source), filled by the importer with the exact text of section 10 of the licence file that came with the release, plus the release version.
  2. Import `EXTERNAL_COPYRIGHT_NOTICE` and `EXTERNAL_COPYRIGHT_LINK`, return them with each term, and show them wherever a term name is shown. Until then, skip the rows where the field is not empty (the licence allows deleting records and names deletion as the alternative: `data/vendor/loinc/LoincLicense_5.8.txt:64-65`, `:204-208`, build host).
  3. Add a "Notices" page in the app (see F7) that prints the notice of every loaded source, and return the notice once per API response instead of the paraphrase.
  4. Record, in `docs/ecosystem/m01-terminology.md`, which columns of the Part and Answer files are imported and why attributions A, B, C and E of the licence file do or do not apply. Record in the same place why the columns left out are not needed "to preserve the meaning of the contents and relationships between records" (`data/vendor/loinc/LoincLicense_5.8.txt:232-234`, build host); for example the answer file is read without its "externally defined" columns (`backend/terminology/loinc_importer.py:98-105`).
  5. Keep the rule that LOINC names in Italian and Chinese come only from the official variant files (`backend/terminology/loinc_importer.py:67-77`): section 12 of the licence (`data/vendor/loinc/LoincLicense_5.8.txt:242-268`, build host) makes any other translation a notifiable derivative work, so AI narration must not translate LOINC names.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
