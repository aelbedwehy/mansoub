# Tasks: new-cairo-network

## 1. Setup and inputs

- [ ] 1.1 Create `tools/network/`:
  - `requirements.txt` (`rasterio`, plus anything else the pipeline needs that is not already in `.venv`);
  - `README.md` (purpose, how to run, inputs, outputs, honesty labels);
  - an empty `build_network.py` with a `main()` and `argparse` (`--offline`, `--out data/new_cairo`).

  Install into `.venv` with `uv pip install --python .venv/bin/python -r tools/network/requirements.txt`.
  - Verify: `.venv/bin/python tools/network/build_network.py --help` works.
- [ ] 1.2 `fetch_streets` and `fetch_dem`, with caching in `data/raw/` (design §3.1–3.2). Elevation sampling with neighbour smoothing.
  - Verify: run both. Record in NOTES the node and edge counts and the elevation min/median/max of the street nodes. The values must be plausible for New Cairo, roughly 200–400 m.

## 2. Network derivation

- [ ] 2.1 `route_gravity` and `place_stations`, with the binary-search calibration (design §3.3–3.4). Write the unit tests on a synthetic grid.
  - Verify: the unit tests pass, and the real run gives 26–34 stations. Record the tuned `MIN_CATCHMENT_LENGTH_M`.
- [ ] 2.2 `build_catchments` and `build_force_mains`, including `TP-MAIN` placement, diameters and slopes (design §3.5–3.6). Unit tests: `downstream_id` is acyclic and the catchments partition the nodes.
  - Verify: invariants 1–2 pass on the real run.
- [ ] 2.3 `calibrate_city_center` (design §3.7), with unit tests for the 2-catchment merge and the 3-catchment failure.
  - Verify: the real run reports `footprint_check.shared_station: true`, and the `calibration` record exists, possibly empty if no merge was needed.

## 3. Gazetteer and outputs

- [ ] 3.1 `build_gazetteer` (design §3.8): the fixture ids with Nominatim coordinates, 10–20 more places with Arabic aliases, and all hospitals as critical.
  - Verify: `LM-AUC` is within 500 m of the OSM AUC campus. Print the table of landmarks with their catchments in NOTES.
- [ ] 3.2 `write_outputs`: deterministic JSON and the manifest (design §3.9).
  - Verify: two warm-cache runs give byte-identical outputs except the manifest timestamp (use `diff`), `du -sh data/new_cairo` is under 3 MB, and invariant 3 passes.

## 4. Integration

- [ ] 4.1 Add `backend/tests/test_real_network.py`: it is skipped when `data/new_cairo` is missing. It asserts that the 2 Dec replay gives `station_fault` at `LS-CITY-CENTER`, and that every landmark has a catchment or `outside_network`.
  - Verify: `MANSOUB_DATA_DIR=data/new_cairo .venv/bin/python -m pytest backend/tests -q` passes in full.
- [ ] 4.2 verify-mansoub run with the generated data and no LLM. Evidence goes in `verification/evidence/<date>-new-cairo-network/`:
  - `network.json` (head)
  - `replay.json`, showing `LS-CITY-CENTER`
  - `ops-replay-1440.png` from `/?autoplay=1`, where the map now shows real New Cairo streets, catchments and stations
  - `NOTES.md`
- [ ] 4.3 Quality gates:
  - `uvx ruff@0.17.6 check tools/network backend/tests/test_real_network.py` → 0 findings
  - full pytest
  - `npm run lint`
  - compileall
