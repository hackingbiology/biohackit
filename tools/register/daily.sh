#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
# Every day: add the new commits of both repositories to the public register and publish it
# (#733). Works in its own clones, so the checkout used by the build system is never touched.
set -euo pipefail
base="${REGISTER_DIR:-$HOME/.cache/biohackit-register}"
mkdir -p "$base"
exec 9>"$base/lock"
flock -n 9 || exit 0
[ -d "$base/biohackit" ] || git clone -q "$(git -C "$HOME/biohackit" remote get-url origin)" "$base/biohackit"
[ -d "$base/biomarkers-range" ] || git clone -q https://github.com/hackingbiology/biomarkers-range.git "$base/biomarkers-range"
git -C "$base/biomarkers-range" fetch -q origin main
git -C "$base/biomarkers-range" reset -q --hard origin/main
cd "$base/biohackit"
for attempt in 1 2 3; do
  git fetch -q origin main
  git reset -q --hard origin/main
  python3 tools/register/register.py --add "$base/biomarkers-range"
  git add docs/log
  git diff --cached --quiet && exit 0
  git commit -q -m "register: new entries (#733)"
  git push -q origin HEAD:main && exit 0
  echo "register: main moved, attempt $attempt"
done
exit 1
