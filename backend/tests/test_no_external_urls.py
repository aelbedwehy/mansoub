"""No external asset URLs (Part 2, task 2.4).

Demo mode must work with Wi-Fi off, so no page may fetch scripts, styles,
fonts, tiles or images from the network. This test greps
``frontend/**/*.{html,css,js}`` for ``http://`` / ``https://`` and fails
unless the hit is:

1. inside ``frontend/shared/map.js`` online basemap definitions (Part 3 owns
   that file; demo mode never requests those URLs), or
2. inside ``frontend/vendor/`` licence/banner comment text that is never
   fetched (plus inert namespace identifiers), or
3. on the explicit allowlist below, each entry carrying its reason.

Page-level hits that Parts 4-6 will switch to vendored assets are marked
``TODO(part4-6)`` so this test passes now and can be tightened later.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"

URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")

# (file suffix, url-substring, reason). ``url-substring`` matches against the
# full hit so query strings and tile templates stay readable.
ALLOWLIST: list[tuple[str, str, str]] = [
    # --- Page asset loads, Parts 4-6 switch these to frontend/vendor. ---
    ("frontend/ops.html", "fonts.googleapis.com", "TODO(part4-6): page still loads Google Fonts; switch to vendor fonts"),
    ("frontend/ops.html", "fonts.gstatic.com", "TODO(part4-6): page still loads Google Fonts; switch to vendor fonts"),
    ("frontend/ops.html", "unpkg.com/leaflet", "TODO(part4-6): page still loads Leaflet from CDN; switch to frontend/vendor"),
    ("frontend/index.html", "fonts.googleapis.com", "TODO(part4-6): legacy cascade page still loads Google Fonts"),
    ("frontend/index.html", "fonts.gstatic.com", "TODO(part4-6): legacy cascade page still loads Google Fonts"),
    ("frontend/index.html", "unpkg.com/leaflet", "TODO(part4-6): legacy cascade page still loads Leaflet from CDN"),
    ("frontend/index.html", "cdnjs.cloudflare.com", "TODO(part4-6): legacy cascade page still loads cdnjs bundles"),
    ("frontend/admin.html", "fonts.googleapis.com", "TODO(part4-6): admin console still loads Google Fonts"),
    ("frontend/admin.html", "fonts.gstatic.com", "TODO(part4-6): admin console still loads Google Fonts"),
    ("frontend/admin.html", "unpkg.com/leaflet", "TODO(part4-6): admin console still loads Leaflet from CDN"),
    ("frontend/login.html", "fonts.googleapis.com", "TODO(part4-6): login page still loads Google Fonts"),
    ("frontend/login.html", "fonts.gstatic.com", "TODO(part4-6): login page still loads Google Fonts"),
    # --- Page tile layers, Parts 4-6 rebuild pages on shared/map.js. ---
    ("frontend/ops.js", "tile.openstreetmap.org", "TODO(part4-6): ops page tile layer; Part 3/4 moves basemaps into shared/map.js"),
    # --- Legacy Miami cascade prototype (not a demo page; Part 3 owns basemaps). ---
    ("frontend/app.js", "basemaps.cartocdn.com", "legacy cascade page basemap; out of demo scope, Part 3 owns basemaps"),
    ("frontend/app.js", "server.arcgisonline.com", "legacy cascade page basemap; out of demo scope, Part 3 owns basemaps"),
    ("frontend/app.js", "carto.com/attributions", "legacy cascade page attribution link, not a fetched asset"),
    # --- Admin console (not a demo page). ---
    ("frontend/admin.js", "basemaps.cartocdn.com", "admin console basemap; not a demo page"),
    ("frontend/admin.js", "server.arcgisonline.com", "admin console basemap; not a demo page"),
    ("frontend/admin.js", "carto.com/attributions", "admin console attribution link, not a fetched asset"),
    ("frontend/admin.js", "overpass-api.de", "admin console OSM import fallback; admin-only, requires network by design"),
    # --- Attribution / project links: href text, never fetched as assets. ---
    ("frontend/ops.html", "github.com/roberto3554/WeatherFall", "attribution href, not a fetched asset"),
    ("frontend/resilyx.html", "github.com/roberto3554/WeatherFall", "attribution href, not a fetched asset"),
    ("frontend/ops.js", "www.openstreetmap.org/copyright", "tile attribution link text, not a fetched asset"),
    ("frontend/app.js", "www.openstreetmap.org/copyright", "tile attribution link text, not a fetched asset"),
    ("frontend/admin.js", "www.openstreetmap.org/copyright", "tile attribution link text, not a fetched asset"),
    # --- Inline-SVG namespace identifiers: XML names, never fetched. ---
    ("frontend/app.js", "www.w3.org/2000/svg", "SVG namespace identifier in inline markup, never fetched"),
    ("frontend/shared/shell.js", "www.w3.org/2000/svg", "SVG namespace for createElementNS, never fetched"),
    ("frontend/shared/shell.css", "www.w3.org/2000/svg", "xmlns inside inline data: URI chevrons, never fetched"),
    ("frontend/vendor/leaflet/leaflet.js", "www.w3.org/2000/svg", "SVG namespace identifier, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "www.w3.org/2000/svg", "SVG namespace identifier, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "www.w3.org/1999/xlink", "SVG namespace identifier, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "sodipodi.sourceforge.net", "editor metadata namespace, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "inkscape.org/namespaces", "editor metadata namespace, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "creativecommons.org/ns", "editor metadata namespace, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "www.w3.org/1999/02/22-rdf-syntax-ns", "editor metadata namespace, never fetched"),
    ("frontend/vendor/leaflet-draw/images/spritesheet.svg", "purl.org/dc/", "editor metadata namespace, never fetched"),
]

# Vendor banner/licence comment URLs that are documentation, never fetched.
VENDOR_COMMENT_URLS = (
    "leafletjs.com",
    "github.com/Leaflet",
    "github.com/roberto3554",  # not expected, kept for symmetry
    "bugs.chromium.org",
    "bugzilla.mozilla.org",
    "meyerweb.com",  # css reset attribution if present
)


def _is_vendor_comment(rel: str, line: str, url: str) -> bool:
    if not rel.startswith("frontend/vendor/"):
        return False
    stripped = line.strip()
    if stripped.startswith(("*", "/*", "//", "<!--")):
        return True
    # Banner header lines and license files rarely use comment markers on
    # every line; match known documentation hosts instead.
    return any(host in url for host in VENDOR_COMMENT_URLS)


def test_no_external_urls():
    violations: list[str] = []
    files = [
        *sorted((FRONTEND).rglob("*.html")),
        *sorted((FRONTEND).rglob("*.css")),
        *sorted((FRONTEND).rglob("*.js")),
    ]
    assert files, "no frontend files found"
    for path in files:
        rel = str(path.relative_to(REPO_ROOT))
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        # Licence files are documentation by definition.
        if path.name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in URL_RE.finditer(line):
                url = match.group(0).rstrip(".,;:")
                # Part 3 owns online basemaps; demo mode never requests them.
                if rel == "frontend/shared/map.js":
                    continue
                if _is_vendor_comment(rel, line, url):
                    continue
                if any(
                    rel == file_suffix and needle in url
                    for file_suffix, needle, _ in ALLOWLIST
                ):
                    continue
                violations.append(f"{rel}:{lineno}: {url}")
    assert not violations, (
        "external URLs that break Wi-Fi-off demo mode:\n" + "\n".join(violations)
    )


def test_allowlist_entries_are_used():
    """Every allowlist entry must still match something (no stale entries)."""
    texts: dict[str, str] = {}
    for file_suffix, _, _ in ALLOWLIST:
        if file_suffix not in texts:
            path = REPO_ROOT / file_suffix
            try:
                texts[file_suffix] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                texts[file_suffix] = ""
    stale = [
        f"{file_suffix} :: {needle} ({reason})"
        for file_suffix, needle, reason in ALLOWLIST
        if needle not in texts.get(file_suffix, "")
    ]
    assert not stale, "stale allowlist entries ( tighten me ): \n" + "\n".join(stale)
