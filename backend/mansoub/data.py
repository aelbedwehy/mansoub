"""Load stations, catchments, landmarks and incidents (design section 1).

Picks ``MANSOUB_DATA_DIR`` (default ``data/new_cairo``), falling back to the
test fixture with one warning when that directory is missing. Validates
contract invariants 1-3 at load time and logs violations.
"""

import functools
import json
import os
import re

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_PACKAGE_DIR))
FIXTURE_DIR = os.path.join(_REPO_ROOT, "backend", "tests", "fixtures", "new_cairo")
INCIDENTS_DIR = os.path.join(_REPO_ROOT, "data", "incidents")

_INCIDENT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


_warned_paths: set = set()


def _resolve_data_dir() -> tuple[str, bool]:
    raw = (os.getenv("MANSOUB_DATA_DIR", "data/new_cairo") or "").strip() or "data/new_cairo"
    candidates = [raw]
    if not os.path.isabs(raw):
        candidates.append(os.path.join(_REPO_ROOT, raw))
    for candidate in candidates:
        if os.path.isfile(os.path.join(candidate, "stations.geojson")):
            return candidate, os.path.abspath(candidate) != os.path.abspath(FIXTURE_DIR)
    if raw not in _warned_paths:
        _warned_paths.add(raw)
        print(f"[WARNING] network data dir '{raw}' missing — falling back to fixture {FIXTURE_DIR}")
    return FIXTURE_DIR, False


def data_dir() -> str:
    """Return the resolved network data directory (fixture fallback included)."""
    path, _ = _resolve_data_dir()
    return path


def _read_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


@functools.lru_cache(maxsize=8)
def _load_bundle(resolved_dir: str) -> dict:
    stations = _read_json(os.path.join(resolved_dir, "stations.geojson")).get("features", [])
    catchments = _read_json(os.path.join(resolved_dir, "catchments.geojson")).get("features", [])
    landmarks = _read_json(os.path.join(resolved_dir, "landmarks.json"))
    _validate(stations, catchments, landmarks)
    return {"stations": stations, "catchments": catchments, "landmarks": landmarks}


def _bundle() -> dict:
    resolved, _ = _resolve_data_dir()
    return _load_bundle(os.path.abspath(resolved))


def _validate(stations: list, catchments: list, landmarks: list) -> None:
    station_ids = {(s.get("properties") or {}).get("id") for s in stations}
    # Invariant 1: every catchment's station_id exists.
    for feature in catchments:
        props = feature.get("properties") or {}
        if props.get("station_id") not in station_ids:
            print(f"[WARNING] catchment {props.get('id')} refers to unknown station {props.get('station_id')}")
    # Invariant 2: every lift station reaches a treatment plant, with no cycles.
    by_id = {(s.get("properties") or {}).get("id"): (s.get("properties") or {}) for s in stations}
    plants = {sid for sid, p in by_id.items() if p.get("kind") == "treatment_plant"}
    for sid, props in by_id.items():
        if props.get("kind") != "lift_station":
            continue
        seen: set = set()
        current: str | None = sid
        reached_plant = False
        while current and current not in seen:
            seen.add(current)
            node = by_id.get(current)
            if node is None:
                break
            if current != sid and current in plants:
                reached_plant = True
                break
            current = node.get("downstream_id")
        if not reached_plant:
            print(f"[WARNING] lift station {sid} has no downstream path to a treatment plant")
    # Invariant 3: every landmark lies inside exactly one catchment, or is flagged outside.
    try:
        from .geo import point_in_polygon
    except ImportError:
        from geo import point_in_polygon
    for landmark in landmarks:
        hits = 0
        for feature in catchments:
            geom = feature.get("geometry") or {}
            coords = geom.get("coordinates") or []
            if coords and point_in_polygon(landmark.get("lon"), landmark.get("lat"), coords[0], coords[1:]):
                hits += 1
        if hits != 1 and not landmark.get("outside_network"):
            print(f"[WARNING] landmark {landmark.get('id')} lies in {hits} catchments (expected exactly 1)")


def get_stations() -> list:
    """Station feature list from the resolved data directory."""
    return _bundle()["stations"]


def get_catchments() -> list:
    """Catchment feature list from the resolved data directory."""
    return _bundle()["catchments"]


def get_landmarks() -> list:
    """Landmark (gazetteer) list from the resolved data directory."""
    return _bundle()["landmarks"]


def stations_by_id() -> dict:
    """Map station id to its properties dict."""
    return {(s.get("properties") or {}).get("id"): (s.get("properties") or {}) for s in get_stations()}


def catchments_by_id() -> dict:
    """Map catchment id to its properties dict."""
    return {(f.get("properties") or {}).get("id"): (f.get("properties") or {}) for f in get_catchments()}


def landmarks_by_id() -> dict:
    """Map landmark id to its record dict."""
    return {lm.get("id"): lm for lm in get_landmarks()}


def load_incident(incident_id: str) -> dict:
    """Load a recorded incident file, e.g. ``2026-12-02``.

    Raises ``ValueError`` for ids outside ``YYYY-MM-DD`` and
    ``FileNotFoundError`` when the file does not exist.
    """
    if not _INCIDENT_RE.fullmatch(incident_id or ""):
        raise ValueError(f"invalid incident id: {incident_id!r}")
    path = os.path.join(INCIDENTS_DIR, f"{incident_id}.json")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"unknown incident: {incident_id}")
    return _read_json(path)
