# [X05] b3 part 2: staging runs in demo mode with load_demo
Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent:

Goal: the staging compose starts in demo mode and loads the committed demo dataset with `load_demo`.
Findings to address (Q1398): the staging `.env` has only `SECRET_KEY`, so `BIOHACKIT_DEMO_PASSWORD` is empty and `load_demo` skips; the backend image context is `./backend`, so `data/demo` and `tools/demo/check_dataset.py` are not in the image; the staging volume may hold non-demo users; a migrated database has no `Biomarker` or `Unit` row, so every series would be skipped as `no-biomarker`.
Depends on: x05 b3a2 (a committed dataset).
Spec refs: x05-product-walkthrough b3b; requirements "Demo dataset is loaded into demo users", "Demo data are marked and isolated".
Acceptance: staging shows `/demo` with the three personas and their lab series; `load_demo` reports 3 users and no skipped series; a database with a non-demo user is refused.
