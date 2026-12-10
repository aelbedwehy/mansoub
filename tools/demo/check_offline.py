#!/usr/bin/env python3
"""Headless Wi-Fi-off check for demo mode (Part 2, task 2.4).

Serves the app with uvicorn (access log on), opens ``/flood-ops?demo=1``
(plus ``/resilyx?demo=1`` and ``/lab?demo=1`` when those routes exist) in
headless Chromium with **every non-origin host blocked**, and asserts:

1. zero requests to any host other than the app's own origin, and
2. zero ``/api/`` requests reaching the server (uvicorn access log shows no
   ``/api/`` line; demo mode answers them from bundled fixtures instead).

It also drives one full user flow per page (ops replay via ``?autoplay=1``,
a RESILYX run) so fixture matching (method + path + body hash, including
the Python/JS canonical-JSON agreement) is exercised in a real browser.

Playwright is used when available (``uvx --from playwright`` or
``npx playwright``); browsers must be installed
(``python -m playwright install chromium`` or ``npx playwright install
chromium``). Without Playwright the script prints how to run the check
manually and exits 2.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

PAGES = [
    # (path, flow) — flow is a JS snippet; "lab" is skipped if the route 404s
    # (lab frontend lives on feat/lab-frontend and may not be merged yet).
    ("/flood-ops?demo=1&autoplay=1", "ops"),
    ("/resilyx?demo=1", "resilyx"),
    ("/lab?demo=1", "lab"),
]


def _have_playwright() -> bool:
    try:
        import playwright  # noqa: F401

        return True
    except ImportError:
        return False


def _wait_for_server(base: str, timeout_s: float = 30.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base + "/flood-ops", timeout=2) as resp:
                if resp.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.3)
    raise RuntimeError(f"server at {base} did not come up in {timeout_s}s")


def _run_playwright_check(base: str, access_log: Path) -> int:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    origin_requests: list[str] = []
    non_origin_requests: list[str] = []
    api_network_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            base_origin = "/".join(base.split("/")[:3])

            def on_request(request):
                url = request.url
                if url.startswith(base_origin):
                    path = url[len(base_origin):]
                    origin_requests.append(path)
                    if path.startswith("/api/"):
                        api_network_requests.append(path)
                else:
                    non_origin_requests.append(url)

            page.on("request", on_request)
            # Belt and braces: block non-origin at the network layer too.
            def _guard(route):
                if route.request.url.startswith(base_origin):
                    route.continue_()
                else:
                    route.abort()

            page.route("**/*", _guard)

            for route_path, flow in PAGES:
                resp = page.goto(base + route_path, wait_until="load")
                if resp is None or resp.status == 404:
                    print(f"  SKIP {route_path}: route not in this worktree yet")
                    continue
                page.wait_for_timeout(2500)
                if flow == "ops":
                    try:
                        page.wait_for_function(
                            "document.body.dataset.replayDone === '1'",
                            timeout=30000,
                        )
                        print("  ops replay completed (fixtures matched)")
                    except PlaywrightTimeoutError:
                        print("  WARN ops replay did not finish; checking page state")
                    err = page.locator("#map-error")
                    if err.count() and err.first.is_visible():
                        print(f"  FAIL ops page shows error: {err.first.inner_text()!r}")
                        return 1
                elif flow == "resilyx":
                    try:
                        page.click("#run-button", timeout=10000)
                        page.wait_for_function(
                            "document.getElementById('run-id').textContent.length > 0",
                            timeout=60000,
                        )
                        print("  resilyx run completed (fixtures matched)")
                    except PlaywrightTimeoutError:
                        print("  WARN resilyx run did not finish; checking page state")
                    if page.locator("#run-error").count() and page.locator(
                        "#run-error"
                    ).first.is_visible():
                        print(
                            "  FAIL resilyx page shows error: "
                            f"{page.locator('#run-error').first.inner_text()!r}"
                        )
                        return 1
        finally:
            browser.close()

    print(f"  same-origin requests: {len(origin_requests)}")
    print(f"  non-origin requests: {len(non_origin_requests)}")
    for url in non_origin_requests[:10]:
        print(f"    NON-ORIGIN: {url}")
    print(f"  /api/ requests over the network: {len(api_network_requests)}")
    for path in api_network_requests[:10]:
        print(f"    API-HIT: {path}")

    failures = []
    if non_origin_requests:
        failures.append(f"{len(non_origin_requests)} non-origin requests were made")
    if api_network_requests:
        failures.append(f"{len(api_network_requests)} /api/ requests hit the network")

    time.sleep(0.5)
    log_text = access_log.read_text(encoding="utf-8", errors="replace")
    api_log_hits = [
        line.strip()
        for line in log_text.splitlines()
        if re.search(r"\"(GET|POST|PUT|DELETE|PATCH) /api/", line)
    ]
    print(f"  /api/ lines in server access log: {len(api_log_hits)}")
    for line in api_log_hits[:10]:
        print(f"    SERVER-API: {line}")
    if api_log_hits:
        failures.append(f"{len(api_log_hits)} /api/ requests reached the server")

    if failures:
        print("OFFLINE CHECK FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("OFFLINE CHECK PASSED: zero non-origin requests, zero /api/ server hits")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Headless Wi-Fi-off demo-mode check.")
    parser.add_argument("--port", type=int, default=8123)
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args(argv)

    if not _have_playwright():
        print(
            "Playwright is not installed; cannot run the headless check.\n"
            "Install it with one of:\n"
            "  uvx --from playwright ... (or pip install playwright; "
            "python -m playwright install chromium)\n"
            "  npx playwright install chromium\n"
            "Manual fallback: start the app, open /flood-ops?demo=1 with "
            "devtools network blocking for all non-origin hosts, run the "
            "replay, and confirm no non-origin and no /api/ requests appear."
        )
        return 2

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            browser.close()
    except PlaywrightError as exc:
        print(f"Chromium is not usable for Playwright: {exc}\nInstall it with:")
        print("  python -m playwright install chromium  (or: npx playwright install chromium)")
        return 2

    env = dict(os.environ)
    env["MANSOUB_DATA_DIR"] = str(REPO_ROOT / "data" / "new_cairo")
    env["COUNCIL_PACE_MS"] = "0"
    env["LLM_CACHE_MODE"] = "replay"
    with tempfile.TemporaryDirectory(prefix="mansoub-offline-") as tmp:
        access_log = Path(tmp) / "access.log"
        with open(access_log, "w", encoding="utf-8") as log_file:
            # NOTE: uvicorn writes its access log to stdout, startup logs to
            # stderr — capture both so /api/ server hits are countable.
            server = subprocess.Popen(
                [
                    args.python,
                    "-u",
                    "-m",
                    "uvicorn",
                    "backend.main:app",
                    "--port",
                    str(args.port),
                    "--access-log",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
            try:
                base = f"http://127.0.0.1:{args.port}"
                _wait_for_server(base)
                print(f"server up at {base}; running headless demo-mode check…")
                # Warm-up request above hits /flood-ops (static, not /api/).
                return _run_playwright_check(base, access_log)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()


if __name__ == "__main__":
    raise SystemExit(main())
