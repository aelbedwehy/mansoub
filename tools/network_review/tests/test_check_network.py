"""Self-test for check_network.py on a tiny synthetic dataset (no network access)."""
import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "check_network", Path(__file__).resolve().parents[1] / "check_network.py")
cn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cn)

SRC = {"provenance": "derived", "source": "synthetic"}


def _pt(fid, lon, lat, **p):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"id": fid, **SRC, **p}}


def _box(fid, x0, y0, x1, y1, **p):
    ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
    return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": {"id": fid, **SRC, **p}}


def _pipe(u, v, a, b, d, s, depth, flow):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [a, b]},
            "properties": {"id": f"P-{u}-{v}", "from_node": u, "to_node": v, "diameter_mm": d,
                           "slope": s, "depth_m": depth, "flow_lps": flow, "kind": "gravity", **SRC}}


def _fc(features):
    return {"type": "FeatureCollection", "features": features}


def make_dataset(tmp_path):
    """Two lift stations in a 0.1 x 0.05 deg box (~48 km2): target 5.8 -> band 3.5-11.6.

    To reach a passing count we add 4 more stations chained into LS-CITY-CENTER.
    """
    cc = _pt("LS-CITY-CENTER", 31.45, 30.02, kind="lift_station", pumps=12, downstream_id="TP-MAIN",
             provenance="sourced", source="https://example.org/youm7")
    east = _pt("LS-D01", 31.49, 30.02, kind="lift_station", pumps=6, downstream_id="LS-CITY-CENTER")
    extra = [_pt(f"LS-X0{i}", 31.47, 30.03 + i * 0.001, kind="lift_station", pumps=2,
                 downstream_id="LS-D01") for i in range(1, 5)]
    tp = _pt("TP-MAIN", 31.40, 30.00, kind="treatment_plant", pumps=None, downstream_id=None)
    stations = [cc, east, *extra, tp]
    catchments = [_box("C-CITY-CENTER", 31.40, 30.00, 31.45, 30.05, station_id="LS-CITY-CENTER"),
                  _box("C-D01", 31.45, 30.00, 31.50, 30.05, station_id="LS-D01")]
    landmarks = [
        {"id": "LM-AUC", "lat": 30.02, "lon": 31.48, **SRC},
        {"id": "LM-POLICE-SOUTH", "lat": 30.02, "lon": 31.42, **SRC},
        {"id": "LM-PROS", "lat": 30.04, "lon": 31.49, **SRC},
        {"id": "LM-MOST", "lat": 30.01, "lon": 31.47, **SRC},
        {"id": "LM-HOSPITAL", "lat": 30.01, "lon": 31.43, **SRC},
        {"id": "LM-FAR", "lat": 31.0, "lon": 32.0, "outside_network": True, **SRC},
    ]
    # Chain a -> b -> c -> station node (31.45, 30.02); 50-80 m segments.
    a, b, c, s = [31.4485, 30.02], [31.4490, 30.02], [31.4495, 30.02], [31.45, 30.02]
    detail = [_pipe("1", "2", a, b, 200, 0.005, 1.2, 10.0),
              _pipe("2", "3", b, c, 250, 0.004, 2.0, 15.0),
              _pipe("3", "4", c, s, 250, 0.004, 2.5, 3000.0)]  # 3 m3/s terminal vs ~1.8 m3/s avg
    manholes = [_pt("M-1", *a, depth_m=1.2, ground_m=275.0), _pt("M-2", *b, depth_m=2.0), _pt("M-3", *c, depth_m=2.5),
                _pt("M-4", *s, depth_m=7.5, ground_m=270.0)]  # station manhole: exempt from the 6 m rule
    manifest = {"inputs": {"study_area_km2": 48.0}, "footprint_check": {"pass": True}}
    files = {"stations.geojson": _fc(stations), "catchments.geojson": _fc(catchments),
             "pipes.geojson": _fc([]), "landmarks.json": landmarks, "manifest.json": manifest,
             "pipes_detail.geojson": _fc(detail), "manholes.geojson": _fc(manholes)}
    for name, obj in files.items():
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    return tmp_path


def _rows(tmp_path):
    return {r[0]: r for r in cn.run_checks(cn.load(tmp_path))}


def test_missing_output_exits_2(tmp_path, capsys):
    assert cn.main(["--data-dir", str(tmp_path)]) == 2
    assert "no generator output yet" in capsys.readouterr().out


def test_good_dataset_passes(tmp_path):
    make_dataset(tmp_path)
    assert cn.main(["--data-dir", str(tmp_path)]) == 0
    rows = _rows(tmp_path)
    assert rows["M05"][2] is True
    assert rows["M10"][2] is True  # 7.5 m at the station is exempt
    assert "CC ground 270 m" in rows["I03"][4]


def test_cycle_fails(tmp_path):
    make_dataset(tmp_path)
    st = json.loads((tmp_path / "stations.geojson").read_text())
    for f in st["features"]:
        if f["properties"]["id"] == "LS-CITY-CENTER":
            f["properties"]["downstream_id"] = "LS-D01"
    (tmp_path / "stations.geojson").write_text(json.dumps(st))
    rows = _rows(tmp_path)
    assert rows["M03"][2] is False
    assert cn.main(["--data-dir", str(tmp_path)]) == 1


def test_footprint_fails_when_auc_downstream(tmp_path):
    make_dataset(tmp_path)
    st = json.loads((tmp_path / "stations.geojson").read_text())
    for f in st["features"]:
        if f["properties"]["id"] == "LS-D01":
            f["properties"]["downstream_id"] = "TP-MAIN"
    (tmp_path / "stations.geojson").write_text(json.dumps(st))
    assert _rows(tmp_path)["M05"][2] is False


def test_diameter_decrease_slope_and_depth_fail(tmp_path):
    make_dataset(tmp_path)
    det = json.loads((tmp_path / "pipes_detail.geojson").read_text())
    det["features"][1]["properties"]["diameter_mm"] = 150  # 200 -> 150 -> 250
    det["features"][0]["properties"]["slope"] = 0.001  # below 0.4 % for 200 mm
    (tmp_path / "pipes_detail.geojson").write_text(json.dumps(det))
    mh = json.loads((tmp_path / "manholes.geojson").read_text())
    mh["features"][1]["properties"]["depth_m"] = 6.4
    (tmp_path / "manholes.geojson").write_text(json.dumps(mh))
    rows = _rows(tmp_path)
    assert rows["M08"][2] is False
    assert rows["M09"][2] is False
    assert rows["M10"][2] is False


def test_smin_matches_ten_states():
    assert cn.smin_ten_states(200) == 0.0040
    assert abs(cn.smin_ten_states(375) - 0.0015) < 1e-12
    assert 0.0004 < cn.smin_ten_states(1500) < 0.0006
