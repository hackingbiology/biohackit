# [review] Uploads do not follow the data directory in the image

Labels: review
Parent: #401

Part of #401

Finding `c001-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** spec-drift / medium.
- **Evidence:** `Dockerfile:46-47`; `cli.py:88-95` (`--data-dir` sets `BIOHACKIT_DATA_DIR`, then `env.setdefault("PRIVATE_MEDIA_ROOT", ...)`: an existing value wins);
  `backend/tests/test_cli_serve.py:333-347` (an explicit `PRIVATE_MEDIA_ROOT` is kept); `settings.py:291` (the default for `manage.py` is `backend/private_media`);
  `test_staging_container.py:197-198` (pins the `ENV`); `docs/QUESTIONS.md:591` (Q1425);
  `spec.md:4` ("SHALL use the data directory given by `--data-dir` ... Unless `PRIVATE_MEDIA_ROOT` is configured, ... the `private_media` folder of the data directory")
  and `spec.md:53` ("under one data directory, configurable by one setting").
- **Failure scenario:** an operator runs the image with another data folder, in either supported way: `-e BIOHACKIT_DATA_DIR=/srv/biohackit -v <host folder>:/srv/biohackit`, or the same with `serve --data-dir`.
  Database, secret key and mail files go to the mounted folder. Retained lab-report originals (`backend/core/models.py:216-218`) still go to `/data/private_media`, which is now the anonymous volume created by `Dockerfile:54`.
  A backup of "the data directory" (`spec.md:59-61`) lacks the originals, and recreating the container for an upgrade drops them while the report rows still point to the files. Nothing warns.
- **Root cause:** the upload default lives in two places with two answers (`settings.py:291` vs `cli.py:95`); the image papers over it with a third.
- **Suggested fix:** derive the default once, in `settings.py`, from the data directory (`default_data_dir(...) / "private_media"`), so `serve` and `manage.py` agree;
  then delete `Dockerfile:47` and the special case at `cli.py:95`, and change the assertion at `test_staging_container.py:198` to "the image does not set `PRIVATE_MEDIA_ROOT`".
  Until then, say in `docs/STAGING.md` that both variables must be changed together.

Source: docs/audit/2026-12-27/files/c001.md
