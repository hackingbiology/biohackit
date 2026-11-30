# SPDX-License-Identifier: AGPL-3.0-or-later
"""Database connection-option helpers (pure, so they can be tested without settings)."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

TRGM_SETTING = "pg_trgm.word_similarity_threshold"
TRGM_THRESHOLD_OPTION = f"-c {TRGM_SETTING}=0.5"


def with_trgm_threshold(options: str) -> str:
    """Append the pg_trgm cut-off to libpq `options`, keeping any existing ones.

    A threshold already present in `options` is left untouched.
    """
    if TRGM_SETTING in options:
        return options.strip()
    return f"{options} {TRGM_THRESHOLD_OPTION}".strip()


def default_data_dir(platform: str, env: Mapping[str, str], home: Path) -> Path:
    """The data directory: BIOHACKIT_DATA_DIR, else the per-OS user default (Q732)."""
    explicit = env.get("BIOHACKIT_DATA_DIR", "")
    if explicit:
        return Path(explicit).expanduser()
    if platform == "darwin":
        return home / "Library" / "Application Support" / "biohackit"
    if platform == "win32":
        return Path(env.get("APPDATA") or home / "AppData" / "Roaming") / "biohackit"
    return home / ".local" / "share" / "biohackit"


def sqlite_database(data_dir: Path) -> dict[str, Any]:
    """Django DATABASES entry for the default SQLite file: WAL, one writer at a time.

    IMMEDIATE transactions take the write lock at BEGIN so a writer waits for the
    busy timeout instead of failing on lock upgrade.
    """
    data_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    data_dir.chmod(0o700)  # health data: owner only, whatever the umask or prior mode
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(data_dir / "biohackit.sqlite3"),
        "OPTIONS": {
            "init_command": "PRAGMA journal_mode=WAL;",
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
        },
    }
