# SPDX-License-Identifier: AGPL-3.0-or-later
"""Django serves a Next.js static export on the API origin (x04 c2)."""

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from django.test import Client, override_settings
from django.urls import clear_url_caches

import biohackit.urls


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
