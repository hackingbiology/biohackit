# [review] Demo dataset and its checker are outside the build context

Labels: review
Parent: #401

Part of #401

Finding `c001-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** gap / medium. Known and planned: `openspec/changes/x05-product-walkthrough/tasks.md:27` (b3b: "the dataset and `tools/demo/` reachable in the container"), `:26` (b3a2: dataset not committed yet).
- **Evidence:** `.dockerignore:3-5` (only `backend/` and `frontend/` are sent); `Dockerfile:40`;
  `backend/demo/management/commands/load_demo.py:22` (default `data/demo/personas.json`, relative to the working directory, which is `/app/backend` — `Dockerfile:34`);
  `backend/demo/load.py:83-88` (loads `<BASE_DIR>/../tools/demo/check_dataset.py`, i.e. `/app/tools/demo/check_dataset.py`; a missing file raises `FileNotFoundError`, which is not a `LoadError`, so the command ends in a traceback);
  `backend/terminology/loinc_importer.py:40` (default LOINC folder `<BASE_DIR>/../data/vendor/loinc` = `/app/data/vendor/loinc`: not in the image and not under `/data`);
  `docs/STAGING.md:5-6`, `:22-24` (staging is "demo data only", but the seed creates one account and no data).
- **Why it matters:** the product rule is that every feature is shown by coherent demo data; the only instance built from this file shows none.
  With the current file even a hand-mounted dataset cannot be loaded (`load_demo --personas /data/personas.json` fails on the missing checker script).
  When b3b adds `load_demo` to the start command, the image, `.dockerignore`, the comment at `.dockerignore:1` and the list in `test_staging_container.py:365-387` all have to change together.
- **Suggested fix:** decide the in-image location now: `!data/demo` and `!tools/demo` in `.dockerignore`, `COPY data/demo /app/data/demo` and `COPY tools/demo /app/tools/demo`,
  and make the `load_demo` default absolute from `BASE_DIR.parent` (as `loinc_importer.py:40` does). Add both paths to the "is in the build context" test.
  For LOINC, document "mount the release under `/data` and pass the path" (the release is user-supplied and must stay out of the image).

Source: docs/audit/2026-12-27/files/c001.md
