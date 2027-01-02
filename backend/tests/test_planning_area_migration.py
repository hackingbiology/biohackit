# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The migration that gives a rule its reference area (M05 r1 part 2a), forwards and
backwards on a new SQLite file, the default database. Every stored row is invented."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

from tests.test_planning_models import RULE, USED, _insert

BEFORE = ("planning", "0001")


def _migrate(data_dir: Path, *target: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env["BIOHACKIT_DATA_DIR"] = str(data_dir)
    env.setdefault("SECRET_KEY", "test-only")
    return subprocess.run(
        [sys.executable, "manage.py", "migrate", *target, "--noinput"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def _migrated(data_dir: Path, *target: str) -> None:
    done = _migrate(data_dir, *target)
    assert done.returncode == 0, done.stderr


def _refused(data_dir: Path, *target: str) -> None:
    done = _migrate(data_dir, *target)
    assert done.returncode != 0
    assert "holds 1 monitoring rule(s)" in done.stderr
    assert "guesses no area" in done.stderr


def _columns(db: sqlite3.Connection) -> set[str]:
    return {row[1] for row in db.execute("PRAGMA table_info(planning_safetyrule)")}


def _store(db: sqlite3.Connection, row: dict[str, Any]) -> None:
    _insert(db, "safetyrule", row)
    db.commit()


def _empty(db: sqlite3.Connection) -> None:
    db.execute("DELETE FROM planning_safetyrule")
    db.commit()


def test_the_area_comes_and_goes_and_is_never_guessed(tmp_path: Path) -> None:
    _migrated(tmp_path)
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    assert "area" in _columns(db)

    _migrated(tmp_path, *BEFORE)
    assert "area" not in _columns(db)
    _store(db, {k: v for k, v in {**RULE, **USED}.items() if k != "area"})
    _refused(tmp_path)
    assert "area" not in _columns(db)
    assert db.execute("SELECT count(*) FROM planning_safetyrule").fetchone() == (1,)

    _empty(db)
    _migrated(tmp_path)
    _store(db, {**RULE, **USED, "area": "eu"})
    _refused(tmp_path, *BEFORE)
    assert db.execute("SELECT area FROM planning_safetyrule").fetchall() == [("eu",)]
    db.close()
