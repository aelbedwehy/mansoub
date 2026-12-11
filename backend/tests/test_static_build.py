"""The Cloudflare Pages build (tools/static/build_static.py) must be complete and safe to ship."""

import importlib.util
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def dist(tmp_path_factory) -> Path:
    spec = importlib.util.spec_from_file_location("build_static", REPO_ROOT / "tools" / "static" / "build_static.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    out = tmp_path_factory.mktemp("dist")
    module.build(out)
    return out


def test_entry_pages_and_config_exist(dist: Path) -> None:
    for name in ("index", "flood-ops", "lab", "resilyx", "styleguide", "404"):
        assert (dist / f"{name}.html").is_file(), name
    for name in ("_headers", "_redirects", "favicon.ico", "static/demo/manifest.json", "static/vendor/leaflet/leaflet.js"):
        assert (dist / name).is_file(), name
    assert not (dist / "static" / "admin.html").exists()


def test_every_html_forces_static_demo_mode(dist: Path) -> None:
    pages = list(dist.rglob("*.html"))
    assert pages
    for page in pages:
        assert '<meta name="mansoub-static" content="1">' in page.read_text(encoding="utf-8"), page


def test_root_redirects_autoplay_to_ops(dist: Path) -> None:
    assert "location.replace('/flood-ops'" in (dist / "index.html").read_text(encoding="utf-8")


def test_headers_are_public_site_safe(dist: Path) -> None:
    headers = (dist / "_headers").read_text(encoding="utf-8")
    assert "X-Content-Type-Options: nosniff" in headers
    assert "frame-ancestors 'none'" in headers
    assert "immutable" in headers
    assert "noindex" not in headers.lower()


def test_no_oversized_files_or_secrets(dist: Path) -> None:
    files = [p for p in dist.rglob("*") if p.is_file()]
    assert len(files) < 20_000
    assert all(p.stat().st_size <= 25 * 1024 * 1024 for p in files)
    assert not [p for p in files if p.name.startswith(".env")]
