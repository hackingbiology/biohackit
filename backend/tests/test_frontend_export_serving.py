# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Django serves a Next.js static export on the API origin (x04 c2)."""

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from django.test import Client, override_settings
from django.urls import clear_url_caches

import biohackit.urls
from biohackit.frontend_views import DYNAMIC_ROUTES


def _write(root: Path, name: str, text: str) -> None:
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


@pytest.fixture
def export(tmp_path: Path) -> Iterator[Path]:
    out = tmp_path / "out"
    _write(out, "index.html", "HOME")
    _write(out, "today.html", "TODAY")
    _write(out, "labs/index.html", "LABS")
    _write(out, "labs/reports/shell.html", "REPORT-SHELL")
    _write(out, "labs/reports/shell.txt", "REPORT-RSC")
    _write(out, "protocols/shell.html", "PROTOCOL-SHELL")
    _write(out, "protocols/shell.txt", "PROTOCOL-RSC")
    _write(out, "protocols/shell/diff.html", "DIFF-SHELL")
    _write(out, "protocols/shell/diff.txt", "DIFF-RSC")
    _write(out, "404.html", "NOT-FOUND-PAGE")
    _write(out, "_next/static/chunks/app.js", "console.log(1)")
    _write(tmp_path / "secret", "settings.py", "SECRET")
    with override_settings(BIOHACKIT_FRONTEND_DIR=str(out)):
        importlib.reload(biohackit.urls)
        clear_url_caches()
        yield out
    importlib.reload(biohackit.urls)
    clear_url_caches()


def _body(response) -> str:  # noqa: ANN001
    return b"".join(response.streaming_content).decode()


def test_client_routes_fall_back_to_the_exported_page(export: Path) -> None:
    # scenario: self-contained-runtime::client-routes-fall-back-to-the-exported-page
    client = Client()
    home = client.get("/")
    assert (home.status_code, _body(home)) == (200, "HOME")
    assert _body(client.get("/today")) == "TODAY"
    assert _body(client.get("/labs")) == "LABS"
    report = client.get("/labs/reports/42")
    assert (report.status_code, _body(report)) == (200, "REPORT-SHELL")
    rsc = client.get("/labs/reports/42.txt")
    assert (rsc.status_code, _body(rsc)) == (200, "REPORT-RSC")
    assert rsc["Content-Type"].startswith("text/plain")
    missing = client.get("/nope")
    assert (missing.status_code, _body(missing)) == (404, "NOT-FOUND-PAGE")
    asset = client.get("/_next/static/chunks/app.js")
    assert asset.status_code == 200
    assert "immutable" in asset["Cache-Control"]
    assert "javascript" in asset["Content-Type"]
    assert client.head("/today").status_code == 200
    assert client.post("/today").status_code == 405


def test_every_dynamic_route_has_a_shell_fallback(export: Path) -> None:
    # scenario: self-contained-runtime::client-routes-fall-back-to-the-exported-page
    client = Client()
    expected = {
        "/protocols/7": "PROTOCOL-SHELL",
        "/protocols/7.txt": "PROTOCOL-RSC",
        "/protocols/7/diff?from=1&to=2": "DIFF-SHELL",
        "/protocols/7/diff.txt": "DIFF-RSC",
    }
    for path, body in expected.items():
        response = client.get(path)
        assert (response.status_code, _body(response)) == (200, body), path
    unknown = client.get("/protocols/7/unknown")
    assert (unknown.status_code, _body(unknown)) == (404, "NOT-FOUND-PAGE")


def test_an_exported_file_wins_over_the_shell(export: Path) -> None:
    # scenario: self-contained-runtime::client-routes-fall-back-to-the-exported-page
    _write(export, "protocols/7.html", "REAL-SEVEN")
    assert _body(Client().get("/protocols/7")) == "REAL-SEVEN"


def test_every_dynamic_frontend_route_is_in_the_route_table() -> None:
    # scenario: self-contained-runtime::every-route-works-from-the-static-build
    app = Path(__file__).resolve().parents[2] / "frontend" / "src" / "app"
    assert app.is_dir()
    missing = []
    for page in sorted(app.rglob("page.tsx")):
        route = page.parent.relative_to(app).as_posix()
        if "[" in route and route not in DYNAMIC_ROUTES:
            missing.append(f"frontend/src/app/{route}")
    assert not missing, f"no shell fallback in DYNAMIC_ROUTES for: {missing}"
    for route in DYNAMIC_ROUTES:
        assert (app / route / "page.tsx").is_file(), f"stale route table entry {route}"


def test_traversal_is_rejected(export: Path) -> None:
    # scenario: self-contained-runtime::client-routes-fall-back-to-the-exported-page
    client = Client()
    for path in (
        "/%2e%2e/secret/settings.py",
        "/../secret/settings.py",
        "/a/../../secret/settings.py",
    ):
        response = client.get(path)
        assert response.status_code == 404
        assert "SECRET" not in (
            _body(response) if response.streaming else response.content.decode()
        )


@pytest.mark.django_db
def test_backend_paths_are_never_shadowed(export: Path) -> None:
    # scenario: self-contained-runtime::backend-paths-are-never-shadowed
    client = Client()
    assert "NOT-FOUND-PAGE" not in client.get("/api/nothing/").content.decode()
    assert client.get("/api/nothing/").status_code == 404
    admin = client.get("/admin/")
    assert admin.status_code == 302 and "/admin/login/" in admin["Location"]
    assert client.get("/_allauth/browser/v1/config").status_code == 200
    assert client.get("/static/nothing.css").status_code == 404
    assert "NOT-FOUND-PAGE" not in client.get("/static/nothing.css").content.decode()


def test_unset_setting_adds_no_catch_all() -> None:
    # scenario: self-contained-runtime::client-routes-fall-back-to-the-exported-page
    with override_settings(BIOHACKIT_FRONTEND_DIR=""):
        importlib.reload(biohackit.urls)
        clear_url_caches()
        assert not any(
            getattr(p.callback, "__name__", "") == "serve_frontend"
            for p in biohackit.urls.urlpatterns
        )
        assert Client().get("/today").status_code == 404


@pytest.mark.parametrize(
    "path", ["/demo", "/demo/", "/demo.html", "/demo.txt", "/demo/index.html"]
)
def test_demo_page_is_404_with_demo_mode_off(export: Path, path: str, settings) -> None:
    # scenario: product-walkthrough::no-demo-page-on-a-real-instance
    _write(export, "demo.html", "DEMO")
    settings.BIOHACKIT_DEMO_MODE = False
    response = Client().get(path)
    assert response.status_code == 404
    assert "DEMO" != _body(response)


def test_demo_page_is_served_with_demo_mode_on(export: Path, settings) -> None:
    # scenario: product-walkthrough::banner-on-every-page
    _write(export, "demo.html", "DEMO")
    settings.BIOHACKIT_DEMO_MODE = True
    response = Client().get("/demo")
    assert response.status_code == 200
    assert _body(response) == "DEMO"
