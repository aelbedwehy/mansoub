"""Network data directory resolution tests (review fix: empty means default)."""

import os

import pytest
from mansoub import data as data_mod

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")


@pytest.fixture(autouse=True)
def _clean_warnings():
    data_mod._warned_paths.clear()
    yield
    data_mod._warned_paths.clear()


def test_empty_data_dir_means_default(monkeypatch, capsys):
    monkeypatch.setenv("MANSOUB_DATA_DIR", "data/new_cairo")
    default = data_mod.data_dir()
    data_mod._warned_paths.clear()
    capsys.readouterr()
    monkeypatch.setenv("MANSOUB_DATA_DIR", "")
    # Empty must behave exactly like the default (real data if generated, else fixture).
    assert data_mod.data_dir() == default


def test_warning_printed_once_per_path(monkeypatch, capsys):
    monkeypatch.setenv("MANSOUB_DATA_DIR", "/nonexistent-dir-for-warn-once-test")
    assert data_mod.data_dir() == FIXTURE_DIR
    assert data_mod.data_dir() == FIXTURE_DIR
    out = capsys.readouterr().out
    assert out.count("falling back to fixture") == 1


def test_dir_without_stations_geojson_is_not_valid(monkeypatch, tmp_path):
    (tmp_path / "catchments.geojson").write_text("{}")
    monkeypatch.setenv("MANSOUB_DATA_DIR", str(tmp_path))
    assert data_mod.data_dir() == FIXTURE_DIR


def test_valid_dir_is_used_without_warning(monkeypatch, capsys):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    assert data_mod.data_dir() == FIXTURE_DIR
    assert "falling back to fixture" not in capsys.readouterr().out
