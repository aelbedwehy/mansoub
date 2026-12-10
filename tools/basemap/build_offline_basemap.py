"""Build deterministic offline basemap assets for the Mansoub Survey Sheet map.

Reads the local OSM XML extract (`data/raw/new_cairo_clip.osm`) and Copernicus
GLO-30 DEM (`data/raw/copernicus_dem.tif`), plus the committed New Cairo
catchments (`data/new_cairo/catchments.geojson`), and writes compact,
deterministic offline assets into `frontend/basemap/`:

  - streets.geojson       Roads by class, simplified, 5 dp coords
  - landuse.geojson       Parks / green / water polygons (if present in OSM)
  - hillshade.png         Warm survey-sheet hillshade PNG (with tEXt provenance)
  - hillshade.json        Exact Leaflet [[south, west], [north, east]] bounds
  - contours.geojson      10 m smoothed elevation contours from the DEM
  - catchment_stats.json  {catchment_id: {elev_mean_m, elev_min_m, elev_max_m}}
  - README.md             Sources, licences and rebuild command
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import xml.etree.ElementTree as ET
import zlib
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import bounds as window_bounds
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter, median_filter, minimum_filter, zoom
from shapely.geometry import LineString, MultiLineString, Polygon, box, mapping, shape
from shapely.ops import linemerge

REPO_ROOT = Path(__file__).resolve().parents[2]
FALLBACK_RAW_DIR = Path("/Users/abdullah/Downloads/Programming_Projects/tagamoa-flood-ops/data/raw")

# Study area bbox covering the New Cairo network + margin (clamped to DEM south edge).
STREET_BBOX = (31.405, 29.995, 31.535, 30.075)  # (west, south, east, north)
DEM_BBOX = (31.405, 30.0003, 31.535, 30.075)

HIGHWAY_CLASS_MAP: dict[str, str] = {
    "motorway": "motorway",
    "motorway_link": "motorway",
    "trunk": "trunk",
    "trunk_link": "trunk",
    "primary": "primary",
    "primary_link": "primary",
    "secondary": "secondary",
    "secondary_link": "secondary",
    "tertiary": "tertiary",
    "tertiary_link": "tertiary",
    "residential": "residential",
    "living_street": "residential",
    "unclassified": "residential",
    "service": "service",
    "track": "service",
    "road": "service",
}

CLASS_ORDER: dict[str, int] = {
    "service": 0,
    "residential": 1,
    "tertiary": 2,
    "secondary": 3,
    "primary": 4,
    "trunk": 5,
    "motorway": 6,
}

CLASS_SIMPLIFY_DEG: dict[str, float] = {
    "motorway": 0.00007,
    "trunk": 0.00007,
    "primary": 0.00008,
    "secondary": 0.00009,
    "tertiary": 0.00012,
    "residential": 0.00015,
    "service": 0.00016,
}

NAMED_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary"}

PARK_LEISURE = {"park", "garden", "golf_course", "pitch", "recreation_ground", "nature_reserve"}
GREEN_LANDUSE = {"grass", "forest", "meadow", "recreation_ground", "village_green", "orchard"}
GREEN_NATURAL = {"wood", "grassland", "scrub"}
WATER_LANDUSE = {"reservoir", "basin"}
WATER_WATERWAY = {"riverbank", "canal", "river"}

CONTOUR_INTERVAL_M = 10
CONTOUR_MAJOR_M = 50
CONTOUR_MIN_LENGTH_DEG = 0.0014  # ~140 m: removes tiny pixel rings


def _resolve_raw(explicit: Path | None, filename: str) -> Path:
    if explicit is not None:
        return explicit
    local = REPO_ROOT / "data" / "raw" / filename
    if local.is_file():
        return local
    fallback = FALLBACK_RAW_DIR / filename
    if fallback.is_file():
        return fallback
    raise FileNotFoundError(f"Could not find {filename} in {local} or {fallback}")


def _round_coords(coords: Any, ndigits: int = 5) -> Any:
    if isinstance(coords, (list, tuple)):
        if coords and isinstance(coords[0], (int, float)):
            return [round(float(coords[0]), ndigits), round(float(coords[1]), ndigits)]
        return [_round_coords(c, ndigits) for c in coords]
    return coords


def _round_geom(geom: Any, ndigits: int = 5) -> dict[str, Any]:
    mapped = mapping(geom)
    return {
        "type": mapped["type"],
        "coordinates": _round_coords(mapped["coordinates"], ndigits),
    }


def _dedup_consecutive(pts: list[list[float]]) -> list[list[float]]:
    out: list[list[float]] = []
    for pt in pts:
        if not out or pt[0] != out[-1][0] or pt[1] != out[-1][1]:
            out.append(pt)
    return out


def _clean_line_coords(geom: LineString, ndigits: int = 5) -> list[list[float]] | None:
    pts = _dedup_consecutive([[round(x, ndigits), round(y, ndigits)] for x, y in geom.coords])
    if len(pts) < 2:
        return None
    return pts


def _iter_lines(geom: Any) -> list[LineString]:
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if isinstance(geom, MultiLineString):
        return [g for g in geom.geoms if not g.is_empty]
    if hasattr(geom, "geoms"):
        lines: list[LineString] = []
        for g in geom.geoms:
            lines.extend(_iter_lines(g))
        return lines
    return []


def _parse_osm(osm_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Extract roads (by class) and parks/green/water polygons from OSM XML."""
    nodes: dict[str, tuple[float, float]] = {}
    raw_roads: dict[tuple[str, str], list[LineString]] = defaultdict(list)
    landuse_features: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    clip_box = box(*STREET_BBOX)

    for _event, elem in ET.iterparse(osm_path, events=("end",)):
        tag = elem.tag
        if tag == "node":
            nid = elem.attrib.get("id")
            if nid is not None:
                nodes[nid] = (float(elem.attrib["lon"]), float(elem.attrib["lat"]))
            elem.clear()
        elif tag == "way":
            tags: dict[str, str] = {}
            refs: list[str] = []
            for child in elem:
                if child.tag == "nd":
                    ref = child.attrib.get("ref")
                    if ref is not None:
                        refs.append(ref)
                elif child.tag == "tag":
                    tags[child.attrib["k"]] = child.attrib["v"]

            hw = tags.get("highway")
            if hw in HIGHWAY_CLASS_MAP and len(refs) >= 2:
                pts = [nodes[r] for r in refs if r in nodes]
                if len(pts) >= 2:
                    cls = HIGHWAY_CLASS_MAP[hw]
                    line = LineString(pts).intersection(clip_box)
                    name = tags.get("name", "").strip() if cls in NAMED_CLASSES else ""
                    for seg in _iter_lines(line):
                        if seg.length > 0:
                            raw_roads[(cls, name)].append(seg)
            else:
                lu_kind = _classify_landuse(tags)
                if lu_kind and len(refs) >= 4 and refs[0] == refs[-1]:
                    pts = [nodes[r] for r in refs if r in nodes]
                    if len(pts) >= 4:
                        poly = Polygon(pts)
                        if not poly.is_valid:
                            poly = poly.buffer(0)
                        clipped = poly.intersection(clip_box)
                        if not clipped.is_empty and clipped.area > 1e-8:
                            simp = clipped.simplify(0.0001, preserve_topology=True)
                            if not simp.is_empty:
                                geom_dict = _round_geom(simp, 5)
                                props: dict[str, Any] = {"kind": lu_kind}
                                if tags.get("name"):
                                    props["name"] = tags["name"].strip()
                                b = simp.bounds
                                key = (lu_kind, round(b[0], 5), round(b[1], 5), round(b[2], 5), round(b[3], 5))
                                landuse_features.append(
                                    (key, {"type": "Feature", "geometry": geom_dict, "properties": props})
                                )
            elem.clear()

    street_features: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for (cls, name), segs in sorted(raw_roads.items(), key=lambda kv: (CLASS_ORDER[kv[0][0]], kv[0][1])):
        tol = CLASS_SIMPLIFY_DEG[cls]
        merged = linemerge(segs) if len(segs) > 1 else segs[0]
        for line in _iter_lines(merged):
            simp = line.simplify(tol, preserve_topology=False)
            coords = _clean_line_coords(simp, 5)
            if not coords:
                continue
            props = {"class": cls}
            if name:
                props["name"] = name
            sort_key = (
                CLASS_ORDER[cls],
                name,
                coords[0][0],
                coords[0][1],
                coords[-1][0],
                coords[-1][1],
                len(coords),
            )
            street_features.append(
                (
                    sort_key,
                    {
                        "type": "Feature",
                        "geometry": {"type": "LineString", "coordinates": coords},
                        "properties": props,
                    },
                )
            )

    street_features.sort(key=lambda item: item[0])
    landuse_features.sort(key=lambda item: item[0])

    streets_fc = {"type": "FeatureCollection", "features": [feat for _, feat in street_features]}
    landuse_fc = {"type": "FeatureCollection", "features": [feat for _, feat in landuse_features]}
    return streets_fc, landuse_fc


def _classify_landuse(tags: dict[str, str]) -> str | None:
    if tags.get("natural") == "water" or tags.get("landuse") in WATER_LANDUSE or tags.get("waterway") in WATER_WATERWAY:
        return "water"
    if tags.get("leisure") in PARK_LEISURE:
        return "park"
    if tags.get("landuse") in GREEN_LANDUSE or tags.get("natural") in GREEN_NATURAL:
        return "green"
    return None


def _encode_png_rgb(rgb: np.ndarray, provenance_text: str) -> bytes:
    """Encode an HxWx3 uint8 array into a deterministic PNG with a tEXt provenance chunk."""
    height, width, channels = rgb.shape
    if channels != 3:
        raise ValueError(f"Expected 3 channels, got {channels}")

    def _chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    # Filter byte 0 (None) per scanline; deterministic zlib level 9.
    raw_rows = b"".join(b"\x00" + rgb[row].tobytes() for row in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    text_payload = b"Comment\x00" + provenance_text.encode("latin-1", errors="replace")
    idat = zlib.compress(raw_rows, level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"tEXt", text_payload)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def _build_hillshade(dem_raw: np.ndarray, bounds: tuple[float, float, float, float]) -> tuple[bytes, dict[str, Any]]:
    """Generate a warm Survey Sheet hillshade PNG + bounds metadata from the DEM."""
    west, south, east, north = bounds
    # Grey-opening (3x3 min then 3x3 median, matching tools/network) strips DSM building noise,
    # followed by Gaussian smoothing and 2x bicubic upsampling for crisp projector rendering.
    bare = median_filter(minimum_filter(dem_raw.astype(np.float64), size=3), size=3)
    smooth = gaussian_filter(bare, sigma=1.6)
    hi = zoom(smooth, 2, order=3)

    rows, cols = hi.shape
    mid_lat_rad = math.radians(0.5 * (south + north))
    dx_m = ((east - west) / cols) * 111320.0 * math.cos(mid_lat_rad)
    dy_m = ((north - south) / rows) * 111320.0

    z_factor = 4.0
    dz_dy, dz_dx = np.gradient(hi * z_factor, dy_m, dx_m)
    # Row 0 is north, so invert dy sign to match geographic north-up coordinates.
    dz_dy = -dz_dy

    azimuth_deg = 315.0
    altitude_deg = 45.0
    az = math.radians(360.0 - azimuth_deg + 90.0)
    alt = math.radians(altitude_deg)

    slope = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect = np.arctan2(dz_dy, -dz_dx)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0.0, 1.0)

    # Normalise shade around flat plane (sin(alt) ≈ 0.707) and blend warm hypsometric ramp.
    neutral = math.sin(alt)
    rel_shade = np.clip((shade - neutral) * 2.1 + 0.5, 0.0, 1.0)
    emin = float(np.nanpercentile(hi, 1))
    emax = float(np.nanpercentile(hi, 99))
    elev_norm = np.clip((hi - emin) / max(emax - emin, 1.0), 0.0, 1.0)

    # Survey sheet topographic ramp:
    # Lowlands (170 m): soft sage-cream (#E4E6D6) -> Mid (260 m): survey cream (#F0EAE0) -> Highlands (350 m): warm ochre-tan (#DCC7A6)
    base_r = 228.0 + 18.0 * elev_norm - 18.0 * (elev_norm**2)
    base_g = 230.0 - 12.0 * elev_norm - 14.0 * (elev_norm**2)
    base_b = 214.0 - 24.0 * elev_norm - 20.0 * (elev_norm**2)

    # Apply directional hillshade lighting cleanly around neutral 0.5.
    light = 0.84 + 0.28 * rel_shade
    r = base_r * light
    g = base_g * light
    b = base_b * light

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    png_bytes = _encode_png_rgb(
        rgb,
        "Source: Copernicus GLO-30 DEM (ESA/Airbus); derived hillshade for Mansoub Survey Sheet",
    )

    meta = {
        "altitude_deg": altitude_deg,
        "azimuth_deg": azimuth_deg,
        "bounds": [
            [round(south, 6), round(west, 6)],
            [round(north, 6), round(east, 6)],
        ],
        "elev_max_m": round(float(np.nanmax(bare)), 1),
        "elev_min_m": round(float(np.nanmin(bare)), 1),
        "height": int(rows),
        "source": "Copernicus GLO-30 DEM (ESA/Airbus)",
        "width": int(cols),
        "z_factor": z_factor,
    }
    return png_bytes, meta


def _marching_squares_segments(grid: np.ndarray, level: float) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Deterministic marching squares returning edge-interpolated (col, row) segments."""
    v00 = grid[:-1, :-1]  # top-left
    v10 = grid[:-1, 1:]   # top-right
    v11 = grid[1:, 1:]    # bottom-right
    v01 = grid[1:, :-1]   # bottom-left

    # Cell bitmask: bit0=TL, bit1=TR, bit2=BR, bit3=BL
    mask = (
        (v00 >= level).astype(np.uint8)
        | ((v10 >= level).astype(np.uint8) << 1)
        | ((v11 >= level).astype(np.uint8) << 2)
        | ((v01 >= level).astype(np.uint8) << 3)
    )

    # Edge table: 0=top, 1=right, 2=bottom, 3=left
    edge_table: dict[int, list[tuple[int, int]]] = {
        1: [(3, 0)],
        2: [(0, 1)],
        3: [(3, 1)],
        4: [(1, 2)],
        5: [(3, 0), (1, 2)],
        6: [(0, 2)],
        7: [(3, 2)],
        8: [(2, 3)],
        9: [(0, 2)],
        10: [(0, 1), (2, 3)],
        11: [(1, 2)],
        12: [(1, 3)],
        13: [(0, 1)],
        14: [(3, 0)],
    }

    def _interp(va: float, vb: float) -> float:
        denom = vb - va
        if abs(denom) < 1e-12:
            return 0.5
        return max(0.0, min(1.0, (level - va) / denom))

    def _edge_pt(r: int, c: int, edge: int, a: float, b: float, d: float, e: float) -> tuple[float, float]:
        if edge == 0:  # top: TL(c,r) -> TR(c+1,r)
            return (c + _interp(a, b), float(r))
        if edge == 1:  # right: TR(c+1,r) -> BR(c+1,r+1)
            return (float(c + 1), r + _interp(b, d))
        if edge == 2:  # bottom: BL(c,r+1) -> BR(c+1,r+1)
            return (c + _interp(e, d), float(r + 1))
        # left: TL(c,r) -> BL(c,r+1)
        return (float(c), r + _interp(a, e))

    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    active_r, active_c = np.nonzero((mask != 0) & (mask != 15))
    for r_np, c_np in zip(active_r, active_c):
        r = int(r_np)
        c = int(c_np)
        m = int(mask[r, c])
        a = float(v00[r, c])
        b = float(v10[r, c])
        d = float(v11[r, c])
        e = float(v01[r, c])
        pairs = edge_table[m]
        # Saddle disambiguation via cell centre value.
        if m in (5, 10):
            centre = 0.25 * (a + b + d + e)
            if (m == 5 and centre < level) or (m == 10 and centre >= level):
                pairs = [(0, 1), (2, 3)] if m == 5 else [(3, 0), (1, 2)]
        for e1, e2 in pairs:
            p1 = _edge_pt(r, c, e1, a, b, d, e)
            p2 = _edge_pt(r, c, e2, a, b, d, e)
            if abs(p1[0] - p2[0]) > 1e-9 or abs(p1[1] - p2[1]) > 1e-9:
                segments.append((p1, p2))
    return segments


def _chaikin_smooth(pts: list[tuple[float, float]], closed: bool) -> list[tuple[float, float]]:
    if len(pts) < 3:
        return pts
    out: list[tuple[float, float]] = []
    if not closed:
        out.append(pts[0])
    n = len(pts) - 1
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
        out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
    if closed:
        out.append(out[0])
    else:
        out.append(pts[-1])
    return out


def _build_contours(dem_raw: np.ndarray, bounds: tuple[float, float, float, float]) -> dict[str, Any]:
    """Extract smoothed 10 m elevation contours from the Copernicus DEM."""
    west, south, east, north = bounds
    cleaned = median_filter(minimum_filter(dem_raw.astype(np.float64), size=3), size=3)
    smooth = gaussian_filter(cleaned, sigma=1.8)
    rows, cols = smooth.shape
    dx = (east - west) / cols
    dy = (north - south) / rows

    min_elev = math.ceil(float(np.nanmin(smooth)) / CONTOUR_INTERVAL_M) * CONTOUR_INTERVAL_M
    max_elev = math.floor(float(np.nanmax(smooth)) / CONTOUR_INTERVAL_M) * CONTOUR_INTERVAL_M

    features: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for level in range(min_elev, max_elev + 1, CONTOUR_INTERVAL_M):
        segs = _marching_squares_segments(smooth, float(level))
        if not segs:
            continue
        # Snap endpoints to 1e-5 grid indices before linemerge so shared cell edges join reliably.
        lines = [
            LineString([(round(p1[0], 5), round(p1[1], 5)), (round(p2[0], 5), round(p2[1], 5))])
            for p1, p2 in segs
        ]
        merged = linemerge(lines)
        for poly in _iter_lines(merged):
            geo_pts = [
                (west + (c + 0.5) * dx, north - (r + 0.5) * dy)
                for c, r in poly.coords
            ]
            if len(geo_pts) < 4:
                continue
            closed = (
                abs(geo_pts[0][0] - geo_pts[-1][0]) < 1e-6
                and abs(geo_pts[0][1] - geo_pts[-1][1]) < 1e-6
            )
            smoothed = _chaikin_smooth(geo_pts, closed=closed)
            geom = LineString(smoothed).simplify(0.00009, preserve_topology=False)
            if geom.length < CONTOUR_MIN_LENGTH_DEG:
                continue
            coords = _clean_line_coords(geom, 5)
            if not coords or len(coords) < 3:
                continue
            sort_key = (level, coords[0][0], coords[0][1], coords[-1][0], coords[-1][1], len(coords))
            features.append(
                (
                    sort_key,
                    {
                        "type": "Feature",
                        "geometry": {"type": "LineString", "coordinates": coords},
                        "properties": {
                            "elev_m": level,
                            "major": level % CONTOUR_MAJOR_M == 0,
                        },
                    },
                )
            )

    features.sort(key=lambda item: item[0])
    return {"type": "FeatureCollection", "features": [feat for _, feat in features]}


def _build_catchment_stats(dem_path: Path, catchments_path: Path) -> dict[str, dict[str, float]]:
    """Compute DEM elevation summary (mean, min, max in metres) for every catchment."""
    with catchments_path.open(encoding="utf-8") as fh:
        fc = json.load(fh)

    stats: dict[str, dict[str, float]] = {}
    with rasterio.open(dem_path) as src:
        for feature in fc.get("features", []):
            cid = feature.get("properties", {}).get("id")
            if not cid:
                continue
            geom = shape(feature["geometry"])
            minx, miny, maxx, maxy = geom.bounds
            win = from_bounds(minx, miny, maxx, maxy, src.transform).round_offsets().round_lengths()
            arr = src.read(1, window=win).astype(np.float64)
            transform = src.window_transform(win)

            mask = geometry_mask([feature["geometry"]], out_shape=arr.shape, transform=transform, invert=True)
            vals = arr[mask]
            if vals.size == 0:
                mask = geometry_mask(
                    [feature["geometry"]],
                    out_shape=arr.shape,
                    transform=transform,
                    invert=True,
                    all_touched=True,
                )
                vals = arr[mask]
            vals = vals[np.isfinite(vals)]
            if vals.size == 0:
                raise ValueError(f"No valid DEM elevation pixels found inside catchment {cid}")

            stats[cid] = {
                "elev_max_m": round(float(np.max(vals)), 1),
                "elev_mean_m": round(float(np.mean(vals)), 1),
                "elev_min_m": round(float(np.min(vals)), 1),
            }
    return dict(sorted(stats.items()))


def _build_readme(counts: dict[str, Any]) -> str:
    return (
        "# Mansoub offline basemap (`frontend/basemap/`)\n\n"
        "Pre-built, deterministic cartographic layers for the New Cairo Survey Sheet "
        "map workbench (`offline-streets` and `offline-relief` basemaps, plus DEM "
        "elevation stats for colour-by elevation). Zero external tile requests are "
        "needed when offline or in demo mode.\n\n"
        "## Files\n\n"
        f"- `streets.geojson` — {counts['streets']} road polylines grouped by OSM class "
        "(`motorway`, `trunk`, `primary`, `secondary`, `tertiary`, `residential`, `service`), "
        "clipped to New Cairo, simplified, coordinates rounded to 5 decimal places.\n"
        f"- `landuse.geojson` — {counts['landuse']} park/green/water polygons extracted from "
        "the OSM clip (empty FeatureCollection when the local clip contains roads only).\n"
        f"- `hillshade.png` + `hillshade.json` — {counts['hillshade_w']}×{counts['hillshade_h']} "
        "warm survey-sheet hillshade raster with exact Leaflet bounds and embedded PNG provenance.\n"
        f"- `contours.geojson` — {counts['contours']} smoothed 10 m elevation contours "
        "(50 m index contours flagged with `major: true`).\n"
        f"- `catchment_stats.json` — DEM mean/min/max elevation in metres for all "
        f"{counts['catchments']} catchments.\n\n"
        "## Sources and licences\n\n"
        "- **Streets & landuse:** © OpenStreetMap contributors, licensed under the "
        "[Open Database License (ODbL 1.0)](https://www.openstreetmap.org/copyright). "
        "Derived from `data/raw/new_cairo_clip.osm`.\n"
        "- **Terrain, hillshade, contours & catchment elevations:** Copernicus DEM GLO-30 "
        "(30 m Digital Surface Model) © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH "
        "2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. "
        "Derived from `data/raw/copernicus_dem.tif`.\n\n"
        "## Rebuild command\n\n"
        "```bash\n"
        ".venv/bin/python tools/basemap/build_offline_basemap.py \\\n"
        "  --osm data/raw/new_cairo_clip.osm \\\n"
        "  --dem data/raw/copernicus_dem.tif \\\n"
        "  --catchments data/new_cairo/catchments.geojson \\\n"
        "  --out frontend/basemap\n"
        "```\n\n"
        "Running the command twice produces byte-identical outputs.\n"
    )


def build_all(osm_path: Path, dem_path: Path, catchments_path: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)

    streets_fc, landuse_fc = _parse_osm(osm_path)

    with rasterio.open(dem_path) as src:
        west = max(DEM_BBOX[0], src.bounds.left)
        south = max(DEM_BBOX[1], src.bounds.bottom)
        east = min(DEM_BBOX[2], src.bounds.right)
        north = min(DEM_BBOX[3], src.bounds.top)
        win = from_bounds(west, south, east, north, src.transform).round_offsets().round_lengths()
        dem_arr = src.read(1, window=win)
        exact_bounds = window_bounds(win, src.transform)

    hillshade_png, hillshade_meta = _build_hillshade(dem_arr, exact_bounds)
    contours_fc = _build_contours(dem_arr, exact_bounds)
    catchment_stats = _build_catchment_stats(dem_path, catchments_path)

    (out_dir / "streets.geojson").write_text(
        json.dumps(streets_fc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "landuse.geojson").write_text(
        json.dumps(landuse_fc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "hillshade.png").write_bytes(hillshade_png)
    (out_dir / "hillshade.json").write_text(
        json.dumps(hillshade_meta, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "contours.geojson").write_text(
        json.dumps(contours_fc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "catchment_stats.json").write_text(
        json.dumps(catchment_stats, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

    counts = {
        "streets": len(streets_fc["features"]),
        "landuse": len(landuse_fc["features"]),
        "contours": len(contours_fc["features"]),
        "catchments": len(catchment_stats),
        "hillshade_w": hillshade_meta["width"],
        "hillshade_h": hillshade_meta["height"],
    }
    (out_dir / "README.md").write_text(_build_readme(counts), encoding="utf-8")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Mansoub offline basemap assets.")
    parser.add_argument("--osm", type=Path, default=None, help="Path to new_cairo_clip.osm")
    parser.add_argument("--dem", type=Path, default=None, help="Path to copernicus_dem.tif")
    parser.add_argument(
        "--catchments",
        type=Path,
        default=REPO_ROOT / "data" / "new_cairo" / "catchments.geojson",
        help="Path to catchments.geojson",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "frontend" / "basemap",
        help="Output directory",
    )
    args = parser.parse_args()

    osm_path = _resolve_raw(args.osm, "new_cairo_clip.osm")
    dem_path = _resolve_raw(args.dem, "copernicus_dem.tif")
    counts = build_all(osm_path, dem_path, args.catchments, args.out)
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()
