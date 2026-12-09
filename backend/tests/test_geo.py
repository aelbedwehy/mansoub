"""Geometry tests (task 1.3)."""

import os

import pytest
from mansoub.geo import catchment_of, downstream_chain, haversine_m, point_in_polygon

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")

SQUARE = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]]


@pytest.fixture(autouse=True)
def _fixture_data_dir(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)


def test_point_inside_polygon():
    assert point_in_polygon(0.5, 0.5, SQUARE) is True


def test_point_outside_polygon():
    assert point_in_polygon(2.0, 0.5, SQUARE) is False


def test_point_on_vertex_counts_as_inside():
    assert point_in_polygon(0.0, 0.0, SQUARE) is True


def test_haversine_cairo_scale():
    # ~1 degree of latitude is ~111 km.
    assert 110000 < haversine_m(30.0, 31.0, 31.0, 31.0) < 112000


def test_catchment_of_each_fixture_landmark():
    assert catchment_of(30.0197, 31.5000) == "C-CITY-1"
    assert catchment_of(30.0060, 31.4300) == "C-CITY-2"
    assert catchment_of(30.0130, 31.4370) == "C-CITY-2"
    assert catchment_of(30.0230, 31.4300) == "C-NORTH-1"
    assert catchment_of(30.0300, 31.4650) == "C-NORTH-1"
    assert catchment_of(30.0500, 31.5500) == "C-EAST-1"


def test_catchment_of_open_water_returns_none():
    assert catchment_of(29.0, 31.0) is None


def test_downstream_chain_reaches_plant():
    assert downstream_chain("LS-CITY-CENTER") == ["LS-CITY-CENTER", "TP-MAIN"]
