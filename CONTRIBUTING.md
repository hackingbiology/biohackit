# Contributing to biohack.it

Thank you for helping. This page states the terms for code, tests, specifications and documentation sent to this repository.

## Licence and copyright

- The software is free software under the **GNU Affero General Public License, version 3 or later** (`AGPL-3.0-or-later`, see [LICENSE](LICENSE)).
- The copyright holder is the **Associazione Hacking Biology**, the legal name of the non-profit behind the project. See [docs/foundation.md](docs/foundation.md).
- **By contributing, you assign the copyright in your contribution to the Associazione Hacking Biology.** The association commits to keep publishing it under the AGPL and cannot take the software away from it.
- Where the law does not allow an assignment, or until it takes effect, you license your contribution to the association and to everyone else under `AGPL-3.0-or-later`.
- You keep every right the AGPL gives to anyone, and your name stays in the git history.

## Sign-off

Sign off every commit with `git commit -s`. The line `Signed-off-by: Name <e-mail>` means that:

1. you accept the terms above;
2. you wrote the contribution, or you have the right to submit it on these terms;
3. if your employer has rights in your work, you have its permission;
4. code taken from another project is named in the pull request, with its source and licence. That code stays with its authors, keeps their notices, and must be compatible with the AGPL.

Code written with an AI tool is accepted on the same terms: you have read it and you answer for it.

## Source files

Every source file starts with the licence header. Add it with:

    python3 tools/licence/headers.py --fix

The backend tests fail when a file lacks it.

## Before you write code

Each piece of work has a GitHub issue and a requirement in [openspec/](openspec/). The rules that never change are in [docs/ROADMAP.md](docs/ROADMAP.md). Scientific data are never invented: every value has a source. The rules for people and AI agents are in [AGENTS.md](AGENTS.md).
