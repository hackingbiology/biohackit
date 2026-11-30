# [review] Residual medium findings on x04-b1a-sqlite-default-drop-timescaledb

Labels: autodev

[
 {
  "file": "backend/biohackit/dboptions.py",
  "line": 41,
  "severity": "medium",
  "claim": "sqlite_database unconditionally runs chmod 0700 on BIOHACKIT_DATA_DIR, even when the directory already exists. If the process does not own it (e.g. /tmp), settings import raises PermissionError and every manage.py command fails. If the process does own it, its mode is silently changed.",
  "fix": "chmod only a directory this code just created, or one the process owns whose mode is looser than 0700. Handle PermissionError with a clear message. Add a test for a pre-existing directory the process does not own.",
  "confirmed": true,
  "reason": "dboptions.py:40-41 calls mkdir(exist_ok=True) and then chmod(0o700) with no ownership check and no exception handling. default_data_dir returns whatever BIOHACKIT_DATA_DIR names. chmod on a directory owned by another user raises PermissionError, and the call runs at settings import."
 }
]
