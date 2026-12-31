#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
# run-gates.sh <commit> <base commit> <covered on base>: the same gates.sh of the repository, on this machine, one run at a time.
# Only the tests are spread over the four processors (pytest-xdist, pytest-cov, installed here and not in the project).
set -u
export PATH=$HOME/.local/bin:$PATH SECRET_KEY=gates-only-not-for-production DEBUG=false ALLOWED_HOSTS=localhost,127.0.0.1
unset DATABASE_URL
exec 8>"$HOME/.gates-lock"; flock 8
cd "$HOME/biohackit" || exit 90
git update-ref refs/remotes/origin/main "$2" && git checkout -q --force --detach "$1" && git clean -qfd || exit 91
(cd backend && uv sync --frozen -q && uv pip install -q pytest-xdist pytest-cov) || exit 92
bin=backend/.venv/bin
if ! grep -q 'gates shim' $bin/pytest; then mv $bin/pytest $bin/pytest-one; printf '#!/usr/bin/env bash\n# gates shim\nexec "$(dirname "$0")/pytest-one" -n 4 "$@"\n' > $bin/pytest; chmod +x $bin/pytest; fi
if ! grep -q 'gates shim' $bin/coverage; then mv $bin/coverage $bin/coverage-one; cat > $bin/coverage <<'S'
#!/usr/bin/env bash
# gates shim: "coverage run … -m pytest <args>" on four processors, same data file; anything else as it is
here=$(dirname "$0")
if [ "${1:-}" = run ]; then
  while [ $# -gt 0 ] && [ "$1" != pytest ]; do shift; done; shift
  exec "$here/pytest-one" -n 4 --cov=. --cov-report= "$@"
fi
exec "$here/coverage-one" "$@"
S
chmod +x $bin/coverage; fi
pnpm --dir frontend install --frozen-lockfile --prefer-offline >/dev/null 2>&1 || exit 93
BASE_COVERED="${3:-}" GATES_SLOTS=1 bash tools/autodev2/gates.sh origin/main
