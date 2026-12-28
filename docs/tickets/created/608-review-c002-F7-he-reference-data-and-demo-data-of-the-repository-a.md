# [review] The reference data and demo data of the repository are out of reach of the container

Labels: review
Parent: #401

Part of #401

Finding `c002-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap
- Severity: low
- Evidence:
  - `docker-compose.yml:21,33` — the build context and the only mount are `./backend`.
    `backend/Dockerfile:10,17` — the code lives directly in `/app`.
  - `backend/terminology/loinc_importer.py:40` — the default folder of the LOINC release is
    `Path(settings.BASE_DIR).parent / "data" / "vendor" / "loinc"`. With `BASE_DIR` = `/app` this is
    `/data/vendor/loinc`, which nothing provides.
  - `backend/demo/management/commands/load_demo.py:22` — the demo personas default to
    `data/demo/personas.json`, relative to the working directory `/app`.
  - The same limit is recorded for the staging image only:
    `openspec/changes/x05-product-walkthrough/tasks.md:27`,
    `docs/tickets/created/297-x05-b3b-staging-demo-mode-compose.md:7`.
- Why it matters: the project's rule is that every feature is shown by coherent demo data. In this
  container `import_loinc` and `load_demo` cannot find their input with their default arguments.
  The only host folder the container sees is `backend/`; a LOINC release copied there to work around
  this would be copied into the next image by `COPY . .` (`backend/Dockerfile:17`), although the
  release must be obtained by each user (`backend/terminology/loinc_importer.py:115-121`) and
  `data/vendor/` is kept out of git (`.gitignore:38`). (The demo dataset itself is not committed yet:
  `openspec/changes/x05-product-walkthrough/tasks.md:25-26`.)
- Suggested fix: build from the repository root with the code in `/app/backend`, as the root image
  does (`Dockerfile:34`), and mount `./data` read-only at `/app/data` in the development compose
  file. Or delete the file with e2 part 2 and solve it once for the single image (x05 b3b).

Source: docs/audit/2026-12-27/files/c002.md
