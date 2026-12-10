"""The district pump cascade read from Hassan et al. 2022 (Fig. 11a) is well formed
and agrees with the generated network on the one flood area it names."""

import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CASCADE = os.path.join(ROOT, "data", "sources", "hassan2022_cascade.json")
MANIFEST = os.path.join(ROOT, "data", "new_cairo", "manifest.json")


def _cascade():
    with open(CASCADE, encoding="utf-8") as fh:
        return json.load(fh)


def _upstream(edges, node):
    parents = {}
    for e in edges:
        parents.setdefault(e["to"], []).append(e["from"])
    seen, stack = set(), [node]
    while stack:
        for p in parents.get(stack.pop(), []):
            if p not in seen:
                seen.add(p)
                stack.append(p)
    return seen


def test_cascade_is_well_formed_and_acyclic():
    data = _cascade()
    ids = set(data["districts"])
    assert data["provenance"] == "sourced" and data["source"].startswith("https://doi.org/")
    for e in data["edges"]:
        assert e["from"] in ids and e["to"] in ids
    for node in ids:
        assert node not in _upstream(data["edges"], node)


def test_south_of_academy_drains_through_city_center_in_source():
    data = _cascade()
    assert "g_academya_raesya" in _upstream(data["edges"], "markaz_madena")


@pytest.mark.skipif(not os.path.isfile(MANIFEST), reason="real network not generated")
def test_generated_network_agrees_with_source_for_south_of_academy():
    with open(MANIFEST, encoding="utf-8") as fh:
        manifest = json.load(fh)
    chain = manifest["footprint_check"]["LM-POLICE-SOUTH"]
    chain = chain.get("chain", chain) if isinstance(chain, dict) else chain
    assert "LS-CITY-CENTER" in chain
