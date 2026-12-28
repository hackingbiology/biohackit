# [review] Accepted mutants are identified by position; licence overrides are not verified and never expire

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `tools/mutmut/accepted_survivors.txt:2` accepts `terminology.services.x_normalize_value__mutmut_22`, and `tools/mutmut/mutmut_gate.py:210` matches by id. mutmut numbers the mutants of a function in order (not re-verified). After an edit above that point, "22" is another mutant, accepted with the old reason.
- `tools/licence/overrides.toml:6-10` keeps an override for `django-timescaledb 0.2.13`, which is in neither `backend/pyproject.toml` nor `backend/uv.lock`.
- `tools/licence/check_licences.py:129-139` requires a `source_url`, but nothing fetches it, and an override that matches no package is not reported.

**Why it matters**

- An acceptance or an override is a written exception. It should stay tied to the thing it was written for.

**Suggested fix**

1. Store the diff of the accepted mutant, or its hash, next to the id, and compare it with `mutmut show`.
2. Fail on an override that matches no installed package.
3. When an override is added, let a test or the verifier role (which has web access) check the `source_url`.

Source: docs/audit/2026-12-27/cross/ci-gates.md
