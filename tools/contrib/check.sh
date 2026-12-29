#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
# Every check a pull request must pass, in one command. Goes on after a failure and lists
# what failed. `--fast` leaves out the full backend tests and the browser checks.
set -uo pipefail
cd "$(dirname "$0")/../.."
export SECRET_KEY="${SECRET_KEY:-local-check}"
fast=0
[ "${1:-}" = "--fast" ] && fast=1
failed=()
run() {
  local name="$1"
  shift
  echo "== $name"
  "$@" || failed+=("$name")
}
in_dir() { (cd "$1" && shift && "$@"); }

run "licence headers" python3 tools/licence/headers.py
run "specification" python3 tools/openspec/validate_gate.py
run "scenarios" python3 tools/trace/matrix.py --strict
run "contracts" python3 tools/contracts/check.py
run "backend packages" in_dir backend uv sync --frozen
run "backend style" in_dir backend uv run ruff check .
run "backend format" in_dir backend uv run ruff format --check .
run "backend types" python3 tools/mypy/mypy_gate.py
if [ $fast = 1 ]; then
  run "backend tests (M09)" in_dir backend uv run pytest -q -k "m09 or dashboard or doctor"
else
  run "backend tests" in_dir backend uv run pytest -q
fi
run "frontend packages" in_dir frontend pnpm install --frozen-lockfile
run "frontend style" in_dir frontend pnpm lint
run "frontend types" in_dir frontend pnpm type-check
run "frontend tests" in_dir frontend pnpm test:ci
[ $fast = 1 ] || run "phone sizes and accessibility" python3 tools/mobile/mobile_gate.py origin/main

echo
if [ ${#failed[@]} -gt 0 ]; then
  printf 'FAILED: %s\n' "${failed[@]}"
  exit 1
fi
echo "ALL CHECKS PASSED"
