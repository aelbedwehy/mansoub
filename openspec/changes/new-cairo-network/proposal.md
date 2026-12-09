# Proposal: new-cairo-network

## Why

New Cairo's real sewer and drainage network is not public. Today the diagnosis runs on a 4-rectangle test fixture. A judge looking at that map sees a toy.

We need a **plausible, defensible** network for the Fifth Settlement. It must be derived from open data, using a method we can explain, and calibrated to the facts we do have:
- about 30 lift stations;
- the City Center station;
- the 3 areas that flooded when that station was blocked, which both outlets confirm.

With that network we can say "derived from OpenStreetMap streets + Copernicus terrain, calibrated to the 2 Dec reports", instead of "drawn by hand".

## What Changes

- **Offline generator** `tools/network/build_network.py` with its own `tools/network/requirements.txt`. It runs once on a developer machine and writes `data/new_cairo/` following [docs/12-data-contract.md](../../../docs/12-data-contract.md). The steps:
  1. **Streets:** download the OSM street graph for the study area (osmnx).
  2. **Terrain:** download the Copernicus GLO-30 DEM tile (keyless, AWS open data) and sample an elevation at every street node.
  3. **Gravity sewers:** route them along the streets by steepest descent on street-node elevations. Sewers follow streets, as in standard practice.
  4. **Lift stations:** place them where gravity flow terminates, at sinks and terrain low points. The station count is calibrated to the sourced figure of about 30.
  5. **Catchments:** build each one as the service area of a station (the street nodes draining to it, turned into a polygon).
  6. **Force mains:** connect stations toward the New Cairo treatment plant.
  7. **Pipe sizes:** apply diameter and slope rules from published design parameters (the values come from the research doc).
  8. **City Center station:** identify it as the derived station whose catchment contains the confirmed flood footprint. This is the calibration rule in the contract, and it is recorded in `manifest.json`.
  9. **Gazetteer:** build `landmarks.json` from OSM/Nominatim, with Arabic aliases. It keeps the fixture ids (`LM-AUC`, `LM-POLICE-SOUTH`, `LM-PROS`, `LM-MOST`, `LM-HOSPITAL`) and adds 10–20 more well-known places and every hospital in the area (`critical: true`).
- **Generated data committed** under `data/new_cairo/`: stations, catchments, simplified trunk pipes, landmarks and manifest. Every feature carries provenance (`sourced` / `derived` / `assumed`).
- **Validation report** `data/new_cairo/manifest.json`. It contains:
  - the inputs, with URLs and download dates;
  - every parameter;
  - counts;
  - contract invariants 1–4, each pass or fail;
  - the share of street length per catchment;
  - whether the 3 confirmed areas share the City Center station.
- **The app switches from the fixture to the real data** with no code change. `MANSOUB_DATA_DIR` defaults to `data/new_cairo`.

**Out of scope:**
- Hydraulic simulation (SWMM runs).
- Rainfall-runoff.
- Re-seeding the old cascade page (`/cascade` stays as it is).
- Changing the diagnosis or UI code.

**Hackathon criteria served:**
- Technical Excellence: real geodata with a defensible method.
- Real-World Impact: the map is recognisably New Cairo.
- Honesty: calibration is stated openly.

## Capabilities

### New Capabilities
- `drainage-network`: how the New Cairo drainage network data is produced from open data, what it must contain, and how it is validated against the sourced facts.

### Modified Capabilities
None. The data shape is already fixed by `docs/12-data-contract.md`, which the `incident-diagnosis` and `ops-room-ui` changes consume.

## Impact

- **New:**
  - `tools/network/` (generator, requirements, README, tests)
  - `data/new_cairo/*` (committed outputs, kept under 3 MB in total)
- **Raw downloads:** the DEM tile and the OSM cache go to `data/raw/`, which is already git-ignored.
- **Runtime:** no runtime dependency change. The generator's dependencies (`rasterio` or an equivalent reader) live only in `tools/network/requirements.txt`.
