# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""``biohackit serve``: the whole application in one process (x04 d1).

It creates the data directory, applies pending migrations, then serves the API and
the exported user interface on one local address with a pure-Python WSGI server.
Once the address is bound it starts the background jobs in a worker thread (x04 d2,
``--no-jobs`` turns it off).
Settings precedence: the real environment, then ``backend/.env``, then the defaults
this command fills in (a secret key kept in the data directory, ``FRONTEND_URL``,
``PRIVATE_MEDIA_ROOT`` inside the data directory).
"""

from __future__ import annotations

import argparse
import errno
import os
import secrets
import sys
import webbrowser
from collections.abc import Callable, Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import environ
from django.conf import settings
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

from biohackit.dboptions import default_data_dir, ensure_data_dir

if TYPE_CHECKING:
    from wsgiref.types import WSGIApplication

    from jobs.worker import Worker

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "127.0.0.1"  # this computer only
DEFAULT_PORT = 8000  # the one default port of `biohackit serve` (Q1420)
SECRET_KEY_FILE = "secret_key"
PRIVATE_MEDIA_DIR = "private_media"  # uploaded originals, inside the data directory
_ANY_ADDRESS = {"0.0.0.0", "::"}
_DISPLAY_VARIABLES = ("DISPLAY", "WAYLAND_DISPLAY")


class ServerUnavailableError(RuntimeError):
    """The WSGI server package is not installed."""


def local_url(host: str, port: int) -> str:
    """The address a browser on this computer opens for ``host:port``."""
    if host in _ANY_ADDRESS:
        host = DEFAULT_HOST
    if ":" in host:
        host = f"[{host}]"
    return f"http://{host}:{port}/"


def load_or_create_secret_key(data_dir: Path) -> str:
    """The Django secret key of this data directory, created on first start.

    It lives next to the database (owner-only) so that a copied data directory
    keeps its sign-in sessions.
    """
    path = data_dir / SECRET_KEY_FILE
    if path.is_file():
        stored = path.read_text(encoding="ascii").strip()
        if stored:
            return stored
    key = secrets.token_urlsafe(50)
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(key, encoding="ascii")
    return key


def prepare_environment(
    env: MutableMapping[str, str], data_dir_option: str | None, url: str
) -> Path:
    """Fill in what Django needs to start; returns the (created) data directory.

    ``DATABASE_URL`` is left alone: unset means the SQLite file in the data directory.
    """
    env.setdefault("DJANGO_SETTINGS_MODULE", "biohackit.settings")
    if data_dir_option:
        env["BIOHACKIT_DATA_DIR"] = str(Path(data_dir_option).expanduser().resolve())
    data_dir = ensure_data_dir(default_data_dir(sys.platform, env, Path.home()))
    if not env.get("SECRET_KEY"):
        env["SECRET_KEY"] = load_or_create_secret_key(data_dir)
    env.setdefault("FRONTEND_URL", url.rstrip("/"))
    # Uploaded originals (health data) stay inside the owner-only data directory.
    env.setdefault("PRIVATE_MEDIA_ROOT", str(data_dir / PRIVATE_MEDIA_DIR))
    return data_dir


def has_desktop(platform: str, env: Mapping[str, str]) -> bool:
    """False on a Linux machine without a graphical session (a server, a container)."""
    if platform in {"darwin", "win32"}:
        return True
    return any(env.get(name) for name in _DISPLAY_VARIABLES)


def run_server(
    wsgi_app: WSGIApplication,
    host: str,
    port: int,
    on_listening: Callable[[], None],
) -> None:
    """Serve ``wsgi_app`` until interrupted (Ctrl+C); the server is imported lazily.

    ``on_listening`` is called once the address is bound, before requests are served.
    """
    try:
        from waitress import create_server
    except ImportError as exc:
        raise ServerUnavailableError from exc
    server = create_server(wsgi_app, host=host, port=port)
    on_listening()
    server.run()


def _announce(url: str, data_dir: Path, ui_included: bool, open_browser: bool) -> None:
    print(f"biohack.it is running. Open this address in your browser: {url}")
    print(f"Your data is kept in this folder: {data_dir}")
    if not ui_included:
        print(
            "The pages of the app are not part of this install, so only the API "
            "answers. Set BIOHACKIT_FRONTEND_DIR to the folder of the built pages."
        )
    print("To stop, press Ctrl+C.", flush=True)
    if open_browser:
        webbrowser.open(url)


def start_jobs() -> Worker:
    """Start the background jobs of this process (x04 d2); returns the worker.

    Jobs left running by an earlier stop are queued again first. Call it only once
    the address is bound: a start that fails because another ``biohackit serve``
    holds the port must not touch the jobs that process is running. The import
    waits until Django has loaded the apps.
    """
    from jobs import worker

    worker.recover()
    return worker.start()


def serve(args: argparse.Namespace) -> int:
    """Run the application; returns the process exit code."""
    environ.Env.read_env(BACKEND_DIR / ".env", overwrite=False)
    url = local_url(args.host, args.port)
    data_dir = prepare_environment(os.environ, args.data_dir, url)
    application = get_wsgi_application()
    call_command("migrate", interactive=False, verbosity=0)
    ui_included = bool(settings.BIOHACKIT_FRONTEND_DIR)
    open_browser = not args.no_browser and has_desktop(sys.platform, os.environ)
    workers: list[Worker] = []

    def on_listening() -> None:
        if not args.no_jobs:
            workers.append(start_jobs())
        _announce(url, data_dir, ui_included, open_browser)

    try:
        return _serve_requests(application, args, on_listening)
    finally:
        for jobs in workers:
            jobs.stop()


def _serve_requests(
    application: WSGIApplication,
    args: argparse.Namespace,
    on_listening: Callable[[], None],
) -> int:
    """Answer requests until interrupted; returns the process exit code."""
    try:
        run_server(application, args.host, args.port, on_listening)
    except ServerUnavailableError:
        print(
            "The web server package (waitress) is not installed. "
            "Install biohack.it again, then run this command once more.",
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        print(
            f"Port {args.port} is already used by another program. "
            f"Choose another one, for example: biohackit serve --port {args.port + 1}",
            file=sys.stderr,
        )
        return 1
    print("biohack.it has stopped.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="biohackit", description="biohack.it on your own computer."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    serve_parser = commands.add_parser(
        "serve",
        help="Start biohack.it and print the address to open in your browser.",
    )
    serve_parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=(
            f"Address to listen on (default {DEFAULT_HOST}: this computer only). "
            "For any other address, also list it in ALLOWED_HOSTS."
        ),
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port to listen on (default {DEFAULT_PORT}).",
    )
    serve_parser.add_argument(
        "--data-dir",
        help=(
            "Folder that holds your data (default: BIOHACKIT_DATA_DIR, "
            "else a biohackit folder in your user profile)."
        ),
    )
    serve_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the browser; only print the address.",
    )
    serve_parser.add_argument(
        "--no-jobs",
        action="store_true",
        help=(
            "Do not run background jobs in this process "
            "(another command, manage.py run_jobs, runs them)."
        ),
    )
    serve_parser.set_defaults(handler=serve)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handler: Callable[[argparse.Namespace], int] = args.handler
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
