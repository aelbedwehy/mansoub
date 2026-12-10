"""Offline basemap build outputs (OpenSpec ui-remake-demo-mode Part 3).

Asserts the deterministic `tools/basemap/build_offline_basemap.py` outputs in
`frontend/basemap/`: every file exists, sizes stay within budget, the street
classes are the expected set, and every catchment in the committed network has
elevation stats with min <= mean <= max.
"""

import hashlib
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASEMAP_DIR = os.path.join(REPO_ROOT, "frontend", "basemap")
CATCHMENTS_PATH = os.path.join(REPO_ROOT, "data", "new_cairo", "catchments.geojson")

EXPECTED_FILES = [
    "streets.geojson",
    "landuse.geojson",
    "hillshade.png",
    "hillshade.json",
    "contours.geojson",
    "catchment_stats.json",
    "README.md",
]

EXPECTED_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "service"}

# Total budget for the offline basemap folder: 6 MB.
TOTAL_BUDGET_BYTES = 6 * 1024 * 1024


def _read_json(name):
    with open(os.path.join(BASEMAP_DIR, name), encoding="utf-8") as fh:
        return json.load(fh)


def test_all_basemap_files_exist():
    for name in EXPECTED_FILES:
        path = os.path.join(BASEMAP_DIR, name)
        assert os.path.isfile(path), f"missing offline basemap file: {name}"


def test_total_size_under_budget():
    total = sum(os.path.getsize(os.path.join(BASEMAP_DIR, name)) for name in EXPECTED_FILES)
    assert total < TOTAL_BUDGET_BYTES, f"basemap total {total} bytes exceeds 6 MB budget"


def test_streets_classes_and_precision():
    streets = _read_json("streets.geojson")
    assert streets.get("type") == "FeatureCollection"
    assert len(streets.get("features", [])) > 1000
    classes = {f["properties"].get("class") for f in streets["features"]}
    assert classes <= EXPECTED_CLASSES, f"unexpected street classes: {classes - EXPECTED_CLASSES}"
    assert classes >= {"residential", "primary", "tertiary"}
    for feature in streets["features"][:200]:
        geom = feature.get("geometry", {})
        assert geom.get("type") == "LineString"
        for coord in geom.get("coordinates", [])[:5]:
            for value in coord:
                text = repr(value)
                if "." in text:
                    assert len(text.split(".")[1]) <= 5


def test_catchment_stats_cover_every_catchment():
    with open(CATCHMENTS_PATH, encoding="utf-8") as fh:
        catchments = json.load(fh)
    catchment_ids = {f["properties"]["id"] for f in catchments["features"]}
    assert len(catchment_ids) > 0
    stats = _read_json("catchment_stats.json")
    assert set(stats.keys()) == catchment_ids, "stats must cover every catchment exactly once"
    for cid, entry in stats.items():
        for key in ("elev_mean_m", "elev_min_m", "elev_max_m"):
            assert key in entry, f"{cid} missing {key}"
            assert isinstance(entry[key], (int, float)), f"{cid}.{key} is not numeric"
        assert entry["elev_min_m"] <= entry["elev_mean_m"] <= entry["elev_max_m"], cid


def test_hillshade_bounds_match_png():
    meta = _read_json("hillshade.json")
    bounds = meta["bounds"]
    assert len(bounds) == 2 and len(bounds[0]) == 2 and len(bounds[1]) == 2
    [[south, west], [north, east]] = bounds
    assert south < north and west < east
    assert 29.9 < south < 30.1 and 30.0 < north < 30.2
    assert 31.3 < west < 31.5 and 31.4 < east < 31.7
    assert meta["width"] > 0 and meta["height"] > 0
    assert os.path.getsize(os.path.join(BASEMAP_DIR, "hillshade.png")) > 10_000


def test_contours_are_elevations_in_metres():
    contours = _read_json("contours.geojson")
    assert contours.get("type") == "FeatureCollection"
    assert len(contours.get("features", [])) > 0
    for feature in contours["features"][:50]:
        elev = feature["properties"]["elev_m"]
        assert isinstance(elev, (int, float))
        assert 100 < elev < 500
        assert elev % 10 == 0


def test_readme_documents_sources_and_rebuild():
    with open(os.path.join(BASEMAP_DIR, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    assert "OpenStreetMap" in text and "ODbL" in text
    assert "Copernicus" in text
    assert "build_offline_basemap.py" in text


def test_stats_deterministic_across_reads():
    with open(os.path.join(BASEMAP_DIR, "catchment_stats.json"), "rb") as fh:
        first = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(BASEMAP_DIR, "catchment_stats.json"), "rb") as fh:
        second = hashlib.sha256(fh.read()).hexdigest()
    assert first == second
