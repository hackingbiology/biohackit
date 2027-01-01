# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Smoke of the staging container without Docker (x04 e2, docs/STAGING.md).

It runs, on this machine, the steps of the root Dockerfile and of
docker-compose.staging.yml: copy frontend/ without installed or built files to a
temporary folder, install it from the frozen lockfile and build the static export
(BIOHACKIT_STATIC_EXPORT=1), then `migrate`, `seed_demo`,
`link_substances --offline`, `seed_reference`, `load_demo` and `biohackit serve` on an empty temporary data directory, and request two pages, one API
route and the server-rendered pages that staging does not route (/admin/,
/accounts/login/). Then it enters as each demo persona and reads their lab reports.
Unlike the container, the smoke stops when `link_substances`, `seed_reference` or
`load_demo` fails.
Nothing is installed or built inside the repository, and the steps never use the
database of backend/.env: DATABASE_URL is set to empty and the smoke stops when the
SQLite file is not in the temporary data directory after `migrate`.

It does not build or start a container: the image itself stays unchecked.

Usage: backend/.venv/bin/python tools/staging/smoke.py

Standard library only. Exit codes: 0 when the pages and the API route returned 200,
the unrouted pages returned 404, each of the three personas has a lab report and no
exported file names http://localhost:8000 (the API fallback origin), 1 otherwise.
"""

from __future__ import annotations

import http.cookiejar
import importlib.util
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
# What .dockerignore keeps out of the frontend build.
NOT_COPIED = shutil.ignore_patterns("node_modules", ".next", "out", "coverage", ".env*")
# The Node version of tools/mobile/mobile_gate.py; the image uses node:20-slim.
NODE_VERSION = "20.20.2"
# The build settings of stage 1 of the Dockerfile (a test keeps the two equal).
# The empty API address makes the browser call the origin that served the page.
BUILD_ENV = {"BIOHACKIT_STATIC_EXPORT": "1", "NOINDEX": "1", "NEXT_PUBLIC_API_URL": ""}
# What frontend/src/lib/api.ts uses when NEXT_PUBLIC_API_URL is not set at build
# time; an export that contains it sends the visitor's browser to their own machine.
FALLBACK_API_ORIGIN = "http://localhost:8000"
PAGE = "/"
# A route that answers without an account (protocols/public_urls.py).
API_ROUTE = "/api/public/protocols/"
# The pages Django renders itself are not routed on staging
# (BIOHACKIT_HIDE_SERVER_PAGES in the compose file).
EXPECTED_STATUS = {
    PAGE: 200,
    "/demo": 200,
    API_ROUTE: 200,
    "/admin/": 404,
    "/admin/login/": 404,
    "/accounts/login/": 404,
    "/accounts/signup/": 404,
}
# The personas of data/demo/personas.json (a test keeps the two equal).
PERSONAS = ["self-tracker", "clinician-guided-protocol", "n-of-1-researcher"]
# The `manage.py` steps of the compose command (a test keeps the two equal).
START_STEPS = (
    ["migrate", "--noinput"],
    ["seed_demo"],
    ["link_substances", "--offline"],
    ["seed_reference"],
    ["load_demo", "--personas", "../data/demo/personas.json"],
)
# The file of backend/biohackit/dboptions.py (a test keeps the two equal).
SQLITE_FILE_NAME = "biohackit.sqlite3"
# The `environment:` of docker-compose.staging.yml with its defaults (a test keeps
# the keys equal); the host name is this machine instead of the staging address.
COMPOSE_ENV = {
    "SECRET_KEY": "smoke-only",
    "DEBUG": "false",
    "NOINDEX": "true",
    "BIOHACKIT_HIDE_SERVER_PAGES": "true",
    "EMAIL_BACKEND": "django.core.mail.backends.console.EmailBackend",
    "ALLOWED_HOSTS": "localhost,127.0.0.1",
    "CSRF_TRUSTED_ORIGINS": "http://127.0.0.1",
    "CORS_ALLOWED_ORIGINS": "http://127.0.0.1",
    "FRONTEND_URL": "http://127.0.0.1",
    "BIOHACKIT_DEMO_MODE": "true",
    "DEMO_USERNAME": "",
    "BIOHACKIT_DEMO_PASSWORD": "enter-the-demo",
    "DRF_NUM_PROXIES": "0",
}
START_TIMEOUT_SECONDS = 300
STOP_ATTEMPTS = 6
STOP_WAIT_SECONDS = 5
SERVE = ["serve", "--host", "0.0.0.0", "--no-browser"]
# Used only where waitress is not installed (docs/QUESTIONS.md Q1424): the same
# `main()` with the standard-library server, as in backend/tests/test_cli_serve.py.
STAND_IN = """
import sys
from wsgiref.simple_server import make_server

from biohackit import cli


def run_server(wsgi_app, host, port, on_listening):
    with make_server(host, port, wsgi_app) as server:
        on_listening()
        server.serve_forever()


cli.run_server = run_server
raise SystemExit(cli.main(sys.argv[1:]))
"""


def build_export(scratch: Path) -> Path:
    """Stage 1 of the Dockerfile in a copy of frontend/; returns the export folder."""
    shutil.copytree(ROOT / "frontend", scratch, ignore=NOT_COPIED)
    env = {**os.environ, **BUILD_ENV}
    pnpm = ["pnpm", f"--config.use-node-version={NODE_VERSION}"]
    for step in (["install", "--frozen-lockfile"], ["build"]):
        subprocess.run([*pnpm, *step], cwd=scratch, env=env, check=True)
    return scratch / "out"


def files_with_other_origin(export: Path) -> list[str]:
    """Exported files that still name the API fallback origin, relative paths."""
    needle = FALLBACK_API_ORIGIN.encode()
    files = sorted(p for p in export.rglob("*") if p.is_file())
    return [str(p.relative_to(export)) for p in files if needle in p.read_bytes()]


def container_environment(data_dir: Path, export: Path) -> dict[str, str]:
    """The settings of the image and of the staging compose file, on this machine.

    Every key is set, never only removed: settings.py and cli.py fill the keys that
    are absent from backend/.env, so a removed DATABASE_URL would come back from a
    developer's file and the steps would run on that database. An empty value is
    kept and selects SQLite in the data directory.
    """
    return {
        **os.environ,
        **COMPOSE_ENV,
        "DATABASE_URL": "",
        "BIOHACKIT_FRONTEND_DIR": str(export),
        "BIOHACKIT_DATA_DIR": str(data_dir),
        "PRIVATE_MEDIA_ROOT": str(data_dir / "private_media"),
        "PYTHONUNBUFFERED": "1",
    }


def prepare_database(data_dir: Path, env: dict[str, str]) -> bool:
    """Run START_STEPS; False when the database file is not in `data_dir`."""
    for step in START_STEPS:
        subprocess.run(
            [sys.executable, "manage.py", *step], cwd=BACKEND, env=env, check=True
        )
        if not (data_dir / SQLITE_FILE_NAME).is_file():
            print(f"{step[0]}: {SQLITE_FILE_NAME} is not in the temporary data folder")
            print("the step ran on another database; stopping before serve")
            return False
    return True


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def serve_command(port: int) -> list[str]:
    arguments = [*SERVE, "--port", str(port)]
    if importlib.util.find_spec("waitress"):
        print("server: waitress")
        return [sys.executable, "-m", "biohackit.cli", *arguments]
    print("server: standard-library stand-in (waitress is not installed here)")
    return [sys.executable, "-c", STAND_IN, *arguments]


def fetch(url: str) -> int:
    """Status of GET `url`, retried until the server answers."""
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while True:
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                robots = response.headers.get("X-Robots-Tag")
                kind = response.headers.get("Content-Type")
                print(
                    f"GET {url} -> {response.status} ({kind}, X-Robots-Tag: {robots})"
                )
                return int(response.status)
        except urllib.error.HTTPError as exc:
            print(f"GET {url} -> {exc.code}")
            return exc.code
        except OSError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.5)


def read_json(
    opener: urllib.request.OpenerDirector, url: str, body: dict[str, str] | None = None
) -> Any:
    """JSON answer to GET `url`, or to POST when there is a body."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with opener.open(request, timeout=30) as response:
        return json.load(response)


def reports_by_persona(origin: str) -> dict[str, int]:
    """Enter as every persona the demo page lists; how many lab reports each one has."""
    found: dict[str, int] = {}
    for persona in read_json(
        urllib.request.build_opener(), f"{origin}/api/demo/personas"
    ):
        cookies = urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        visitor = urllib.request.build_opener(cookies)
        name = persona["username"]
        login = {"username": name, "password": persona["password"]}
        read_json(visitor, f"{origin}/api/demo/login", login)
        found[name] = read_json(visitor, f"{origin}/api/labs/reports/")["count"]
    print(f"lab reports read as each persona: {found}")
    return found


def personas_have_reports(found: dict[str, int]) -> bool:
    return sorted(found) == sorted(PERSONAS) and all(found.values())


def stop(server: subprocess.Popen[bytes]) -> int:
    """Send SIGINT (the STOPSIGNAL of the image) until the server exits.

    The standard-library stand-in logs and drops an interrupt that arrives while
    it finishes a response, so one signal is not always enough. A server that
    ignores every signal is killed, so that no process is left behind.
    """
    for _ in range(STOP_ATTEMPTS):
        server.send_signal(signal.SIGINT)
        try:
            return server.wait(timeout=STOP_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            continue
    server.kill()
    return server.wait()


def smoke(data_dir: Path, export: Path) -> bool:
    env = container_environment(data_dir, export)
    if not prepare_database(data_dir, env):
        return False
    port = free_port()
    origin = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(serve_command(port), cwd=BACKEND, env=env)
    try:
        statuses = {path: fetch(f"{origin}{path}") for path in EXPECTED_STATUS}
        reports = reports_by_persona(origin)
    finally:
        print(f"serve exit code after SIGINT: {stop(server)}")
    print("data directory:", sorted(p.name for p in data_dir.iterdir()))
    return statuses == EXPECTED_STATUS and personas_have_reports(reports)


def main() -> int:
    sys.stdout.reconfigure(
        line_buffering=True
    )  # keep our lines in order with the steps'
    with tempfile.TemporaryDirectory(prefix="biohackit-smoke-") as tmp:
        export = build_export(Path(tmp) / "frontend")
        pages = sum(1 for _ in export.rglob("*.html"))
        print(
            f"export: {pages} html files, index.html: {(export / 'index.html').is_file()}"
        )
        stray = files_with_other_origin(export)
        print(f"export: files naming {FALLBACK_API_ORIGIN}: {stray or 'none'}")
        passed = smoke(Path(tmp) / "data", export) and not stray
    print("smoke: ok" if passed else "smoke: FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
