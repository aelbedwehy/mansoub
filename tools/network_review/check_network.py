"""Read-only engineering checker for the generated New Cairo network.

Loads data/new_cairo/*.geojson, landmarks.json and manifest.json, runs the
checks from docs/15-network-engineering-review.md section 4, prints a table.

Exit codes: 0 all must-pass checks pass, 1 a must-pass check failed,
2 no generator output yet.

Usage: .venv/bin/python tools/network_review/check_network.py [--data-dir DIR]
"""
import argparse
import json
import math
import sys
from itertools import pairwise
from pathlib import Path

import shapely
from shapely.geometry import Point, shape

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "data" / "new_cairo"
CITY = "LS-CITY-CENTER"
FOOTPRINT = ["LM-AUC", "LM-POLICE-SOUTH", "LM-PROS"]
REPORT_ONLY = ["LM-MOST", "LM-HOSPITAL"]
PROVENANCE = {"sourced", "derived", "assumed", "calibrated"}  # calibrated: re-routed to match the official account (disclosed)
MANNING_N = 0.013
MAX_DEPTH_M = 6.0
MIN_COVER_M = 1.0
DEPTH_TOL_M = 0.05
SLOPE_TOL = 0.02  # generator rounds slopes to 5 decimals
STATION_SNAP_M = 5.0
CITY_FLOW_M3_DAY = 325_000.0  # Khattab 300-350k m3/day (docs/11)
CITY_AREA_KM2 = 250.0  # Hassan et al. 2022 (docs/11)
CITY_STATIONS = 30.0  # ministry, ~30 stations (docs/11)
MAX_TOTAL_BYTES = 3 * 1024 * 1024  # spec: data/new_cairo under 3 MB
# Ten States Standards 2014 s.33.41 minimum slopes (m/m) for D <= 1050 mm.
TEN_STATES_SMIN = [(200, 0.0040), (250, 0.0028), (300, 0.0022), (375, 0.0015), (450, 0.0012),
                   (525, 0.0010), (600, 0.0008), (675, 0.00067), (750, 0.00058), (825, 0.00052),
                   (900, 0.00046), (975, 0.00041), (1050, 0.00037)]
LAT0 = 30.03
KX = 111_320.0 * math.cos(math.radians(LAT0))
KY = 110_574.0


def smin_ten_states(d_mm):
    """Min slope: Ten States table (linear in D), Manning v_full 0.9 m/s above 1050 mm."""
    if d_mm > 1050:
        r = d_mm / 1000.0 / 4.0
        return (0.9 * MANNING_N / r ** (2.0 / 3.0)) ** 2
    pts = TEN_STATES_SMIN
    if d_mm <= pts[0][0]:
        return pts[0][1]
    for (d0, s0), (d1, s1) in pairwise(pts):
        if d_mm <= d1:
            return s0 + (s1 - s0) * (d_mm - d0) / (d1 - d0)
    return pts[-1][1]


def qcap_two_thirds(d_m, s):
    """Manning capacity (m3/s) of a circular pipe flowing 2/3 full."""
    th = 2.0 * math.acos(1.0 - 2.0 * (2.0 / 3.0))
    a = d_m * d_m / 8.0 * (th - math.sin(th))
    r = a / (d_m * th / 2.0)
    return a * r ** (2.0 / 3.0) * math.sqrt(max(s, 0.0)) / MANNING_N


def to_metres(geom):
    return shapely.transform(geom, lambda c: c * [KX, KY])


def dist_m(lon0, lat0, lon1, lat1):
    return math.hypot((lon1 - lon0) * KX, (lat1 - lat0) * KY)


def load(data_dir):
    """Return dict of parsed files, or None when the generator has not run yet."""
    d = Path(data_dir)
    if not (d / "stations.geojson").is_file():
        return None

    def read(name):
        p = d / name
        if not p.is_file():
            return None
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)

    data = {name: read(name) for name in ["stations.geojson", "catchments.geojson", "pipes.geojson",
                                         "landmarks.json", "manifest.json", "pipes_detail.geojson",
                                         "manholes.geojson"]}
    data["_sizes"] = {p.name: p.stat().st_size for p in d.iterdir() if p.is_file()}
    return data


def feats(data, name):
    obj = data.get(name)
    return obj.get("features", []) if obj else []


def chain_of(start, downstream, limit=200):
    """Follow downstream_id from start. Returns (chain, ok) where ok means no cycle."""
    chain, cur = [], start
    while cur is not None and len(chain) < limit:
        if cur in chain:
            return chain, False
        chain.append(cur)
        cur = downstream.get(cur)
    return chain, cur is None


def run_checks(data):
    """Return list of (code, level, ok, name, detail). level M=must, A=advisory, I=info; ok None=skipped."""
    out = []

    def add(code, level, ok, name, detail):
        out.append((code, level, ok, name, detail))

    stations = {f["properties"]["id"]: f for f in feats(data, "stations.geojson")}
    props = {k: v["properties"] for k, v in stations.items()}
    lifts = [k for k, p in props.items() if p.get("kind") == "lift_station"]
    plants = {k for k, p in props.items() if p.get("kind") == "treatment_plant"}
    downstream = {k: p.get("downstream_id") for k, p in props.items()}
    catch = [(f["properties"], shape(f["geometry"])) for f in feats(data, "catchments.geojson")]
    landmarks = data.get("landmarks.json") or []
    manifest = data.get("manifest.json") or {}

    missing = [n for n in ["catchments.geojson", "pipes.geojson", "landmarks.json", "manifest.json"]
               if data.get(n) is None]
    add("M01", "M", not missing, "contract files present", "missing: " + ", ".join(missing) if missing else "all 5")

    bad = sorted({p.get("station_id") for p, _ in catch} - set(props))
    add("M02", "M", bool(catch) and not bad, "catchment station_id exists",
        f"{len(catch)} catchments; unknown: {bad[:5]}")

    broken = []
    for s in lifts:
        chain, ok = chain_of(s, downstream)
        if not ok or chain[-1] not in plants:
            broken.append(f"{s}->{'/'.join(chain[-3:])}")
    dangling = sorted({v for v in downstream.values() if v and v not in props})
    add("M03", "M", bool(lifts) and not broken and not dangling and bool(plants),
        "downstream_id acyclic, ends at a plant", f"{len(lifts)} lift stations; broken {broken[:3]}; dangling {dangling[:3]}")

    station_of_lm, multi = {}, []
    for lm in landmarks:
        pt = Point(lm["lon"], lm["lat"])
        hits = [p["id"] for p, g in catch if g.covers(pt)]
        ties = (manifest.get("boundary_ties") or {}) if isinstance(manifest, dict) else {}
        if len(hits) > 1 and lm["id"] in ties:
            hits = [min(hits)]  # documented deterministic tie-break (manifest.boundary_ties)
        if len(hits) == 1:
            station_of_lm[lm["id"]] = next(p["station_id"] for p, _ in catch if p["id"] == hits[0])
        elif len(hits) > 1 or not lm.get("outside_network"):
            multi.append(f"{lm['id']}:{len(hits)}")
    add("M04", "M", bool(landmarks) and not multi, "landmark in exactly 1 catchment or outside_network",
        f"{len(landmarks)} landmarks; bad {multi[:5]}")

    foot = {}
    for lid in FOOTPRINT + REPORT_ONLY:
        st = station_of_lm.get(lid)
        chain, _ = chain_of(st, downstream) if st else ([], True)
        foot[lid] = (st, CITY in chain)
    fails = [lid for lid in FOOTPRINT if not foot[lid][1]]
    add("M05", "M", CITY in props and not fails, "footprint upstream of LS-CITY-CENTER",
        "; ".join(f"{lid}={foot[lid][0]}{'(up)' if foot[lid][1] else ''}" for lid in FOOTPRINT))
    add("I01", "I", None, "single-source reports (info)",
        "; ".join(f"{lid}={foot[lid][0]}{' upstream' if foot[lid][1] else ' NOT upstream'}" for lid in REPORT_ONLY))
    below = sorted(s for s in lifts if s != CITY and CITY in chain_of(s, downstream)[0])
    downs = [s for s in chain_of(CITY, downstream)[0][1:]] if CITY in props else []
    add("I02", "I", None, "stations upstream / downstream of City Center",
        f"upstream {below}; downstream {downs}")
    _head_check(data, props, landmarks, add)
    mf = (manifest.get("footprint_check") or {}).get("pass")
    if mf is not None:
        add("A01", "A", bool(mf) == (CITY in props and not fails), "manifest footprint agrees with recompute",
            f"manifest pass={mf}")

    cc = props.get(CITY, {})
    add("M06", "M", cc.get("pumps") == 12 and cc.get("provenance") == "sourced" and bool(cc.get("source")),
        "City Center: 12 pumps, sourced", f"pumps={cc.get('pumps')} provenance={cc.get('provenance')}")

    area_km2 = (manifest.get("inputs") or {}).get("study_area_km2")
    if not area_km2 and catch:
        area_km2 = to_metres(shapely.union_all([g for _, g in catch])).area / 1e6
    target = CITY_STATIONS * (area_km2 or 0.0) / CITY_AREA_KM2
    n = len(lifts)
    add("M07", "M", target > 0 and 0.6 * target <= n <= 2.0 * target, "station count vs area-scaled target",
        f"{n} lift stations; target {target:.1f} (band {0.6 * target:.1f}-{2.0 * target:.1f}) for {area_km2 or 0:.1f} km2")
    add("A02", "A", target > 0 and 0.8 * target <= n <= 1.4 * target, "station count tight band",
        f"band {0.8 * target:.1f}-{1.4 * target:.1f}")

    _detail_checks(data, props, add)
    _flow_check(data, catch, manifest, add)

    sizes = data.get("_sizes", {})
    total = sum(sizes.values())
    contract = sum(sizes.get(n, 0) for n in ["stations.geojson", "catchments.geojson", "pipes.geojson",
                                             "landmarks.json", "manifest.json"])
    detail_ok = sizes.get("pipes_detail.geojson", 0) <= 8 * 1048576 and sizes.get("manholes.geojson", 0) <= 3 * 1048576
    add("M12", "M", contract <= MAX_TOTAL_BYTES and detail_ok,
        "core <= 3 MB; pipes_detail <= 8 MB; manholes <= 3 MB (spec, revised)",
        f"total {total / 1048576:.2f} MB; contract files {contract / 1048576:.2f} MB; "
        + ", ".join(f"{k} {v / 1048576:.2f}" for k, v in sorted(sizes.items())))

    badp = []
    for name in ["stations.geojson", "catchments.geojson", "pipes.geojson", "pipes_detail.geojson",
                 "manholes.geojson"]:
        for f in feats(data, name):
            p = f["properties"]
            if p.get("provenance") not in PROVENANCE or not p.get("source"):
                badp.append(p.get("id"))
    for lm in landmarks:
        if lm.get("provenance") not in PROVENANCE or not lm.get("source"):
            badp.append(lm.get("id"))
    add("M13", "M", not badp, "provenance + source on every record", f"bad: {badp[:5]} ({len(badp)})")
    return out


def _head_check(data, props, landmarks, add):
    """Ground at each flood landmark minus ground at City Center (nearest manhole).

    A blocked station surcharges its lowest manholes first; points far above it
    cannot flood by backflow alone (review section 2, item 1).
    """
    holes = [(f["geometry"]["coordinates"], f["properties"].get("ground_m")) for f in feats(data, "manholes.geojson")
             if f["properties"].get("ground_m") is not None]
    cc = (data.get("stations.geojson") or {}).get("features", [])
    cc = next((f["geometry"]["coordinates"] for f in cc if f["properties"]["id"] == CITY), None)
    if not holes or cc is None:
        add("I03", "I", None, "flood point height above City Center", "SKIP: no manholes ground_m")
        return

    def ground(x, y):
        return min(holes, key=lambda h: dist_m(x, y, *h[0]))[1]

    z0 = ground(*cc)
    by_id = {lm["id"]: lm for lm in landmarks}
    parts = [f"{lid} {ground(by_id[lid]['lon'], by_id[lid]['lat']) - z0:+.0f} m"
             for lid in FOOTPRINT + REPORT_ONLY if lid in by_id]
    add("I03", "I", None, "flood point height above City Center", f"CC ground {z0:.0f} m; " + "; ".join(parts))


def _detail_checks(data, props, add):
    pipes = [f for f in feats(data, "pipes_detail.geojson")
             if f["properties"].get("kind", "gravity") == "gravity" and not f["properties"].get("pumped_spill")]
    if not pipes:
        for code, name in [("M08", "diameters non-decreasing downstream"), ("M09", "min slope for diameter"),
                           ("M10", "depth <= 6 m except at stations")]:
            add(code, "M", None, name, "SKIP: no pipes_detail.geojson")
        return
    spts = stations_xy(data)
    node_xy, out_d = {}, {}
    for f in pipes:
        p, c = f["properties"], f["geometry"]["coordinates"]
        node_xy.setdefault(p["from_node"], c[0])
        node_xy.setdefault(p["to_node"], c[-1])
        out_d.setdefault(p["from_node"], []).append(p["diameter_mm"])
    station_nodes = {n for n, (x, y) in node_xy.items()
                     if any(dist_m(x, y, sx, sy) <= STATION_SNAP_M for sx, sy in spts)}

    dec = [p["id"] for p in (f["properties"] for f in pipes)
           if p["to_node"] not in station_nodes and any(d < p["diameter_mm"] for d in out_d.get(p["to_node"], []))]
    add("M08", "M", not dec, "diameters non-decreasing downstream", f"{len(dec)} decreases of {len(pipes)}; e.g. {dec[:3]}")

    ok = sum(1 for f in pipes
             if f["properties"]["slope"] >= smin_ten_states(f["properties"]["diameter_mm"]) * (1 - SLOPE_TOL))
    share = ok / len(pipes)
    add("M09", "M", share >= 0.95, "min slope for diameter (Ten States)", f"{share:.1%} of {len(pipes)} meet it (need >= 95%)")

    holes = feats(data, "manholes.geojson")
    if holes:
        depths = [(f["properties"]["depth_m"], f["geometry"]["coordinates"]) for f in holes]
    else:
        depths = [(f["properties"].get("depth_m", 0.0), f["geometry"]["coordinates"][0]) for f in pipes]
    plain = sorted(d for d, (x, y) in depths if not any(dist_m(x, y, sx, sy) <= STATION_SNAP_M for sx, sy in spts))
    if plain:
        q = lambda f: plain[min(len(plain) - 1, int(f * len(plain)))]
        too_deep = sum(1 for d in plain if d > MAX_DEPTH_M + DEPTH_TOL_M)
        add("M10", "M", too_deep == 0, "depth <= 6 m except at stations",
            f"p50 {q(0.5):.2f} p90 {q(0.9):.2f} max {plain[-1]:.2f} m; {too_deep} deeper than 6 m")
        shallow = sum(1 for d in plain if d < MIN_COVER_M - DEPTH_TOL_M)
        add("A03", "A", shallow == 0 and 1.5 <= q(0.5) <= 4.5, "depth p50 1.5-4.5 m, none under 1 m cover",
            f"{shallow} under 1 m")

    over = 0
    for f in pipes:
        p = f["properties"]
        if "flow_lps" in p and p["flow_lps"] / 1000.0 > qcap_two_thirds(p["diameter_mm"] / 1000.0, p["slope"]) * 1.01:
            over += 1
    add("A04", "A", over <= 0.05 * len(pipes), "flow <= capacity at 2/3 full", f"{over} of {len(pipes)} over capacity")

    longest = {}
    for f in pipes:
        p = f["properties"]
        c = f["geometry"]["coordinates"]
        L = sum(dist_m(*a, *b) for a, b in pairwise(c))
        lim = 120.0 if p["diameter_mm"] <= 375 else 150.0
        if L > lim:
            longest[p["id"]] = round(L)
    add("A05", "A", not longest, "manhole spacing <= 120/150 m (Ten States)", f"{len(longest)} too long")


def stations_xy(data):
    return [tuple(f["geometry"]["coordinates"][:2]) for f in feats(data, "stations.geojson")
            if f["properties"].get("kind") == "lift_station"]


def _flow_check(data, catch, manifest, add):
    """Design inflow to stations vs the area-scaled share of the citywide dry flow."""
    pipes = [f["properties"] for f in feats(data, "pipes_detail.geojson")
             if f["properties"].get("kind", "gravity") == "gravity" and "flow_lps" in f["properties"]]
    q_lps, basis = None, ""
    if pipes:
        froms = {p["from_node"] for p in pipes}
        q_lps = sum(p["flow_lps"] for p in pipes if p["to_node"] not in froms)
        basis = "sum of terminal gravity flows (pipes_detail)"
    elif manifest.get("station_capacity_lps"):
        q_lps = sum(manifest["station_capacity_lps"].values())
        basis = "sum of manifest station_capacity_lps"
    if q_lps is None or not catch:
        add("M11", "M", None, "design flow at TP-MAIN vs city share", "SKIP: no flow data")
        return
    area = to_metres(shapely.union_all([g for _, g in catch])).area / 1e6
    q_avg = CITY_FLOW_M3_DAY / 86400.0 * area / CITY_AREA_KM2 * 1000.0
    ratio = q_lps / q_avg if q_avg else float("inf")
    add("M11", "M", 0.8 <= ratio <= 10.0, "design flow at TP-MAIN vs city share (0.8-10x)",
        f"{q_lps / 1000:.2f} m3/s vs avg dry {q_avg / 1000:.2f} m3/s for {area:.1f} km2 = {ratio:.1f}x ({basis})")
    add("A06", "A", 1.2 <= ratio <= 4.0, "sanitary-peak band 1.2-4x", "above 4x = rain-dominated sizing")


def print_table(rows):
    print(f"{'result':6} {'lvl':3} {'code':4}  {'check':48} detail")
    for code, level, ok, name, detail in rows:
        res = "SKIP" if ok is None and level != "I" else ("INFO" if ok is None else ("PASS" if ok else "FAIL"))
        print(f"{res:6} {level:3} {code:4}  {name[:48]:48} {detail}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", default=str(DEFAULT_DIR))
    args = ap.parse_args(argv)
    data = load(args.data_dir)
    if data is None:
        print(f"no generator output yet ({args.data_dir})")
        return 2
    rows = run_checks(data)
    print_table(rows)
    failed = [r[0] for r in rows if r[1] == "M" and r[2] is False]
    print(f"\nmust-pass failures: {', '.join(failed) if failed else 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
