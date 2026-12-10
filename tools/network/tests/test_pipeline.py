"""Unit tests for tools/network/build_network.py (no network access).

Synthetic grids/arrays only: routing, spread selection, depth rule,
sizing monotonicity, downstream acyclicity, footprint check, determinism.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import build_network as bn


def _line(n=25, spacing=60.0, z0=100.0, drop_per=0.0):
    nodes = list(range(n))
    neighbors = {i: [] for i in nodes}
    lengths = {}
    ground = {}
    for i in nodes:
        ground[i] = z0 - drop_per * i
        if i > 0:
            neighbors[i].append(i - 1)
            neighbors[i - 1].append(i)
            lengths[(i - 1, i)] = spacing
    for k, v in neighbors.items():
        neighbors[k] = sorted(v)
    return nodes, neighbors, lengths, ground


def test_steepest_descent_successor_and_sink():
    nodes, neighbors, lengths, ground = _line(n=4, drop_per=1.0)
    succ = bn.route_successors(nodes, neighbors, ground, lengths)
    assert succ == {0: 1, 1: 2, 2: 3, 3: None}


def test_steepest_slope_prefers_steeper_over_closer_drop():
    # 0 links to 1 (drop 1 over 60m) and to 2 (drop 2 over 200m): slope wins.
    nodes = [0, 1, 2]
    neighbors = {0: [1, 2], 1: [0], 2: [0]}
    lengths = {(0, 1): 60.0, (0, 2): 200.0}
    ground = {0: 100.0, 1: 99.0, 2: 98.0}
    succ = bn.route_successors(nodes, neighbors, ground, lengths)
    assert succ[0] == 1
    assert succ[1] is None or succ[2] is None


def test_tie_break_lowest_id():
    nodes = [5, 6, 7]
    neighbors = {5: [6, 7], 6: [5], 7: [5]}
    lengths = {(5, 6): 60.0, (5, 7): 60.0}
    ground = {5: 100.0, 6: 99.0, 7: 99.0}
    succ = bn.route_successors(nodes, neighbors, ground, lengths)
    assert succ[5] == 6


def test_manning_smin_matches_research_table():
    assert bn.manning_smin(0.20) == abs(bn.manning_smin(0.20))
    assert abs(bn.manning_smin(0.20) - 0.0042) < 0.0003
    assert abs(bn.manning_smin(0.60) - 0.0010) < 0.0002
    # Above 700 mm the design velocity is 1.0 m/s, not 0.75.
    assert abs(bn.manning_smin(1.50) - 0.00051) < 0.00005
    assert bn.manning_smin(0.80) > bn.manning_smin(0.60)


def test_peak_factor_harmon():
    assert abs(bn.peak_factor(1160.5) - (1 + 14 / (4 + 34.07))) < 0.02
    assert bn.peak_factor(0.01) > bn.peak_factor(100.0) > 1.0


def test_sewage_q_scales_with_area():
    small = bn.sewage_q(1000.0, 500.0)
    big = bn.sewage_q(100000.0, 5000.0)
    assert small > 0
    assert big > small * 10


def test_force_main_diameter_from_peak_flow():
    assert bn.force_main_diameter_q(0.05) == 200
    assert bn.force_main_diameter_q(0.32) == 500
    assert bn.force_main_diameter_q(5.0) == 1500


def test_size_edge_minimum_diameter_and_slope_floor():
    D, S, _Qcap, exceeded = bn.size_edge(0.005, 0.0001)
    assert D == 0.20
    assert not exceeded
    assert S >= bn.manning_smin(D)


def test_greedy_spread_forced_city_and_separation():
    cands = [10, 20, 30, 40]
    contrib = {10: 9000.0, 20: 8000.0, 30: 7000.0, 40: 100.0}
    ordered = sorted(cands, key=lambda s: (-contrib[s], s))
    def dist(a, b):
        return abs(a - b) * 100.0

    sel = bn.greedy_spread(ordered, dist, 3, forced=[99], min_sep=1500.0)
    assert sel[0] == 99
    assert len(sel) == 3
    assert 10 in sel


def test_invert_walk_flags_deep_segment():
    nodes, _neighbors, lengths, ground = _line(n=25, spacing=60.0, z0=100.0, drop_per=0.0)
    # Forced chain with a hand-set 1% design slope: depth grows 0.6 m/segment.
    succ = {i: (i + 1 if i < 24 else None) for i in nodes}
    order = bn.topo_order(nodes, succ)
    S_edge = {(i, i + 1): 0.01 for i in range(24)}
    _iu, _idn, _dep, exceed = bn.invert_pass(nodes, order, succ, lengths, ground, S_edge, set())
    assert exceed is not None
    # Depth grows downstream: 1.0 + 0.6*k exceeds 6 m from node 9 on.
    assert exceed >= 9
    # A station at the exceed node is exempt.
    _iu, _idn, _dep, exceed2 = bn.invert_pass(nodes, order, succ, lengths, ground, S_edge, {exceed})
    assert exceed2 is None or exceed2 != exceed


def test_diameter_never_decreases_downstream():
    # Tree: leaves 0,1 -> 2 -> 3 (sink). Areas accumulate downstream.
    nodes = [0, 1, 2, 3]
    neighbors = {0: [2], 1: [2], 2: [0, 1, 3], 3: [2]}
    lengths = {(0, 2): 60.0, (1, 2): 60.0, (2, 3): 60.0}
    ground = {0: 102.0, 1: 102.0, 2: 100.0, 3: 98.0}
    succ = bn.route_successors(nodes, neighbors, ground, lengths)
    assert succ == {0: 2, 1: 2, 2: 3, 3: None}
    order = bn.topo_order(nodes, succ)
    areas = {0: 20000.0, 1: 20000.0, 2: 1000.0, 3: 1000.0}
    area_up, _len_up, len_total, _ = bn.upstream_stats(nodes, succ, lengths, areas)
    D_edge, S_edge, _Q, _Qc, _exc = bn.size_network(nodes, order, succ, lengths, ground, area_up, len_total)
    assert D_edge[(2, 3)] >= D_edge[(0, 2)]
    assert D_edge[(2, 3)] >= D_edge[(1, 2)]
    for (u, v), D in D_edge.items():
        assert S_edge[(u, v)] >= bn.manning_smin(D) - 1e-12


def test_slope_ge_minimum_on_line():
    nodes, _neighbors, lengths, ground = _line(n=6, drop_per=0.5)
    succ = {i: (i + 1 if i < 5 else None) for i in nodes}
    order = bn.topo_order(nodes, succ)
    areas = {n: 3000.0 for n in nodes}
    area_up, _len_up, len_total, _ = bn.upstream_stats(nodes, succ, lengths, areas)
    D_edge, S_edge, _Q, _Qc, _exc = bn.size_network(nodes, order, succ, lengths, ground, area_up, len_total)
    for edge, D in D_edge.items():
        assert S_edge[edge] >= bn.manning_smin(D) - 1e-12


def test_downstream_chain_acyclic_and_reaches_plant():
    station_nodes = {"LS-A": 1, "LS-B": 2}
    edge_list = [(1, 2, 100.0), (2, 3, 100.0)]
    und = bn._undirected_weighted(edge_list, bn._lengths_from_edges(edge_list))
    dist = bn._single_source(und, 3)
    down = bn.compute_downstream(station_nodes, edge_list, dist, 3)
    for st in station_nodes:
        chain = bn.downstream_chain(st, down)
        assert chain[-1] == "TP-MAIN" or down.get(chain[-1]) == "TP-MAIN"
        assert len(set(chain)) == len(chain)


def test_footprint_upstream_direct_and_via_chain():
    down = {"LS-A": "LS-CITY-CENTER", "LS-CITY-CENTER": "TP-MAIN"}
    chains = {"LS-A": bn.downstream_chain("LS-A", down)}
    assert bn.footprint_upstream("LS-A", chains, "LS-CITY-CENTER") is True
    assert bn.footprint_upstream("LS-CITY-CENTER", chains, "LS-CITY-CENTER") is True
    assert bn.footprint_upstream("LS-B", {"LS-B": ["LS-B", "TP-MAIN"]}, "LS-CITY-CENTER") is False


def test_assign_partition_no_overlaps_and_deterministic():
    from shapely.geometry import box

    polys = {
        "C-B": box(5, 0, 15, 10),  # overlaps C-A over x in [5, 10]
        "C-A": box(0, 0, 10, 10),
        "C-C": box(20, 0, 30, 10),  # disjoint
    }
    once = bn.assign_partition(polys)
    twice = bn.assign_partition(polys)
    assert set(once) == {"C-A", "C-B", "C-C"}
    for k in once:
        assert once[k].equals_exact(twice[k], 0.0)
    keys = sorted(once)
    worst = 0.0
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            worst = max(worst, once[a].intersection(once[b]).area)
    assert worst < 1.0  # square metres: no area overlaps
    # Coverage is preserved: union area unchanged (up to float noise).
    from shapely.ops import unary_union
    before = unary_union(list(polys.values())).area
    after = unary_union(list(once.values())).area
    assert abs(before - after) < 1.0
    # Overlapping point goes to the lowest id.
    from shapely.geometry import Point
    assert once["C-A"].covers(Point(7, 5))


def test_deterministic_routing_and_sizing():
    nodes, neighbors, lengths, ground = _line(n=8, drop_per=0.7)
    first = bn.route_successors(nodes, neighbors, ground, lengths)
    second = bn.route_successors(nodes, neighbors, ground, lengths)
    assert first == second
    assign1 = bn.compute_assignment(nodes, first)
    assign2 = bn.compute_assignment(nodes, second)
    assert assign1 == assign2
    order = bn.topo_order(nodes, first)
    areas = {n: 1500.0 for n in nodes}
    area_up, _len_up, len_total, _ = bn.upstream_stats(nodes, first, lengths, areas)
    out1 = bn.size_network(nodes, order, first, lengths, ground, area_up, len_total)
    out2 = bn.size_network(nodes, order, second, lengths, ground, area_up, len_total)
    assert out1[0] == out2[0]
