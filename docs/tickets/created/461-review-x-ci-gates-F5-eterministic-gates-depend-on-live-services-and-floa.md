# [review] "Deterministic" gates depend on live services and floating inputs

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- The header of `gates.sh:2` says "Deterministic quality gates".
- Inputs fetched at run time and not pinned by content:
  - the Semgrep registry rule sets `p/django` and `p/typescript` (`tools/semgrep/semgrep_gate.py:22-25`, `:35`);
  - the advisory data behind pip-audit and pnpm audit (`tools/audit/pip_audit_gate.py:63-67`, `tools/audit/pnpm_audit_gate.py:86`);
  - the dependency trees of the tools. Only the top package is pinned: `pip-audit==2.10.1` and `semgrep==1.187.0` through uvx, `@fission-ai/openspec@2.2.0` through `pnpm dlx` (`tools/openspec/validate_gate.py:18`, `:28`), `mypy==2.4.1` with `django-stubs==6.1.2` (`tools/mypy/mypy_gate.py:20-21`, `:49-50`), `mutmut==3.8.1` (`tools/mutmut/mutmut_gate.py:29`, `:133-134`);
  - a Node.js binary that pnpm downloads (`tools/mobile/mobile_gate.py:42`, `:196`).
- Each of these steps fails closed with exit 2 when its service cannot be reached. That is right, but the result looks like any other failure (F1).
- In the repository: the fix-main task of `docs/digest/2026-12-26.md:10` already guesses "a new advisory in pip-audit or pnpm audit, or another external, time-dependent check". `docs/AUTODEV-LOG.md:217` and `:221` record that it could not be reproduced.
- The audit and Semgrep steps are not scoped to the diff. A new advisory or a changed rule blocks every branch, whatever it changes.

**Why it matters**

- The same commit can pass on one day and fail on the next.
- A failure that has nothing to do with the branch stops unrelated work, and with F1 nobody can see that this is the case.

**Suggested fix**

1. Report "could not run" apart from "found a problem" and retry it (F1).
2. Run the audits on a schedule against main. A new advisory becomes a ticket that names the package and the fixed version. In a branch gate, fail only when the branch is worse than its merge base or changes a lockfile.
3. Pin the rule sets: keep the Semgrep rules in the repository at a reviewed revision, or record their hash and report when it changes.
4. Pin the tool environments with lockfiles and hashes: one small project with a `uv.lock` for the Python tools, one `package.json` with a lockfile for the OpenSpec CLI.

Source: docs/audit/2026-12-27/cross/ci-gates.md
