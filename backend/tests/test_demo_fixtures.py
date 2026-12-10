"""Tests for zero-network demo fixtures (Part 2, task 2.3).

- ``tools/demo/build_fixtures.py`` run twice into temp dirs produces
  byte-identical output and stays under the 15 MB budget.
- Every ``/api/`` endpoint the pages call (found by grepping
  ``frontend/*.js``, plus the Scenario Lab contract from
  ``openspec/changes/scenario-lab-council/design.md`` sections 1.3/2.5)
  has a fixture route in ``manifest.json``, unless it is on the
  intentional-absence allowlist below.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DEMO = REPO_ROOT / "tools" / "demo"
FRONTEND = REPO_ROOT / "frontend"

sys.path.insert(0, str(TOOLS_DEMO))

import build_fixtures

BUDGET_BYTES = 15 * 1024 * 1024

# Endpoints that intentionally have NO fixture, with reasons. Demo mode
# answers them 503 ("Not available in demo mode") by design.
ALLOWLIST_ABSENT: dict[str, str] = {
    # Auth: the demo has no login flow; all demo pages are public.
    # ui-polish P4: lab.js embeds a marked fallback copy; P6 records the fixture in build_fixtures.
    "/api/v1/lab/model": "lab.js falls back to its embedded copy of the 11 Dec model description",
    "/api/v1/auth/login": "auth is out of demo scope; demo pages are public",
    "/api/v1/auth/logout": "auth is out of demo scope; demo pages are public",
    "/api/v1/auth/me": "auth is out of demo scope; demo pages are public",
    # Admin console only (frontend/admin.js); not a demo page.
    "/api/v1/nodes": "admin console CRUD, not part of the demo pages",
    "/api/v1/edges": "admin console CRUD, not part of the demo pages",
    "/api/v1/topology/validate": "admin console diagnostic, not part of the demo pages",
    "/api/v1/osm/search": "admin console OSM import proxy, not part of the demo pages",
    "/api/v1/config/map": "admin console map API-key config, not part of the demo pages",
    # Legacy Miami cascade prototype (frontend/app.js + index.html); not a demo page.
    "/api/v1/topology": "legacy Miami cascade prototype, not one of the demo pages",
    "/api/v1/simulate": "legacy Miami cascade prototype, not one of the demo pages",
}

# Scenario Lab contract (design.md 1.3/2.5): the lab frontend lives on
# ``feat/lab-frontend`` and is not in this worktree yet, but its API usage
# is fixed, so fixtures must cover it.
LAB_CONTRACT_ROUTES = {
    ("GET", "/api/v1/lab/presets"),
    ("POST", "/api/v1/lab/simulate"),
    ("POST", "/api/v1/lab/council"),
}

# Prefixes that are API base constants, not endpoints (e.g. resilyx.js
# ``const API = '/api/v1/resilyx'``); covered when a longer route matches.
API_BASE_PREFIXES = ("/api/v1/resilyx",)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot(out_dir: Path) -> dict[str, str]:
    return {
        str(p.relative_to(out_dir)): _sha256_file(p)
        for p in sorted(out_dir.rglob("*"))
        if p.is_file()
    }


def _dir_size(out_dir: Path) -> int:
    return sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())


def _manifest_routes(manifest: dict) -> set[tuple[str, str]]:
    """Parse manifest route keys ``'METHOD /path[#bodyhash]'`` into pairs."""
    pairs: set[tuple[str, str]] = set()
    for key in manifest.get("routes", {}):
        method, _, rest = key.partition(" ")
        path = rest.split("#", 1)[0]
        pairs.add((method, path))
    return pairs


def _grep_frontend_api_paths() -> set[str]:
    """Extract every ``/api/v1/...`` path literal from top-level frontend JS."""
    found: set[str] = set()
    for path in sorted(FRONTEND.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"/api/v1/[A-Za-z0-9_\-/{}.$]*", text):
            candidate = match.group(0).rstrip(".")
            found.add(candidate)
        # resilyx.js builds URLs as API + '/suffix': resolve against its base.
        base_match = re.search(r"const\s+API\s*=\s*['\"]([^'\"]+)['\"]", text)
        if base_match:
            base = base_match.group(1)
            for call in re.finditer(r"api\(\s*['\"]([^'\"]+)['\"]", text):
                found.add(base + call.group(1))
    return found


def test_build_fixtures_is_deterministic_and_under_budget(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    build_fixtures.build_fixtures(first)
    build_fixtures.build_fixtures(second)

    snap_first = _snapshot(first)
    snap_second = _snapshot(second)
    assert snap_first.keys() == snap_second.keys()
    assert snap_first, "builder produced no files"
    for rel, digest in snap_first.items():
        assert snap_second[rel] == digest, f"non-deterministic fixture: {rel}"

    total = _dir_size(first)
    assert total < BUDGET_BYTES, f"fixtures total {total} B exceeds 15 MB budget"


def test_every_page_endpoint_has_a_fixture(tmp_path):
    out_dir = tmp_path / "demo"
    build_fixtures.build_fixtures(out_dir)
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    routes = _manifest_routes(manifest)
    route_paths = {path for _, path in routes}

    missing: list[str] = []
    for api_path in sorted(_grep_frontend_api_paths()):
        # Base constants (e.g. '/api/v1/resilyx') are covered by their routes.
        if any(
            api_path == rp or rp.startswith(api_path.rstrip("/") + "/")
            for rp in route_paths
        ):
            continue
        if api_path in ALLOWLIST_ABSENT:
            continue
        if any(
            api_path == allowed or api_path.startswith(allowed.rstrip("/") + "/")
            for allowed in ALLOWLIST_ABSENT
        ):
            continue
        if "/api/v1/lab/" in api_path and api_path in {
            p for _, p in LAB_CONTRACT_ROUTES
        }:
            continue
        missing.append(api_path)
    assert not missing, f"endpoints without fixtures: {missing}"

    # The lab contract must be covered even though lab.js is not in this worktree.
    for method, path in LAB_CONTRACT_ROUTES:
        assert (method, path) in routes, f"lab contract route missing: {method} {path}"

    # Spot-check: recompute a body hash and confirm the manifest key matches.
    replay_body = {"incident": "2026-12-02"}
    expected_key = f"POST /api/v1/incidents/replay#{build_fixtures.body_hash16(replay_body)}"
    assert expected_key in manifest["routes"]
