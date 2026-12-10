"""Deterministic multi-hazard flood scenario engine for New Cairo (design section 1).

Pure and deterministic: reads only the cached network bundle and manifest from
``data.data_dir()``, precomputes projected catchment geometries and topological
station order once per data directory, and returns identical JSON for identical
inputs. Every model coefficient is reported in ``assumptions`` with provenance
(``assumed``, ``calibrated`` to 2 Dec, or ``sourced``).
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator
from shapely import make_valid
from shapely.geometry import Point, Polygon
from shapely.prepared import prep

try:
    from .data import data_dir, get_catchments, get_landmarks, get_stations
    from .dispatch import trucks_available_default
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from dispatch import trucks_available_default

    from data import data_dir, get_catchments, get_landmarks, get_stations

_EARTH_RADIUS_M = 6_371_000.0
_METRES_PER_DEG = math.radians(1.0) * _EARTH_RADIUS_M
_BBOX_EXPAND_DEG = 0.05

DEFAULT_PUMP_CAPACITY_LPS = 40.0
DEFAULT_STATION_CAPACITY_LPS = 400.0
DEPTH_CAP_CM = 120.0
FLOOD_THRESHOLD_CM = 3.0
TRUCK_CAPACITY_M3 = 30.0
SOURCED_TRUCKS = 25  # Youm7, 2 Dec 2026 (same rule as dispatch.plan)
DEFAULT_FAULT_ONLY_DURATION_MIN = 60.0

DEPTH_CLASSES = ("dry", "ankle", "tire", "knee", "car_seat")
DEPTH_RANK = {name: idx for idx, name in enumerate(DEPTH_CLASSES)}

PARAM_BOUNDS: dict[str, tuple[float, float]] = {
    "runoff_c": (0.1, 0.95),
    "base_flow_fraction": (0.0, 1.0),
    "ponding_fraction": (0.0005, 0.2),
    "inlet_capture": (0.005, 1.0),
}

DEFAULT_INLET_CAPTURE = 0.012
DEFAULT_PONDING_FRACTION = 0.0008
INLET_CAPTURE_NOTE = (
    "Calibrated so that the 2 Dec light rain alone (6 mm/h, 90 min) overloads no station, "
    "which matches the official account that the City Center fault caused the flooding. "
    "Few New Cairo streets have storm inlets."
)


# ─── Input models (design section 1.1) ───────────────────────────────────


class CircleShape(BaseModel):
    kind: Literal["circle"]
    lat: float = Field(allow_inf_nan=False)
    lon: float = Field(allow_inf_nan=False)
    radius_m: float = Field(ge=50.0, le=10_000.0, allow_inf_nan=False)


class PolygonShape(BaseModel):
    kind: Literal["polygon"]
    ring: list[tuple[float, float]] = Field(min_length=3, max_length=200)

    @field_validator("ring")
    @classmethod
    def _validate_ring(cls, ring: list[tuple[float, float]]) -> list[tuple[float, float]]:
        for lon, lat in ring:
            if not (math.isfinite(lon) and math.isfinite(lat)):
                raise ValueError("polygon ring coordinates must be finite numbers")
        poly = Polygon(ring)
        if not poly.is_valid or poly.is_empty or poly.area <= 0.0:
            raise ValueError("polygon ring must form a valid non-degenerate non-self-intersecting polygon")
        return ring


Shape = Annotated[CircleShape | PolygonShape, Field(discriminator="kind")]


class RainHazard(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,16}$")
    type: Literal["rain"]
    shape: Shape
    intensity_mm_h: float = Field(ge=0.5, le=200.0, allow_inf_nan=False)
    duration_min: float = Field(ge=5.0, le=720.0, allow_inf_nan=False)


class StationFaultHazard(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,16}$")
    type: Literal["station_fault"]
    station_id: str = Field(min_length=1, max_length=64)
    capacity_pct: float = Field(ge=0.0, le=100.0, allow_inf_nan=False)


class PowerOutageHazard(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,16}$")
    type: Literal["power_outage"]
    shape: Shape
    duration_min: float = Field(ge=5.0, le=720.0, allow_inf_nan=False)
    backup_pct: float = Field(ge=0.0, le=100.0, allow_inf_nan=False)


Hazard = Annotated[RainHazard | StationFaultHazard | PowerOutageHazard, Field(discriminator="type")]


class ScenarioParams(BaseModel):
    runoff_c: float = Field(default=0.5, ge=0.1, le=0.95, allow_inf_nan=False)
    base_flow_fraction: float = Field(default=0.4, ge=0.0, le=1.0, allow_inf_nan=False)
    ponding_fraction: float = Field(default=DEFAULT_PONDING_FRACTION, ge=0.0005, le=0.2, allow_inf_nan=False)
    inlet_capture: float = Field(default=DEFAULT_INLET_CAPTURE, ge=0.005, le=1.0, allow_inf_nan=False)


class ScenarioInput(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    hazards: list[Hazard] = Field(min_length=1, max_length=12)
    params: ScenarioParams = Field(default_factory=ScenarioParams)
    # None keeps the TRUCKS_AVAILABLE env default (dispatch.trucks_available_default).
    trucks_available: int | None = Field(default=None, ge=0, le=200)

    @field_validator("params", mode="before")
    @classmethod
    def _default_params(cls, value: Any) -> Any:
        if value is None:
            return ScenarioParams()
        return value

    @model_validator(mode="after")
    def _validate_against_network(self) -> ScenarioInput:
        seen_ids: set[str] = set()
        for hazard in self.hazards:
            if hazard.id in seen_ids:
                raise ValueError(f"duplicate hazard id: {hazard.id}")
            seen_ids.add(hazard.id)

        idx = _network_index()
        min_lon = idx.bbox[0] - _BBOX_EXPAND_DEG
        min_lat = idx.bbox[1] - _BBOX_EXPAND_DEG
        max_lon = idx.bbox[2] + _BBOX_EXPAND_DEG
        max_lat = idx.bbox[3] + _BBOX_EXPAND_DEG

        for hazard in self.hazards:
            if isinstance(hazard, StationFaultHazard):
                if hazard.station_id not in idx.lift_station_ids:
                    raise ValueError(f"hazard {hazard.id}: unknown lift station '{hazard.station_id}'")
                continue
            shape = hazard.shape
            if isinstance(shape, CircleShape):
                if not (min_lon <= shape.lon <= max_lon and min_lat <= shape.lat <= max_lat):
                    raise ValueError(
                        f"hazard {hazard.id}: circle centre ({shape.lon}, {shape.lat}) is outside network bounds"
                    )
            else:
                for lon, lat in shape.ring:
                    if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
                        raise ValueError(
                            f"hazard {hazard.id}: polygon vertex ({lon}, {lat}) is outside network bounds"
                        )
        return self


# ─── Cached projected network index ──────────────────────────────────────


@dataclass(frozen=True)
class _CatchmentRec:
    id: str
    station_id: str
    geom: Any
    bounds: tuple[float, float, float, float]
    area_m2: float
    area_km2: float


@dataclass(frozen=True)
class _StationRec:
    id: str
    name_en: str
    downstream_id: str | None
    point: Point
    local_capacity_lps: float
    capacity_lps: float
    local_catchments: tuple[str, ...]
    base_shares: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class _LandmarkRec:
    id: str
    name_en: str
    catchment_id: str | None
    critical: bool


@dataclass(frozen=True)
class _NetworkIndex:
    bbox: tuple[float, float, float, float]  # min_lon, min_lat, max_lon, max_lat
    lat0: float
    lon0: float
    cos_lat0: float
    catchments: tuple[_CatchmentRec, ...]
    catchments_by_id: dict[str, _CatchmentRec]
    stations_topo: tuple[_StationRec, ...]  # upstream first
    stations_by_id: dict[str, _StationRec]
    lift_station_ids: frozenset[str]
    upstream_of: dict[str, tuple[str, ...]]  # direct upstream lift stations
    all_upstream_of: dict[str, frozenset[str]]  # transitive upstream lift stations
    landmarks: tuple[_LandmarkRec, ...]
    used_default_capacities: bool
    has_cascading_stations: bool


def _project_point(lon: float, lat: float, lon0: float, lat0: float, cos_lat0: float) -> tuple[float, float]:
    return (lon - lon0) * cos_lat0 * _METRES_PER_DEG, (lat - lat0) * _METRES_PER_DEG


def _project_ring(ring: list, lon0: float, lat0: float, cos_lat0: float) -> list[tuple[float, float]]:
    return [_project_point(float(lon), float(lat), lon0, lat0, cos_lat0) for lon, lat in ring]


def _load_manifest(resolved_dir: str) -> dict[str, Any]:
    path = os.path.join(resolved_dir, "manifest.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _topo_sort_stations(lift_ids: list[str], downstream_map: dict[str, str | None]) -> list[str]:
    """Topological order (upstream first) over lift stations, deterministic tie-breaking by id."""
    lift_set = set(lift_ids)
    in_degree: dict[str, int] = {sid: 0 for sid in lift_ids}
    for sid in lift_ids:
        dst = downstream_map.get(sid)
        if dst in lift_set and dst != sid:
            in_degree[dst] += 1

    ready = sorted(sid for sid, deg in in_degree.items() if deg == 0)
    order: list[str] = []
    while ready:
        current = ready.pop(0)
        order.append(current)
        dst = downstream_map.get(current)
        if dst in lift_set and dst != current:
            in_degree[dst] -= 1
            if in_degree[dst] == 0:
                ready.append(dst)
                ready.sort()

    # Fallback if a malformed fixture ever contained a cycle.
    if len(order) < len(lift_ids):
        seen = set(order)
        order.extend(sorted(sid for sid in lift_ids if sid not in seen))
    return order


@functools.lru_cache(maxsize=8)
def _build_network_index(resolved_dir: str) -> _NetworkIndex:
    stations_raw = get_stations()
    catchments_raw = get_catchments()
    landmarks_raw = get_landmarks()
    manifest = _load_manifest(resolved_dir)
    manifest_caps = manifest.get("station_capacity_lps") if isinstance(manifest, dict) else None
    used_default_caps = not isinstance(manifest_caps, dict) or not manifest_caps

    # Compute network bbox from catchments and lift stations.
    min_lon = float("inf")
    min_lat = float("inf")
    max_lon = float("-inf")
    max_lat = float("-inf")

    for feat in catchments_raw:
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        for ring in coords:
            for lon, lat in ring:
                lon_f, lat_f = float(lon), float(lat)
                min_lon = min(min_lon, lon_f)
                max_lon = max(max_lon, lon_f)
                min_lat = min(min_lat, lat_f)
                max_lat = max(max_lat, lat_f)

    for feat in stations_raw:
        props = feat.get("properties") or {}
        if props.get("kind") != "lift_station":
            continue
        pt = (feat.get("geometry") or {}).get("coordinates") or []
        if len(pt) >= 2:
            lon_f, lat_f = float(pt[0]), float(pt[1])
            min_lon = min(min_lon, lon_f)
            max_lon = max(max_lon, lon_f)
            min_lat = min(min_lat, lat_f)
            max_lat = max(max_lat, lat_f)

    lat0 = 0.5 * (min_lat + max_lat)
    lon0 = 0.5 * (min_lon + max_lon)
    cos_lat0 = math.cos(math.radians(lat0))

    # Project & validate catchment polygons (honour holes).
    catchment_recs: list[_CatchmentRec] = []
    for feat in sorted(catchments_raw, key=lambda f: (f.get("properties") or {}).get("id", "")):
        props = feat.get("properties") or {}
        cid = str(props["id"])
        sid = str(props["station_id"])
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        ext = _project_ring(coords[0], lon0, lat0, cos_lat0)
        holes = [_project_ring(h, lon0, lat0, cos_lat0) for h in coords[1:]]
        poly = Polygon(ext, holes)
        if not poly.is_valid:
            poly = make_valid(poly)
        area_m2 = float(poly.area)
        catchment_recs.append(
            _CatchmentRec(
                id=cid,
                station_id=sid,
                geom=poly,
                bounds=poly.bounds,
                area_m2=area_m2,
                area_km2=area_m2 / 1_000_000.0,
            )
        )
    catchments_by_id = {c.id: c for c in catchment_recs}

    # Build lift station metadata and topological order.
    lift_features: dict[str, dict[str, Any]] = {}
    downstream_map: dict[str, str | None] = {}
    for feat in stations_raw:
        props = feat.get("properties") or {}
        if props.get("kind") != "lift_station":
            continue
        sid = str(props["id"])
        lift_features[sid] = feat
        downstream_map[sid] = props.get("downstream_id")

    topo_ids = _topo_sort_stations(sorted(lift_features), downstream_map)
    lift_set = frozenset(topo_ids)

    direct_upstream: dict[str, list[str]] = {sid: [] for sid in topo_ids}
    for sid in topo_ids:
        dst = downstream_map.get(sid)
        if dst in lift_set and dst != sid:
            direct_upstream[dst].append(sid)
    upstream_of = {sid: tuple(sorted(ups)) for sid, ups in direct_upstream.items()}
    has_cascading = any(bool(ups) for ups in upstream_of.values())

    # Local capacities from manifest.station_capacity_lps, or pump-count fallback for fixture.
    local_cap: dict[str, float] = {}
    for sid in topo_ids:
        if not used_default_caps and sid in manifest_caps and manifest_caps[sid] is not None:
            local_cap[sid] = float(manifest_caps[sid])
        else:
            pumps = (lift_features[sid].get("properties") or {}).get("pumps")
            if isinstance(pumps, (int, float)) and pumps > 0:
                local_cap[sid] = float(pumps) * DEFAULT_PUMP_CAPACITY_LPS
            else:
                local_cap[sid] = DEFAULT_STATION_CAPACITY_LPS

    # Cumulative capacities along calibrated cascades (matches build_network.py fm_flow_lps).
    cum_cap: dict[str, float] = dict(local_cap)
    all_upstream_sets: dict[str, set[str]] = {sid: set() for sid in topo_ids}
    for sid in topo_ids:
        for up in upstream_of[sid]:
            cum_cap[sid] += cum_cap[up]
            all_upstream_sets[sid].add(up)
            all_upstream_sets[sid].update(all_upstream_sets[up])
    all_upstream_of = {sid: frozenset(ups) for sid, ups in all_upstream_sets.items()}

    local_by_station: dict[str, list[_CatchmentRec]] = {sid: [] for sid in topo_ids}
    for c in catchment_recs:
        if c.station_id in local_by_station:
            local_by_station[c.station_id].append(c)

    stations_topo: list[_StationRec] = []
    for sid in topo_ids:
        feat = lift_features[sid]
        props = feat.get("properties") or {}
        lon_s, lat_s = (feat.get("geometry") or {}).get("coordinates")[:2]
        sx, sy = _project_point(float(lon_s), float(lat_s), lon0, lat0, cos_lat0)
        local_cs = sorted(local_by_station[sid], key=lambda c: c.id)
        total_area = sum(c.area_m2 for c in local_cs)
        if total_area > 0.0:
            shares = tuple((c.id, c.area_m2 / total_area) for c in local_cs)
        elif local_cs:
            eq = 1.0 / len(local_cs)
            shares = tuple((c.id, eq) for c in local_cs)
        else:
            shares = ()
        stations_topo.append(
            _StationRec(
                id=sid,
                name_en=str(props.get("name_en") or props.get("name_ar") or sid),
                downstream_id=downstream_map[sid],
                point=Point(sx, sy),
                local_capacity_lps=local_cap[sid],
                capacity_lps=cum_cap[sid],
                local_catchments=tuple(c.id for c in local_cs),
                base_shares=shares,
            )
        )
    stations_by_id = {s.id: s for s in stations_topo}

    # Resolve landmark catchments once.
    landmark_recs: list[_LandmarkRec] = []
    for lm in sorted(landmarks_raw, key=lambda item: str(item.get("id", ""))):
        lid = str(lm["id"])
        name_en = str(lm.get("name_en") or lm.get("name_ar") or lid)
        cid = lm.get("catchment_id")
        if cid not in catchments_by_id:
            cid = None
            if not lm.get("outside_network") and lm.get("lon") is not None and lm.get("lat") is not None:
                lx, ly = _project_point(float(lm["lon"]), float(lm["lat"]), lon0, lat0, cos_lat0)
                pt = Point(lx, ly)
                for c in catchment_recs:
                    bx0, by0, bx1, by1 = c.bounds
                    if bx0 <= lx <= bx1 and by0 <= ly <= by1 and c.geom.covers(pt):
                        cid = c.id
                        break
        landmark_recs.append(
            _LandmarkRec(
                id=lid,
                name_en=name_en,
                catchment_id=cid,
                critical=bool(lm.get("critical")),
            )
        )

    return _NetworkIndex(
        bbox=(min_lon, min_lat, max_lon, max_lat),
        lat0=lat0,
        lon0=lon0,
        cos_lat0=cos_lat0,
        catchments=tuple(catchment_recs),
        catchments_by_id=catchments_by_id,
        stations_topo=tuple(stations_topo),
        stations_by_id=stations_by_id,
        lift_station_ids=lift_set,
        upstream_of=upstream_of,
        all_upstream_of=all_upstream_of,
        landmarks=tuple(landmark_recs),
        used_default_capacities=used_default_caps,
        has_cascading_stations=has_cascading,
    )


def _network_index() -> _NetworkIndex:
    return _build_network_index(os.path.abspath(data_dir()))


def _project_shape(shape: Shape, idx: _NetworkIndex) -> Any:
    if isinstance(shape, CircleShape):
        cx, cy = _project_point(shape.lon, shape.lat, idx.lon0, idx.lat0, idx.cos_lat0)
        return Point(cx, cy).buffer(shape.radius_m, quad_segs=32)
    ring_m = _project_ring(shape.ring, idx.lon0, idx.lat0, idx.cos_lat0)
    poly = Polygon(ring_m)
    if not poly.is_valid:
        poly = make_valid(poly)
    return poly


def _depth_class(depth_cm: float) -> str:
    if depth_cm < 3.0:
        return "dry"
    if depth_cm < 10.0:
        return "ankle"
    if depth_cm < 25.0:
        return "tire"
    if depth_cm < 45.0:
        return "knee"
    return "car_seat"


def scenario_json(scenario: ScenarioInput) -> dict[str, Any]:
    """JSON dump that omits an unset ``trucks_available`` so older hashes and LLM caches stay valid."""
    return scenario.model_dump(mode="json", exclude={"trucks_available"} if scenario.trucks_available is None else None)


def _canonical_hash(scenario: ScenarioInput) -> str:
    canonical = json.dumps(
        scenario_json(scenario),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _select_root_cause(
    stations_out: dict[str, dict[str, Any]],
    impaired_ids: set[str],
    idx: _NetworkIndex,
) -> str | None:
    """Most upstream overloaded/failed station with largest overflow; prefers impaired stations."""
    overloaded = [
        sid for sid, st in stations_out.items() if st["status"] in ("overloaded", "failed")
    ]
    if not overloaded:
        return None
    impaired_overloaded = [sid for sid in overloaded if sid in impaired_ids]
    pool = impaired_overloaded if impaired_overloaded else overloaded
    pool_set = set(pool)
    most_upstream = [
        sid for sid in pool if not (idx.all_upstream_of[sid] & pool_set)
    ]
    candidates = most_upstream if most_upstream else pool
    return min(candidates, key=lambda sid: (-stations_out[sid]["overflow_m3"], sid))


def _format_duration(duration_min: float) -> int | float:
    rounded = round(duration_min, 1)
    return int(rounded) if rounded == int(rounded) else rounded


def _assumptions(params: ScenarioParams, trucks_cap: int, idx: _NetworkIndex) -> list[dict[str, Any]]:
    """Every model coefficient with provenance; shared by ``simulate`` and ``model_description``."""
    assumptions: list[dict[str, Any]] = [
        {
            "name": "runoff_c",
            "value": params.runoff_c,
            "provenance": "assumed",
            "note": "Rational-method urban runoff coefficient C",
        },
        {
            "name": "base_flow_fraction",
            "value": params.base_flow_fraction,
            "provenance": "assumed",
            "note": "Dry-weather sanitary flow as a fraction of local station capacity (combined system)",
        },
        {
            "name": "ponding_fraction",
            "value": params.ponding_fraction,
            "provenance": "calibrated",
            "note": "Fraction of catchment area (street low points/intersections) where sewer surcharge ponds; calibrated with inlet_capture to the 2 Dec replay",
        },
        {
            "name": "inlet_capture",
            "value": params.inlet_capture,
            "provenance": "calibrated",
            "note": INLET_CAPTURE_NOTE,
        },
        {
            "name": "depth_cap_cm",
            "value": DEPTH_CAP_CM,
            "provenance": "assumed",
            "note": "Upper cap on predicted street ponding depth (cm)",
        },
        {
            "name": "flood_threshold_cm",
            "value": FLOOD_THRESHOLD_CM,
            "provenance": "assumed",
            "note": "Minimum ponding depth (cm) counted as ankle-deep flooding",
        },
        {
            "name": "truck_capacity_m3",
            "value": TRUCK_CAPACITY_M3,
            "provenance": "assumed",
            "note": "Assumed suction-truck removal capacity per shift (m3)",
        },
        {
            "name": "trucks_available",
            "value": trucks_cap,
            "provenance": "sourced" if trucks_cap == SOURCED_TRUCKS else "assumed",
            "note": "Suction-truck fleet cap; 25 is the Youm7-reported fleet (TRUCKS_AVAILABLE or scenario input)",
        },
    ]
    if idx.has_cascading_stations:
        assumptions.append(
            {
                "name": "cascading_station_capacity",
                "value": "cumulative_upstream_plus_local",
                "provenance": "assumed",
                "note": "Cascading stations sum upstream + local manifest station_capacity_lps to match force-main sizing",
            }
        )
    if idx.used_default_capacities:
        assumptions.append(
            {
                "name": "default_pump_capacity_lps",
                "value": DEFAULT_PUMP_CAPACITY_LPS,
                "provenance": "assumed",
                "note": "Fallback capacity per pump (L/s) when manifest.json omits station_capacity_lps",
            }
        )
    return assumptions


# ─── Public API (design sections 1.2–1.4) ────────────────────────────────


def simulate(
    scenario: ScenarioInput | dict[str, Any],
    *,
    station_capacity_overrides: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run the deterministic multi-hazard flood model (design section 1.2).

    ``station_capacity_overrides`` (optional mapping ``station_id -> pct`` in
    ``[0, 100]``) lets counterfactual checks such as ``min_fix`` evaluate
    restored station capacity without mutating hazard geometry.
    """
    model = scenario if isinstance(scenario, ScenarioInput) else ScenarioInput.model_validate(scenario)
    idx = _network_index()
    params = model.params
    overrides = station_capacity_overrides or {}

    # 1. Event duration D (longest rain or outage duration; 60 min if only station faults).
    timed_durations = [
        h.duration_min for h in model.hazards if isinstance(h, (RainHazard, PowerOutageHazard))
    ]
    duration_min = max(timed_durations) if timed_durations else DEFAULT_FAULT_ONLY_DURATION_MIN

    # Pre-project rain and outage shapes once.
    rain_shapes: list[tuple[RainHazard, Any, Any, tuple[float, float, float, float]]] = []
    outage_shapes: list[tuple[PowerOutageHazard, Any, tuple[float, float, float, float]]] = []
    fault_by_station: dict[str, list[StationFaultHazard]] = {}
    hazard_order = {h.id: pos for pos, h in enumerate(model.hazards)}

    for h in model.hazards:
        if isinstance(h, RainHazard):
            poly = _project_shape(h.shape, idx)
            rain_shapes.append((h, poly, prep(poly), poly.bounds))
        elif isinstance(h, PowerOutageHazard):
            poly = _project_shape(h.shape, idx)
            outage_shapes.append((h, poly, poly.bounds))
        else:
            fault_by_station.setdefault(h.station_id, []).append(h)

    # 2. Rain and runoff per catchment.
    rain_mm_h: dict[str, float] = {}
    runoff_lps: dict[str, float] = {}
    catchment_rain_causes: dict[str, set[str]] = {}

    for c in idx.catchments:
        i_c = 0.0
        causes_c: set[str] = set()
        if c.area_m2 > 0.0:
            cx0, cy0, cx1, cy1 = c.bounds
            for rh, rpoly, rprep, (hx0, hy0, hx1, hy1) in rain_shapes:
                if hx1 < cx0 or cx1 < hx0 or hy1 < cy0 or cy1 < hy0:
                    continue
                if rprep.contains(c.geom):
                    frac = 1.0
                elif rprep.disjoint(c.geom):
                    frac = 0.0
                else:
                    inter_area = c.geom.intersection(rpoly).area
                    frac = inter_area / c.area_m2
                if frac > 0.0:
                    i_c += frac * rh.intensity_mm_h * rh.duration_min / duration_min
                    causes_c.add(rh.id)
        rain_mm_h[c.id] = i_c
        runoff_lps[c.id] = params.runoff_c * i_c * c.area_m2 / 3600.0 * params.inlet_capture
        catchment_rain_causes[c.id] = causes_c

    # 3. Stations, upstream first (topological order).
    pumped_out_map: dict[str, float] = {}
    inflow_contrib: dict[str, dict[str, float]] = {}
    catchment_excess_lps: dict[str, float] = {c.id: 0.0 for c in idx.catchments}
    station_causes: dict[str, set[str]] = {}
    stations_raw_out: dict[str, dict[str, Any]] = {}
    impaired_ids: set[str] = set()
    total_station_overflow_m3 = 0.0

    for st in idx.stations_topo:
        causes: set[str] = set()

        # Fault factor (lowest pct among faults targeting this station).
        faults = fault_by_station.get(st.id, [])
        if faults:
            fault_pct = min(f.capacity_pct for f in faults)
            for f in faults:
                if f.capacity_pct < 100.0:
                    causes.add(f.id)
        else:
            fault_pct = 100.0

        # Power outage factor (lowest backup_pct among outages covering station point).
        sx, sy = st.point.x, st.point.y
        covering_outages: list[PowerOutageHazard] = []
        for oh, opoly, (ox0, oy0, ox1, oy1) in outage_shapes:
            if ox0 <= sx <= ox1 and oy0 <= sy <= oy1 and opoly.covers(st.point):
                covering_outages.append(oh)
        if covering_outages:
            power_pct = min(oh.backup_pct for oh in covering_outages)
            for oh in covering_outages:
                if oh.backup_pct < 100.0:
                    causes.add(oh.id)
        else:
            power_pct = 100.0

        if st.id in overrides:
            effective_lps = st.capacity_lps * (max(0.0, min(100.0, float(overrides[st.id]))) / 100.0)
        else:
            effective_lps = st.capacity_lps * (fault_pct / 100.0) * (power_pct / 100.0)
        if effective_lps < st.capacity_lps - 1e-9:
            impaired_ids.add(st.id)

        # Dry-weather local sanitary base flow + local catchment runoff.
        base_local = params.base_flow_fraction * st.local_capacity_lps
        contrib: dict[str, float] = {}
        for cid, share in st.base_shares:
            flow = runoff_lps[cid] + base_local * share
            contrib[cid] = flow
            causes.update(catchment_rain_causes[cid])

        # Upstream pumped inflows and flow-conserving catchment attribution.
        upstream_inflow = 0.0
        for up_id in idx.upstream_of[st.id]:
            up_pumped = pumped_out_map[up_id]
            upstream_inflow += up_pumped
            up_contrib = inflow_contrib[up_id]
            up_total = sum(up_contrib.values())
            if up_total > 0.0 and up_pumped > 0.0:
                pass_ratio = up_pumped / up_total
                for cid, flow in up_contrib.items():
                    contrib[cid] = contrib.get(cid, 0.0) + flow * pass_ratio
            causes.update(station_causes[up_id])

        inflow_lps = base_local + sum(runoff_lps[cid] for cid in st.local_catchments) + upstream_inflow
        inflow_contrib[st.id] = contrib
        station_causes[st.id] = causes

        if effective_lps <= 0.0:
            pumped_out_lps = 0.0
            excess_lps = inflow_lps
            load_ratio: float | None = None
            status = "failed"
        else:
            pumped_out_lps = min(inflow_lps, effective_lps)
            excess_lps = max(0.0, inflow_lps - pumped_out_lps)
            if excess_lps < 1e-9:
                excess_lps = 0.0
                pumped_out_lps = inflow_lps
            load_ratio = inflow_lps / effective_lps
            if excess_lps > 0.0:
                status = "overloaded"
            elif load_ratio >= 0.8 - 1e-9:
                status = "stressed"
            else:
                status = "ok"

        pumped_out_map[st.id] = pumped_out_lps
        overflow_m3 = excess_lps * duration_min * 60.0 / 1000.0
        total_station_overflow_m3 += overflow_m3

        # 4. Attribute station overflow across feeding catchments by contribution to inflow.
        if excess_lps > 0.0 and inflow_lps > 0.0:
            spill_ratio = excess_lps / inflow_lps
            for cid, flow in contrib.items():
                catchment_excess_lps[cid] += flow * spill_ratio

        ordered_causes = sorted(causes, key=lambda hid: hazard_order.get(hid, 0))
        stations_raw_out[st.id] = {
            "id": st.id,
            "name_en": st.name_en,
            "capacity_lps": round(st.capacity_lps, 1),
            "effective_capacity_lps": round(effective_lps, 1),
            "inflow_lps": round(inflow_lps, 1),
            "pumped_out_lps": round(pumped_out_lps, 1),
            "load_ratio": round(load_ratio, 3) if load_ratio is not None else None,
            "overflow_m3": round(overflow_m3, 1),
            "status": status,
            "causes": ordered_causes,
        }

    # 5 & 6. Catchment depths, classes, and time to flood.
    catchments_out: list[dict[str, Any]] = []
    catchment_depth_class: dict[str, str] = {}
    catchment_overflow_raw: dict[str, float] = {}

    for c in idx.catchments:
        excess_c_lps = catchment_excess_lps[c.id]
        overflow_c_m3 = excess_c_lps * duration_min * 60.0 / 1000.0
        catchment_overflow_raw[c.id] = overflow_c_m3
        ponding_area_m2 = params.ponding_fraction * c.area_m2
        if ponding_area_m2 > 0.0 and overflow_c_m3 > 0.0:
            raw_depth_cm = min(DEPTH_CAP_CM, (overflow_c_m3 / ponding_area_m2) * 100.0)
        else:
            raw_depth_cm = 0.0
        depth_cm = round(raw_depth_cm, 1)
        dclass = _depth_class(depth_cm)
        catchment_depth_class[c.id] = dclass

        if dclass == "dry" or excess_c_lps <= 0.0 or ponding_area_m2 <= 0.0:
            ttf: int | None = None
        else:
            excess_m3_per_min = excess_c_lps * 60.0 / 1000.0
            ttf = max(0, round((0.03 * ponding_area_m2) / excess_m3_per_min))

        catchments_out.append(
            {
                "id": c.id,
                "station_id": c.station_id,
                "area_km2": round(c.area_km2, 3),
                "rain_mm_h": round(rain_mm_h[c.id], 1),
                "runoff_lps": round(runoff_lps[c.id], 1),
                "overflow_m3": round(overflow_c_m3, 1),
                "depth_cm": depth_cm,
                "depth_class": dclass,
                "time_to_flood_min": ttf,
            }
        )

    # Landmarks.
    landmarks_out: list[dict[str, Any]] = []
    critical_at_risk = 0
    for lm in idx.landmarks:
        dclass = catchment_depth_class.get(lm.catchment_id, "dry") if lm.catchment_id else "dry"
        if lm.critical and dclass != "dry":
            critical_at_risk += 1
        landmarks_out.append(
            {
                "id": lm.id,
                "name_en": lm.name_en,
                "catchment_id": lm.catchment_id,
                "depth_class": dclass,
                "critical": lm.critical,
            }
        )

    # 7. Suction truck allocation (depth class desc, then overflow desc, then id).
    trucks_cap = model.trucks_available if model.trucks_available is not None else trucks_available_default()
    flooded_for_trucks = [
        (c["id"], c["depth_class"], catchment_overflow_raw[c["id"]])
        for c in catchments_out
        if c["depth_class"] != "dry" and catchment_overflow_raw[c["id"]] > 0.0
    ]
    flooded_for_trucks.sort(key=lambda item: (-DEPTH_RANK[item[1]], -item[2], item[0]))

    trucks_needed = 0
    remaining = trucks_cap
    dispatch_out: list[dict[str, Any]] = []
    for cid, _dclass, ov_m3 in flooded_for_trucks:
        need = math.ceil(ov_m3 / TRUCK_CAPACITY_M3)
        trucks_needed += need
        assigned = min(need, remaining)
        if assigned > 0:
            dispatch_out.append({"catchment_id": cid, "trucks": assigned})
            remaining -= assigned

    trucks_assigned = sum(item["trucks"] for item in dispatch_out)
    flooded_count = sum(1 for c in catchments_out if c["depth_class"] != "dry")
    root_cause = _select_root_cause(stations_raw_out, impaired_ids, idx)

    assumptions = _assumptions(params, trucks_cap, idx)

    stations_list = [stations_raw_out[sid] for sid in sorted(stations_raw_out)]

    return {
        "scenario_hash": _canonical_hash(model),
        "assumptions": assumptions,
        "event_duration_min": _format_duration(duration_min),
        "stations": stations_list,
        "catchments": catchments_out,
        "landmarks": landmarks_out,
        "dispatch": dispatch_out,
        "totals": {
            "overflow_m3": round(total_station_overflow_m3, 1),
            "flooded_catchments": flooded_count,
            "critical_sites_at_risk": critical_at_risk,
            "trucks_needed": trucks_needed,
            "trucks_assigned": trucks_assigned,
        },
        "root_cause_station": root_cause,
    }


def sensitivity(scenario: ScenarioInput | dict[str, Any], param: str, value: float) -> dict[str, Any]:
    """Run ``simulate`` with one model parameter overridden (design section 1.3)."""
    if param not in PARAM_BOUNDS:
        raise ValueError(f"unknown sensitivity parameter: {param!r}")
    model = scenario if isinstance(scenario, ScenarioInput) else ScenarioInput.model_validate(scenario)
    updated_params = model.params.model_dump()
    updated_params[param] = value
    return simulate(ScenarioInput.model_validate({**scenario_json(model), "params": updated_params}))


def min_fix(scenario: ScenarioInput | dict[str, Any]) -> dict[str, Any]:
    """Find the smallest station-capacity intervention that makes every catchment dry.

    Uses upstream-first bisection on integer percentage points over impaired
    stations, then verifies both feasibility (all catchments dry with fixes
    applied) and minimality (lowering any fix by 1 percentage point leaves at
    least one catchment wet). When rain alone floods the network even at 100%
    capacity, returns ``possible: False`` with ``blocking_stations``.
    """
    model = scenario if isinstance(scenario, ScenarioInput) else ScenarioInput.model_validate(scenario)
    idx = _network_index()

    baseline = simulate(model)
    if baseline["totals"]["flooded_catchments"] == 0:
        return {"possible": True, "fixes": [], "blocking_stations": [], "verified": True}

    all_full = {st.id: 100.0 for st in idx.stations_topo}
    full_run = simulate(model, station_capacity_overrides=all_full)
    if full_run["totals"]["flooded_catchments"] > 0:
        blocking = [
            s["id"] for s in full_run["stations"] if s["status"] in ("overloaded", "failed")
        ]
        return {"possible": False, "fixes": [], "blocking_stations": blocking, "verified": True}

    base_stations = {s["id"]: s for s in baseline["stations"]}
    from_pct_map: dict[str, float] = {}
    impaired_topo: list[str] = []
    for st in idx.stations_topo:
        s_out = base_stations[st.id]
        pct = (s_out["effective_capacity_lps"] / s_out["capacity_lps"] * 100.0) if s_out["capacity_lps"] > 0 else 100.0
        pct = max(0.0, min(100.0, pct))
        from_pct_map[st.id] = pct
        if pct < 100.0 - 1e-6:
            impaired_topo.append(st.id)

    def _is_all_dry(overrides: dict[str, float]) -> bool:
        return simulate(model, station_capacity_overrides=overrides)["totals"]["flooded_catchments"] == 0

    # Start with every impaired station restored to 100% (proven all-dry above),
    # then bisect each station upstream-first down to its minimum sufficient pct.
    current_overrides: dict[str, float] = {sid: 100.0 for sid in impaired_topo}
    fixes: list[dict[str, Any]] = []

    for sid in impaired_topo:
        from_pct = from_pct_map[sid]
        trial_without = {k: v for k, v in current_overrides.items() if k != sid}
        if _is_all_dry(trial_without):
            current_overrides = trial_without
            continue

        lo = min(100, math.floor(from_pct) + 1)
        hi = 100
        while lo < hi:
            mid = (lo + hi) // 2
            trial = dict(current_overrides)
            trial[sid] = float(mid)
            if _is_all_dry(trial):
                hi = mid
            else:
                lo = mid + 1
        current_overrides[sid] = float(lo)
        fixes.append(
            {
                "station_id": sid,
                "from_pct": round(from_pct, 1),
                "to_pct": int(lo),
            }
        )

    # Verify feasibility and 1-percentage-point minimality.
    verified = _is_all_dry(current_overrides)
    if verified:
        for fix in fixes:
            lowered = dict(current_overrides)
            lowered[fix["station_id"]] = max(0.0, float(fix["to_pct"] - 1))
            if _is_all_dry(lowered):
                verified = False
                break

    fixes.sort(key=lambda item: item["station_id"])
    return {
        "possible": True,
        "fixes": fixes,
        "blocking_stations": [],
        "verified": verified,
    }


# Labels and slider scale for the Lab's parameter panel; bounds, defaults and
# provenance come from ScenarioParams and _assumptions.
PARAM_UI: dict[str, tuple[str, str]] = {
    "runoff_c": ("Share of rain that becomes runoff", "linear"),
    "base_flow_fraction": ("Dry-weather sewage, share of station capacity", "linear"),
    "ponding_fraction": ("Share of district area where water ponds", "log"),
    "inlet_capture": ("Share of runoff entering the sewer", "log"),
}
MODEL_CONSTANTS = ("flood_threshold_cm", "truck_capacity_m3")


def _field_bounds(field: Any) -> tuple[float | None, float | None]:
    lo = hi = None
    for meta in field.metadata:
        lo = getattr(meta, "ge", lo)
        hi = getattr(meta, "le", hi)
    return lo, hi


def model_description() -> dict[str, Any]:
    """Defaults, bounds and provenance for the Lab panel (ui-polish design section 6)."""
    idx = _network_index()
    trucks_default = trucks_available_default()
    by_name = {a["name"]: a for a in _assumptions(ScenarioParams(), trucks_default, idx)}
    params = []
    for name, field in ScenarioParams.model_fields.items():
        lo, hi = _field_bounds(field)
        label, scale = PARAM_UI[name]
        params.append(
            {
                "name": name,
                "label": label,
                "default": field.default,
                "min": lo,
                "max": hi,
                "scale": scale,
                "provenance": by_name[name]["provenance"],
                "note": by_name[name]["note"],
            }
        )
    lo, hi = _field_bounds(ScenarioInput.model_fields["trucks_available"])
    return {
        "params": params,
        "stations": [
            {
                "id": st.id,
                "name_en": st.name_en,
                "capacity_lps": st.local_capacity_lps,
                "provenance": "assumed" if idx.used_default_capacities else "derived",
            }
            for st in sorted(idx.stations_topo, key=lambda st: st.id)
        ],
        "trucks_available": {
            "default": trucks_default,
            "min": lo,
            "max": hi,
            "provenance": by_name["trucks_available"]["provenance"],
            "note": by_name["trucks_available"]["note"],
        },
        "constants": [
            {k: by_name[name][k] for k in ("name", "value", "provenance", "note")} for name in MODEL_CONSTANTS
        ],
    }


def get_presets() -> list[dict[str, Any]]:
    """Return the four built-in Scenario Lab presets (design section 1.4)."""
    idx = _network_index()
    min_lon, min_lat, max_lon, max_lat = idx.bbox
    mid_lat = round(0.5 * (min_lat + max_lat), 5)
    w = max_lon - min_lon
    h = max_lat - min_lat

    whole_box_ring = [
        [round(min_lon, 5), round(min_lat, 5)],
        [round(max_lon, 5), round(min_lat, 5)],
        [round(max_lon, 5), round(max_lat, 5)],
        [round(min_lon, 5), round(max_lat, 5)],
    ]
    south_half_ring = [
        [round(min_lon, 5), round(min_lat, 5)],
        [round(max_lon, 5), round(min_lat, 5)],
        [round(max_lon, 5), mid_lat],
        [round(min_lon, 5), mid_lat],
    ]

    presets = [
        {
            "id": "dec2-replay",
            "name": "2 Dec replay — light rain + City Center at 40%",
            "description": "Whole-box light rain (6 mm/h, 90 min) combined with LS-CITY-CENTER reduced to 40% capacity.",
            "hazards": [
                {
                    "id": "R1",
                    "type": "rain",
                    "shape": {"kind": "polygon", "ring": whole_box_ring},
                    "intensity_mm_h": 6.0,
                    "duration_min": 90,
                },
                {
                    "id": "F1",
                    "type": "station_fault",
                    "station_id": "LS-CITY-CENTER",
                    "capacity_pct": 40,
                },
            ],
        },
        {
            "id": "east-cell",
            "name": "East cloudburst — 45 mm/h cell",
            "description": "Intense 45 mm/h rain cell for 60 minutes over the eastern side of the study box.",
            "hazards": [
                {
                    "id": "R1",
                    "type": "rain",
                    "shape": {
                        "kind": "circle",
                        "lat": mid_lat,
                        "lon": round(min_lon + 0.80 * w, 5),
                        "radius_m": 2200,
                    },
                    "intensity_mm_h": 45.0,
                    "duration_min": 60,
                }
            ],
        },
        {
            "id": "south-blackout",
            "name": "South blackout — 25% backup + 10 mm/h rain",
            "description": "Power outage across the southern half (25% backup) during 10 mm/h rain for 120 minutes.",
            "hazards": [
                {
                    "id": "P1",
                    "type": "power_outage",
                    "shape": {"kind": "polygon", "ring": south_half_ring},
                    "duration_min": 120,
                    "backup_pct": 25,
                },
                {
                    "id": "R1",
                    "type": "rain",
                    "shape": {"kind": "polygon", "ring": whole_box_ring},
                    "intensity_mm_h": 10.0,
                    "duration_min": 120,
                },
            ],
        },
        {
            "id": "multi-cell",
            "name": "Multi-cell storm — 15, 30 and 60 mm/h cells",
            "description": "Three simultaneous convective rain cells (15, 30 and 60 mm/h) across west, centre and east.",
            "hazards": [
                {
                    "id": "R1",
                    "type": "rain",
                    "shape": {
                        "kind": "circle",
                        "lat": round(min_lat + 0.65 * h, 5),
                        "lon": round(min_lon + 0.25 * w, 5),
                        "radius_m": 1600,
                    },
                    "intensity_mm_h": 15.0,
                    "duration_min": 60,
                },
                {
                    "id": "R2",
                    "type": "rain",
                    "shape": {
                        "kind": "circle",
                        "lat": round(min_lat + 0.35 * h, 5),
                        "lon": round(min_lon + 0.50 * w, 5),
                        "radius_m": 1600,
                    },
                    "intensity_mm_h": 30.0,
                    "duration_min": 60,
                },
                {
                    "id": "R3",
                    "type": "rain",
                    "shape": {
                        "kind": "circle",
                        "lat": round(min_lat + 0.75 * h, 5),
                        "lon": round(min_lon + 0.85 * w, 5),
                        "radius_m": 1600,
                    },
                    "intensity_mm_h": 60.0,
                    "duration_min": 60,
                },
            ],
        },
    ]
    return presets
