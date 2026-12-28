# [review] Licence overrides: one is stale, one under-declares, nothing detects unused entries

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:**
  - `tools/licence/overrides.toml:5-10`: override for `django-timescaledb` 0.2.13, a package that is no longer locked or installed.
  - `tools/licence/overrides.toml:40-45`: fido2 2.2.1 is recorded as `BSD-2-Clause` only, and `docs/QUESTIONS.md:99` (Q13) asks whether any part is Apache or MPL. The installed package answers it (build host, `backend/.venv/lib/python3.12/site-packages/fido2-2.2.1.dist-info/METADATA:84-99`): the files under `fido2/hid/` are Apache-2.0 and `fido2/public_suffix_list.dat` is MPL-2.0, each with its licence file in the package.
  - `tools/licence/overrides.toml:19-24`: qrcode 8.2 is recorded as `BSD-3-Clause`; its licence file also carries an MIT-licensed part, and its metadata also carries the classifier "Other/Proprietary License" (build host, `qrcode-8.2.dist-info/LICENSE`, `METADATA:14`). The comment says "Metadata says BSD only".
  - `tools/licence/overrides.toml:10`, `:17`: two `source_url` values point to a branch (`master`, `main`), not to the release that was read.
  - `tools/licence/check_licences.py:129-146`: an override replaces the package's own metadata completely, and no code reports an override that matches no package.
- **Why it matters:** the override file is the project's licence evidence for the packages whose metadata is unclear. An incomplete entry gives a wrong third-party notice (Apache-2.0 and MPL-2.0 have their own notice duties), even though the verdict "allowed" stays right.
- **Suggested fix:** correct fido2 to `BSD-2-Clause AND Apache-2.0 AND MPL-2.0` and close Q13; note the MIT part of qrcode; remove the stale entry; pin `source_url` to a tag or commit; make the gate fail on an override that matches no installed or locked package.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md
