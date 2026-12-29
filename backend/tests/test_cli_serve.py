# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`biohackit serve` starts the whole application in one process (x04 d1).

The two scenario tests start the command in a subprocess on a free localhost port.
With waitress installed they run `python -m biohackit.cli` unchanged; without it they
run the same `main()` with `run_server` replaced by a standard-library stand-in
(`SERVER` below says which). No external network is used.
"""

import errno
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from django.db.migrations.loader import MigrationLoader

from biohackit import cli

BACKEND = Path(__file__).resolve().parent.parent
SERVER = "waitress" if importlib.util.find_spec("waitress") else "wsgiref stand-in"
START_TIMEOUT_SECONDS = 300
EMAIL = "backup@example.org"
PASSWORD = "correct-horse-battery-staple-42"
_STAND_IN = """
import sys
from wsgiref.simple_server import WSGIRequestHandler, make_server

from biohackit import cli


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def run_server(wsgi_app, host, port, on_listening):
    with make_server(host, port, wsgi_app, handler_class=Quiet) as server:
        on_listening()
        server.serve_forever()


cli.run_server = run_server
raise SystemExit(cli.main(sys.argv[1:]))
"""
_UNSET = (
    "DATABASE_URL",
    "SECRET_KEY",
    "BIOHACKIT_DATA_DIR",
    "FRONTEND_URL",
    "PRIVATE_MEDIA_ROOT",
)
LOINC_CODE = "0000-0"  # synthetic, as in test_lab_original_retention.py
CSV = (
    b"loinc_code,value,unit,collected_at,reported_at,laboratory,method\n"
    b"0000-0,2.5,xa/L,,,,\n"
)
# Terminology rows written straight into the data directory while `serve` runs.
_SEED_TERMINOLOGY = """
from datetime import date

import django

django.setup()

from core.models import Biomarker, BiomarkerRole
from terminology.models import Source, Unit

source = Source.objects.create(
    name="synthetic fixture",
    licence="test only",
    url="https://example.org/synthetic",
    retrieved_at=date(2026, 11, 26),
)
unit = Unit.objects.create(ucum_code="xa/L", display="xa/L", source=source)
Biomarker.objects.create(
    name="synthetic analyte",
    loinc_code="0000-0",
    role=BiomarkerRole.BASELINE,
    unit=unit,
    source=source,
)
"""


def _command() -> list[str]:
    if SERVER == "waitress":
        return [sys.executable, "-m", "biohackit.cli"]
    return [sys.executable, "-c", _STAND_IN]


def _export(tmp_path: Path) -> Path:
    out = tmp_path / "out"
    out.mkdir()
    (out / "sign-in.html").write_text("SIGN-IN-PAGE")
    (out / "404.html").write_text("NOT-FOUND-PAGE")
    return out


def _env(export: Path, **extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in _UNSET}
    env["BIOHACKIT_FRONTEND_DIR"] = str(export)
    return {**env, **extra}


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _request(
    url: str, payload: dict[str, str] | None = None, token: str = ""
) -> tuple[int, str, str]:
    """(status, content type, body) of a GET, or of a JSON POST when payload is set."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            return (
                response.status,
                response.headers.get("Content-Type", ""),
                response.read().decode(),
            )
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("Content-Type", ""), error.read().decode()


def _seed_terminology(env: dict[str, str], data_dir: Path) -> None:
    seed_env = {
        **env,
        "DJANGO_SETTINGS_MODULE": "biohackit.settings",
        "BIOHACKIT_DATA_DIR": str(data_dir),
        "SECRET_KEY": (data_dir / cli.SECRET_KEY_FILE).read_text(),
    }
    subprocess.run(  # noqa: S603
        [sys.executable, "-c", _SEED_TERMINOLOGY],
        cwd=BACKEND,
        env=seed_env,
        check=True,
        timeout=START_TIMEOUT_SECONDS,
    )


def _import_csv(url: str, token: str) -> dict[str, Any]:
    """Confirm the import of `CSV` as a multipart upload; returns the new report."""
    boundary = "biohackit-test-boundary"
    body = (
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="labs.csv"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode()
        + CSV
        + f"\r\n--{boundary}--\r\n".encode()
    )
    request = urllib.request.Request(  # noqa: S310
        f"{url}/api/labs/imports/csv/confirm/",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
        assert response.status == 201
        report: dict[str, Any] = json.loads(response.read())
    return report


def _wait_until_up(process: subprocess.Popen[str], url: str, log: Path) -> None:
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        assert process.poll() is None, f"serve exited early:\n{log.read_text()}"
        try:
            _request(url)
        except (urllib.error.URLError, ConnectionError):
            time.sleep(0.2)
        else:
            return
    raise AssertionError(f"serve did not answer in time:\n{log.read_text()}")


@contextmanager
def _serving(env: dict[str, str], log: Path, *options: str) -> Iterator[str]:
    """Run `serve` on a free port until the block ends; yields its base URL."""
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    with log.open("w") as output:
        process = subprocess.Popen(
            [*_command(), "serve", "--port", str(port), "--no-browser", *options],
            cwd=BACKEND,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            _wait_until_up(process, url, log)
            yield url
        finally:
            process.terminate()
            process.wait(timeout=60)


# scenario: self-contained-runtime::fresh-desktop-start
def test_fresh_start_serves_the_ui_and_the_api_on_one_address(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    log = tmp_path / "serve.log"
    env = _env(_export(tmp_path), BIOHACKIT_DATA_DIR=str(data))
    with _serving(env, log) as url:
        assert _request(f"{url}/sign-in")[::2] == (200, "SIGN-IN-PAGE")
        status, content_type, _ = _request(f"{url}/api/auth/me/")
        assert status == 401
        assert content_type.startswith("application/json")
        database = sqlite3.connect(data / "biohackit.sqlite3")
        assert database.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        applied = set(database.execute("SELECT app, name FROM django_migrations"))
        database.close()
        on_disk = set(MigrationLoader(None).disk_migrations)
        assert on_disk and on_disk <= applied
    assert f"{url}/" in log.read_text()
    assert data.stat().st_mode & 0o777 == 0o700
    assert (data / cli.SECRET_KEY_FILE).stat().st_mode & 0o777 == 0o600


# scenario: self-contained-runtime::backup-is-a-copy-of-the-directory
def test_a_copied_data_directory_keeps_everything(tmp_path: Path) -> None:
    """Users, measurements, uploads and terminology are all in the copied folder."""
    first, second = tmp_path / "first", tmp_path / "second"
    env = _env(_export(tmp_path))
    account = {"email": EMAIL, "password": PASSWORD}
    ranges_path = f"/api/terminology/biomarkers/{LOINC_CODE}/ranges/"
    with _serving(env, tmp_path / "first.log", "--data-dir", str(first)) as url:
        assert _request(f"{url}/api/auth/register/", account)[0] == 201
        status, _, body = _request(f"{url}/api/auth/token/", account)
        assert status == 200
        token = json.loads(body)["access"]
        _seed_terminology(env, first)
        report = _import_csv(url, token)
        assert report["original_retained"] is True
        report_path = f"/api/labs/reports/{report['id']}/"
        status, _, report_before = _request(f"{url}{report_path}", token=token)
        assert status == 200
        status, _, ranges_before = _request(f"{url}{ranges_path}", token=token)
        assert status == 200
    upload = Path(cli.PRIVATE_MEDIA_DIR) / "lab-reports" / f"{report['id']}.csv"
    assert (first / upload).read_bytes() == CSV
    assert not (BACKEND / upload).exists()  # nothing is written outside the folder
    shutil.copytree(first, second)
    shutil.rmtree(first)  # the copy must not depend on the original folder
    with _serving(env, tmp_path / "second.log", "--data-dir", str(second)) as url:
        # Users. The secret key travels with the folder: an earlier sign-in stays valid.
        assert _request(f"{url}/api/auth/token/", account)[0] == 200
        status, _, body = _request(f"{url}/api/auth/me/", token=token)
        assert (status, json.loads(body)["email"]) == (200, EMAIL)
        # Measurements: the report and its result read back unchanged.
        status, _, report_after = _request(f"{url}{report_path}", token=token)
        assert status == 200
        assert json.loads(report_after) == json.loads(report_before)
        assert "2.5" in report_after
        assert json.loads(report_after)["original_retained"] is True
        # Terminology: the analyte with its unit.
        status, _, ranges_after = _request(f"{url}{ranges_path}", token=token)
        assert status == 200
        assert json.loads(ranges_after) == json.loads(ranges_before)
        assert LOINC_CODE in ranges_after
    # Uploads: the original, byte for byte, with the digest the report recorded.
    copied = (second / upload).read_bytes()
    assert copied == CSV
    assert hashlib.sha256(copied).hexdigest() == report["original_sha256"]
    assert not first.exists()


def test_local_url() -> None:
    assert cli.local_url("127.0.0.1", 8000) == "http://127.0.0.1:8000/"
    assert cli.local_url("0.0.0.0", 9001) == "http://127.0.0.1:9001/"  # noqa: S104
    assert cli.local_url("::", 9001) == "http://127.0.0.1:9001/"
    assert cli.local_url("::1", 8000) == "http://[::1]:8000/"
    assert cli.local_url("localhost", 80) == "http://localhost:80/"


# scenario: self-contained-runtime::first-start-creates-the-secret-key
def test_secret_key_is_created_once_and_owner_only(tmp_path: Path) -> None:
    key = cli.load_or_create_secret_key(tmp_path)
    path = tmp_path / cli.SECRET_KEY_FILE
    assert len(key) >= 50
    assert path.read_text() == key
    assert path.stat().st_mode & 0o777 == 0o600
    assert cli.load_or_create_secret_key(tmp_path) == key
    path.write_text("")
    replaced = cli.load_or_create_secret_key(tmp_path)
    assert replaced and replaced != key
    assert path.read_text() == replaced


def test_prepare_environment_fills_only_what_is_missing(tmp_path: Path) -> None:
    chosen = tmp_path / "chosen"
    env = {"BIOHACKIT_DATA_DIR": str(tmp_path / "from-env")}
    data = cli.prepare_environment(env, str(chosen), "http://127.0.0.1:8000/")
    assert data == chosen.resolve()
    assert data.stat().st_mode & 0o777 == 0o700
    assert not (tmp_path / "from-env").exists()
    assert env == {
        "BIOHACKIT_DATA_DIR": str(chosen.resolve()),
        "DJANGO_SETTINGS_MODULE": "biohackit.settings",
        "SECRET_KEY": (chosen / cli.SECRET_KEY_FILE).read_text(),
        "FRONTEND_URL": "http://127.0.0.1:8000",
        "PRIVATE_MEDIA_ROOT": str(chosen.resolve() / cli.PRIVATE_MEDIA_DIR),
    }


# scenario: self-contained-runtime::first-start-creates-the-secret-key
def test_prepare_environment_keeps_explicit_settings(tmp_path: Path) -> None:
    explicit = {
        "BIOHACKIT_DATA_DIR": str(tmp_path / "from-env"),
        "DJANGO_SETTINGS_MODULE": "other.settings",
        "SECRET_KEY": "explicit",
        "FRONTEND_URL": "https://example.org",
        "DATABASE_URL": "postgres://elsewhere/db",
        "PRIVATE_MEDIA_ROOT": str(tmp_path / "uploads-elsewhere"),
    }
    env = dict(explicit)
    data = cli.prepare_environment(env, None, "http://127.0.0.1:8000/")
    assert data == tmp_path / "from-env"
    assert data.is_dir()
    assert env == explicit
    assert not (data / cli.SECRET_KEY_FILE).exists()


def test_has_desktop() -> None:
    assert cli.has_desktop("darwin", {})
    assert cli.has_desktop("win32", {})
    assert not cli.has_desktop("linux", {})
    assert not cli.has_desktop("linux", {"DISPLAY": ""})
    assert cli.has_desktop("linux", {"DISPLAY": ":0"})
    assert cli.has_desktop("linux", {"WAYLAND_DISPLAY": "wayland-0"})


def test_run_server_binds_then_announces_then_serves(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[Any] = []

    def create_server(app: object, host: str, port: int) -> SimpleNamespace:
        events.append(("bound", app, host, port))
        return SimpleNamespace(run=lambda: events.append("served"))

    fake = SimpleNamespace(create_server=create_server)
    monkeypatch.setitem(sys.modules, "waitress", fake)
    app = object()
    cli.run_server(app, "127.0.0.1", 8123, lambda: events.append("announced"))  # type: ignore[arg-type]
    assert events == [("bound", app, "127.0.0.1", 8123), "announced", "served"]


def test_run_server_reports_a_missing_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "waitress", None)
    with pytest.raises(cli.ServerUnavailableError):
        cli.run_server(object(), "127.0.0.1", 8123, lambda: None)  # type: ignore[arg-type]


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SimpleNamespace:
    """`serve` with Django start-up, migration, server and browser replaced by records."""
    record = SimpleNamespace(commands=[], served=[], opened=[], data=tmp_path / "data")
    for name, value in {
        "BIOHACKIT_DATA_DIR": str(record.data),
        "SECRET_KEY": "test-only",
        "FRONTEND_URL": "http://localhost:3000",
        "DISPLAY": ":0",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr(cli.sys, "platform", "linux")
    monkeypatch.setattr(cli, "get_wsgi_application", lambda: "the-app")
    monkeypatch.setattr(
        cli, "call_command", lambda *args, **kwargs: record.commands.append(args)
    )
    monkeypatch.setattr(cli.webbrowser, "open", record.opened.append)
    # The worker thread has its own tests (test_jobs_serve.py); none starts here.
    monkeypatch.setattr(cli, "start_jobs", lambda: SimpleNamespace(stop=lambda: None))

    def run_server(
        app: str, host: str, port: int, on_listening: Callable[[], None]
    ) -> None:
        record.served.append((app, host, port))
        on_listening()

    monkeypatch.setattr(cli, "run_server", run_server)
    return record


def test_serve_migrates_then_serves_and_opens_the_browser(
    started: SimpleNamespace, capsys: pytest.CaptureFixture[str], settings: Any
) -> None:
    settings.BIOHACKIT_FRONTEND_DIR = ""
    assert cli.main(["serve", "--port", "8123"]) == 0
    assert started.commands == [("migrate",)]
    assert started.served == [("the-app", "127.0.0.1", 8123)]
    assert started.opened == ["http://127.0.0.1:8123/"]
    assert started.data.is_dir()
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8123/" in out
    assert str(started.data) in out
    assert "BIOHACKIT_FRONTEND_DIR" in out
    assert out.rstrip().endswith("biohack.it has stopped.")


def test_serve_uses_the_default_port_and_can_skip_the_browser(
    started: SimpleNamespace, capsys: pytest.CaptureFixture[str], settings: Any
) -> None:
    settings.BIOHACKIT_FRONTEND_DIR = "/somewhere/out"
    assert cli.main(["serve", "--no-browser"]) == 0
    assert started.served == [("the-app", cli.DEFAULT_HOST, cli.DEFAULT_PORT)]
    assert started.opened == []
    assert "BIOHACKIT_FRONTEND_DIR" not in capsys.readouterr().out


def test_serve_does_not_open_a_browser_without_a_desktop(
    started: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DISPLAY")
    assert cli.main(["serve"]) == 0
    assert started.opened == []


def _failing(error: Exception) -> Callable[..., None]:
    def run_server(*args: object) -> None:
        raise error

    return run_server


def test_serve_explains_a_missing_server(
    started: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "run_server", _failing(cli.ServerUnavailableError()))
    assert cli.main(["serve"]) == 1
    assert "waitress" in capsys.readouterr().err


def test_serve_explains_a_port_in_use(
    started: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    busy = OSError(errno.EADDRINUSE, "Address already in use")
    monkeypatch.setattr(cli, "run_server", _failing(busy))
    assert cli.main(["serve", "--port", "8123"]) == 1
    err = capsys.readouterr().err
    assert "Port 8123 is already used" in err
    assert "--port 8124" in err


def test_serve_does_not_hide_other_socket_errors(
    started: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    denied = OSError(errno.EACCES, "Permission denied")
    monkeypatch.setattr(cli, "run_server", _failing(denied))
    with pytest.raises(OSError, match="Permission denied"):
        cli.main(["serve", "--port", "80"])


def test_a_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main([])
    assert stopped.value.code == 2
    assert "serve" in capsys.readouterr().err
