#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
# Deterministic quality gates. APPEND-ONLY: removing or weakening a line is rejected by the orchestrator.
# Usage: tools/autodev2/gates.sh [base-ref]   (env BASE_COVERED = covered scenarios on base)
set -uo pipefail
# Machine-wide slot semaphore (burn mode 2026-11-28): at most GATES_SLOTS gate runs at once on this host
if [ -z "${GATES_SLOT_HELD:-}" ]; then export GATES_SLOT_HELD=1; while :; do for i in $(seq 1 "${GATES_SLOTS:-6}"); do exec 9>"/tmp/biohackit-gates-slot-$i"; flock -n 9 && break 2; done; sleep 15; done; fi
cd "$(git rev-parse --show-toplevel)" || exit 2
BASE=${1:-origin/main}; FAIL=0
step() { echo "=== GATE: $1"; }
bad() { echo "!!! GATE FAILED: $1"; FAIL=1; }
# Append-only file: this second definition replaces the one above; it also keeps the names for the last lines.
FAILED_GATES=""
bad() { echo "!!! GATE FAILED: $1"; FAIL=1; FAILED_GATES="${FAILED_GATES:+$FAILED_GATES, }$1"; }

step "protected paths"
CHANGED=$(git diff --name-only "$BASE"...HEAD)
echo "$CHANGED" | grep -E '^tools/autodev2/' | grep -vE '^tools/autodev2/gates\.sh$' && bad "orchestrator files modified"
git diff "$BASE"...HEAD -- tools/autodev2/gates.sh | grep -E '^-[^-]' && bad "gates.sh lines removed/changed (append-only)"

step "secrets"
git diff "$BASE"...HEAD | grep -E '^\+' | grep -nE 'sk-ant-|BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}' && bad "secret-like string added"

step "backend ruff format"; backend/.venv/bin/ruff format --check backend || bad "ruff format"
step "backend ruff check";  backend/.venv/bin/ruff check backend || bad "ruff check"
step "backend migrations";  backend/.venv/bin/python backend/manage.py makemigrations --check --dry-run >/dev/null || bad "missing migrations"
step "backend pytest";      backend/.venv/bin/pytest -q -p no:cacheprovider backend 2>&1 | tail -25; [ "${PIPESTATUS[0]}" = 0 ] || bad "pytest"

if [ -f frontend/package.json ]; then
  step "frontend lint";       pnpm --dir frontend lint >/tmp/gate-fe-$$.log 2>&1 || { tail -30 /tmp/gate-fe-$$.log; bad "eslint"; }
  step "frontend type-check"; pnpm --dir frontend type-check >/tmp/gate-fe-$$.log 2>&1 || { tail -30 /tmp/gate-fe-$$.log; bad "tsc"; }
  step "frontend jest";       pnpm --dir frontend test:ci >/tmp/gate-fe-$$.log 2>&1 || { tail -40 /tmp/gate-fe-$$.log; bad "jest"; }
  rm -f /tmp/gate-fe-$$.log
fi

step "traceability"
python3 tools/trace/matrix.py --strict || bad "test declares unknown scenario id"
COV=$(python3 tools/trace/matrix.py --json | python3 -c "import json,sys;print(json.load(sys.stdin)['covered'])")
echo "covered=$COV base=${BASE_COVERED:-?}"
[ -n "${BASE_COVERED:-}" ] && [ "$COV" -lt "$BASE_COVERED" ] && bad "scenario coverage regressed"

step "licences"
python3 tools/licence/check_licences.py || bad "AGPL-incompatible or unknown dependency licence"

step "changed-file coverage"
backend/.venv/bin/python tools/coverage/changed_coverage.py "$BASE" || bad "changed backend file below 90% coverage"

step "backend pip-audit"
python3 tools/audit/pip_audit_gate.py || bad "pip-audit"

step "openspec validate"
python3 tools/openspec/validate_gate.py || bad "openspec validate"

step "semgrep"
python3 tools/semgrep/semgrep_gate.py || bad "semgrep"

step "mypy strict"
python3 tools/mypy/mypy_gate.py || bad "mypy"

step "mutmut"
python3 tools/mutmut/mutmut_gate.py || bad "mutmut"

step "frontend pnpm audit"
python3 tools/audit/pnpm_audit_gate.py || bad "pnpm audit"

step "landscape"
python3 tools/landscape/validate.py || bad "landscape dataset invalid or validator could not run"

step "mobile"
python3 tools/mobile/mobile_gate.py "$BASE" || bad "mobile gate: a route fails at 320/375/768 px, the allowlist grew, or the gate could not run"

step "portability"
python3 tools/portability/check.py --base "$BASE" || bad "portability: postgres-specific code, a TimescaleDB dependency, a new compose service, a grown baseline or allowlist, or the gate could not run"

step "backend pytest (sqlite default)"; env -u DATABASE_URL backend/.venv/bin/pytest -q -p no:cacheprovider backend 2>&1 | tail -25; [ "${PIPESTATUS[0]}" = 0 ] || bad "pytest on the default SQLite database"

step "demo stubs + dataset"
python3 tools/demo/stubs.py || bad "demo stub inventory: a DEMO-STUB names a task id missing from tasks.md"
python3 tools/demo/check_dataset.py || bad "demo dataset check failed"

step "contracts"
python3 tools/contracts/check.py || bad "contract check: a module contract is unparsable, has an undefined \$ref, an unmapped resource schema, a coded field without its code system, or the check could not run"

[ -z "$FAILED_GATES" ] || echo "FAILED GATES: $FAILED_GATES"
[ $FAIL = 0 ] && echo "ALL GATES PASSED" || echo "GATES FAILED"
exit $FAIL
