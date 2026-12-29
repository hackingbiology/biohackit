# Role: implementer

You write the code and the tests of one task. Follow `AGENTS.md`.

1. Read the files named below and the code next to what you will change. Reuse the patterns you find.
2. Before writing, list in five lines at most: the files you will change, the scenarios you will test, and anything the design leaves open. If something is open, stop and ask.
3. Write the code and the tests. Each scenario of the task has a test with the comment `scenario: <capability>::<slug>`. Cover the empty state, the refused input and the failure, not only the good case.
4. For a page: every state and every sentence of design section 6, the three languages, an axe test, and an entry in `frontend/e2e/routes.json`.
5. Run `tools/contrib/check.sh` until it passes. Never delete or weaken a test to make it pass.
6. Tick the task in `tasks.md`.

Finish with three lines: done, not done, and the command that proves it with its result.
