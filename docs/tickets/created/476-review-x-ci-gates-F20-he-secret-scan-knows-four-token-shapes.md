# [review] The secret scan knows four token shapes

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F20` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `gates.sh:18` searches the added lines for `sk-ant-`, `BEGIN ... PRIVATE KEY`, `ghp_` and `AKIA`.
- The kinds of credential this project uses are not among them: the bot token of `tools/telegram/post.py:6`, the client secrets and the database address with a password of `.env.example:16` and `:41-54`, a Django `SECRET_KEY`.
- The step is not in CI.
- A match is printed with its line (`grep -n`), so the value goes into the gate output and the logs.

**Why it matters**

- The repository is public. A secret committed by mistake is published with the push.

**Suggested fix**

1. Use a maintained scanner with a baseline, in `gates.sh` and in CI, after the licence check. Print the file and line, not the value.
2. Turn on push protection on the hosting side if the plan offers it.

Source: docs/audit/2026-12-27/cross/ci-gates.md
