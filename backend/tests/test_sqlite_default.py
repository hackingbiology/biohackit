# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The default database is one SQLite file in the data directory (x04)."""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from biohackit.dboptions import default_data_dir, sqlite_database

BACKEND = Path(__file__).resolve().parent.parent


# scenario: self-contained-runtime::database-defaults-to-the-data-directory
def test_migrate_on_fresh_sqlite_file(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env["BIOHACKIT_DATA_DIR"] = str(tmp_path)
    env.setdefault("SECRET_KEY", "test-only")
    done = subprocess.run(
        [sys.executable, "manage.py", "migrate", "--noinput"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert done.returncode == 0, done.stderr
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    applied = db.execute(
        "SELECT count(*) FROM django_migrations WHERE app='terminology'"
    ).fetchone()[0]
    assert applied >= 9
    indexed = db.execute(
        "SELECT count(*) FROM sqlite_master "
        "WHERE type='index' AND name='measurement_user_time_idx'"
    ).fetchone()[0]
    assert indexed == 1
    plan_rows = db.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM core_measurement "
        "WHERE user_id = 1 AND time >= '2020-01-01' AND time <= '2030-01-01' "
        "ORDER BY time"
    ).fetchall()
    assert "measurement_user_time_idx" in " ".join(str(r) for r in plan_rows)
    plan = subprocess.run(
        [sys.executable, "manage.py", "migrate", "--check"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert plan.returncode == 0, plan.stderr


def test_data_dir_defaults_per_os() -> None:
    home = Path("/h")
    assert default_data_dir("linux", {}, home) == home / ".local/share/biohackit"
    assert (
        default_data_dir("darwin", {}, home)
        == home / "Library/Application Support/biohackit"
    )
    assert default_data_dir("win32", {"APPDATA": "/a"}, home) == Path("/a/biohackit")
    assert default_data_dir("linux", {"BIOHACKIT_DATA_DIR": "/d"}, home) == Path("/d")


def test_data_dir_is_owner_only(tmp_path: Path) -> None:
    fresh = tmp_path / "fresh"
    sqlite_database(fresh)
    assert fresh.stat().st_mode & 0o777 == 0o700
    loose = tmp_path / "loose"
    loose.mkdir(mode=0o755)
    loose.chmod(0o755)
    sqlite_database(loose)
    assert loose.stat().st_mode & 0o777 == 0o700


def test_sqlite_database_options(tmp_path: Path) -> None:
    cfg = sqlite_database(tmp_path / "new")
    assert cfg["NAME"] == str(tmp_path / "new" / "biohackit.sqlite3")
    assert cfg["OPTIONS"]["transaction_mode"] == "IMMEDIATE"
    assert "journal_mode=WAL" in cfg["OPTIONS"]["init_command"]
    assert cfg["OPTIONS"]["timeout"] > 0


# scenario: self-contained-runtime::no-second-service-is-needed
def test_default_settings_use_sqlite_in_data_dir_without_tcp_host(
    tmp_path: Path,
) -> None:
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env["BIOHACKIT_DATA_DIR"] = str(tmp_path)
    env.setdefault("SECRET_KEY", "test-only")
    env["DJANGO_SETTINGS_MODULE"] = "biohackit.settings"
    code = (
        "import json; from django.conf import settings; "
        "print(json.dumps(settings.DATABASES['default']))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    config = json.loads(done.stdout.strip().splitlines()[-1])
    assert config["ENGINE"] == "django.db.backends.sqlite3"
    assert Path(config["NAME"]).parent == tmp_path
    assert not config.get("HOST")
    assert not config.get("PORT")


def test_stored_exactly_depends_on_the_engine(monkeypatch) -> None:
    """Q843: SQLite keeps 15 significant digits; other engines keep every digit."""
    from decimal import Decimal
    from types import SimpleNamespace

    from core import decimal_storage

    wide = Decimal("1234567890123.4567")  # 17 significant digits
    assert decimal_storage.significant_digits(Decimal("0")) == 1
    assert decimal_storage.significant_digits(wide) == 17
    monkeypatch.setattr(decimal_storage, "connection", SimpleNamespace(vendor="sqlite"))
    assert not decimal_storage.stored_exactly(wide)
    assert decimal_storage.stored_exactly(Decimal("123456789012345"))
    monkeypatch.setattr(
        decimal_storage, "connection", SimpleNamespace(vendor="postgresql")
    )
    assert decimal_storage.stored_exactly(wide)
