"""Pure-Python drainage geometry: no shapely/geopandas (design section 1)."""

import math

try:
    from .data import get_catchments, get_stations
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from data import get_catchments, get_stations

_EARTH_RADIUS_M = 6371000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * _EARTH_RADIUS_M * math.asin(math.sqrt(max(0.0, min(1.0, a))))


def _on_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> bool:
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    if abs(cross) > 1e-9:
        return False
    return min(ax, bx) - 1e-9 <= px <= max(ax, bx) + 1e-9 and min(ay, by) - 1e-9 <= py <= max(ay, by) + 1e-9


def point_in_polygon(lon: float, lat: float, ring: list) -> bool:
    """Ray casting over the outer ring. Boundary points (edges and vertices) count as inside."""
    pts = [(float(x), float(y)) for x, y in ring]
    if not pts:
        return False
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    for ax, ay in pts:
        if abs(ax - lon) < 1e-9 and abs(ay - lat) < 1e-9:
            return True
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        if _on_segment(lon, lat, ax, ay, bx, by):
            return True
    inside = False
    n = len(pts) - 1
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        if (ay > lat) != (by > lat):
            xinters = ax + (lat - ay) * (bx - ax) / (by - ay)
            if xinters > lon:
                inside = not inside
    return inside


def catchment_of(lat: float, lon: float) -> str | None:
    """Return the id of the catchment containing (lat, lon), or None."""
    for feature in get_catchments():
        geom = feature.get("geometry") or {}
        coords = geom.get("coordinates") or []
        if not coords:
            continue
        ring = coords[0]
        if point_in_polygon(lon, lat, ring):
            return (feature.get("properties") or {}).get("id")
    return None


def downstream_chain(station_id: str) -> list[str]:
    """Follow downstream_id from a station until a plant, a dead end, or a cycle guard trips."""
    by_id = {(s.get("properties") or {}).get("id"): (s.get("properties") or {}) for s in get_stations()}
    chain = [station_id]
    seen = {station_id}
    current = by_id.get(station_id)
    while current:
        nxt = current.get("downstream_id")
        if not nxt or nxt in seen:
            if nxt:
                chain.append(nxt)
            break
        chain.append(nxt)
        seen.add(nxt)
        current = by_id.get(nxt)
    return chain
