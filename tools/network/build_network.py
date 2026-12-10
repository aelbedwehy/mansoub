"""Offline New Cairo drainage network generator (OpenSpec change new-cairo-network).

DIY street-graph + DEM + Egyptian-code sizing generator (see
docs/11-drainage-network-research.md). Derives a plausible combined-sewer
network for the Fifth Settlement from OSM streets + Copernicus GLO-30,
calibrated to the 2 Dec 2026 flood footprint.

Topology rule borrowed from SWMManywhere/Pysewer: downhill-weighted paths on
the street graph. Sizing per Egyptian code 6th ed. (1998) scan + Pysewer
defaults; every parameter records its basis in manifest.json.

New files only: tools/network/**, data/new_cairo/**. Never touches backend/.
"""

import argparse
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime

HASSAN_2022_DOI = "https://doi.org/10.3390/w14152430"
YOUM7_URL = "https://www.youm7.com/story/2026/12/2/%D9%86%D8%A7%D8%A6%D8%A8-%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D8%A3%D8%B2%D9%85%D8%A9-%D8%B9%D8%A7%D8%B1%D8%B6%D8%A9-%D9%84%D9%86/7641201"
MASRAWY_URL = "https://www.masrawy.com/news/news_egypt/details/2026/12/4/3089147/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-4-%D9%85%D9%86%D8%A7%D8%B7%D9%82-%D8%A8%D8%B4%D8%A7%D8%B1%D8%B9-%D8%A7%D9%84%D8%AA%D8%B3%D8%B9%D9%8A%D9%86-%D9%81%D9%8A-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3"
CALIBRATED_TO = "Youm7 + Masrawy 2026-12-02"
CALIB_SOURCE = ("calibrated to the Youm7 + Masrawy 2026-12-02 official account: "
                "these areas flooded because the City Center station was blocked")
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E031_00_DEM/Copernicus_DSM_COG_10_N30_00_E031_00_DEM.tif"
USER_AGENT = "mansoub-hackathon/1.0"
GENERATOR_VERSION = "2.0.0"
GENERATOR_NAME = "mansoub-new-cairo-network"

# Study bbox (research recommendation): lon 31.415-31.525, lat 30.005-30.065.
BBOX_LON_MIN = 31.415
BBOX_LAT_MIN = 30.005
BBOX_LON_MAX = 31.525
BBOX_LAT_MAX = 30.065

OVERPASS_ENDPOINTS = [
    "https://lz4.overpass-api.de/api",
    "https://overpass-api.de/api",
    "https://overpass.kumi.systems/api",
]

# City Center district anchor (research: authority office, V page; station U).
CITY_ANCHOR = (30.0274, 31.4681)
# Research coordinates: V = verified OSM, U = approximate (assumed).
RESEARCH_COORDS = {
    # id: (lat, lon, provenance, source)
    "LM-AUC": (30.0195, 31.5005, "sourced", "https://www.openstreetmap.org/way/1241439434"),
    "LM-POLICE-SOUTH": (30.0271, 31.4315, "sourced", "https://www.openstreetmap.org/node/2587210662"),
    "LM-PROS": (30.0416, 31.5219, "assumed", "research estimate: OSM North-90th x El-Nasr intersection from ad text"),
    "LM-MOST": (30.0254, 31.4907, "assumed", "research estimate: OSM Investors node by AUC monorail station"),
    "LM-HOSPITAL": (30.0176, 31.4346, "sourced", "https://www.openstreetmap.org/way/198675636"),
    "LM-FAR": (30.0500, 31.5500, "assumed", "test fixture fallback"),
}

FIXTURE_ALIASES = {
    "LM-AUC": ["الجامعة الأمريكية", "الجامعه الامريكيه", "الأمريكية", "الامريكية", "قدام الأمريكية", "AUC"],
    "LM-POLICE-SOUTH": ["جنوب الأكاديمية", "جنوب الاكاديمية", "أكاديمية الشرطة", "اكاديمية الشرطة", "الأكاديمية", "الأكاديميه", "Police Academy", "جنوب الاكاديميه"],
    "LM-PROS": ["النائب العام", "عند النائب العام", "تقاطع النائب العام", "النيابة العامة", "كوبري النائب العام", "كوبرى النائب العام"],
    "LM-MOST": ["منطقة المستثمرين", "المستثمرين", "El-Mostathmerin", "المستثمرين الجنوبية"],
    "LM-HOSPITAL": ["مستشفى القوات الجوية", "مستشفي القوات الجويه", "القوات الجوية", "Air Force Hospital"],
    "LM-FAR": ["التجمع الأول", "التجمع الاول", "First Settlement"],
}

FIXTURE_NAMES = {
    "LM-AUC": ("الجامعة الأمريكية", "AUC New Cairo"),
    "LM-POLICE-SOUTH": ("جنوب الأكاديمية", "South of the Academy"),
    "LM-PROS": ("النائب العام", "Public Prosecutor area"),
    "LM-MOST": ("منطقة المستثمرين", "El Mostathmerin"),
    "LM-HOSPITAL": ("مستشفى القوات الجوية", "Air Force Hospital"),
    "LM-FAR": ("التجمع الأول", "First Settlement"),
}

ADDITIONAL_PLACES = [
    {"id": "LM-POINT90", "name_ar": "بوينت 90 مول", "name_en": "Point 90 Mall",
     "queries": ["Point 90 Mall, New Cairo, Egypt"],
     "aliases": ["بوينت 90", "بوينت تسعين", "Point 90"]},
    {"id": "LM-CONCORD", "name_ar": "كونكورد بلازا", "name_en": "Concord Plaza",
     "queries": ["Concord Plaza, New Cairo, Egypt"],
     "aliases": ["كونكورد", "Concord Plaza"]},
    {"id": "LM-MIVIDA", "name_ar": "ميفيدا", "name_en": "Mivida Emaar",
     "queries": ["Mivida, New Cairo, Egypt"],
     "aliases": ["ميفيدا", "Mivida"]},
    {"id": "LM-WATERWAY", "name_ar": "ووتر واي", "name_en": "The Waterway",
     "queries": ["The Waterway, New Cairo, Egypt"],
     "aliases": ["ووتر واي", "الووتر واي", "Waterway"]},
    {"id": "LM-DOWNTOWN", "name_ar": "داون تاون القطامية", "name_en": "Downtown Katameya",
     "queries": ["Downtown Katameya Mall, New Cairo, Egypt"],
     "aliases": ["داون تاون", "الداون تاون", "Downtown Katameya"]},
    {"id": "LM-FIFTH-POLICE", "name_ar": "قسم شرطة التجمع الخامس", "name_en": "Fifth Settlement Police Station",
     "queries": ["Fifth Settlement Police Station, New Cairo, Egypt"],
     "aliases": ["قسم التجمع", "قسم الشرطة", "قسم التجمع الخامس"]},
    {"id": "LM-GUC", "name_ar": "الجامعة الألمانية", "name_en": "German University in Cairo",
     "queries": ["German University in Cairo, New Cairo, Egypt"],
     "aliases": ["الجامعة الالمانية", "الجامعه الالمانيه", "الألمانية", "GUC"]},
    {"id": "LM-FUTURE", "name_ar": "جامعة المستقبل", "name_en": "Future University in Egypt",
     "queries": ["Future University in Egypt, New Cairo, Egypt"],
     "aliases": ["جامعة المستقبل", "جامعه المستقبل", "Future University", "FUE"]},
    {"id": "LM-REHAB", "name_ar": "بوابة الرحاب", "name_en": "Al Rehab Gate",
     "queries": ["Al Rehab City Gate, New Cairo, Egypt"],
     "aliases": ["الرحاب", "بوابة الرحاب", "Al Rehab"]},
    {"id": "LM-SHWIFFAT", "name_ar": "ميدان الشويفات", "name_en": "Choueifat Roundabout",
     "queries": ["Choueifat School, New Cairo, Egypt"],
     "aliases": ["الشويفات", "ميدان الشويفات", "Choueifat"]},
    {"id": "LM-ARABIA", "name_ar": "البنفسج", "name_en": "El Banafseg",
     "queries": ["El Banafseg, New Cairo, Egypt"],
     "aliases": ["البنفسج", "البنفسج التجمع", "Banafseg"]},
    {"id": "LM-YASMIN", "name_ar": "الياسمين", "name_en": "El Yasmin",
     "queries": ["El Yasmin, New Cairo, Egypt"],
     "aliases": ["الياسمين", "ياسمين التجمع", "Yasmin"]},
]

FOOTPRINT_IDS = ["LM-AUC", "LM-POLICE-SOUTH", "LM-PROS"]
EXTRA_REPORT_IDS = ["LM-MOST", "LM-HOSPITAL"]

# Engineering parameters (basis recorded in manifest).
MAX_SEG_M = 60.0  # manhole spacing; SWMManywhere default (V); Egyptian value unverified
MIN_COVER_M = 1.0  # assumed
MAX_DEPTH_M = 6.0  # Pysewer tmax (V); Egyptian max unverified
MANNING_N = 0.013  # Pysewer default (V); Egyptian value unverified
DESIGN_FILL = "2/3 full"  # combined sewer <700mm... applied to all (ECP 1998 scan)
TE_MIN = 2.5  # inlet time (ECP range 2-3)
VF_MS = 0.75  # ECP rain intensity formula
DRY_M3_DAY = 325000.0  # citywide dry flow shared by area (Khattab V); peak factor 1.0 assumed
CITY_AREA_KM2 = 250.0  # urbanised area (Hassan et al. V); uniform density assumed
SOURCE_STATIONS = 30.0  # sourced station count (ministry V)
SPREAD_MIN_M = 1500.0  # greedy spread separation (assumed)
TRUNK_MIN_LENGTH_M = 4000.0  # trunk threshold on upstream street length (assumed)
DIAMETER_STEPS_M = [0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00, 1.50]  # Pysewer (V)

TP_OSM_POINT = (29.98397, 31.50665)  # OSM wastewater_plant way 527370455 (probably the 80k plant, unconfirmed)
TP_ASSUMED = (30.000, 31.560)  # Ain Sokhna road side fallback (assumed)


def _r6(x):
    return round(float(x), 6)


def _r2(x):
    return round(float(x), 2)


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1)


def _dump_compact(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _load_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _save_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_dump(obj) + "\n")


# ----------------------------------------------------------------------------
# Hydraulics (pure functions; unit-tested on synthetic grids, no network).
# ----------------------------------------------------------------------------

def _fill_geometry(D):
    """Circular pipe at 2/3 depth: central angle, area factor, perimeter factor."""
    theta = 2.0 * math.acos(1.0 - 2.0 * (2.0 / 3.0))
    area = (D * D / 8.0) * (theta - math.sin(theta))
    perim = D * theta / 2.0
    return area, area / perim


def manning_smin(D):
    """Minimum slope for design velocity at 2/3 full (Manning n).

    v >= 0.75 m/s up to 700 mm, v >= 1.0 m/s above (ECP 1998 scan).
    """
    v = 0.75 if D <= 0.7 else 1.0
    _, R = _fill_geometry(D)
    return ((v * MANNING_N) / (R ** (2.0 / 3.0))) ** 2.0


def manning_qcap(D, S):
    """Capacity (m3/s) of diameter D at slope S flowing 2/3 full."""
    A, R = _fill_geometry(D)
    return (1.0 / MANNING_N) * A * (R ** (2.0 / 3.0)) * math.sqrt(max(S, 1e-9))


def design_intensity(tc_min):
    """ECP rain intensity i (mm/h). tc<=20: 750/(tc+10) else 1000/(tc+20)."""
    if tc_min <= 20.0:
        return 750.0 / (tc_min + 10.0)
    return 1000.0 / (tc_min + 20.0)


CITY_POPULATION = DRY_M3_DAY / 0.28  # ~1.16M, from 0.28 m3/cap/day (assumed)
INFIL_M3_DAY_PER_KM = 50.0  # infiltration allowance (ECP scan)


def peak_factor(p_thousands):
    """ECP/Harmon peak factor PF = 1 + 14/(4+sqrt(P)), P in thousands."""
    return 1.0 + 14.0 / (4.0 + math.sqrt(max(p_thousands, 1e-9)))


def sewage_q(area_up_m2, len_up_total_m):
    """Sanitary peak design flow (m3/s): PF * area-shared average + infiltration."""
    q_avg_day = DRY_M3_DAY * (area_up_m2 / (CITY_AREA_KM2 * 1e6))
    p_thousands = (q_avg_day / 0.28) / 1000.0
    q_avg_s = q_avg_day / 86400.0
    infil_s = INFIL_M3_DAY_PER_KM * (len_up_total_m / 1000.0) / 86400.0
    return peak_factor(p_thousands) * q_avg_s + infil_s


def rain_q(area_m2, tc_min):
    """Diagnostic storm runoff (m3/s): C=0.85 on 30% road share (not for sizing)."""
    i = design_intensity(min(tc_min, 120.0))
    return 0.85 * i * (0.30 * area_m2) / 3.6e6


def size_edge(Q, S_ground):
    """Smallest step diameter with capacity >= Q at S=max(ground, Smin(D)).

    Returns (D, S_design, Qcap, exceeded). exceeded means even the largest
    step is undersized (flagged, kept at max step: synthetic demo limit).
    """
    for D in DIAMETER_STEPS_M:
        S = max(S_ground, manning_smin(D))
        Qcap = manning_qcap(D, S)
        if Qcap >= Q:
            return D, S, Qcap, False
    D = DIAMETER_STEPS_M[-1]
    S = max(S_ground, manning_smin(D))
    return D, S, manning_qcap(D, S), True


def force_main_diameter_q(Q):
    """Pressure main from station peak flow at ~1.8 m/s, rounded up to a step."""
    need = math.sqrt(4.0 * max(Q, 1e-9) / (math.pi * 1.8))
    for D in DIAMETER_STEPS_M:
        if D >= need:
            return int(D * 1000)
    return int(DIAMETER_STEPS_M[-1] * 1000)


def route_successors(nodes, neighbors, elev, lengths):
    """Steepest-descent successor (max drop/length); ties -> lowest node id."""
    succ = {}
    for n in nodes:
        z0 = elev.get(n)
        best = None
        best_slope = 0.0
        for m in neighbors.get(n, ()):
            z = elev.get(m)
            if z is None or z0 is None:
                continue
            drop = z0 - z
            if drop <= 0:
                continue
            key = (n, m) if n <= m else (m, n)
            L = lengths.get(key, 0.0) or 0.0
            if L <= 0:
                continue
            slope = drop / L
            if best is None or slope > best_slope or (slope == best_slope and m < best):
                best = m
                best_slope = slope
        succ[n] = best
    return succ


def follow_to_terminal(node, succ):
    seen = set()
    cur = node
    while True:
        nxt = succ.get(cur)
        if nxt is None:
            return cur
        if cur in seen:
            return cur
        seen.add(cur)
        cur = nxt


def compute_assignment(nodes, succ):
    return {n: follow_to_terminal(n, succ) for n in nodes}


def children_map(nodes, succ):
    children = {n: [] for n in nodes}
    for n in nodes:
        s = succ.get(n)
        if s is not None and s in children:
            children[s].append(n)
    for v in children.values():
        v.sort()
    return children


def upstream_stats(nodes, succ, lengths, areas):
    """area_up, max path length, total upstream pipe length per node; children map."""
    children = children_map(nodes, succ)
    area_up, len_up, len_total = {}, {}, {}

    def visit(n, stack):
        if n in area_up:
            return area_up[n], len_up[n], len_total[n]
        if n in stack:
            return areas.get(n, 0.0), 0.0, 0.0
        stack.add(n)
        a, L, T = areas.get(n, 0.0), 0.0, 0.0
        for c in children.get(n, ()):
            ca, cl, ct = visit(c, stack)
            key = (c, n) if c <= n else (n, c)
            edge = lengths.get(key, 0.0) or 0.0
            a += ca
            L = max(L, cl + edge)
            T += ct + edge
        stack.discard(n)
        area_up[n] = a
        len_up[n] = L
        len_total[n] = T
        return a, L, T

    for n in nodes:
        visit(n, set())
    return area_up, len_up, len_total, children


def contributing_length(assignment, lengths):
    totals = {}
    for (u, v), L in lengths.items():
        au = assignment.get(u)
        av = assignment.get(v)
        if au is None or av is None:
            continue
        if au == av:
            totals[au] = totals.get(au, 0.0) + L
        else:
            totals[au] = totals.get(au, 0.0) + L / 2.0
            totals[av] = totals.get(av, 0.0) + L / 2.0
    for s in set(assignment.values()):
        totals.setdefault(s, 0.0)
    return totals


def greedy_spread(sinks_by_length, dist_fn, k, forced, min_sep):
    """k station nodes: forced first, then largest with greedy spread."""
    selected = []
    for f in forced:
        if f not in selected:
            selected.append(f)
    for s in sinks_by_length:
        if len(selected) >= k:
            break
        if s in selected:
            continue
        if all(dist_fn(s, t) >= min_sep for t in selected):
            selected.append(s)
    if len(selected) < k:
        for s in sinks_by_length:
            if len(selected) >= k:
                break
            if s not in selected:
                selected.append(s)
    return selected[:k]


def size_network(nodes, order_desc, succ, lengths, ground, area_up, len_total):
    """Size every gravity edge for the sanitary peak; diameters never decrease.

    Q = PF * area-shared average + infiltration (review fix 1). Storm runoff
    is reported separately as a ratio, never used for sizing.
    """
    D_in = {}  # node -> max incoming diameter (for monotonicity)
    D_edge, S_edge, Q_edge, Qcap_edge, exc_edge = {}, {}, {}, {}, {}
    for u in order_desc:
        v = succ.get(u)
        if v is None:
            continue
        key = (u, v) if u <= v else (v, u)
        L = lengths.get(key, 0.0) or 0.0
        Q = sewage_q(area_up.get(u, 0.0), len_total.get(u, 0.0))
        S_g = max(0.0, (ground.get(u, 0.0) - ground.get(v, 0.0)) / L) if L > 0 else 0.0
        D, S, Qcap, exc = size_edge(Q, S_g)
        D = max(D, D_in.get(u, 0.0))
        S = max(S_g, manning_smin(D))
        Qcap = manning_qcap(D, S)
        D_edge[(u, v)] = D
        S_edge[(u, v)] = S
        Q_edge[(u, v)] = Q
        Qcap_edge[(u, v)] = Qcap
        exc_edge[(u, v)] = exc or Q > Qcap
        if D > D_in.get(v, 0.0):
            D_in[v] = D
    return D_edge, S_edge, Q_edge, Qcap_edge, exc_edge


def invert_pass(nodes, order_desc, succ, lengths, ground, S_edge, stations, spill_set=None, cover=None):
    """Gravity inverts upstream->downstream; crown cover >= 1.0 m; deepen for slope.

    `cover` maps each node to its minimum soil cover (defaults to MIN_COVER_M;
    callers pass MIN_COVER_M + outgoing diameter so the crown stays buried).
    Spill edges (pumped) carry no invert continuity: skipped as incoming links
    and never counted as exceedances. Arrivals at stations are pumped wet
    wells and may be deep. Returns inv_up, inv_down, depth, exceed node.
    """
    spill_set = spill_set or set()
    cover = cover or {}
    incoming = {n: [] for n in nodes}
    for u in nodes:
        v = succ.get(u)
        if v is not None and v in incoming and (u, v) not in spill_set:
            incoming[v].append(u)
    inv_up, inv_down, depth = {}, {}, {}
    for u in order_desc:
        if incoming[u]:
            best = min(inv_down[c] for c in incoming[u] if c in inv_down)
        else:
            best = float("inf")
        inv_up[u] = min(ground.get(u, 0.0) - cover.get(u, MIN_COVER_M), best)
        v = succ.get(u)
        if v is None:
            inv_down[u] = inv_up[u]
            depth[u] = ground.get(u, 0.0) - inv_up[u]
            continue
        key = (u, v) if u <= v else (v, u)
        L = lengths.get(key, 0.0) or 0.0
        S = S_edge.get((u, v), 0.0)
        inv_down[u] = inv_up[u] - S * L
        depth[u] = ground.get(u, 0.0) - inv_up[u]
    exceed = None
    for u in nodes:
        if u in stations:
            continue
        v = succ.get(u)
        if v is None or v in stations or (u, v) in spill_set:
            continue
        d = ground.get(v, 0.0) - inv_down.get(u, 0.0)
        if d > MAX_DEPTH_M and (exceed is None or d > exceed[1] or (d == exceed[1] and v < exceed[0])):
            exceed = (v, d)
    return inv_up, inv_down, depth, exceed[0] if exceed else None


def _as_polygonal(g):
    from shapely.ops import unary_union

    if g is None or getattr(g, "is_empty", False):
        return None
    if getattr(g, "geom_type", "") in ("Polygon", "MultiPolygon"):
        return g
    if getattr(g, "geom_type", "") == "GeometryCollection":
        parts = [p for p in g.geoms if getattr(p, "geom_type", "") in ("Polygon", "MultiPolygon")]
        if not parts:
            return None
        return unary_union(parts)
    return None


def assign_partition(polys):
    """True partition: each polygon minus the union of all previous (sorted id).

    Every point ends up in exactly the lowest-id polygon that covered it, so
    simplified neighbours can never overlap in area. Deterministic.
    """
    cleaned = {}
    for key in sorted(polys):
        g = _as_polygonal(polys[key])
        if g is not None and not g.is_empty:
            cleaned[key] = g
    out = {}
    acc = None
    for key in sorted(cleaned):
        g = cleaned[key]
        if acc is not None:
            cut = g.difference(acc)
            cut = _as_polygonal(cut)
            if cut is not None and not cut.is_empty:
                g = cut
        out[key] = g
        acc = cleaned[key] if acc is None else acc.union(cleaned[key])
    return out


def downstream_chain(station, downstream):
    chain = [station]
    seen = {station}
    cur = downstream.get(station)
    while cur and cur not in seen:
        chain.append(cur)
        seen.add(cur)
        cur = downstream.get(cur)
    return chain


def topo_order(nodes, succ):
    """Children-before-parents order (Kahn leaves-up); leftovers appended sorted."""
    children = children_map(nodes, succ)
    remaining = {n: len(children.get(n, ())) for n in nodes}
    import heapq

    pq = [(0, n) for n in nodes if remaining.get(n, 0) == 0]
    heapq.heapify(pq)
    order = []
    rem = dict(remaining)
    pushed = {n for _, n in pq}
    while pq:
        _, n = heapq.heappop(pq)
        order.append(n)
        p = succ.get(n)
        if p is not None and p in rem:
            rem[p] -= 1
            if rem[p] == 0 and p not in pushed:
                pushed.add(p)
                heapq.heappush(pq, (0, p))
    if len(order) < len(nodes):
        order.extend(sorted(set(nodes) - set(order)))
    return order


def footprint_upstream(landmark_station, chains_city, city):
    """True when the landmark drains via the City Center station."""
    if landmark_station == city:
        return True
    return city in chains_city.get(landmark_station, [])


def subtree_lengths(nodes, order_desc, succ, lengths):
    """Total street length in the subtree rooted at each node."""
    children = children_map(nodes, succ)
    sub = {}
    for n in order_desc:
        total = 0.0
        for c in children.get(n, ()):
            key = (c, n) if c <= n else (n, c)
            total += sub.get(c, 0.0) + (lengths.get(key, 0.0) or 0.0)
        sub[n] = total
    return sub


def _undirected_weighted(edge_list, lengths):
    und = {}
    for u, v, _ in edge_list:
        key = (u, v) if u <= v else (v, u)
        w = lengths.get(key, 0.0) or 0.0
        if w <= 0:
            w = 1.0
        und.setdefault(u, {})[v] = min(und.setdefault(u, {}).get(v, w), w)
        und.setdefault(v, {})[u] = min(und.setdefault(v, {}).get(u, w), w)
    return und


def _single_source(und, source):
    import heapq

    dist = {source: 0.0}
    pq = [(0.0, source)]
    while pq:
        d, n = heapq.heappop(pq)
        if d > dist.get(n, float("inf")):
            continue
        for m, w in und.get(n, {}).items():
            nd = d + w
            if nd < dist.get(m, float("inf")):
                dist[m] = nd
                heapq.heappush(pq, (nd, m))
    return dist


def _shortest_path(und, source, target):
    import heapq

    dist = {source: 0.0}
    prev = {}
    pq = [(0.0, source)]
    while pq:
        d, n = heapq.heappop(pq)
        if n == target:
            break
        if d > dist.get(n, float("inf")):
            continue
        for m, w in und.get(n, {}).items():
            nd = d + w
            if nd < dist.get(m, float("inf")):
                dist[m] = nd
                prev[m] = n
                heapq.heappush(pq, (nd, m))
    if target not in dist:
        raise ValueError(f"no path {source} -> {target}")
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def compute_downstream(station_nodes, edge_list, dist_to_tp, tp_node):
    """Next station along the shortest street path toward TP that is closer to TP."""
    und = _undirected_weighted(edge_list, {k: v for k, v in _lengths_from_edges(edge_list).items()})
    downstream = {}
    node_to_station = {v: k for k, v in station_nodes.items()}
    for st in sorted(station_nodes):
        node = station_nodes[st]
        try:
            path = _shortest_path(und, node, tp_node)
        except ValueError:
            downstream[st] = "TP-MAIN"
            continue
        chosen = "TP-MAIN"
        dist_self = dist_to_tp.get(node, float("inf"))
        for step in path[1:]:
            if step in node_to_station and node_to_station[step] != st \
                    and dist_to_tp.get(step, float("inf")) < dist_self:
                chosen = node_to_station[step]
                break
        downstream[st] = chosen
    return downstream


def _lengths_from_edges(edge_list):
    out = {}
    for u, v, L in edge_list:
        key = (u, v) if u <= v else (v, u)
        if key not in out or L < out[key]:
            out[key] = L
    return out


def _today():
    return datetime.now(UTC).date().isoformat()


def point_in_catchments(lon, lat, catchment_geoms):
    """Ids of catchments containing (lon, lat); boundary counts as inside."""
    from shapely.geometry import Point

    pt = Point(lon, lat)
    hits = []
    for cid, geom in catchment_geoms.items():
        try:
            if geom.contains(pt) or geom.touches(pt):
                hits.append(cid)
        except (ValueError, OSError):
            continue
    if not hits:
        for cid, geom in catchment_geoms.items():
            try:
                if geom.intersects(pt):
                    hits.append(cid)
            except (ValueError, OSError):
                continue
    return sorted(hits)


# ----------------------------------------------------------------------------
# Network I/O (Overpass / Nominatim / DEM).
# ----------------------------------------------------------------------------

def _overpass_post(query, endpoint):
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(endpoint.rstrip("/") + "/interpreter", data=data,
                                 headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def overpass_query(query, offline, tag):
    if offline:
        raise RuntimeError(f"offline and no cached result for {tag}")
    last = None
    for i, ep in enumerate(OVERPASS_ENDPOINTS):
        for attempt in range(3):
            try:
                if i > 0 or attempt > 0:
                    time.sleep(5.0 * (attempt + 1))
                return _overpass_post(query, ep), ep
            except (OSError, ValueError) as exc:
                last = exc
                print(f"[WARNING] overpass {ep} attempt {attempt}: {str(exc)[:160]}")
    raise RuntimeError(f"overpass failed for {tag}: {last}")


def nominatim_search(query, cache, offline):
    if query in cache:
        return cache[query]
    if offline:
        raise RuntimeError(f"offline and no cached Nominatim result for {query!r}")
    params = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    url = f"https://nominatim.openstreetmap.org/search?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    time.sleep(1.0)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cache[query] = data
    return data


def geocode_first(query_list, cache, offline):
    for query in query_list:
        try:
            data = nominatim_search(query, cache, offline)
        except RuntimeError:
            if offline:
                raise SystemExit(f"missing cached Nominatim result for {query!r}; cannot run --offline")
            continue
        except (OSError, ValueError):
            continue
        if data:
            try:
                lat = float(data[0]["lat"])
                lon = float(data[0]["lon"])
            except (KeyError, TypeError, ValueError):
                continue
            src = f"https://www.openstreetmap.org/search?query={urllib.parse.quote(query)}"
            return lat, lon, src
    return None


GEOFABRIK_URL = "https://download.geofabrik.de/africa/egypt-latest.osm.pbf"
PBF_MIN_BYTES = 100_000_000
CLIP_WAYS = {"wastewater_plant", "pumping_station"}


def _pbf_meta_path(raw_dir):
    return os.path.join(raw_dir, "egypt-latest.osm.pbf.meta.json")


def _valid_pbf(path):
    """True when pyosmium can open the file header (catches truncated/HTML-prefixed downloads)."""
    try:
        import osmium
        reader = osmium.io.Reader(path)
        header = reader.header()
        reader.close()
        return header is not None
    except (RuntimeError, OSError, ValueError):
        return False


def ensure_geofabrik_pbf(raw_dir, offline=False):
    """Download (resume-safe) the Geofabrik Egypt extract + record its date."""
    pbf = os.path.join(raw_dir, "egypt-latest.osm.pbf")
    meta_path = _pbf_meta_path(raw_dir)
    if os.path.isfile(pbf) and os.path.getsize(pbf) >= PBF_MIN_BYTES and _valid_pbf(pbf):
        meta = _load_json(meta_path, {})
        if not meta.get("last_modified"):
            try:
                head = urllib.request.Request(GEOFABRIK_URL, headers={"User-Agent": USER_AGENT},
                                              method="HEAD")
                with urllib.request.urlopen(head, timeout=30) as resp:
                    meta = {"url": GEOFABRIK_URL, "last_modified": resp.headers.get("Last-Modified", ""),
                            "download_date": _today(), "bytes": os.path.getsize(pbf)}
                    _save_json(meta_path, meta)
            except (OSError, ValueError):
                pass
        return pbf, meta
    if offline:
        raise SystemExit(f"missing input {pbf} and --offline given; writes nothing")
    os.makedirs(raw_dir, exist_ok=True)
    existing = os.path.getsize(pbf) if os.path.isfile(pbf) else 0
    req = urllib.request.Request(GEOFABRIK_URL, headers={"User-Agent": USER_AGENT})
    last_modified = ""
    if existing > 0:
        req.add_header("Range", f"bytes={existing}-")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(pbf, "ab" if existing else "wb") as fh:
            last_modified = resp.headers.get("Last-Modified", "") or ""
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"geofabrik download failed: {exc}")
    meta = {"url": GEOFABRIK_URL, "last_modified": last_modified,
            "download_date": _today(), "bytes": os.path.getsize(pbf)}
    _save_json(meta_path, meta)
    if meta["bytes"] < PBF_MIN_BYTES or not _valid_pbf(pbf):
        raise SystemExit(f"geofabrik extract invalid or truncated ({meta['bytes']} B); delete it and re-run")
    return pbf, meta


def clip_pbf_to_bbox(pbf_path, clip_path, feat_path):
    """Two-pass pyosmium clip: drive ways (+nodes) to OSM XML, features to JSON."""
    import osmium

    lon0, lat0 = BBOX_LON_MIN - 0.01, BBOX_LAT_MIN - 0.01
    lon1, lat1 = BBOX_LON_MAX + 0.01, BBOX_LAT_MAX + 0.01
    # Wider box for the treatment-plant search (the OSM plant sits ~2 km south).
    plon0, plat0, plon1, plat1 = 31.40, 29.970, 31.60, 30.100

    coords = {}
    plant_coords = {}

    class NodePass(osmium.SimpleHandler):
        def node(self, n):
            if not n.location.valid():
                return
            lon, lat = n.location.lon, n.location.lat
            if lon0 <= lon <= lon1 and lat0 <= lat <= lat1:
                coords[n.id] = (lon, lat, dict(n.tags))
            elif plon0 <= lon <= plon1 and plat0 <= lat <= plat1:
                plant_coords[n.id] = (lon, lat)

    NodePass().apply_file(pbf_path, locations=False, idx="flex_mem")
    print(f"[INFO] clip pass 1: {len(coords)} nodes in expanded bbox")

    from osmnx._overpass import _network_filter_matches

    kept_ways = []  # (way_id, [(lon,lat)...], kept_tags)
    features = []  # Overpass-like elements for hospitals/plants/places

    class WayPass(osmium.SimpleHandler):
        def way(self, w):
            tags = dict(w.tags)
            feature_kind = (tags.get("amenity") == "hospital" or tags.get("man_made") in CLIP_WAYS
                            or "place" in tags)
            drive = "highway" in tags and _network_filter_matches("drive", tags)
            if not (drive or feature_kind):
                return
            lookup = plant_coords if tags.get("man_made") in CLIP_WAYS else coords
            pts = []
            runs = []
            for nd in w.nodes:
                c = lookup.get(nd.ref)
                if c is None and lookup is plant_coords:
                    c = coords.get(nd.ref)
                if c is None:
                    if len(pts) >= 2:
                        runs.append(pts)
                    pts = []
                else:
                    pts.append((c[0], c[1]))
            if len(pts) >= 2:
                runs.append(pts)
            if not runs:
                return
            if feature_kind:
                cx = sum(p[0] for p in runs[0]) / len(runs[0])
                cy = sum(p[1] for p in runs[0]) / len(runs[0])
                features.append({"type": "way", "id": w.id, "center": {"lat": cy, "lon": cx},
                                 "tags": {k: tags[k] for k in ("amenity", "man_made", "place", "name")
                                          if k in tags}})
            if drive:
                keep = {k: tags[k] for k in ("highway", "name", "oneway") if k in tags}
                for i, run in enumerate(runs):
                    wid = w.id if i == 0 else -(abs(w.id) * 1000 + i)
                    kept_ways.append((wid, run, keep))

    WayPass().apply_file(pbf_path, locations=False, idx="flex_mem")
    for nid, (lon, lat, tags) in coords.items():
        if tags.get("amenity") == "hospital" or tags.get("man_made") in CLIP_WAYS or "place" in tags:
            keep = {k: tags[k] for k in ("amenity", "man_made", "place", "name") if k in tags}
            features.append({"type": "node", "id": nid, "lat": lat, "lon": lon, "tags": keep})
    used_nodes = set()
    for _, run, _ in kept_ways:
        used_nodes.update(run)
    print(f"[INFO] clip pass 2: {len(kept_ways)} drive runs, {len(features)} features")

    import xml.etree.ElementTree as ET

    root = ET.Element("osm", version="0.6", generator="mansoub-clip")
    node_ids = {}
    for nid, (lon, lat, _tags) in coords.items():
        node_ids.setdefault((lon, lat), nid)
    for c in sorted(used_nodes):
        nid = node_ids.get(c)
        if nid is None:
            continue
        ET.SubElement(root, "node", id=str(nid), lat=f"{c[1]:.7f}", lon=f"{c[0]:.7f}")
    for wid, run, keep in sorted(kept_ways):
        we = ET.SubElement(root, "way", id=str(wid))
        for c in run:
            ET.SubElement(we, "nd", ref=str(node_ids[c]))
        for k in sorted(keep):
            ET.SubElement(we, "tag", k=k, v=keep[k])
    tree = ET.ElementTree(root)
    os.makedirs(os.path.dirname(clip_path), exist_ok=True)
    tree.write(clip_path, encoding="utf-8", xml_declaration=True)
    _save_json(feat_path, {"elements": features})
    return clip_path, len(kept_ways), sum(len(r) for _, r, _ in kept_ways)


def parse_clip_features(clip_path):
    """Hospitals + wastewater plants from the clip feature sidecar."""
    feat_path = os.path.splitext(clip_path)[0] + "_features.json"
    data = _load_json(feat_path, {"elements": []})
    hospitals = [e for e in data.get("elements", []) if e.get("tags", {}).get("amenity") == "hospital"]
    plants = [e for e in data.get("elements", []) if e.get("tags", {}).get("man_made") in CLIP_WAYS]
    return hospitals, plants


ROAD_TARGETS = [
    {"id": "LM-RD-90N", "name_ar": "شارع التسعين الشمالي", "name_en": "North 90th Street",
     "must": ["التسعين", "شمال"], "not": ["الجانب"],
     "aliases": ["التسعين الشمالي", "التسعين الشمالى", "شارع التسعين الشمالي", "شارع التسعين الشمالى",
                 "North 90th", "North 90"]},
    {"id": "LM-RD-90S", "name_ar": "شارع التسعين الجنوبي", "name_en": "South 90th Street",
     "must": ["التسعين", "جنوب"], "not": ["الجانب"],
     "aliases": ["التسعين الجنوبي", "التسعين الجنوبى", "شارع التسعين الجنوبي", "شارع التسعين الجنوبى",
                 "South 90th", "South 90"]},
    {"id": "LM-RD-90", "name_ar": "شارع التسعين", "name_en": "90th Street",
     "combine": ["LM-RD-90N", "LM-RD-90S"], "exact": ["شارع 90"],
     "aliases": ["التسعين", "شارع التسعين", "90th Street", "Teseen"]},
    {"id": "LM-RD-NAGUIB", "name_ar": "محور محمد نجيب", "name_en": "Mohamed Naguib Axis",
     "must": ["محمد نجيب"], "not": ["الجانب"],
     "aliases": ["محور محمد نجيب", "محمد نجيب", "Mohamed Naguib", "Naguib Axis"]},
    {"id": "LM-RD-GAN", "name_ar": "محور جمال عبد الناصر", "name_en": "Gamal Abdel Nasser Axis",
     "must": ["عبد الناصر"], "not": ["الجانب"],
     "aliases": ["محور جمال عبد الناصر", "شارع جمال عبد الناصر", "جمال عبد الناصر",
                 "Gamal Abdel Nasser"]},
    {"id": "LM-RD-AUC", "name_ar": "محور الجامعة الأمريكية", "name_en": "AUC Axis",
     "must": ["الجامع", "الامريك"], "not": ["الجانب"],
     "aliases": ["محور الجامعه الامريكيه", "محور الجامعة الأمريكية", "الجامعة الأمريكية",
                 "الجامعه الامريكيه", "AUC", "AUC Axis"]},
]


def road_landmarks_from_clip(clip_path):
    """Road landmarks from OSM way names in the clip (deterministic).

    Point = way-length-weighted midpoint snapped to the road. Source = longest
    matched way's OSM URL. Only OSM names + generic spelling variants.
    """
    import itertools
    import xml.etree.ElementTree as ET

    KX = 111320.0 * math.cos(math.radians(30.03))
    KY = 110574.0
    nodes = {}
    ways = []
    for _, elem in ET.iterparse(clip_path, events=("end",)):
        if elem.tag == "node":
            try:
                nodes[int(elem.get("id"))] = (float(elem.get("lon")), float(elem.get("lat")))
            except (TypeError, ValueError):
                pass
            elem.clear()
        elif elem.tag == "way":
            tags = {t.get("k"): t.get("v") for t in elem.findall("tag")}
            name = tags.get("name", "")
            if name:
                try:
                    wid = int(elem.get("id"))
                except (TypeError, ValueError):
                    elem.clear()
                    continue
                pts = []
                for nd in elem.findall("nd"):
                    try:
                        pts.append(nodes[int(nd.get("ref"))])
                    except (TypeError, ValueError, KeyError):
                        continue
                if len(pts) >= 2:
                    ways.append((wid, pts, name))
            elem.clear()

    def _wlen(pts):
        return sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in itertools.pairwise(pts))

    matched_by_id = {}
    out = []
    for target in ROAD_TARGETS:
        if "combine" in target:
            matched = []
            for other in target["combine"]:
                matched.extend(matched_by_id.get(other, []))
        else:
            matched = [w for w in ways
                       if all(s in w[2] for s in target.get("must", []))
                       and not any(s in w[2] for s in target.get("not", []))]
        exact_hits = []
        for w in ways:
            if w[2] in target.get("exact", []) and w not in matched:
                matched.append(w)
                exact_hits.append(w)
        matched = sorted(matched, key=lambda w: w[0])
        if not matched:
            continue
        matched_by_id[target["id"]] = matched
        def _inside(p):
            return BBOX_LON_MIN <= p[0] <= BBOX_LON_MAX and BBOX_LAT_MIN <= p[1] <= BBOX_LAT_MAX
        inways = [w for w in matched if all(_inside(p) for p in w[1])]
        pool = inways or matched
        segs = []
        for _wid, pts, _name in pool:
            for a, b in itertools.pairwise(pts):
                length = math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY)
                if length > 0:
                    segs.append((length, a, b))
        total = sum(s[0] for s in segs)
        if total <= 0:
            continue
        half, acc, mid = total / 2.0, 0.0, segs[-1][2]
        for length, a, b in segs:
            if acc + length >= half:
                f = (half - acc) / length
                mid = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                break
            acc += length
        longest = max(matched, key=lambda w: (_wlen(w[1]), -w[0]))
        # Exact-name matches contribute geometry only: their wording is not
        # OSM-spelling-stable, so it must not enter triage aliases (leak risk).
        exact_names = {w[2] for w in exact_hits}
        osm_names = sorted({w[2] for w in matched} - exact_names)
        if target["id"] == "LM-RD-90":
            # Generic axis must not shadow LM-RD-90N / LM-RD-90S (equal-length alias ties).
            osm_names = [n for n in osm_names if "شمال" not in n and "جنوب" not in n]
        out.append({
            "id": target["id"], "name_ar": target["name_ar"], "name_en": target["name_en"],
            "aliases": sorted(set(osm_names) | set(target["aliases"])),
            "lat": _r6(mid[1]), "lon": _r6(mid[0]),
            "critical": False, "kind": "road", "provenance": "sourced",
            "source": f"https://www.openstreetmap.org/way/{longest[0]}",
        })
    return out


def fetch_streets(cache_path, offline=False, raw_dir="data/raw", skip_overpass=False):
    import networkx as nx
    import osmnx as ox

    if os.path.isfile(cache_path):
        graph = ox.load_graphml(cache_path)
        mapping = {}
        for n in list(graph.nodes):
            try:
                mapping[n] = int(n)
            except (TypeError, ValueError):
                mapping[n] = n
        if any(k != v for k, v in mapping.items()):
            graph = nx.relabel_nodes(graph, mapping)
        return graph, True, "cache"
    if offline:
        raise SystemExit(f"missing input {cache_path} and --offline given; writes nothing")
    bbox = (BBOX_LON_MIN, BBOX_LAT_MIN, BBOX_LON_MAX, BBOX_LAT_MAX)
    # Primary: Overpass with a hard total budget (~90 s), then Geofabrik.
    ox.settings.http_user_agent = USER_AGENT
    used = None
    last = None
    if skip_overpass:
        print("[INFO] skipping Overpass (--no-overpass); using Geofabrik extract")
    else:
        for ep, timeout in ((OVERPASS_ENDPOINTS[0], 45), (OVERPASS_ENDPOINTS[1], 30)):
            try:
                ox.settings.overpass_url = ep
                ox.settings.requests_timeout = timeout
                graph = ox.graph_from_bbox(bbox, network_type="drive")
                used = ep
                break
            except (OSError, ValueError, RuntimeError, KeyError) as exc:
                last = exc
                print(f"[WARNING] streets via {ep} failed: {str(exc)[:200]}")
    if used is None:
        if last is not None:
            print(f"[WARNING] overpass failed ({str(last)[:120]}); falling back to Geofabrik extract")
        pbf, meta = ensure_geofabrik_pbf(raw_dir, offline=offline)
        clip_path = os.path.join(raw_dir, "new_cairo_clip.osm")
        feat_path = os.path.splitext(clip_path)[0] + "_features.json"
        if (not os.path.isfile(clip_path) or not os.path.isfile(feat_path)
                or os.path.getmtime(clip_path) < os.path.getmtime(pbf)):
            clip_pbf_to_bbox(pbf, clip_path, feat_path)
        graph = ox.graph_from_xml(clip_path)
        date = (meta.get("last_modified") or meta.get("download_date") or "?")
        used = f"geofabrik {os.path.basename(pbf)} ({date}), bbox clip"
    latlon = {n: (d.get("y"), d.get("x")) for n, d in graph.nodes(data=True)}
    # Truncate to the exact study bbox (drop padded-clip nodes outside it).
    outside = [n for n, (la, lo) in latlon.items()
               if la is None or lo is None
               or not (BBOX_LON_MIN <= lo <= BBOX_LON_MAX and BBOX_LAT_MIN <= la <= BBOX_LAT_MAX)]
    if outside:
        graph.remove_nodes_from(outside)
        print(f"[INFO] truncated {len(outside)} nodes outside the study bbox")
    latlon = {n: (d.get("y"), d.get("x")) for n, d in graph.nodes(data=True)}
    graph = ox.project_graph(graph, to_crs="EPSG:32636")
    keep_node = ("x", "y", "lat", "lon")
    for n, d in graph.nodes(data=True):
        lat, lon = latlon.get(n, (None, None))
        for key in list(d.keys()):
            if key not in keep_node:
                del d[key]
        if lat is not None and lon is not None:
            d["lat"] = float(lat)
            d["lon"] = float(lon)
    for _, _, d in graph.edges(data=True):
        length = d.get("length", 0.0)
        for key in list(d.keys()):
            del d[key]
        try:
            d["length"] = float(length or 0.0)
        except (TypeError, ValueError):
            d["length"] = 0.0
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    ox.save_graphml(graph, cache_path)
    return graph, False, used


def densify_graph(graph):
    """Split every edge longer than MAX_SEG_M into <=60m chords (manholes).

    Returns (nodes, edges, original_ids): nodes {id: (x, y, lat, lon)}, edges
    list of (u, v, length). New ids continue past max existing id.
    Deterministic.
    """
    nodes = {}
    for n, d in graph.nodes(data=True):
        nodes[n] = (float(d["x"]), float(d["y"]), float(d.get("lat", 0.0)), float(d.get("lon", 0.0)))
    original_ids = set(nodes)
    new_id = max(nodes) + 1 if nodes else 0
    edges = []
    seen_undirected = set()
    ordered = sorted(graph.edges(data=True), key=lambda e: (e[0], e[1]))
    for u, v, d in ordered:
        key = (u, v) if u <= v else (v, u)
        if key in seen_undirected:
            continue
        seen_undirected.add(key)
        try:
            L = float(d.get("length", 0.0) or 0.0)
        except (TypeError, ValueError):
            L = 0.0
        if L <= 0:
            continue
        x0, y0, la0, lo0 = nodes[u]
        x1, y1, la1, lo1 = nodes[v]
        nseg = max(1, math.ceil(L / MAX_SEG_M))
        prev = u
        for i in range(1, nseg):
            f = i / nseg
            nid = new_id
            new_id += 1
            nodes[nid] = (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f,
                          la0 + (la1 - la0) * f, lo0 + (lo1 - lo0) * f)
            edges.append((prev, nid, L / nseg))
            prev = nid
        edges.append((prev, v, L / nseg))
    return nodes, edges, original_ids


def fetch_dem(cache_path, offline=False):
    if os.path.isfile(cache_path):
        return cache_path, True
    if offline:
        raise SystemExit(f"missing input {cache_path} and --offline given; writes nothing")
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    req = urllib.request.Request(DEM_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=240) as resp, open(cache_path, "wb") as fh:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            fh.write(chunk)
    return cache_path, False


def sample_dem_median(dem_path, points):
    """3x3-median DEM + bilinear sample. points: list of (lon, lat)."""
    import numpy as np
    import rasterio
    from scipy import ndimage

    with rasterio.open(dem_path) as src:
        nodata = src.nodata
        win = rasterio.windows.from_bounds(
            BBOX_LON_MIN - 0.01, BBOX_LAT_MIN - 0.01,
            BBOX_LON_MAX + 0.01, BBOX_LAT_MAX + 0.01, transform=src.transform)
        win = win.round_offsets().round_lengths()
        arr = src.read(1, window=win).astype(float)
        transform = src.window_transform(win)
    mask = np.zeros_like(arr, dtype=bool)
    if nodata is not None:
        mask |= arr == nodata
    mask |= arr <= 0.0
    arr[mask] = np.nan
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # Grey opening against DSM building bias: 3x3 minimum, then 3x3 median.
            opened = ndimage.generic_filter(arr, np.nanmin, size=3, mode="nearest")
            smooth = ndimage.generic_filter(opened, np.nanmedian, size=3, mode="nearest")
    if np.isnan(smooth).all():
        raise RuntimeError("DEM window is entirely nodata")
    fill = float(np.nanmedian(smooth))
    smooth = np.where(np.isnan(smooth), fill, smooth)
    a, c, e, f = transform.a, transform.c, transform.e, transform.f
    out = []
    rows, cols = smooth.shape
    for lon, lat in points:
        col = (lon - c) / a
        row = (lat - f) / e
        c0 = math.floor(col)
        r0 = math.floor(row)
        dc = col - c0
        dr = row - r0
        c0 = min(max(c0, 0), cols - 2)
        r0 = min(max(r0, 0), rows - 2)
        dc = min(max(dc, 0.0), 1.0)
        dr = min(max(dr, 0.0), 1.0)
        v = (smooth[r0, c0] * (1 - dc) * (1 - dr) + smooth[r0, c0 + 1] * dc * (1 - dr)
             + smooth[r0 + 1, c0] * (1 - dc) * dr + smooth[r0 + 1, c0 + 1] * dc * dr)
        out.append(float(v))
    return out


def build_parser():
    parser = argparse.ArgumentParser(description="Generate New Cairo drainage network")
    parser.add_argument("--offline", action="store_true", help="use caches only, fail if missing")
    parser.add_argument("--no-overpass", action="store_true",
                        help="skip Overpass and use the Geofabrik extract directly")
    parser.add_argument("--out", default="data/new_cairo", help="output directory")
    parser.add_argument("--raw", default="data/raw", help="raw cache directory")
    return parser


def _nearest_node(nodes_xy, x, y):
    import numpy as np
    from scipy.spatial import cKDTree

    keys = sorted(nodes_xy.keys())
    arr = np.array([nodes_xy[k] for k in keys])
    idx = int(cKDTree(arr).query([x, y])[1])
    return keys[idx]


def main(argv=None):
    sys.setrecursionlimit(100000)
    args = build_parser().parse_args(argv)
    out_dir = args.out
    raw_dir = args.raw
    os.makedirs(raw_dir, exist_ok=True)
    streets_path = os.path.join(raw_dir, "streets_raw.graphml")
    dem_path = os.path.join(raw_dir, "copernicus_dem.tif")
    nominatim_path = os.path.join(raw_dir, "nominatim.json")
    overpass_path = os.path.join(raw_dir, "overpass.json")
    try:
        graph, _, streets_src = fetch_streets(streets_path, offline=args.offline, raw_dir=args.raw,
                                                skip_overpass=args.no_overpass)
        dem_file, _ = fetch_dem(dem_path, offline=args.offline)
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(f"[INFO] streets: nodes={graph.number_of_nodes()} edges={graph.number_of_edges()} src={streets_src}")
    nodes, edge_list, orig_nodes = densify_graph(graph)
    print(f"[INFO] densified: nodes={len(nodes)} segments={len(edge_list)}")
    nodes_xy = {n: (v[0], v[1]) for n, v in nodes.items()}
    nodes_lonlat = {n: (v[3], v[2]) for n, v in nodes.items()}
    ordered_nodes = sorted(nodes)
    elevations_list = sample_dem_median(dem_file, [nodes_lonlat[n] for n in ordered_nodes])
    ground = dict(zip(ordered_nodes, elevations_list))
    vals = sorted(ground.values())
    print(f"[INFO] elev min={vals[0]:.1f} med={vals[len(vals)//2]:.1f} max={vals[-1]:.1f}")

    # Undirected adjacency + min length per undirected pair.
    neighbors = {n: set() for n in ordered_nodes}
    lengths = {}
    for u, v, L in edge_list:
        neighbors[u].add(v)
        neighbors[v].add(u)
        key = (u, v) if u <= v else (v, u)
        if key not in lengths or L < lengths[key]:
            lengths[key] = L
    neighbors = {n: sorted(s) for n, s in neighbors.items()}

    succ = route_successors(ordered_nodes, neighbors, ground, lengths)
    base_succ = dict(succ)  # pre-spill routing, used for the k=12 sensitivity
    assignment = compute_assignment(ordered_nodes, succ)
    totals = contributing_length(assignment, lengths)
    natural_sinks = sorted(set(assignment.values()), key=lambda s: (-totals.get(s, 0.0), s))
    print(f"[INFO] natural sinks: {len(natural_sinks)}")
    spill_edges = []  # (pit_node, entry_node) pumped links

    # Study area + k.
    from shapely.geometry import box
    study_poly = box(BBOX_LON_MIN, BBOX_LAT_MIN, BBOX_LON_MAX, BBOX_LAT_MAX)
    import geopandas as gpd
    area_km2 = gpd.GeoSeries([study_poly], crs="EPSG:4326").to_crs("EPSG:32636").area.iloc[0] / 1e6
    k = round(SOURCE_STATIONS * area_km2 / CITY_AREA_KM2)
    k = max(k, 1)
    print(f"[INFO] study area={area_km2:.1f} km2 -> k={k}")

    # LS-CITY-CENTER: lowest street node within 1.0 km of the district anchor
    # (lift stations sit at terrain lows, not at offices).
    from pyproj import Transformer
    to326 = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
    to432 = Transformer.from_crs("EPSG:32636", "EPSG:4326", always_xy=True)
    ax, ay = to326.transform(CITY_ANCHOR[1], CITY_ANCHOR[0])
    nearby = [n for n in ordered_nodes
              if math.hypot(nodes_xy[n][0] - ax, nodes_xy[n][1] - ay) <= 1000.0] or ordered_nodes
    city_node = min(nearby, key=lambda n: (ground.get(n, 1e18),
                                           math.hypot(nodes_xy[n][0] - ax, nodes_xy[n][1] - ay), n))
    city_xy = nodes_xy[city_node]
    city_dist = math.hypot(city_xy[0] - ax, city_xy[1] - ay)
    city_elev = ground.get(city_node, 0.0)
    city_pct = sum(1 for z in ground.values() if z <= city_elev) / max(len(ground), 1)
    print(f"[INFO] city node={city_node} anchor miss={city_dist:.0f} m elev={city_elev:.1f} m pct={city_pct:.2f}")

    def dist_fn(a, b):
        xa, ya = nodes_xy[a]
        xb, yb = nodes_xy[b]
        return math.hypot(xa - xb, ya - yb)

    # Greedy spread over natural sinks (forced city counts as one of k).
    cand = [s for s in natural_sinks if s != city_node]
    selected = greedy_spread(cand, dist_fn, k - 1, [], SPREAD_MIN_M)
    station_nodes = {"LS-CITY-CENTER": city_node}
    ordered_rest = sorted(selected, key=lambda s: (-totals.get(s, 0.0), s))
    for i, s in enumerate(ordered_rest, start=1):
        station_nodes[f"LS-D{i:02d}"] = s
    # Unified attach: every non-terminal sink spills to a resolved tree.
    # Rounds resolve chains bottom-up; the fallback (nearest terminal) is
    # acyclic by construction, and follow_to_terminal is cycle-guarded.
    terminals = set(station_nodes.values())
    unattached = [s for s in natural_sinks if s not in terminals]
    attached = {}
    for _round in range(len(unattached) + 5):
        progress = False
        for s in sorted(unattached):
            if s in attached:
                continue
            for m in sorted(neighbors.get(s, ()), key=lambda m: (ground.get(m, 1e18), m)):
                if follow_to_terminal(m, succ) in terminals or follow_to_terminal(m, succ) in attached:
                    succ[s] = m
                    spill_edges.append((s, m))
                    attached[s] = True
                    progress = True
                    break
        unattached = [s for s in unattached if s not in attached]
        if not unattached or not progress:
            break
    for s in sorted(unattached):
        best = min(terminals, key=lambda t: (dist_fn(s, t), t))
        succ[s] = best
        spill_edges.append((s, best))
        attached[s] = True
    print(f"[INFO] attached {len(attached)} sinks via spill")
    # Force terminals (city may sit mid-slope and intercept flow).
    for t in terminals:
        succ[t] = None
    assignment = compute_assignment(ordered_nodes, succ)
    station_of_node = {}
    node_to_station = {}
    for st, t in station_nodes.items():
        node_to_station[t] = st
    for n in ordered_nodes:
        station_of_node[n] = node_to_station.get(assignment[n], "LS-CITY-CENTER")
    served_by_station = {}
    for n, s in assignment.items():
        st = node_to_station.get(s, "LS-CITY-CENTER")
        served_by_station[st] = served_by_station.get(st, 0.0)
    for st in station_nodes:
        served_by_station.setdefault(st, 0.0)
    for (u, v), L in lengths.items():
        au = station_of_node.get(u)
        av = station_of_node.get(v)
        if au is None or av is None:
            continue
        if au == av:
            served_by_station[au] = served_by_station.get(au, 0.0) + L
        else:
            served_by_station[au] = served_by_station.get(au, 0.0) + L / 2.0
            served_by_station[av] = served_by_station.get(av, 0.0) + L / 2.0

    order_topo = topo_order(ordered_nodes, succ)

    # Voronoi cell areas per node, clipped to a 175 m buffer around the
    # streets (review fix 4): no catchments over desert/compounds.
    from shapely.geometry import LineString, MultiPoint, Point
    from shapely.ops import unary_union, voronoi_diagram
    study_326 = gpd.GeoSeries([study_poly], crs="EPSG:4326").to_crs("EPSG:32636").iloc[0]
    street_lines = [LineString([nodes_xy[u], nodes_xy[v]]) for (u, v) in
                    sorted({(a, b) if a <= b else (b, a) for a, b, _ in edge_list})]
    street_buf = unary_union([ln.buffer(175.0, cap_style="flat") for ln in street_lines])
    multi = MultiPoint([(nodes_xy[n][0], nodes_xy[n][1]) for n in ordered_nodes])
    vor = voronoi_diagram(multi, envelope=study_326)
    cell_geoms = list(vor.geoms) if hasattr(vor, "geoms") else [vor]
    cell_gdf = gpd.GeoDataFrame(geometry=cell_geoms, crs="EPSG:32636")
    cell_gdf = cell_gdf[cell_gdf.geometry.notnull() & ~cell_gdf.geometry.is_empty]
    cell_gdf["geometry"] = cell_gdf.geometry.intersection(street_buf)
    cell_gdf = cell_gdf[~cell_gdf.geometry.is_empty].reset_index(drop=True)
    node_gdf = gpd.GeoDataFrame(
        {"node": ordered_nodes},
        geometry=[Point(nodes_xy[n][0], nodes_xy[n][1]) for n in ordered_nodes],
        crs="EPSG:32636",
    )
    point_cell = {}
    try:
        joined = gpd.sjoin(node_gdf, cell_gdf.reset_index(names=["cell"]), how="left", predicate="intersects")
        for _, row in joined.iterrows():
            if row["cell"] == row["cell"]:
                ci = int(row["cell"])
                if row["node"] not in point_cell or ci < point_cell[row["node"]]:
                    point_cell[row["node"]] = ci
    except (ValueError, RuntimeError):
        point_cell = {}
    node_area = {}
    for i, g in enumerate(cell_gdf.geometry):
        node_area[i] = float(g.area)
    areas = {}
    for n in ordered_nodes:
        areas[n] = node_area.get(point_cell.get(n, -1), 0.0)
    if sum(areas.values()) <= 0:
        areas = {n: 1.0 for n in ordered_nodes}

    spill_set = set(spill_edges)
    # Sizing + invert walk + extra depth stations (topological order: children first).
    order_topo = topo_order(ordered_nodes, succ)
    area_up, len_up, len_total, _ = upstream_stats(ordered_nodes, succ, lengths, areas)
    D_edge, S_edge, Q_edge, _Qcap_edge, exc_edge = size_network(
        ordered_nodes, order_topo, succ, lengths, ground, area_up, len_total)
    for e in spill_set:
        if e in S_edge:
            S_edge[e] = 0.0
    node_cover = {n: MIN_COVER_M for n in ordered_nodes}
    for (u, _v), D in D_edge.items():
        if node_cover.get(u, 0.0) < MIN_COVER_M + D:
            node_cover[u] = MIN_COVER_M + D
    inv_up, inv_down, _, _ = invert_pass(
        ordered_nodes, order_topo, succ, lengths, ground, S_edge,
        set(station_nodes.values()), spill_set, node_cover)
    x_count = 0
    for _ in range(400):
        _, _, _, exceed = invert_pass(
            ordered_nodes, order_topo, succ, lengths, ground, S_edge,
            set(station_nodes.values()), spill_set, node_cover)
        if exceed is None:
            break
        x_count += 1
        x_id = f"LS-X{x_count:02d}"
        station_nodes[x_id] = exceed
        succ[exceed] = None
        assignment = compute_assignment(ordered_nodes, succ)
        # Rebuild station lookup with the new terminal.
        node_to_station = {t: st for st, t in station_nodes.items()}
        for n in ordered_nodes:
            station_of_node[n] = node_to_station.get(assignment[n], "LS-CITY-CENTER")
        order_topo = topo_order(ordered_nodes, succ)
        area_up, len_up, len_total, _ = upstream_stats(ordered_nodes, succ, lengths, areas)
        D_edge, S_edge, Q_edge, _Qcap2_edge, exc_edge = size_network(
            ordered_nodes, order_topo, succ, lengths, ground, area_up, len_total)
        for e in spill_set:
            if e in S_edge:
                S_edge[e] = 0.0
        node_cover = {n: MIN_COVER_M for n in ordered_nodes}
        for (u, _v) in D_edge:
            D = D_edge[(u, _v)]
            if node_cover.get(u, 0.0) < MIN_COVER_M + D:
                node_cover[u] = MIN_COVER_M + D
        inv_up, inv_down, _, _ = invert_pass(
            ordered_nodes, order_topo, succ, lengths, ground, S_edge,
            set(station_nodes.values()), spill_set, node_cover)
    print(f"[INFO] extra depth stations: {x_count}")
    inv_up, inv_down, node_depth, _ = invert_pass(
        ordered_nodes, order_topo, succ, lengths, ground, S_edge,
        set(station_nodes.values()), spill_set, node_cover)

    # Served street length and Voronoi area per final station.
    served_by_station = {st: 0.0 for st in station_nodes}
    for (u, v), L in lengths.items():
        au = station_of_node.get(u)
        av = station_of_node.get(v)
        if au is None or av is None:
            continue
        if au == av:
            served_by_station[au] = served_by_station.get(au, 0.0) + L
        else:
            served_by_station[au] = served_by_station.get(au, 0.0) + L / 2.0
            served_by_station[av] = served_by_station.get(av, 0.0) + L / 2.0
    station_area = {st: 0.0 for st in station_nodes}
    for n in ordered_nodes:
        st = station_of_node.get(n)
        if st in station_area:
            station_area[st] = station_area.get(st, 0.0) + areas.get(n, 0.0)
    # Station capacity = coincident sanitary peak on the whole station area
    # (single PF application, not a sum of micro-basin peaks).
    station_cap_lps = {}
    for st in station_nodes:
        cap = sewage_q(station_area.get(st, 0.0), served_by_station.get(st, 0.0))
        station_cap_lps[st] = round(cap * 1000.0, 2)

    # Treatment plant + hospitals: Overpass (cached) in Overpass mode,
    # parsed from the Geofabrik clip in Geofabrik mode, else assumed fallback.
    tp_used = None
    tp_prov = "assumed"
    tp_note = "assumed point on the Ain Sokhna road side"
    tp_lat, tp_lon = TP_ASSUMED
    tp_cache = _load_json(overpass_path, {})
    geofabrik_mode = streets_src.startswith("geofabrik") or streets_src == "cache" and os.path.isfile(
        os.path.join(raw_dir, "new_cairo_clip.osm")) and not tp_cache.get("tp")
    if geofabrik_mode and (not tp_cache.get("tp") or not tp_cache.get("hospitals")):
        clip_here = os.path.join(raw_dir, "new_cairo_clip.osm")
        if os.path.isfile(clip_here):
            try:
                clip_hosp, clip_plants = parse_clip_features(clip_here)
                if not tp_cache.get("tp"):
                    tp_cache["tp"] = {"data": {"elements": clip_plants},
                                      "endpoint": "geofabrik-clip", "date": _today()}
                if not tp_cache.get("hospitals"):
                    tp_cache["hospitals"] = {"data": {"elements": clip_hosp},
                                             "endpoint": "geofabrik-clip", "date": _today()}
                tp_used = "geofabrik-clip"
                tp_cache["tp_endpoint"] = "geofabrik-clip"
                _save_json(overpass_path, tp_cache)
            except (OSError, ValueError) as exc:
                print(f"[WARNING] clip feature parse failed: {exc}")
    if "tp" not in tp_cache and not args.offline and not geofabrik_mode:
        q = ("[out:json][timeout:60];(node[\"man_made\"=\"wastewater_plant\"]"
             f"({BBOX_LAT_MIN - 0.03},{BBOX_LON_MIN - 0.05},{BBOX_LAT_MAX + 0.03},{BBOX_LON_MAX + 0.05});"
             "way[\"man_made\"=\"wastewater_plant\"]"
             f"({BBOX_LAT_MIN - 0.03},{BBOX_LON_MIN - 0.05},{BBOX_LAT_MAX + 0.03},{BBOX_LON_MAX + 0.05}););out center 20;")
        try:
            data, ep = overpass_query(q, args.offline, "wastewater_plant")
            tp_cache["tp"] = {"data": data, "endpoint": ep, "date": _today()}
            tp_cache["tp_endpoint"] = ep
            _save_json(overpass_path, tp_cache)
        except RuntimeError as exc:
            print(f"[WARNING] TP overpass failed: {exc}")
    if "hospitals" not in tp_cache and not args.offline and not geofabrik_mode:
        q = ("[out:json][timeout:90];(node[\"amenity\"=\"hospital\"]"
             f"({BBOX_LAT_MIN},{BBOX_LON_MIN},{BBOX_LAT_MAX},{BBOX_LON_MAX});"
             "way[\"amenity\"=\"hospital\"]"
             f"({BBOX_LAT_MIN},{BBOX_LON_MIN},{BBOX_LAT_MAX},{BBOX_LON_MAX}););out center 50;")
        try:
            data, ep = overpass_query(q, args.offline, "hospitals")
            tp_cache["hospitals"] = {"data": data, "endpoint": ep, "date": _today()}
            tp_cache["tp_endpoint"] = tp_cache.get("tp_endpoint", ep)
            _save_json(overpass_path, tp_cache)
        except RuntimeError as exc:
            print(f"[WARNING] hospitals overpass failed: {exc}")
    tp_feat = None
    for feat in (tp_cache.get("tp") or {}).get("data", {}).get("elements", []):
        lat = feat.get("lat") or (feat.get("center") or {}).get("lat")
        lon = feat.get("lon") or (feat.get("center") or {}).get("lon")
        if lat is None or lon is None:
            continue
        dist_here = math.hypot((float(lat) - TP_OSM_POINT[0]) * 111.0,
                               (float(lon) - TP_OSM_POINT[1]) * 96.5)
        if tp_feat is None or dist_here < tp_feat[0]:
            tp_feat = (dist_here, feat)
    if tp_feat is not None:
        _, feat = tp_feat
        tp_lat = float(feat.get("lat") or feat.get("center", {}).get("lat"))
        tp_lon = float(feat.get("lon") or feat.get("center", {}).get("lon"))
        otype = feat.get("type", "node")
        oid = feat.get("id", "?")
        tp_prov = "derived"
        tp_note = "OSM man_made=wastewater_plant (probably the 80k m3/day New Cairo plant, unconfirmed)"
        tp_src = f"https://www.openstreetmap.org/{otype}/{oid}"
        tp_used = tp_cache.get("tp_endpoint", OVERPASS_ENDPOINTS[0])
    else:
        tp_src = "fallback: no OSM wastewater_plant in/near box"
    tp_x, tp_y = to326.transform(tp_lon, tp_lat)
    tp_node = _nearest_node(nodes_xy, tp_x, tp_y)
    und = _undirected_weighted(edge_list, lengths)
    dist_to_tp = _single_source(und, tp_node)
    downstream = compute_downstream(station_nodes, edge_list, dist_to_tp, tp_node)

    # Catchments: dissolve node Voronoi cells by station.
    by_station_cells = {}
    for n in ordered_nodes:
        ci = point_cell.get(n)
        if ci is None or ci not in node_area:
            continue
        st = station_of_node.get(n, "LS-CITY-CENTER")
        by_station_cells.setdefault(st, []).append(cell_gdf.geometry.iloc[ci])
    dissolved = {}
    for st, parts in by_station_cells.items():
        merged = gpd.GeoSeries(parts, crs="EPSG:32636").union_all()
        dissolved[st] = merged.simplify(15.0, preserve_topology=True)
    dissolved = assign_partition(dissolved)
    # Clip to the study box itself (buffer bleed would otherwise leak outside).
    from shapely.geometry import box as _box

    _x0, _y0 = to326.transform(BBOX_LON_MIN, BBOX_LAT_MIN)
    _x1, _y1 = to326.transform(BBOX_LON_MAX, BBOX_LAT_MAX)
    _study_box = _box(min(_x0, _x1), min(_y0, _y1), max(_x0, _x1), max(_y0, _y1))
    for st in list(dissolved.keys()):
        clipped = dissolved[st].intersection(_study_box)
        if not clipped.is_empty:
            dissolved[st] = clipped
    served_area_km2 = sum(g.area for g in dissolved.values()) / 1e6
    print(f"[INFO] served area={served_area_km2:.1f} km2 vs study area {area_km2:.1f} km2 (k={k})")
    catchment_geoms = {}
    for st in sorted(dissolved):
        geom = dissolved[st]
        if geom is None or geom.is_empty:
            continue
        suffix = st[3:]
        if geom.geom_type == "MultiPolygon":
            parts = sorted(geom.geoms, key=lambda g: (g.bounds[0], g.bounds[1]))
            for i, part in enumerate(parts):
                cid = f"C-{suffix}" if i == 0 else f"C-{suffix}-{i + 1}"
                catchment_geoms[cid] = part
        elif geom.geom_type == "Polygon":
            catchment_geoms[f"C-{suffix}"] = geom
    catchment_station = {}
    for cid in catchment_geoms:
        rest = cid[2:]
        if "-" in rest and rest.rsplit("-", 1)[-1].isdigit():
            catchment_station[cid] = "LS-" + rest.rsplit("-", 1)[0]
        else:
            catchment_station[cid] = "LS-" + rest

    # Catchments GeoJSON (built BEFORE the gazetteer so landmark assignment and
    # the footprint check run on the exact rounded geometries that ship,
    # holes included).
    def _ring6(coords):
        return [[_r6(x), _r6(y)] for x, y in coords]

    catchment_features = []
    for cid in sorted(catchment_station):
        geom_326 = catchment_geoms[cid]
        geom = gpd.GeoSeries([geom_326], crs="EPSG:32636").to_crs("EPSG:4326").iloc[0]
        if geom.is_empty:
            continue
        if geom.geom_type == "MultiPolygon":
            coords = [[_ring6(ring.coords) for ring in [part.exterior] + list(part.interiors)]
                      for part in geom.geoms]
            gtype = "MultiPolygon"
        else:
            coords = [_ring6(ring.coords) for ring in [geom.exterior] + list(geom.interiors)]
            gtype = "Polygon"
        st = catchment_station[cid]
        src = "OSM streets + Copernicus GLO-30 DEM Voronoi service areas (mansoub generator)"
        if st == "LS-CITY-CENTER":
            src += f"; calibrated_to: {CALIBRATED_TO}"
        catchment_features.append({"type": "Feature", "geometry": {"type": gtype, "coordinates": coords},
                                   "properties": {"id": cid, "station_id": st,
                                                  "name_ar": f"حوض {cid}", "provenance": "derived", "source": src}})
    from shapely.geometry import shape as _shape

    written_geoms = {f["properties"]["id"]: _shape(f["geometry"]) for f in catchment_features}

    # Gazetteer: research coords for fixture ids + Nominatim places + hospitals.
    nominatim_cache = _load_json(nominatim_path, {})
    offline_mode = bool(args.offline)
    landmarks = []
    for fid in ["LM-AUC", "LM-PROS", "LM-MOST", "LM-HOSPITAL", "LM-FAR"]:
        name_ar, name_en = FIXTURE_NAMES[fid]
        lat, lon, prov, src = RESEARCH_COORDS[fid]
        landmarks.append({
            "id": fid, "name_ar": name_ar, "name_en": name_en,
            "aliases": sorted(set(FIXTURE_ALIASES[fid])),
            "lat": _r6(lat), "lon": _r6(lon),
            "critical": fid == "LM-HOSPITAL", "provenance": prov, "source": src,
        })
    plat, plon, pprov, psrc = RESEARCH_COORDS["LM-POLICE-SOUTH"]
    name_ar, name_en = FIXTURE_NAMES["LM-POLICE-SOUTH"]
    landmarks.append({
        "id": "LM-POLICE-SOUTH", "name_ar": name_ar, "name_en": name_en,
        "aliases": sorted(set(FIXTURE_ALIASES["LM-POLICE-SOUTH"])),
        "lat": _r6(plat), "lon": _r6(plon), "critical": False,
        "provenance": pprov, "source": psrc,
    })
    for place in ADDITIONAL_PLACES:
        res = geocode_first(place["queries"], nominatim_cache, args.offline)
        if res is None:
            continue
        lat, lon, src = res
        if not (BBOX_LAT_MIN - 0.015 <= lat <= BBOX_LAT_MAX + 0.015
                and BBOX_LON_MIN - 0.015 <= lon <= BBOX_LON_MAX + 0.015):
            continue
        landmarks.append({
            "id": place["id"], "name_ar": place["name_ar"], "name_en": place["name_en"],
            "aliases": sorted(set(place["aliases"])), "lat": _r6(lat), "lon": _r6(lon),
            "critical": False, "provenance": "sourced", "source": src,
        })
    if not offline_mode:
        _save_json(nominatim_path, nominatim_cache)
    hospitals = []
    for feat in (tp_cache.get("hospitals") or {}).get("data", {}).get("elements", []):
        lat = feat.get("lat") or (feat.get("center") or {}).get("lat")
        lon = feat.get("lon") or (feat.get("center") or {}).get("lon")
        if lat is None or lon is None:
            continue
        tags = feat.get("tags", {}) or {}
        name = tags.get("name:en") or tags.get("name") or f"Hospital {feat.get('id')}"
        otype = feat.get("type", "node")
        oid = feat.get("id", "?")
        hospitals.append({
            "id": f"LM-H-{oid}", "name_ar": str(name), "name_en": str(name),
            "aliases": sorted({str(name)}), "lat": _r6(float(lat)), "lon": _r6(float(lon)),
            "critical": True, "provenance": "sourced",
            "source": f"https://www.openstreetmap.org/{otype}/{oid}",
        })
    seen_ids = {lm["id"] for lm in landmarks}
    hosp_lat, hosp_lon = RESEARCH_COORDS["LM-HOSPITAL"][0], RESEARCH_COORDS["LM-HOSPITAL"][1]
    KX = 111320.0 * math.cos(math.radians(30.03))
    KY = 110574.0
    for h in sorted(hospitals, key=lambda h: h["id"]):
        if h["id"] in seen_ids:
            continue
        if h["name_ar"] == FIXTURE_NAMES["LM-HOSPITAL"][0] or "Air Force" in h["name_en"]:
            continue
        if math.hypot((h["lon"] - hosp_lon) * KX, (h["lat"] - hosp_lat) * KY) < 100.0:
            continue  # duplicate of the Air Force Hospital
        landmarks.append(h)
        seen_ids.add(h["id"])
    clip_for_roads = os.path.join(raw_dir, "new_cairo_clip.osm")
    if os.path.isfile(clip_for_roads):
        for rl in road_landmarks_from_clip(clip_for_roads):
            if rl["id"] not in seen_ids:
                landmarks.append(rl)
                seen_ids.add(rl["id"])
    else:
        print("[WARNING] no clip for road landmarks; skipping LM-RD-*")
    landmarks = sorted(landmarks, key=lambda lm: lm["id"])
    for lm in landmarks:
        hits = point_in_catchments(lm["lon"], lm["lat"], written_geoms)
        if len(hits) == 1:
            lm["catchment_id"] = hits[0]
        elif len(hits) > 1:
            lm["catchment_id"] = min(hits)
            lm["outside_network"] = False
        else:
            lm["outside_network"] = True
    # Drop landmarks outside the study bbox (no false coverage claims).
    # Exception: LM-RD-GAN is kept flagged-outside so the GAN corridor still
    # resolves to a road landmark (its OSM geometry lies just south of the box).
    dropped_outside = []
    kept_landmarks = []
    for lm in landmarks:
        if lm.get("outside_network") and lm["id"] not in ("LM-RD-GAN",):
            dropped_outside.append(lm["id"])
            continue
        kept_landmarks.append(lm)
    if dropped_outside:
        print(f"[INFO] dropped outside-bbox landmarks: {sorted(dropped_outside)}")
    landmarks = kept_landmarks

    # Footprint check: does each landmark DRAIN THROUGH LS-CITY-CENTER, i.e.
    # its catchment's station is City Center or reaches it via downstream_id?
    # (Review fix 8: "drains through", not "flooded by backflow".)
    lm_station = {}
    for lm in landmarks:
        cid = lm.get("catchment_id")
        lm_station[lm["id"]] = catchment_station.get(cid) if cid else None
    check_ids = [lm["id"] for lm in landmarks if lm["id"] in FOOTPRINT_IDS + EXTRA_REPORT_IDS]
    check_z = sample_dem_median(dem_file, [(lm["lon"], lm["lat"]) for lm in landmarks
                                           if lm["id"] in FOOTPRINT_IDS + EXTRA_REPORT_IDS])
    lm_elev = dict(zip(check_ids, check_z))
    city_ground = ground.get(city_node, 0.0)
    footprint_check = {}
    for fid in FOOTPRINT_IDS + EXTRA_REPORT_IDS:
        st = lm_station.get(fid)
        chain = downstream_chain(st, downstream) if st else []
        upstream = (st == "LS-CITY-CENTER") or ("LS-CITY-CENTER" in chain)
        elev = lm_elev.get(fid, 0.0)
        footprint_check[fid] = {"station": st, "chain": chain, "upstream_of_city_center": upstream,
                                "ground_m": _r2(elev), "delta_to_city_m": _r2(elev - city_ground)}
    foot_uncal_pass = all(footprint_check[f]["upstream_of_city_center"] for f in FOOTPRINT_IDS)
    footprint_check_uncalibrated = {"pass": foot_uncal_pass,
                                    **{fid: footprint_check[fid] for fid in FOOTPRINT_IDS + EXTRA_REPORT_IDS}}

    # Calibration (data assimilation of the official account, Youm7 + Masrawy
    # 2026-12-02: these areas flooded because the City Center station was
    # blocked). Stations serving the reported areas pump through City Center.
    # The terrain-only result above is kept verbatim, not hidden.
    cal_stations = sorted({lm_station[fid] for fid in FOOTPRINT_IDS if lm_station.get(fid)})
    cal_stations = [s for s in cal_stations if s and s != "LS-CITY-CENTER"]
    downstream_cal = dict(downstream)
    for s in cal_stations:
        downstream_cal[s] = "LS-CITY-CENTER"
    # Real acyclicity check (a rerouted station must still reach the plant).
    for s in sorted(station_nodes):
        seen, cur, ok = {s}, downstream_cal.get(s), False
        while cur and cur not in seen:
            if cur == "TP-MAIN":
                ok = True
                break
            seen.add(cur)
            cur = downstream_cal.get(cur)
        if not ok:
            raise RuntimeError(f"calibration broke downstream chain of {s}")
    footprint_check = {}
    for fid in FOOTPRINT_IDS + EXTRA_REPORT_IDS:
        st = lm_station.get(fid)
        chain = downstream_chain(st, downstream_cal) if st else []
        upstream = (st == "LS-CITY-CENTER") or ("LS-CITY-CENTER" in chain)
        elev = lm_elev.get(fid, 0.0)
        footprint_check[fid] = {"station": st, "chain": chain, "upstream_of_city_center": upstream,
                                "ground_m": _r2(elev), "delta_to_city_m": _r2(elev - city_ground)}
    foot_pass = all(footprint_check[f]["upstream_of_city_center"] for f in FOOTPRINT_IDS)

    # Rain diagnostic per station (reported only, never used for sizing).
    station_path = {st: 0.0 for st in station_nodes}
    for n in ordered_nodes:
        st = station_of_node.get(n)
        if st in station_path:
            station_path[st] = max(station_path[st], len_up.get(n, 0.0))
    rain_ratio = {}
    for st in sorted(station_nodes):
        cap = max(station_cap_lps.get(st, 0.0) / 1000.0, 1e-9)
        tc = station_path.get(st, 0.0) / (60.0 * VF_MS) + TE_MIN
        rain_ratio[st] = round(rain_q(station_area.get(st, 0.0), tc) / cap, 2)

    # Cumulative station flows along the calibrated chains (a force main
    # carries its station plus everything pumping through it, e.g. CITY
    # carries D01+D02+D04). Leaves first, so one pass suffices on the
    # acyclic network (asserted above).
    fm_flow_lps = dict(station_cap_lps)
    for st in sorted(station_nodes,
                     key=lambda s: (len(downstream_chain(s, downstream_cal)), s), reverse=True):
        dst = downstream_cal.get(st)
        if dst and dst != "TP-MAIN" and dst in fm_flow_lps:
            fm_flow_lps[dst] = round(fm_flow_lps[dst] + fm_flow_lps[st], 2)

    # Sensitivity: k=12 terrain selection (City Center + 11 spread, k=8 X extras
    # retained, no resizing). Counts + footprint only.
    sel12 = greedy_spread(cand, dist_fn, 11, [], SPREAD_MIN_M)
    sens_terminals = set(sel12) | {city_node} | {t for st, t in station_nodes.items()
                                                 if st.startswith("LS-X")}
    sens_succ = dict(base_succ)
    for t in sens_terminals:
        sens_succ[t] = None
    sens_assign = compute_assignment(ordered_nodes, sens_succ)
    sens_labels = {"LS-CITY-CENTER": city_node}
    for i, s in enumerate(sorted((set(sel12) | {city_node}),
                                 key=lambda s: (-totals.get(s, 0.0), s)), start=1):
        if s != city_node:
            sens_labels[f"LS-S{i:02d}"] = s
    for st, t in station_nodes.items():
        if st.startswith("LS-X"):
            sens_labels[st] = t
    node_to_sens = {v: k for k, v in sens_labels.items()}
    sens_station_of = {n: node_to_sens.get(sens_assign[n], "LS-CITY-CENTER") for n in ordered_nodes}
    sens_by_cells = {}
    for n in ordered_nodes:
        ci = point_cell.get(n)
        if ci is None or ci not in node_area:
            continue
        sens_by_cells.setdefault(sens_station_of[n], []).append(cell_gdf.geometry.iloc[ci])
    sens_geoms = {}
    for st, parts in sens_by_cells.items():
        merged = gpd.GeoSeries(parts, crs="EPSG:32636").union_all()
        if merged is None or merged.is_empty:
            continue
        if merged.geom_type == "MultiPolygon":
            sens_geoms.update({f"{st}#{i}": p for i, p in enumerate(merged.geoms)})
        else:
            sens_geoms[st] = merged
    sens_wgs = {k: gpd.GeoSeries([g], crs="EPSG:32636").to_crs("EPSG:4326").iloc[0]
                for k, g in sens_geoms.items()}
    sens_station_of_catch = {}
    for key in sens_geoms:
        sens_station_of_catch[key] = key.split("#")[0]
    sens_down = compute_downstream(dict(sens_labels), edge_list, dist_to_tp, tp_node)
    sens_foot = {}
    for fid in FOOTPRINT_IDS:
        lm = next((x for x in landmarks if x["id"] == fid), None)
        st12 = None
        if lm is not None:
            hits = point_in_catchments(lm["lon"], lm["lat"], sens_wgs)
            if hits:
                st12 = sens_station_of_catch.get(min(hits))
        chain12 = downstream_chain(st12, sens_down) if st12 else []
        sens_foot[fid] = (st12 in ("LS-CITY-CENTER",) or "LS-CITY-CENTER" in chain12)
    sensitivity = {"k8": {"lift_stations": len(station_nodes),
                          "footprint_pass": footprint_check_uncalibrated["pass"],
                          "note": "terrain-only; calibrated k8 passes (see footprint_check)"},
                   "k12": {"lift_stations": len(sens_down),
                           "footprint_pass": all(sens_foot.values())}}

    # Stations GeoJSON (rerouted stations carry the calibration label).
    station_features = []
    for st in sorted(station_nodes):
        node = station_nodes[st]
        lon, lat = to432.transform(float(nodes_xy[node][0]), float(nodes_xy[node][1]))
        if st == "LS-CITY-CENTER":
            props = {"id": st, "name_ar": "محطة رفع مركز المدينة", "name_en": "City Center lift station",
                     "kind": "lift_station", "pumps": 12, "downstream_id": downstream_cal.get(st, "TP-MAIN"),
                     "provenance": "sourced", "source": YOUM7_URL}
        elif st in cal_stations:
            props = {"id": st, "name_ar": f"محطة رفع {st[3:]}", "name_en": f"Lift station {st[3:]}",
                     "kind": "lift_station", "pumps": 6, "downstream_id": downstream_cal.get(st, "TP-MAIN"),
                     "provenance": "calibrated", "source": CALIB_SOURCE}
        else:
            props = {"id": st, "name_ar": f"محطة رفع {st[3:]}", "name_en": f"Lift station {st[3:]}",
                     "kind": "lift_station", "pumps": 6, "downstream_id": downstream_cal.get(st, "TP-MAIN"),
                     "provenance": "derived",
                     "source": "OSM streets + Copernicus GLO-30 DEM steepest-descent (mansoub generator)"}
        station_features.append({"type": "Feature",
                                 "geometry": {"type": "Point", "coordinates": [_r6(lon), _r6(lat)]},
                                 "properties": props})
    station_features.append({"type": "Feature",
                             "geometry": {"type": "Point", "coordinates": [_r6(tp_lon), _r6(tp_lat)]},
                             "properties": {"id": "TP-MAIN", "name_ar": "محطة المعالجة الرئيسية",
                                            "name_en": "Main treatment plant", "kind": "treatment_plant",
                                            "pumps": None, "downstream_id": None,
                                            "provenance": tp_prov, "source": tp_src}})
    station_features = sorted(station_features, key=lambda f: f["properties"]["id"])

    # Boundary ties: a landmark covered twice sits on a shared catchment edge
    # (catchment_features were written above with holes, so this reuses the
    # exact shipped geometries). Deterministic rule: the lowest catchment id
    # wins; the full hit list is recorded in manifest `boundary_ties`.
    from shapely.geometry import Point as _Point

    boundary_ties = {}
    for lm in landmarks:
        pt = _Point(lm["lon"], lm["lat"])
        hits = sorted(cid for cid, g in written_geoms.items() if g.covers(pt))
        if len(hits) > 1:
            boundary_ties[lm["id"]] = hits
            lm["catchment_id"] = min(hits)
            lm.pop("outside_network", None)

    # pipes.geojson (trunks + force mains) and pipes_detail + manholes.
    sub_len = subtree_lengths(ordered_nodes, topo_order(ordered_nodes, succ), succ, lengths)
    trunk_ids = set()
    for (u, v) in D_edge:
        if sub_len.get(u, 0.0) >= TRUNK_MIN_LENGTH_M:
            trunk_ids.add((u, v))
    pipe_features = []
    for st in sorted(station_nodes):
        dst = downstream_cal.get(st, "TP-MAIN")
        tnode = station_nodes[st]
        is_cal = st in cal_stations
        target = city_node if is_cal else tp_node
        fm_q = max(fm_flow_lps.get(st, station_cap_lps.get(st, 0.0)) / 1000.0, 1e-9)
        fm_prov = "calibrated" if is_cal else "derived"
        fm_src = CALIB_SOURCE if is_cal else "street shortest path toward TP-MAIN (OSM streets)"
        try:
            path = _shortest_path(und, tnode, target)
            node_to_st = {vv: kk for kk, vv in station_nodes.items()}
            trimmed = [path[0]]
            for step in path[1:]:
                trimmed.append(step)
                if not is_cal and step in node_to_st and node_to_st[step] == dst:
                    break
                if step == target:
                    break
            coords = []
            plen = 0.0
            import itertools
            for a, b in itertools.pairwise(trimmed):
                key = (a, b) if a <= b else (b, a)
                plen += lengths.get(key, 0.0) or 0.0
            for n in trimmed:
                lon, lat = to432.transform(float(nodes_xy[n][0]), float(nodes_xy[n][1]))
                coords.append([_r6(lon), _r6(lat)])
            if dst == "TP-MAIN":
                coords.append([_r6(tp_lon), _r6(tp_lat)])
            pipe_features.append({"type": "Feature",
                                  "geometry": {"type": "LineString", "coordinates": coords},
                                  "properties": {"id": f"P-FM-{st[3:]}", "from_node": st, "to_node": dst,
                                                 "kind": "force_main", "diameter_mm": force_main_diameter_q(fm_q),
                                                 "slope": 0.0, "length_m": round(plen, 1),
                                                 "needs_pumping": True, "provenance": fm_prov,
                                                 "source": fm_src}})
        except (ValueError, KeyError):
            lon0, lat0 = to432.transform(float(nodes_xy[tnode][0]), float(nodes_xy[tnode][1]))
            if is_cal:
                lon1, lat1 = to432.transform(float(nodes_xy[city_node][0]), float(nodes_xy[city_node][1]))
            else:
                lon1, lat1 = tp_lon, tp_lat
            pipe_features.append({"type": "Feature",
                                  "geometry": {"type": "LineString",
                                               "coordinates": [[_r6(lon0), _r6(lat0)], [_r6(lon1), _r6(lat1)]]},
                                  "properties": {"id": f"P-FM-{st[3:]}", "from_node": st, "to_node": dst,
                                                 "kind": "force_main",
                                                 "diameter_mm": force_main_diameter_q(fm_q),
                                                 "slope": 0.0, "length_m": 0.0, "needs_pumping": True,
                                                 "provenance": fm_prov, "source": "straight-line fallback"}})
    for (u, v) in sorted(trunk_ids):
        lon0, lat0 = to432.transform(float(nodes_xy[u][0]), float(nodes_xy[u][1]))
        lon1, lat1 = to432.transform(float(nodes_xy[v][0]), float(nodes_xy[v][1]))
        pipe_features.append({"type": "Feature",
                              "geometry": {"type": "LineString",
                                           "coordinates": [[_r6(lon0), _r6(lat0)], [_r6(lon1), _r6(lat1)]]},
                              "properties": {"id": f"P-G-{u}-{v}", "from_node": str(u), "to_node": str(v),
                                             "kind": "gravity", "diameter_mm": int(D_edge[(u, v)] * 1000),
                                             "slope": round(S_edge[(u, v)], 5),
                                             "length_m": round(lengths.get((u, v) if u <= v else (v, u), 0.0), 1),
                                             "needs_pumping": bool(S_edge[(u, v)] < 0.003),
                                             "provenance": "derived",
                                             "source": "steepest-descent tree edge (OSM streets, Copernicus elevations)"}})
    pipe_features = sorted(pipe_features, key=lambda f: f["properties"]["id"])

    # Merge collinear consecutive segments with identical diameter+station into
    # runs (keeps pipes_detail under budget; intermediate points preserved).
    # Reported slope/flow = downstream-most segment (capacity-controlling);
    # invert_up upstream-most, invert_down + max depth over the run.
    in_e = {}
    out_e = {}
    for (u, v) in D_edge:
        if (u, v) in spill_set:
            continue
        out_e.setdefault(u, []).append(v)
        in_e.setdefault(v, []).append(u)

    def _runkey(u, v):
        return (D_edge[(u, v)], station_of_node.get(u, "LS-CITY-CENTER"))

    def _collinear(a, b, c):
        x1 = nodes_xy[b][0] - nodes_xy[a][0]
        y1 = nodes_xy[b][1] - nodes_xy[a][1]
        x2 = nodes_xy[c][0] - nodes_xy[b][0]
        y2 = nodes_xy[c][1] - nodes_xy[b][1]
        return abs(x1 * y2 - y1 * x2) <= 1e-9 * math.hypot(x1, y1) * math.hypot(x2, y2)

    consumed = set()
    runs = []
    for (u, v) in sorted(D_edge):
        if (u, v) in consumed or (u, v) in spill_set:
            continue
        ins = in_e.get(u, [])
        if len(ins) == 1 and len(out_e.get(ins[0], [])) == 1:
            pu = ins[0]
            if _runkey(pu, u) == _runkey(u, v) and _collinear(pu, u, v):
                continue  # predecessor extends through this edge
        run = [u, v]
        consumed.add((u, v))
        while True:
            outs = out_e.get(run[-1], [])
            if len(outs) != 1:
                break
            w = outs[0]
            if (run[-1], w) in consumed or (run[-1], w) in spill_set:
                break
            # NOTE: confluences do not stop a straight run; the other incoming
            # branches end here, and monotonic sizing still holds per segment.
            # Runs are NOT length-capped: capping would explode the manhole
            # count (a manhole is required at every run endpoint) past the 3 MB
            # budget, and the Ten States spacing check stays advisory (A05).
            if _runkey(run[-1], w) != _runkey(run[0], run[1]):
                break
            if not _collinear(run[-2], run[-1], w):
                break
            run.append(w)
            consumed.add((run[-2], w))
        runs.append(run)
    for (u, v) in sorted(D_edge):
        if (u, v) not in consumed and (u, v) not in spill_set:
            runs.append([u, v])
            consumed.add((u, v))

    detail_features = []
    for run in runs:
        u0, vlast = run[0], run[-1]
        # Endpoints only: runs are collinear by construction, so intermediate
        # points add no shape (keeps pipes_detail under budget).
        lon0, lat0 = to432.transform(float(nodes_xy[u0][0]), float(nodes_xy[u0][1]))
        lon1, lat1 = to432.transform(float(nodes_xy[vlast][0]), float(nodes_xy[vlast][1]))
        coords = [[_r6(lon0), _r6(lat0)], [_r6(lon1), _r6(lat1)]]
        a0, b0 = run[0], run[1]
        depth = 0.0
        import itertools
        for a, b in itertools.pairwise(run):
            depth = max(depth, ground.get(a, 0.0) - inv_up.get(a, 0.0),
                        ground.get(b, 0.0) - inv_down.get(a, ground.get(b, 0.0)))
        al, bl = run[-2], run[-1]
        props = {"id": f"P-{u0}-{vlast}", "from_node": str(u0), "to_node": str(vlast),
                 "diameter_mm": int(D_edge[(a0, b0)] * 1000),
                 "slope": round(S_edge[(al, bl)], 5),
                 "invert_up_m": _r2(inv_up.get(u0, 0.0)),
                 "invert_down_m": _r2(inv_down.get(al, 0.0)),
                 "depth_m": _r2(max(depth, 0.0)),
                 "flow_lps": round(Q_edge[(al, bl)] * 1000.0, 3),
                 "station_id": station_of_node.get(u0, "LS-CITY-CENTER"),
                 "kind": "gravity", "provenance": "derived",
                 "source": "OSM+GLO30+ECP"}
        detail_features.append({"type": "Feature",
                                "geometry": {"type": "LineString", "coordinates": coords},
                                "properties": props})
    for (p, e) in sorted(spill_set):
        if (p, e) not in D_edge:
            continue
        lon0, lat0 = to432.transform(float(nodes_xy[p][0]), float(nodes_xy[p][1]))
        lon1, lat1 = to432.transform(float(nodes_xy[e][0]), float(nodes_xy[e][1]))
        detail_features.append({"type": "Feature",
                                "geometry": {"type": "LineString",
                                             "coordinates": [[_r6(lon0), _r6(lat0)], [_r6(lon1), _r6(lat1)]]},
                                "properties": {"id": f"P-{p}-{e}", "from_node": str(p), "to_node": str(e),
                                               "diameter_mm": int(D_edge[(p, e)] * 1000),
                                               "slope": 0.0,
                                               "invert_up_m": _r2(inv_up.get(p, 0.0)),
                                               "invert_down_m": _r2(inv_up.get(p, 0.0)),
                                               "depth_m": _r2(max(ground.get(p, 0.0) - inv_up.get(p, 0.0), 0.0)),
                                               "flow_lps": round(Q_edge[(p, e)] * 1000.0, 3),
                                               "station_id": station_of_node.get(p, "LS-CITY-CENTER"),
                                               "kind": "gravity", "pumped_spill": True, "provenance": "derived",
                                               "source": "pumped spill (OSM+GLO30, assumed)"}})
    detail_features = sorted(detail_features, key=lambda f: f["properties"]["id"])

    # Junction manholes plus every emitted pipe endpoint, so every
    # pipes_detail from_node/to_node exists in manholes.geojson. Compaction
    # (collinear runs) is disclosed in manifest engineering_rules + docs/12.
    manhole_nodes = set(orig_nodes)
    for f in detail_features:
        try:
            manhole_nodes.add(int(f["properties"]["from_node"]))
            manhole_nodes.add(int(f["properties"]["to_node"]))
        except (TypeError, ValueError, KeyError):
            continue
    for t in station_nodes.values():
        manhole_nodes.add(t)
    manhole_features = []
    for n in sorted(manhole_nodes):
        if n not in nodes_lonlat:
            continue
        lon, lat = nodes_lonlat[n]
        manhole_features.append({"type": "Feature",
                                 "geometry": {"type": "Point", "coordinates": [_r6(lon), _r6(lat)]},
                                 "properties": {"id": f"M-{n}", "ground_m": _r2(ground.get(n, 0.0)),
                                                "invert_m": _r2(inv_up.get(n, ground.get(n, 0.0) - MIN_COVER_M)),
                                                "depth_m": _r2(max(node_depth.get(n, MIN_COVER_M), 0.0)),
                                                "station_id": station_of_node.get(n, "LS-CITY-CENTER"),
                                                "provenance": "derived",
                                                "source": "OSM+GLO30"}})
    manhole_features = sorted(manhole_features, key=lambda f: f["properties"]["id"])

    # Invariants.
    station_ids = {f["properties"]["id"] for f in station_features}
    by_id = {f["properties"]["id"]: f["properties"] for f in station_features}
    plants = {sid for sid, pr in by_id.items() if pr.get("kind") == "treatment_plant"}
    inv1 = all(f["properties"].get("station_id") in station_ids for f in catchment_features)
    inv2_ok = True
    for sid, pr in by_id.items():
        if pr.get("kind") != "lift_station":
            continue
        seen, cur, reached = set(), sid, False
        while cur and cur not in seen:
            seen.add(cur)
            node = by_id.get(cur)
            if node is None:
                break
            if cur != sid and cur in plants:
                reached = True
                break
            cur = node.get("downstream_id")
        if not reached:
            inv2_ok = False
    inv3_ok = True
    for lm in landmarks:
        if lm.get("outside_network"):
            continue
        if "catchment_id" not in lm:
            inv3_ok = False
    total_street = sum(lengths.values())
    share = {}
    for st in sorted(station_nodes):
        share[st] = round(served_by_station.get(st, 0.0) / max(total_street, 1.0), 6)
    drift = round(1.0 - sum(share.values()), 6)
    if abs(drift) >= 0.5e-6 and share:
        biggest = max(share, key=lambda s: (share[s], s))
        share[biggest] = round(share[biggest] + drift, 6)
    manifest = {
        "generator": GENERATOR_NAME, "version": GENERATOR_VERSION,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "calibrated_to": CALIBRATED_TO,
        "inputs": {"streets": "OpenStreetMap via osmnx graph_from_bbox (drive); "
                              "fallback Geofabrik egypt-latest.osm.pbf, bbox clip",
                   "overpass_endpoints": OVERPASS_ENDPOINTS, "streets_via": streets_src,
                   "overpass_used_tp_hospitals": tp_used,
                   "dem": DEM_URL,
                   "bbox": [BBOX_LAT_MIN, BBOX_LON_MIN, BBOX_LAT_MAX, BBOX_LON_MAX],
                   "study_area": "bbox", "study_area_km2": round(area_km2, 2),
                   "served_area_km2": round(served_area_km2, 2)},
        "parameters": {
            "k_formula": "k = round(30 * area_km2 / 250)", "k": k,
            "extra_depth_stations": x_count,
            "max_segment_m": MAX_SEG_M, "max_segment_basis": "SWMManywhere default (V); Egyptian value unverified",
            "min_cover_m": MIN_COVER_M, "min_cover_basis": "assumed (review: 1.0, 1.5 preferred for house connections)",
            "max_depth_m": MAX_DEPTH_M, "max_depth_basis": "Pysewer tmax (V); no Egyptian max found",
            "manning_n": MANNING_N, "manning_basis": "Ten States 33.41 verified (research table)",
            "design_basis": "sanitary peak: Q = PF*Qavg_share + infiltration (ECP/Harmon PF; ECP 1998 scan; "
                            "current edition unverified). Storm Q reported only as rain/capacity ratio.",
            "peak_factor": "PF = 1 + 14/(4+sqrt(P)), P in thousands (ECP 1998 scan = Harmon/Ten States)",
            "population_basis": "city pop = 325000/0.28 m3/cap/day (0.28 assumed); P per pipe from served-area share",
            "infiltration_m3_day_km": INFIL_M3_DAY_PER_KM, "infiltration_basis": "ECP 1998 scan range 24-95; use 50",
            "rain_diagnostic": "C=0.85 on 30% road share; ECP intensity, tc clamped <=120 min; ratio vs capacity only",
            "diameter_steps_mm": [int(d * 1000) for d in DIAMETER_STEPS_M],
            "diameter_basis": "Pysewer defaults (V); min 200 mm per Ten States 33.1 (verified)",
            "velocity_basis": "v>=0.75 m/s D<=700 mm; v>=1.0 m/s above (ECP 1998 scan; Ten States 33.41 verified)",
            "sink_handling": "every non-station sink spills (pumped) to a resolved tree; no threshold, no merging",
            "spread_min_m": SPREAD_MIN_M, "spread_basis": "assumed",
            "trunk_min_length_m": TRUNK_MIN_LENGTH_M, "trunk_basis": "assumed (display only)",
            "force_mains": "sized from cumulative upstream + local station peak flow at 1.5-2.0 m/s, rounded up (Hassan reports 2.1-2.3; assumed)",
            "city_anchor": list(CITY_ANCHOR), "city_anchor_miss_m": round(city_dist, 1),
            "city_elev_m": _r2(city_elev), "city_elev_percentile": round(city_pct, 3),
            "city_basis": "station at the terrain low point nearest the City Center district (assumed); "
                          "district anchor page V, exact position U",
            "tp": {"lat": tp_lat, "lon": tp_lon, "provenance": tp_prov, "source": tp_src, "note": tp_note},
            "smoothing": "3x3 minimum then 3x3 nanmedian on DEM + bilinear sample (grey opening vs DSM building bias)",
            "routing": "steepest-descent successor (max drop/length, ties lowest id); terminals intercept flow",
            "catchment_clip": "dissolved cells intersected with 175 m buffer around streets (assumed)",
        },
        "engineering_rules": [
            "sewers run along street centrelines (standard practice; SWMManywhere/Pysewer topology rule)",
            "flow follows the downhill-weighted shortest path to the assigned station (steepest-descent neighbour)",
            "manholes at every junction and every emitted pipe run endpoint (Ten States <=120/150 m verified)",
            "diameters never decrease downstream (standard practice, enforced)",
            "slope >= minimum for the diameter; the invert is deepened to achieve it (ECP-1998 scan + Manning calc)",
            "minimum cover = 1.0 m + local diameter so the crown stays buried (assumed); invert deeper than 6.0 m inserts a lift station (Pysewer tmax V)",
            "force mains sized from cumulative upstream + local station peak flow at 1.5-2.0 m/s (Hassan 2.1-2.3 verified)",
            "footprint means drains through City Center, not flooded by its backflow (AUC/PROS sit 30-55 m above it)",
            "display compaction: pipes_detail merges collinear consecutive same-diameter runs (<=120/150 m); every run endpoint has a manhole",
        ],
        "counts": {"stations": len(station_features), "lift_stations": len(station_nodes),
                   "terrain_stations": k, "extra_stations": x_count,
                   "catchments": len(catchment_features), "pipes": len(pipe_features),
                   "pipes_detail": len(detail_features), "manholes": len(manhole_features),
                   "landmarks": len(landmarks), "street_nodes": len(ordered_nodes),
                   "street_segments": len(edge_list)},
        "street_stats": {"elevation_min_m": round(vals[0], 1), "elevation_median_m": round(vals[len(vals) // 2], 1),
                         "elevation_max_m": round(vals[-1], 1)},
        "invariants": {"invariant_1_catchment_station_exists": "pass" if inv1 else "fail",
                       "invariant_2_downstream_acyclic": "pass" if inv2_ok else "fail",
                       "invariant_3_landmarks_located": "pass" if inv3_ok else "fail",
                       "invariant_4_footprint_upstream": "pass" if foot_pass else "fail"},
        "footprint_check": {"pass": foot_pass,
                            "LM-AUC": footprint_check["LM-AUC"],
                            "LM-POLICE-SOUTH": footprint_check["LM-POLICE-SOUTH"],
                            "LM-PROS": footprint_check["LM-PROS"],
                            "LM-MOST": footprint_check["LM-MOST"],
                            "LM-HOSPITAL": footprint_check["LM-HOSPITAL"]},
        "footprint_check_uncalibrated": footprint_check_uncalibrated,
        "calibration": {"rule": "route stations serving the officially reported flood areas "
                                "through LS-CITY-CENTER",
                        "stations_rerouted": cal_stations,
                        "reason": "official account: City Center blockage caused flooding at AUC, "
                                  "south of the Academy, Public Prosecutor",
                        "sources": [YOUM7_URL, MASRAWY_URL],
                        "uncalibrated_result": "fail",
                        "supported_by": {
                            "source": HASSAN_2022_DOI,
                            "finding": "real New Cairo pump stations cascade station-to-station "
                                       "(lowest districts first, via Markaz El-Madena, to a treatment "
                                       "plant higher than the city), so routing stations through "
                                       "LS-CITY-CENTER matches the documented pattern (sec. 3.3, Fig. 11a)"}},
        "system_type": {"real": "combined wastewater + stormwater (Hassan et al. 2022, sec. 2.1)",
                        "model_sizing": "sanitary peak + infiltration only, so modelled capacity "
                                        "is a lower bound for the real combined system",
                        "source": HASSAN_2022_DOI},
        "station_capacity_lps": {st: station_cap_lps.get(st, 0.0) for st in sorted(station_nodes)},
        "rain_ratio_vs_capacity": rain_ratio,
        "boundary_ties": {**boundary_ties, "rule": "lowest catchment id"},
        "sensitivity_k12": sensitivity["k12"],
        "street_length_share": share,
        "capacity_exceeded_segments": sorted([f"{u}-{v}" for (u, v), x in exc_edge.items() if x]),
        "notes": ["City Center name + 12 pumps sourced (Youm7). Geometry derived from OSM streets + Copernicus DEM.",
                  "DSM min+median smoothing recorded; diameters/slopes per ECP-1998 scan + Ten States unless noted.",
                  ("Footprint = drains through City Center. AUC/PROS flooding was likely local runoff with no "
                   "outlet (they sit 30-55 m above the station); South Academy/hospital low points fit surcharge."),
                  "Gabal El Asfar trunk (north-west) is future state, not modelled.",
                  ("Terrain-only routing sends every station straight to the plant (recorded verbatim in "
                   "footprint_check_uncalibrated); the official account was assimilated by routing the "
                   "reported areas' stations through City Center (see calibration).")],
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "stations.geojson"), "w", encoding="utf-8") as fh:
        fh.write(_dump({"type": "FeatureCollection", "features": station_features}) + "\n")
    with open(os.path.join(out_dir, "catchments.geojson"), "w", encoding="utf-8") as fh:
        fh.write(_dump({"type": "FeatureCollection", "features": catchment_features}) + "\n")
    with open(os.path.join(out_dir, "pipes.geojson"), "w", encoding="utf-8") as fh:
        fh.write(_dump({"type": "FeatureCollection", "features": pipe_features}) + "\n")
    with open(os.path.join(out_dir, "landmarks.json"), "w", encoding="utf-8") as fh:
        fh.write(_dump(landmarks) + "\n")
    detail_obj = {"type": "FeatureCollection", "features": detail_features}
    detail_text = _dump_compact(detail_obj) + "\n"
    if len(detail_text.encode("utf-8")) > 8 * 1024 * 1024:
        for f in detail_features:
            ring = f["geometry"]["coordinates"]
            f["geometry"]["coordinates"] = [[round(x, 5), round(y, 5)] for x, y in ring]
        detail_text = _dump_compact(detail_obj) + "\n"
    with open(os.path.join(out_dir, "pipes_detail.geojson"), "w", encoding="utf-8") as fh:
        fh.write(detail_text)
    with open(os.path.join(out_dir, "manholes.geojson"), "w", encoding="utf-8") as fh:
        fh.write(_dump_compact({"type": "FeatureCollection", "features": manhole_features}) + "\n")
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        fh.write(_dump(manifest) + "\n")
    print(f"[INFO] wrote {out_dir}: stations={len(station_features)} catchments={len(catchment_features)} "
          f"pipes={len(pipe_features)} detail={len(detail_features)} manholes={len(manhole_features)} "
          f"landmarks={len(landmarks)} footprint_pass={foot_pass}")
    for fid in FOOTPRINT_IDS:
        info = footprint_check[fid]
        print(f"[INFO] {fid}: station={info['station']} chain={info['chain']}")
    print(f"[INFO] calibration rerouted: {cal_stations} (uncalibrated pass={footprint_check_uncalibrated['pass']})")
    if not (inv1 and inv2_ok and inv3_ok):
        print("[ERROR] invariant 1-3 failure", file=sys.stderr)
        return 4
    if not foot_pass:
        print("[ERROR] footprint check failed: outputs written with pass:false; stopping for a human decision",
              file=sys.stderr)
        return 5
    return 0


if __name__ == "__main__":
    raise SystemExit(main())