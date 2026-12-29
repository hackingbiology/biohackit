# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Staging as one container with one volume (x04 e2 part 1).

Docker is not available where these tests run, so they read the files a deploy
uses (docker-compose.staging.yml, the root Dockerfile, .dockerignore) with the
standard library only: no YAML parser, no container is built or started.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import allauth.urls
import environ
import pytest
from django.test import Client, override_settings
from django.urls import clear_url_caches, resolve

import biohackit.urls
from biohackit import cli, dboptions

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.staging.yml"
DOCKERFILE = ROOT / "Dockerfile"
DOCKERIGNORE = ROOT / ".dockerignore"
DATA_DIR = "/data"
HOST_PORT = 18800
ANY_ADDRESS = "0.0.0.0"
SERVE_MODULE = "biohackit.cli"

_spec = importlib.util.spec_from_file_location(
    "staging_smoke", ROOT / "tools/staging/smoke.py"
)
assert _spec and _spec.loader
smoke: ModuleType = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(smoke)

Instruction = tuple[str, str]


def _compose_lines() -> list[str]:
    """The compose file without blank lines and comment lines."""
    lines = COMPOSE.read_text(encoding="utf-8").splitlines()
    return [x for x in lines if x.strip() and not x.lstrip().startswith("#")]


def _compose_code() -> str:
    return "\n".join(_compose_lines())


def _entries(section: str) -> list[str]:
    """Names declared directly under a top-level key of the compose file."""
    names: list[str] = []
    inside = False
    for line in _compose_lines():
        if not line.startswith(" "):
            inside = line.rstrip() == f"{section}:"
        elif inside and (match := re.fullmatch(r"  ([\w.-]+):.*", line)):
            names.append(match.group(1))
    return names


def _list_items(key: str) -> list[str]:
    """Items of every `key:` list of the compose file, without quotes."""
    items: list[str] = []
    indent: int | None = None
    for line in _compose_lines():
        depth = len(line) - len(line.lstrip())
        if line.strip() == f"{key}:":
            indent = depth
        elif indent is not None and depth > indent and line.lstrip().startswith("- "):
            items.append(line.lstrip()[2:].strip().strip("\"'"))
        else:
            indent = None
    return items


def _compose_environment() -> dict[str, str]:
    """Name and raw value of every entry of the service `environment:`."""
    found: dict[str, str] = {}
    inside = False
    for line in _compose_lines():
        if line.strip() == "environment:":
            inside = True
        elif inside and (match := re.fullmatch(r"      ([A-Z_]+): (.*)", line)):
            found[match.group(1)] = match.group(2).strip("\"'")
        else:
            inside = False
    return found


def _compose_command() -> list[str]:
    """The shell steps of the service `command:`, in order."""
    match = re.search(r'sh -c "(.*?)"', _compose_code(), re.S)
    assert match, "the service command must be one `sh -c` line"
    return [" ".join(step.split()) for step in match.group(1).split("&&")]


def _instructions() -> list[Instruction]:
    """(keyword, arguments) of every Dockerfile instruction, continuations joined."""
    text = DOCKERFILE.read_text(encoding="utf-8").replace("\\\n", " ")
    lines = [x.strip() for x in text.splitlines()]
    pairs = [x.split(None, 1) for x in lines if x and not x.startswith("#")]
    return [(pair[0].upper(), pair[1]) for pair in pairs]


def _stages() -> list[list[Instruction]]:
    stages: list[list[Instruction]] = []
    for keyword, arguments in _instructions():
        if keyword == "FROM":
            stages.append([])
        stages[-1].append((keyword, arguments))
    return stages


def _env(stage: list[Instruction]) -> dict[str, str]:
    pairs = [a.split("=", 1) for keyword, a in stage if keyword == "ENV"]
    return {name: value.strip('"') for name, value in pairs}


def _serve_arguments(command: str) -> list[str]:
    """What follows `python -m biohackit.cli` in a shell or JSON-array command."""
    words = shlex.split(command.strip("[]").replace(",", " "))
    return words[words.index(SERVE_MODULE) + 1 :]


def _glob_regex(pattern: str) -> re.Pattern[str]:
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern[i] in "*?":
            out += "[^/]*" if pattern[i] == "*" else "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out)


def _ignore_rules() -> list[tuple[bool, re.Pattern[str]]]:
    """(brings back?, pattern) of every .dockerignore line, in file order."""
    lines = [x.strip() for x in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()]
    kept = [x for x in lines if x and not x.startswith("#")]
    return [(x.startswith("!"), _glob_regex(x.lstrip("!").strip("/"))) for x in kept]


def _in_build_context(path: str) -> bool:
    """Docker's rule: the last line matching the path or one of its folders wins."""
    parts = path.strip("/").split("/")
    prefixes = ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
    included = True
    for brings_back, pattern in _ignore_rules():
        if any(pattern.fullmatch(prefix) for prefix in prefixes):
            included = brings_back
    return included


def _tracked(path: str) -> bool:
    """True when git has the file, or at least one file of the folder."""
    listed = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--", path],
        capture_output=True,
        text=True,
        check=True,
    )
    return bool(listed.stdout.strip())


# scenario: self-contained-runtime::staging-compose-has-one-service-and-one-volume
def test_compose_has_one_service_built_from_the_root_dockerfile() -> None:
    assert len(_entries("services")) == 1
    lines = [line.strip() for line in _compose_lines()]
    assert "context: ." in lines
    assert "dockerfile: Dockerfile" in lines
    assert not [x for x in lines if x.startswith(("image:", "depends_on:"))]


# scenario: self-contained-runtime::staging-compose-has-one-service-and-one-volume
def test_compose_has_one_named_volume_on_the_data_directory() -> None:
    volumes = _entries("volumes")
    assert len(volumes) == 1
    assert _list_items("volumes") == [f"{volumes[0]}:{DATA_DIR}"]
    image_env = _env(_stages()[-1])
    assert image_env["BIOHACKIT_DATA_DIR"] == DATA_DIR
    # Uploads are inside the data directory, so the one volume holds them (Q1425).
    assert image_env["PRIVATE_MEDIA_ROOT"] == f"{DATA_DIR}/{cli.PRIVATE_MEDIA_DIR}"


# scenario: self-contained-runtime::staging-compose-has-one-service-and-one-volume
def test_compose_publishes_only_18800_on_the_serve_port() -> None:
    assert _list_items("ports") == [f"{HOST_PORT}:{cli.DEFAULT_PORT}"]
    serve = _serve_arguments(_compose_command()[-1])
    assert cli.build_parser().parse_args(serve).port == cli.DEFAULT_PORT


# scenario: self-contained-runtime::staging-compose-has-one-service-and-one-volume
# scenario: self-contained-runtime::no-second-service-is-needed
def test_staging_names_no_database_server() -> None:
    for path in (COMPOSE, DOCKERFILE):
        text = path.read_text(encoding="utf-8").lower()
        for word in ("database_url", "postgres", "timescale", "gunicorn", "redis"):
            assert word not in text, f"{path.name} names {word}"


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_only_secret_key_has_no_default() -> None:
    code = _compose_code()
    variables = re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(..)", code)
    assert variables, "the compose file reads no variable"
    # ":-" gives a default, ":?" stops the start with a message when the value is missing.
    assert {operator for _, operator in variables} == {":-", ":?"}
    required = {name for name, operator in variables if operator == ":?"}
    assert required == {"SECRET_KEY"}
    # No `$NAME` without braces (it has no default) and no file of extra settings.
    assert not re.search(r"\$(?!\{)", code)
    assert "env_file" not in code


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_compose_start_migrates_seeds_then_serves() -> None:
    steps = _compose_command()
    assert steps[:-1] == [
        "python manage.py migrate --noinput",
        "python manage.py seed_demo",
    ]
    assert steps[-1].startswith(f"exec python -m {SERVE_MODULE} serve ")
    args = cli.build_parser().parse_args(_serve_arguments(steps[-1]))
    assert args.host == ANY_ADDRESS
    assert args.no_browser
    assert not args.no_jobs
    # Demo mode and the demo dataset are a later task (x05 b3b).
    code = _compose_code()
    assert "BIOHACKIT_DEMO_MODE" not in code
    assert "load_demo" not in code


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_dockerfile_ends_in_the_serve_command() -> None:
    keyword, arguments = _instructions()[-1]
    assert keyword == "CMD"
    words = shlex.split(arguments.strip("[]").replace(",", " "))
    assert words[:3] == ["python", "-m", SERVE_MODULE]
    args = cli.build_parser().parse_args(_serve_arguments(arguments))
    assert args.handler is cli.serve
    assert args.host == ANY_ADDRESS
    assert args.port == cli.DEFAULT_PORT
    assert args.no_browser
    assert args.data_dir is None  # the data directory comes from BIOHACKIT_DATA_DIR
    final = _stages()[-1]
    assert ("EXPOSE", str(cli.DEFAULT_PORT)) in final
    assert ("VOLUME", DATA_DIR) in final
    assert "runserver" not in DOCKERFILE.read_text(encoding="utf-8")


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_dockerfile_builds_the_static_export_and_serves_it() -> None:
    build, final = _stages()
    assert _env(build)["NOINDEX"] == "1"
    export_set = build.index(("ENV", "BIOHACKIT_STATIC_EXPORT=1"))
    assert export_set < build.index(("RUN", "pnpm build"))
    stage_name = build[0][1].split(" AS ")[1]
    workdir = next(a for keyword, a in build if keyword == "WORKDIR")
    copies = [a.split() for keyword, a in final if keyword == "COPY"]
    exported = [c for c in copies if c[0] == f"--from={stage_name}"]
    assert exported == [
        [
            f"--from={stage_name}",
            f"{workdir}/out",
            _env(final)["BIOHACKIT_FRONTEND_DIR"],
        ]
    ]
    assert ("RUN", "uv sync --frozen --no-dev") in final


def _build_settings() -> dict[str, str]:
    """ENV of the frontend stage that is set before `pnpm build` runs."""
    build = _stages()[0]
    return _env(build[: build.index(("RUN", "pnpm build"))])


# A process that drops the first interrupt and exits with 7 on the second.
DROPS_ONE_INTERRUPT = """
import signal, sys, time
seen = []
def on_interrupt(number, frame):
    seen.append(number)
    if len(seen) == 2:
        sys.exit(7)
signal.signal(signal.SIGINT, on_interrupt)
print("ready", flush=True)
while True:
    time.sleep(0.05)
"""


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_stops_a_server_that_dropped_the_first_interrupt(monkeypatch) -> None:
    monkeypatch.setattr(smoke, "STOP_WAIT_SECONDS", 0.5)
    server = subprocess.Popen(
        [sys.executable, "-c", DROPS_ONE_INTERRUPT], stdout=subprocess.PIPE
    )
    assert server.stdout and server.stdout.readline() == b"ready\n"
    assert smoke.stop(server) == 7


# scenario: self-contained-runtime::container-start-needs-only-secret-key
# scenario: self-contained-runtime::no-second-service-is-needed
def test_export_calls_the_api_on_the_origin_that_served_it() -> None:
    # Empty, not absent: the frontend falls back to http://localhost:8000 when the
    # variable is not set at build time (frontend/src/lib/api.ts).
    assert _build_settings()["NEXT_PUBLIC_API_URL"] == ""
    api = (ROOT / "frontend/src/lib/api.ts").read_text(encoding="utf-8")
    assert f'process.env.NEXT_PUBLIC_API_URL ?? "{smoke.FALLBACK_API_ORIGIN}"' in api
    # The value cannot be changed at build or start time by the compose file.
    assert "NEXT_PUBLIC_API_URL" not in _compose_code()
    assert not [a for keyword, a in _instructions() if keyword == "ARG"]


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_builds_the_export_with_the_settings_of_the_image() -> None:
    settings = _build_settings()
    assert {name: settings[name] for name in smoke.BUILD_ENV} == smoke.BUILD_ENV


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_reports_exported_files_that_name_another_origin(tmp_path: Path) -> None:
    chunks = tmp_path / "_next" / "static"
    chunks.mkdir(parents=True)
    (tmp_path / "index.html").write_text("<p>ok</p>", encoding="utf-8")
    (chunks / "good.js").write_text('fetch("/api/")', encoding="utf-8")
    assert smoke.files_with_other_origin(tmp_path) == []
    (chunks / "bad.js").write_text(
        f'fetch("{smoke.FALLBACK_API_ORIGIN}/api/")', encoding="utf-8"
    )
    assert smoke.files_with_other_origin(tmp_path) == ["_next/static/bad.js"]


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_every_copied_path_is_in_the_repository_and_in_the_build_context() -> None:
    sources: list[str] = []
    for keyword, arguments in _instructions():
        words = arguments.split()
        if keyword == "COPY" and not words[0].startswith("--from="):
            sources += words[:-1]
    assert {"backend", "frontend", "backend/uv.lock"} <= set(sources)
    for source in sources:
        assert (ROOT / source).exists(), f"{source} is missing"
        assert _tracked(source), f"{source} is not in git"
        assert _in_build_context(source), f"{source} is excluded by .dockerignore"


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_build_context_leaves_out_local_settings_and_installed_files() -> None:
    for path in (
        ".env",
        ".git/config",
        "docs/STAGING.md",
        "backend/.env",
        "backend/.venv/bin/python",
        "backend/private_media/original.pdf",
        "backend/core/__pycache__/models.cpython-312.pyc",
        "frontend/.env.local",
        "frontend/node_modules/next/package.json",
        "frontend/out/index.html",
    ):
        assert not _in_build_context(path), f"{path} would be sent to the build"
    for path in (
        "backend/manage.py",
        "backend/biohackit/cli.py",
        "backend/uv.lock",
        "frontend/package.json",
        "frontend/pnpm-lock.yaml",
        "frontend/src/app/layout.tsx",
    ):
        assert _in_build_context(path), f"{path} is missing from the build"


HIDDEN_PAGES = (
    "/admin/",
    "/admin/login/",
    "/accounts/login/",
    "/accounts/signup/",
    "/accounts/password/reset/",
    "/accounts/logout/",
    "/accounts/2fa/",
    "/accounts/3rdparty/",
)


def _reload_routes() -> None:
    importlib.reload(allauth.urls)
    importlib.reload(biohackit.urls)
    clear_url_caches()


@pytest.fixture
def server_pages_hidden(tmp_path: Path) -> Iterator[None]:
    """The routes as staging has them: export served, server pages switched off."""
    (tmp_path / "404.html").write_text("NOT-FOUND-PAGE", encoding="utf-8")
    with override_settings(
        BIOHACKIT_HIDE_SERVER_PAGES=True,
        HEADLESS_ONLY=True,
        BIOHACKIT_FRONTEND_DIR=str(tmp_path),
    ):
        _reload_routes()
        yield
    _reload_routes()


# scenario: self-contained-runtime::staging-does-not-route-the-server-rendered-pages
def test_compose_switches_the_server_rendered_pages_off() -> None:
    assert _compose_environment()["BIOHACKIT_HIDE_SERVER_PAGES"] == "true"
    settings = (ROOT / "backend/biohackit/settings.py").read_text(encoding="utf-8")
    assert 'env.bool("BIOHACKIT_HIDE_SERVER_PAGES", default=False)' in settings
    assert "HEADLESS_ONLY = BIOHACKIT_HIDE_SERVER_PAGES" in settings


# scenario: self-contained-runtime::staging-does-not-route-the-server-rendered-pages
@pytest.mark.django_db
def test_hidden_server_pages_answer_404(server_pages_hidden: None) -> None:
    client = Client()
    for path in HIDDEN_PAGES:
        response = client.get(path)
        assert response.status_code == 404, path
        # Django answers, not the exported "page not found" page.
        assert not response.streaming, path
    assert client.post("/admin/login/", {"username": "a"}).status_code == 404
    assert client.post("/accounts/login/", {"login": "a"}).status_code == 404
    # The sign-in API of the user interface and the API stay.
    assert client.get("/_allauth/browser/v1/config").status_code == 200
    assert client.get("/api/public/protocols/").status_code == 200
    # Third-party sign-in comes back to a callback under /accounts/.
    callback = resolve("/accounts/discourse_connect/callback/")
    assert callback.url_name == "discourse_connect_callback"


# scenario: self-contained-runtime::staging-does-not-route-the-server-rendered-pages
@pytest.mark.django_db
def test_server_pages_are_routed_by_default() -> None:
    client = Client()
    admin = client.get("/admin/")
    assert admin.status_code == 302 and "/admin/login/" in admin["Location"]
    assert client.get("/accounts/login/").status_code == 200


STATUS_OF_HIDDEN_PAGES = """
import django
django.setup()
from django.conf import settings
from django.test import Client
print(settings.HEADLESS_ONLY, Client().get("/admin/").status_code,
      Client().get("/accounts/login/").status_code)
"""


# scenario: self-contained-runtime::staging-does-not-route-the-server-rendered-pages
def test_the_compose_value_hides_the_pages_in_a_fresh_process(tmp_path: Path) -> None:
    env = smoke.container_environment(tmp_path, tmp_path / "out")
    env["BIOHACKIT_HIDE_SERVER_PAGES"] = _compose_environment()[
        "BIOHACKIT_HIDE_SERVER_PAGES"
    ]
    env.update(DJANGO_SETTINGS_MODULE="biohackit.settings", ALLOWED_HOSTS="testserver")
    done = subprocess.run(
        [sys.executable, "-c", STATUS_OF_HIDDEN_PAGES],
        cwd=ROOT / "backend",
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.split() == ["True", "404", "404"]


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_sets_every_setting_of_the_compose_file() -> None:
    assert set(smoke.COMPOSE_ENV) == set(_compose_environment())
    assert set(smoke.EXPECTED_STATUS) >= {"/admin/", "/accounts/login/"}
    assert smoke.SQLITE_FILE_NAME == dboptions.SQLITE_FILE_NAME


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_never_uses_the_database_of_a_local_env_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgres://someone@db.invalid/real")
    env = smoke.container_environment(tmp_path / "data", tmp_path / "out")
    assert env["DATABASE_URL"] == ""
    assert env["BIOHACKIT_DATA_DIR"] == str(tmp_path / "data")
    # What settings.py and cli.py do with backend/.env: absent keys are filled.
    local = tmp_path / ".env"
    lines = [f"{name}=from-the-file" for name in ("DATABASE_URL", *smoke.COMPOSE_ENV)]
    local.write_text("\n".join([*lines, "ONLY_IN_FILE=1"]), encoding="utf-8")
    monkeypatch.setattr(environ.Env, "ENVIRON", env)
    environ.Env.read_env(local, overwrite=False)
    assert env["ONLY_IN_FILE"] == "1"
    assert env["DATABASE_URL"] == ""
    assert {name: env[name] for name in smoke.COMPOSE_ENV} == smoke.COMPOSE_ENV
    assert "DATABASE_URL" in os.environ  # the caller's environment is not changed


# scenario: self-contained-runtime::container-start-needs-only-secret-key
def test_smoke_stops_when_the_database_file_is_not_in_the_data_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[str] = []

    def record(command: list[str], **_: object) -> None:
        ran.append(command[2])

    monkeypatch.setattr(smoke.subprocess, "run", record)
    assert not smoke.migrate_and_seed(tmp_path, {})
    assert ran == ["migrate"]
    (tmp_path / smoke.SQLITE_FILE_NAME).write_bytes(b"")
    assert smoke.migrate_and_seed(tmp_path, {})
    assert ran == ["migrate", "migrate", "seed_demo"]
