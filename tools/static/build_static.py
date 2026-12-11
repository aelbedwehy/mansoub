#!/usr/bin/env python3
"""Build the zero-backend static copy of Mansoub for Cloudflare Pages.

    python3 tools/static/build_static.py [--out dist] [--live-api]

Every HTML file gets <meta name="mansoub-static" content="1">, which forces
demo mode on (frontend/shared/demo.js + settings.js), so no /api call ever
leaves the browser. Python stdlib only.

With --live-api the browser calls the live API through a Pages Function
proxy instead: the forced-demo meta is NOT injected;
<meta name="mansoub-live-fallback" content="1"> is injected, so requests go
live and fall back to the recorded fixtures only when the API is unreachable
(502/503/504 or network error). The deploy root build/pages/functions/ is
copied from cloudflare/functions/ for wrangler (deploy from build/pages).
"""

from __future__ import annotations

import argparse
import re
import shutil
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"

META = '<meta name="mansoub-static" content="1">'
LIVE_META = '<meta name="mansoub-live-fallback" content="1">'
FUNCTIONS_SRC = REPO_ROOT / "cloudflare" / "functions"
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_FILES = 20_000

# URL path (without leading slash) -> source page in frontend/.
PAGES = {
    "flood-ops": "ops.html",
    "lab": "lab.html",
    "resilyx": "resilyx.html",
    "styleguide": "styleguide.html",
}

# Legacy WeatherFall console (/cascade, /login, /admin): needs auth + a database and
# is not linked from the four main pages. Everything here only references each other.
EXCLUDE = {
    "index.html", "app.js", "admin.html", "admin.js", "login.html", "login.js",
    "style.css", "site-nav.css", "miami-dark-map.png",
    # Dev-only map playground: no demo.js and an unpkg.com fallback, so it cannot run offline.
    "map-workbench.html",
}
EXCLUDE_SUFFIXES = {".md"}  # docs inside frontend/ (e.g. CONTRAST.md); basemap/README too

ROOT_REDIRECT = (
    "<script>if(new URLSearchParams(location.search).get('autoplay')==='1')"
    "location.replace('/flood-ops'+location.search+location.hash)</script>"
)

HEADERS = """\
/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Content-Security-Policy: frame-ancestors 'none'
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()

/
  Cache-Control: public, max-age=0, must-revalidate
""" + "".join(
    f"\n/{name}\n  Cache-Control: public, max-age=0, must-revalidate\n" for name in PAGES
) + """
/static/vendor/*
  Cache-Control: public, max-age=31536000, immutable

/static/demo/*
  Cache-Control: public, max-age=3600

/static/basemap/*
  Cache-Control: public, max-age=86400

/favicon.ico
  Cache-Control: public, max-age=86400
"""

# The legacy console routes would 404 here; send them to the cover page.
REDIRECTS = """\
/cascade / 302
/login / 302
/admin / 302
"""


NOT_FOUND = (
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Not found</title>'
    '<meta name="viewport" content="width=device-width,initial-scale=1"></head>'
    '<body style="font-family:system-ui;max-width:32rem;margin:20vh auto;padding:0 1rem">'
    '<h1>Page not found</h1><p><a href="/">Back to the cover page</a></p></body></html>'
)


def inject_meta(html: str, extra_head: str = "", *, meta: str = META) -> str:
    """Insert the static marker (and optional head snippet) right after <head>."""
    new, n = re.subn(r"(<head[^>]*>)", lambda m: m.group(1) + meta + extra_head, html, count=1, flags=re.I)
    if n != 1:
        raise ValueError("no <head> found")
    return new


# The cover tells visitors to switch demo mode on; the public copy is always recorded.
COVER_DEMO_NOTE = re.compile(r'<p class="caption cover-demo">.*?</p>', re.S)
COVER_DEMO_STATIC = (
    '<p class="caption cover-demo"><span class="chip chip--derived">Recorded data</span> '
    "This public copy runs on recorded output from the real engine, with no server behind it.</p>"
)


def static_cover(html: str) -> str:
    return COVER_DEMO_NOTE.sub(COVER_DEMO_STATIC, html, count=1)


def favicon_ico() -> bytes:
    """16x16 32-bit ICO, solid dark navy square with a gold dot (no deps)."""
    size = 16
    pixels = bytearray()
    for y in range(size - 1, -1, -1):  # BMP rows are bottom-up
        for x in range(size):
            dot = (x - 7.5) ** 2 + (y - 7.5) ** 2 <= 9
            b, g, r = (0x74, 0xC4, 0xE8) if dot else (0x21, 0x1A, 0x17)  # BGR
            pixels += bytes((b, g, r, 255))
    mask = bytes(4 * size)  # 1bpp AND mask, rows padded to 4 bytes
    dib = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, len(pixels) + len(mask), 0, 0, 0, 0)
    image = dib + bytes(pixels) + mask
    header = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(image), 22)
    return header + image


def build(out: Path, live: bool = False) -> list[Path]:
    out = out.resolve()
    if out in (REPO_ROOT, FRONTEND) or REPO_ROOT.parent == out or out == Path(out.anchor):
        raise SystemExit(f"refusing to wipe {out}")
    if out.exists():
        shutil.rmtree(out)
    static = out / "static"
    marker = LIVE_META if live else META

    def ignore(directory: str, names: list[str]) -> set[str]:
        at_root = Path(directory) == FRONTEND
        return {
            n for n in names
            if (at_root and n in EXCLUDE) or Path(n).suffix in EXCLUDE_SUFFIXES or n == ".DS_Store"
        }

    shutil.copytree(FRONTEND, static, ignore=ignore)

    for html in static.rglob("*.html"):
        html.write_text(inject_meta(html.read_text(encoding="utf-8"), meta=marker), encoding="utf-8")

    home = inject_meta(static_cover((FRONTEND / "home.html").read_text(encoding="utf-8")), ROOT_REDIRECT, meta=marker)
    (static / "home.html").write_text(inject_meta(static_cover((FRONTEND / "home.html").read_text(encoding="utf-8")), meta=marker), encoding="utf-8")
    (out / "index.html").write_text(home, encoding="utf-8")
    for url, src in PAGES.items():
        (out / f"{url}.html").write_text(inject_meta((FRONTEND / src).read_text(encoding="utf-8"), meta=marker), encoding="utf-8")

    # Without a 404.html Pages answers unknown paths with index.html (SPA mode, status 200).
    (out / "404.html").write_text(inject_meta(NOT_FOUND, meta=marker), encoding="utf-8")
    (out / "favicon.ico").write_bytes(favicon_ico())
    (out / "_headers").write_text(HEADERS, encoding="utf-8")
    (out / "_redirects").write_text(REDIRECTS, encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file())

    if live:
        # Deploy root for `cd build/pages && wrangler pages deploy ../../dist`:
        # wrangler picks up ./functions from the cwd.
        deploy_pages = out.parent / "build" / "pages"
        dest = deploy_pages / "functions"
        if dest.exists():
            shutil.rmtree(dest)
        if not FUNCTIONS_SRC.is_dir():
            raise SystemExit(f"functions source missing: {FUNCTIONS_SRC}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(FUNCTIONS_SRC, dest)
    return files


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(REPO_ROOT / "dist"), help="output directory (wiped first)")
    ap.add_argument(
        "--live-api",
        action="store_true",
        help="live API behind a Pages Function proxy with recorded fallback "
        "(injects mansoub-live-fallback instead of mansoub-static, "
        "writes build/pages/functions for wrangler)",
    )
    args = ap.parse_args(argv)

    files = build(Path(args.out), live=args.live_api)
    sizes = [(p.stat().st_size, p) for p in files]
    total = sum(s for s, _ in sizes)
    out = Path(args.out).resolve()
    print(f"Built {out}: {len(files)} files, {total / 1024 / 1024:.2f} MiB")
    print("Largest files:")
    for size, p in sorted(sizes, reverse=True)[:5]:
        print(f"  {size / 1024 / 1024:7.2f} MiB  {p.relative_to(out)}")
    too_big = [p for s, p in sizes if s > MAX_FILE_BYTES]
    if too_big or len(files) > MAX_FILES:
        print(f"ERROR: exceeds Cloudflare Pages limits (25 MiB/file, {MAX_FILES} files): {too_big}", file=sys.stderr)
        return 1
    print("Within Cloudflare Pages limits (25 MiB per file, 20,000 files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
