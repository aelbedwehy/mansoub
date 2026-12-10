# Spec Delta: drainage-network

## Purpose
Defines the New Cairo drainage-network data the app runs on: how it is derived from open data, what it must contain, and how it is checked against the sourced facts of 2 Dec 2026.

## ADDED Requirements

### Requirement: Reproducible generation from open data
`python tools/network/build_network.py` SHALL rebuild all of `data/new_cairo/` from these inputs:
- OpenStreetMap, via osmnx/Overpass;
- the Copernicus GLO-30 DEM, keyless.

Downloads SHALL be cached in `data/raw/`. A second run with a warm cache SHALL produce byte-identical output, apart from the generation timestamp in `manifest.json`.

#### Scenario: Warm-cache rebuild
- **WHEN** the generator runs twice with the same cache and parameters
- **THEN** `stations.geojson`, `catchments.geojson`, `pipes.geojson` and `landmarks.json` are byte-identical between the runs

#### Scenario: No network access and no cache
- **WHEN** the generator runs offline with an empty `data/raw/`
- **THEN** it exits non-zero with a message naming the missing input, and writes nothing to `data/new_cairo/`

### Requirement: Contract-conformant, honest output
The outputs SHALL follow `docs/12-data-contract.md`. Every feature SHALL carry `provenance` and `source`:
- the City Center station name and its 12 pumps are `sourced`, with the Youm7 URL;
- derived geometry is `derived`, and its `source` names the method and inputs;
- chosen parameters are `assumed`.

The total size of the contract files (`stations.geojson`, `catchments.geojson`, `pipes.geojson`, `landmarks.json`, `manifest.json`) SHALL be under 3 MB; `pipes_detail.geojson` SHALL be under 8 MB and `manholes.geojson` under 3 MB, counted separately.

#### Scenario: Contract invariants
- **WHEN** `manifest.json` is read after a run
- **THEN** invariants 1–3 report `pass`:
  - every catchment's `station_id` exists;
  - every lift station reaches the treatment plant with no cycle;
  - every landmark is in exactly one catchment or is flagged `outside_network`.

#### Scenario: Station count calibrated to the source
- **WHEN** the generator finishes
- **THEN** the number of terrain-sink lift stations equals `round(30 × study_area_km² / 250)` (sourced: about 30 stations serving about 250 km²; uniform density assumed), plus any extra lift stations required by the maximum-depth rule
- **AND** `manifest.json` records both counts and the formula

### Requirement: Calibration to the 2 Dec footprint is explicit
The City Center station (`LS-CITY-CENTER`) SHALL be placed at the lowest street
node within 1.0 km of the City Center district point `30.0274, 31.4681`
(a lift station sits at a terrain low, not at an office):
- the district is verified; the exact station position is `assumed`;
- the miss distance, ground elevation and elevation percentile are recorded.

The generator SHALL then check that each of these landmarks is **hydraulically upstream** of `LS-CITY-CENTER`:
- `LM-AUC`
- `LM-POLICE-SOUTH`
- `LM-PROS`

A landmark is hydraulically upstream when its catchment's station is `LS-CITY-CENTER`, or reaches it through the `downstream_id` chain. The result SHALL be recorded in `manifest.json` under `footprint_check`, together with each landmark's chain. "Upstream" means *drains through*, not *flooded by backflow*.

The generator SHALL NOT move a landmark or hand-edit a `downstream_id` to make the check pass. The terrain-only result SHALL be kept verbatim under `footprint_check_uncalibrated`; the only change allowed afterwards is the rule-based calibration in the next requirement.

#### Scenario: Uncalibrated result is kept
- **WHEN** the terrain-only network routes a footprint landmark's station straight to `TP-MAIN`
- **THEN** `manifest.footprint_check_uncalibrated.pass` is `false` and lists every landmark's chain
- **AND** no landmark coordinate differs from its source

### Requirement: Assimilated calibration is disclosed, never drawn
When the terrain-only model does not reproduce the official account (Youm7 +
Masrawy 2026-12-02: the City Center blockage flooded AUC, south of the
Academy and the Public Prosecutor area), a human MAY approve routing the
serving lift stations through `LS-CITY-CENTER`. The generator SHALL then:
- keep the terrain-only result verbatim as `manifest.footprint_check_uncalibrated`;
- set those stations' `downstream_id` to `LS-CITY-CENTER` (re-routed force mains,
  re-sized from station peak flow, graph still acyclic);
- mark the re-routed stations and force mains `provenance: calibrated` with the
  official-account source, and record the rule, station list, reason and sources
  under `manifest.calibration`.

#### Scenario: Footprint drains through City Center
- **WHEN** the generated data has `footprint_check.pass: true` and the diagnosis replay of 2026-12-02 runs on it
- **THEN** the replay returns `station_fault` at `LS-CITY-CENTER`

#### Scenario: Calibration is visible
- **WHEN** `manifest.json` is read
- **THEN** it states the City Center placement rule, the anchor point and its basis, and the three chains

### Requirement: Recognisable gazetteer
`landmarks.json` SHALL contain:
- the 5 fixture ids, with coordinates from OSM/Nominatim or derived from them. "South of the Academy" is a point on 90th Street south of the Police Academy, labelled `derived`.
- at least 10 more well-known New Cairo places, each with Arabic aliases including common spelling variants;
- every OSM `amenity=hospital` inside the study area, flagged `critical: true`.

#### Scenario: Real coordinates
- **WHEN** `LM-AUC` is read
- **THEN** its coordinates are within 500 m of the AUC New Cairo campus in OSM, and its `source` is an OSM or Nominatim URL
