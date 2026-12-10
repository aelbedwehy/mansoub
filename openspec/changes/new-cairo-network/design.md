# Design: new-cairo-network

## Context

- **Consumers:** `backend/mansoub/data.py` reads `data/new_cairo/`, in the shape fixed by `docs/12-data-contract.md`. The fixture ids (`LM-AUC`, `LM-POLICE-SOUTH`, `LM-PROS`, `LM-MOST`, `LM-HOSPITAL`, `LS-CITY-CENTER`, `TP-MAIN`) are used by tests and by the 2 Dec replay. **Keep them.**
- **Research:** `docs/11-drainage-network-research.md` holds the research on tools (including SWMManywhere), data URLs, Egyptian sewer design parameters and landmark coordinates. Use its numbers wherever it gives them. If the file is missing or a value is absent, use the defaults below and label them `assumed`.
- **Environment:** the `.venv` already has `osmnx` 2.2, `geopandas`, `shapely` 2.2 and `scipy`. It lacks a GeoTIFF reader. `rasterio` goes into `tools/network/requirements.txt`, which is installed into the same `.venv`. The backend does not import it.

## Goals / Non-Goals

**Goals:**
- A network that looks right on the map: it follows real streets, and its stations sit at terrain low points.
- A network that is explainable in one slide.
- A network that is calibrated honestly.

**Non-Goals:**
- Hydraulic accuracy.
- Real pipe inventory.
- SWMM simulation.

## Decisions

### 1. Approach
We use our own small pipeline on osmnx + DEM. **SWMManywhere** (Imperial College) is the reference method we cite. We adopt it only if the research doc shows it installs and runs on this area within the time budget. If we do adopt it, replace steps 3–6 with its output, converted to our contract, and keep steps 1, 2, 7 and 8.

### 2. Study area
- **Bounding box:** lat 29.985–30.075, lon 31.395–31.520. This covers the 90th Street corridor, the City Center, AUC, the Police Academy, the Public Prosecutor area, El-Mostathmerin and the Air Force Hospital. Widen it only if a fixture landmark falls outside.
- **Clipping:** clip to the OSM boundary of New Cairo if osmnx finds it; otherwise use the bounding box.
- **Provenance:** record the area in the manifest.

### 3. Pipeline (`build_network.py`)
Write plain functions, each unit-testable.

1. **`fetch_streets`**
   - Call `osmnx.graph_from_bbox` with `network_type="drive_service"` (or `"drive"` plus `"service"`).
   - Simplify the graph, then project it to UTM 36N (EPSG:32636).
   - Cache it as GraphML in `data/raw/`.
2. **`fetch_dem`**
   - Download the Copernicus GLO-30 COG tile covering N30 E031: `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E031_00_DEM/Copernicus_DSM_COG_10_N30_00_E031_00_DEM.tif`. Confirm or correct this URL against the research doc.
   - Cache it in `data/raw/`.
   - Sample the elevation at every street node (bilinear, or nearest cell). Copernicus is a DSM, so building heights add noise. **Smooth node elevations** by averaging each node with its 1-hop neighbours (2 passes). Record this in the manifest.
3. **`route_gravity`**
   - For each node, the gravity successor is the neighbour with the lowest elevation, if it is lower than the node.
   - Ties are broken by the lowest node id.
   - The result is a forest of downhill trees. The roots are **sinks**.
4. **`place_stations`**
   - For each sink, compute its **contributing street length**: the sum of edge lengths in its tree.
   - Sinks whose contributing length is below `MIN_CATCHMENT_LENGTH_M` are merged into the neighbouring tree with the lowest root elevation that is within `MERGE_RADIUS_M`. This represents pumping a short distance or a deeper gravity line.
   - **Tuning:** `MIN_CATCHMENT_LENGTH_M` is tuned by binary search until the station count is within 26–34, around the sourced target of about 30. Record the final value.
   - Station ids are `LS-D01…` in descending order of contributing length, before the City Center renaming in step 7.
5. **`build_catchments`**
   - Take the street nodes assigned to each station.
   - Build a Voronoi diagram over all street nodes, clipped to the study area (`shapely.voronoi_polygons`).
   - Dissolve the Voronoi cells by station, then simplify with a 15 m tolerance.
   - Convert back to WGS84.
   - Ids are `C-<station suffix>`.
6. **`build_force_mains`**
   - **The plant:** the treatment plant `TP-MAIN` is the New Cairo Wastewater Treatment Plant, at OSM coordinates or the research doc's coordinates. If neither is available, use an `assumed` point east of the city and label it.
   - **`downstream_id`:** each station's `downstream_id` is the next station along the shortest street path toward `TP-MAIN` that is closer to `TP-MAIN` by street distance. If none is closer, it is `TP-MAIN`. This guarantees no cycles.
   - **`pipes.geojson`:** contains only the force mains (station → downstream), plus gravity **trunks**. Trunks are the tree edges whose upstream contributing length is ≥ `TRUNK_MIN_LENGTH_M`, simplified. This keeps the file under about 2 MB.
   - **Diameter:**
     - gravity pipes are sized by contributing length, in bands (≥ 200 mm minimum);
     - force mains use the research doc's typical range, or else 300–600 mm by served length;
     - all diameters are labelled `assumed` unless sourced.
   - **`slope`:** `(z_up - z_down) / length`, with a floor of 0.
7. **`calibrate_city_center`**
   - Locate `LM-AUC`, `LM-POLICE-SOUTH` and `LM-PROS` in the catchments.
   - The station with the most of them is renamed `LS-CITY-CENTER`, with `name_ar: "محطة رفع مركز المدينة"` and `pumps: 12`. The name and the pump count are `sourced` (Youm7).
   - If the three landmarks span 2 catchments, merge those catchments under `LS-CITY-CENTER` and reassign the other station's upstream links. Record the merge in `manifest.calibration`. If they span 3 or more catchments, **fail loudly**. Do not merge 3 or more. Report it, and the parameters must be revisited.
8. **`build_gazetteer`**
   - **Fixture ids:** take the coordinates from Nominatim queries, with the User-Agent `mansoub-hackathon/1.0` and 1 request per second. The queries are listed in a `LANDMARK_QUERIES` table in the script. `LM-POLICE-SOUTH` is derived as the 90th Street node about 400 m south of the Police Academy centroid.
   - **Additional places:** add 10–20 more recognisable places, for example Cairo Festival City, Point 90 Mall, Concord Plaza, Mivida, Al-Rehab gate, Waterway, Downtown Mall, Gamal Abdel Nasser Axis, North 90th, South 90th, and the Fifth Settlement police station. Each gets Arabic aliases, including spelling variants, plus an English alias.
   - **Hospitals:** every OSM `amenity=hospital` in the area becomes `LM-H-<osm id>` with `critical: true`. `LM-HOSPITAL` stays as the Air Force Hospital.
   - **Catchment and provenance:** each landmark gets its `catchment_id` through the same point-in-polygon logic. Its provenance is `sourced` with an OSM URL, or `derived`.
9. **`write_outputs`**
   - Write deterministic JSON: sorted keys, coordinates rounded to 6 decimals, features sorted by id.
   - Write the manifest last. It includes the invariant results, and `footprint_check: {LM-AUC: C-…, LM-POLICE-SOUTH: C-…, LM-PROS: C-…, shared_station: true/false}`.

### 4. Defaults when research gives nothing (all `assumed`)

| Parameter | Default | Note |
| --- | --- | --- |
| `MIN_CATCHMENT_LENGTH_M` | start 3000 | Tuned by binary search |
| `MERGE_RADIUS_M` | 800 | |
| `TRUNK_MIN_LENGTH_M` | 4000 | |
| Gravity diameter bands by contributing length | 200 / 300 / 400 / 600 mm at < 2 km / < 8 km / < 20 km / ≥ 20 km | |
| Minimum slope check | 0.3 % | Segments below this are flagged `needs_pumping: true` in `pipes.geojson` properties |

### 5. Tests (`tools/network/tests/`)
- **No network access.** Tests use a tiny synthetic graph (a 3×3 grid with given elevations) and a synthetic DEM array. They cover:
  - steepest descent and sink detection;
  - the merge rule;
  - `downstream_id` being acyclic;
  - the calibration rule merging exactly 2 catchments and failing on 3;
  - deterministic output ordering.
- **Integration (task 4.x):** run the real generator, then run `backend/tests` with `MANSOUB_DATA_DIR=data/new_cairo`. Add one backend test, `test_real_network_replay`, which is **skipped when `data/new_cairo` is absent** and asserts the 2 Dec replay result.

## Risks / Trade-offs

- **[DSM noise from buildings]** → mitigated by neighbour smoothing. The manifest says it is a DSM.
- **[Overpass or Nominatim rate limits]** → mitigated by caching and 1 request per second. If both fail, use the coordinates in the research doc, labelled `assumed`.
- **[The 3 landmarks land in 3 or more catchments]** → the generator fails loudly. The fallbacks, in order:
  1. Raise `MIN_CATCHMENT_LENGTH_M` for that zone only. **Not allowed:** it would be per-zone tuning.
  2. Keep the honest result and flag it in the UI as "the model's catchments disagree with the reported footprint".

  Escalate to Claude. Do not hack around it.
- **[Output too large]** → simplify geometry and keep only the trunks.

## Revision after research (2026-12-09): this section overrides §2, §3.1, §3.4, §3.6, §3.7 and §4

Source: `docs/11-drainage-network-research.md`. Follow its Recommendation section. The deltas are listed below.

1. **Approach.** Use the DIY generator. SWMManywhere failed on macOS arm64: `swmm-toolkit` signing, then a hung building download. We cite SWMManywhere and Pysewer as the origin of the topology rule (downhill-weighted shortest paths on the street graph).
2. **Bounding box.** lon 31.415–31.525, lat 30.005–30.065, about 70.7 km². Overpass goes through `https://lz4.overpass-api.de/api`, because overpass-api.de banned this machine. `network_type="drive"`. Split edges longer than 60 m to make manhole nodes. Smooth elevations with a 3×3 median on the DEM, or the neighbour median on the nodes.
3. **Stations.**
   - The base count is `k = round(30 × area_km² / 250)`, which is 8 for this box. Pick the k sinks with a greedy spread over the largest contributing areas.
   - **Force `LS-CITY-CENTER`** to the lowest street node within 1.0 km of `30.0274, 31.4681` (a lift station sits at a terrain low, not at an office; district verified, position assumed, 12 pumps sourced), and count it as one of the k. Record miss distance, ground elevation and elevation percentile.
   - Then walk each gravity line from its upstream end. **Insert an extra lift station wherever the invert depth would exceed 6.0 m** (min cover 1.0 m), and restart the line at minimum depth. Extra stations get ids `LS-X01…`.
   - Record k, the extra-station count, and the formula in the manifest.
4. **Routing and catchments.**
   - Every node goes to its steepest-descent neighbour, with edge cost `length × downhill-weighted slope`. Each node is assigned to the station its line reaches.
   - A catchment is the union of the node Voronoi cells.
   - Station-to-station `downstream_id` follows the terrain path toward `TP-MAIN`. Use the OSM `wastewater_plant` near `29.984, 31.507` if it is inside or near the box, labelled `derived (OSM)`. Otherwise use an assumed point on the Ain Sokhna road side.
5. **Sizing (Egyptian code 1998, from a scan, plus Pysewer defaults; all labelled `assumed` unless the research marks them V).**
   - Combined sewer, pipe 2/3 full, v ≥ 0.75 m/s, Manning n = 0.013.
   - Diameters step 0.20 / 0.25 / 0.30 / 0.40 / 0.50 / 0.60 / 0.80 / 1.00 / 1.50 m.
   - Minimum slopes per diameter, from the research table.
   - Design flow is rational runoff `Q = C·i·A` with C = 0.4 for residential and 0.85 for roads, and the Egyptian intensity formula `i = 750/(tc+10)` (tc ≤ 20 min, else `1000/(tc+20)`), plus a dry flow of 325k m³/day shared out by area.
   - `pipes.geojson` keeps trunks and force mains only, under 2 MB.
6. **Footprint check (replaces merging).**
   - Check that `LM-AUC`, `LM-POLICE-SOUTH` and `LM-PROS` are hydraulically upstream of `LS-CITY-CENTER`, either directly or through the `downstream_id` chain.
   - Also report `LM-MOST` and `LM-HOSPITAL`, which are single-source.
   - No merging, and no hand edits. On failure, write the outputs with `footprint_check.pass: false` and stop for a human decision.
7. **Assimilated calibration (approved 2026-12-10; see spec).** When the terrain-only check fails but the official account (Youm7 + Masrawy: the City Center blockage flooded those three areas) is confirmed by a human, the generator reroutes exactly the serving lift stations through `LS-CITY-CENTER` (force mains re-run along the shortest street path and re-sized from station peak flow; acyclicity asserted). The terrain-only result is kept verbatim as `manifest.footprint_check_uncalibrated`; the rerouted stations and force mains carry `provenance: calibrated`. Wording: "drains through City Center", never "flooded by backflow" (AUC and the Prosecutor area sit 50+ m above the station, so their flooding was local runoff with no outlet).
8. **Diagnosis compatibility.** `incident-diagnosis` is being updated to attribute reports to every station on their downstream chain, and to pick the **most upstream station common to ≥ 60% of the located reports**. An upstream footprint is therefore enough. The reports do not need to share one catchment.
9. **Station ids.** `LS-CITY-CENTER`, then `LS-D01…` for the other terrain sinks and `LS-X01…` for the depth-rule stations. The treatment plant stays `TP-MAIN`.
