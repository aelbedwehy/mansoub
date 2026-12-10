# Synthetic drainage network for New Cairo: research (2026-12-09)

Legend: **V** = I opened or ran the source myself. **U** = unverified (search snippet only, blocked page, or my inference). "Read from scan" = I read the numbers off page images of a scanned PDF, so a misread digit is possible.

## 1. Tools

### SWMManywhere
| Item | Finding | Status |
|---|---|---|
| Exists / version | `swmmanywhere` 0.2.4, uploaded 2026-10-01, Python >=3.10. https://pypi.org/pypi/swmmanywhere/json | V |
| Authors / paper | Dobson, Jovanovic, Alonso-Alvarez, Chegini (Imperial). Env. Modelling & Software 186:106358 (doi 10.1016/j.envsoft.2025.106358); JOSS 10(110):7729. https://joss.theoj.org/papers/10.21105/joss.07729 | U (search result only) |
| License | BSD-3-Clause. Last push 2026-12-07, 59 stars, 98 open issues. https://api.github.com/repos/ImperialCollegeLondon/SWMManywhere | V |
| Inputs | OSM streets/rivers (osmnx), **NASADEM** via Microsoft Planetary Computer STAC, buildings from **Overture** on S3 (anonymous). ERA5 via cdsapi is optional and needs a key. Own files can replace data through `address_overrides` (e.g. `elevation`). Source: `prepare_data.py` in the installed package; https://imperialcollegelondon.github.io/SWMManywhere/config_guide/ | V |
| Outputs | `<base_dir>/<project>/bbox_1/model_1/model_1.inp`, plus `nodes.geojson`, `edges.geojson`, `subcatchments.geojson`. https://imperialcollegelondon.github.io/SWMManywhere/quickstart/ | V |
| Install weight | 97 packages, **727 MB** venv, 16 min on this connection (mostly download). Deps: geopandas, osmnx, rasterio, pyswmm, swmm-toolkit, planetary-computer, cdsapi, netcdf4, pyflwdir, pywbt, numba, ... | V (my test, `/tmp/swmm-test`) |
| Runtime for 70 km2 | **Not measured.** Docs warn graph metrics are slow above ~5000 nodes. | U |
| Offline after download | Only if every input is supplied by file; otherwise it needs OSM, Planetary Computer and S3 at run time. Overrides not tested. | U |
| Defaults that matter | `max_street_length` 60 m, `node_merge_distance` 10 m, `min_depth` 0.5 m, `max_depth` 5 m, `min_v` 0.75 m/s, `max_v` 5, `max_fr` 0.8, design storm 6 mm, min wall shear 2 Pa. When no river outfall exists for a subgraph, it inserts a dummy outfall at the lowest-elevation node. | V (`parameters.py`, `outfall_graphfcns.py`) |
| Lift stations | **None.** `grep -i pump` hits only `post_processing.py`. It sizes gravity pipes down to an outfall, with a 5 m depth cap and no pumping. | V |

Problems hit in my test (macOS arm64, Python 3.12, `uv venv /tmp/swmm-test`):
1. `import pyswmm` and `import swmm.toolkit.solver` die with **SIGKILL (exit 137)**. `codesign -v` reports "invalid signature" on `libomp.dylib`. The fix is `codesign --force --sign -` on the dylibs and .so files inside the venv. Before the fix, `python -m swmmanywhere` exits silently with no output.
2. `base_dir` must already exist, otherwise `FileNotFoundError`.
3. A 2 km x 2 km bbox in New Cairo ([31.455, 30.018, 31.480, 30.036]): NASADEM downloaded in ~30 s. The **Overture building download hung for more than 8 minutes** and left a 4-byte `building.geoparquet`, so I killed it. **No .inp was produced.**

### Alternatives
| Tool | What it does | Status |
|---|---|---|
| **Pysewer** 0.4.0, GPL-3.0-only, py>=3.10. https://pypi.org/pypi/pysewer/json , https://github.com/ddspot/pysewer | Roads + buildings + DEM in, sewer layout out (directed Steiner tree, RSPH). Has a **pump penalty**, so it adds pumps where gravity fails. Defaults: tmax/tmin trench depth 6.0/0.25 m, velocity 0.7-3.0 m/s, d/D <= 0.75, Manning n 0.013, 0.15 m3/person/day, peak factor 4.0, min slope 1%, diameters 0.2-2.0 m. Light deps (numpy, geopandas, rasterio, fiona, scikit-learn). Not installed or run by me. | V (README) |
| SewerTris (MIT, fully synthetic cities), ASHED_sewerReconstruction (GPL-3.0, reconstruction from partial data) | Not suited to a real-street demo. | U (snippet only) https://zenodo.org/records/21176532 , https://github.com/LllC-mmd/ASHED_sewerReconstruction |

### DIY baseline (my recommendation, see end)
osmnx street graph + Copernicus GLO-30 elevations -> steepest-descent routing along streets -> pipes sized by Manning with the Egyptian code's fill and velocity rules -> a lift station wherever invert depth would exceed the maximum -> catchments by flow membership. About 150-250 lines of Python on osmnx, rasterio and networkx.

Why DIY over SWMManywhere: no pumps (the whole story is a lift station); the Overture download hung; the macOS signing problem; 727 MB install; and `.inp` output has no value for a Leaflet demo. Why DIY over Pysewer: GPL, and its sinks are treatment plants, not neighbourhood lift stations. Its **defaults** are still a good citeable source.

## 2. Open DEM, no API key
- **Copernicus GLO-30 COG (AWS Open Data):** `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{N|S}{lat:02d}_00_{E|W}{lon:03d}_00_DEM/Copernicus_DSM_COG_10_{...}_DEM.tif`
  - Tile for New Cairo, lat 30-31 N, lon 31-32 E: `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E031_00_DEM/Copernicus_DSM_COG_10_N30_00_E031_00_DEM.tif` : HTTP 200, 49,536,822 bytes, EPSG:4326, 3600x3600 px, 1 arc-second. **V (downloaded)**
  - Southern New Cairo (lat < 30.000) is in `..._N29_00_E031_00_...` (43 MB). V (downloaded). The recommended bbox needs only N30.
  - It is a **DSM** (the file name says so), so buildings and trees are included. Smooth it.
- Alternative, also keyless: `https://s3.amazonaws.com/elevation-tiles-prod/skadi/N30/N30E031.hgt.gz` (HTTP 200, SRTM 1", **V** header only).
- **Terrain (my GLO-30 stats, bbox 29.95-30.10 N, 31.35-31.60 E):** 5th-95th percentile 134-403 m, median 257 m. The mean is 189 m in the west third vs 328 m in the east third, and 200 m in the north third vs 313 m in the south third, so the terrain falls **toward the west/northwest**. (The merged array contains some 0 values at the edges; ignore the min.) V (my computation)
- Published: Hassan et al. say New Cairo is high at the southeast boundary (420 m) and low in the northwest (142 m), slopes 0-5 deg (up to 13 deg on the west side), and use a 30 m USGS DEM. https://www.mdpi.com/2073-4441/14/15/2430 **V**

## 3. New Cairo sewer facts
| Fact | Source | Status |
|---|---|---|
| ~30 sewage lift stations; 29 normal, 1 blocked; 12 pumps stopped ~1 h; city-wide flow 300-350k m3/day. The article does not name the station. Four flooded areas: south of the Academy, Investors area (المستثمرين), in front of the American University, Attorney General intersection (تقاطع النائب العام). Speaker: Eng. Amr Khattab. | https://aldawla24.com/2026/12/05/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-4-%D9%85%D9%86%D8%A7%D8%B7%D9%82-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE/ | V |
| Deputy Minister: "عطل جزئي بمحطة رفع مركز المدينة"; ~30 stations; capacity raised so stations take sewage **and** rain. | https://www.shorouknews.com/news/view.aspx?cdate=02122026&id=f9a6e488-d9e1-46f1-9379-5f83db337ce2 | V |
| Stations upgraded in 2024: Investors Extension, South Investors, **City Center**, South of the Main Academy, Industrial Zone. Under construction: no. 2, no. 4 (Beit El Watan), no. 12 (Third Settlement). SCADA on 6 stations. Treatment plant of 80,000 m3/day under rehabilitation. | https://www.youm7.com/story/2025/1/5/%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D9%8A%D9%83%D8%B4%D9%81-%D8%AA%D9%81%D8%A7%D8%B5%D9%8A%D9%84-%D8%A7%D9%84%D9%85%D8%B4%D8%B1%D9%88%D8%B9%D8%A7%D8%AA-%D8%AF%D8%A7%D8%AE%D9%84-%D9%85%D8%AF%D9%8A%D9%86%D8%A9-%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D9%88%D8%A7%D8%A8%D8%B1%D8%B2/6835340 | V |
| **New Cairo WWTP:** 80,000 m3/day design capacity after upgrade, trial run 10 Jul 2025, on the **Ain Sokhna road** inside New Cairo (no district named), treated water for irrigation inside the city. | https://www.elbalad.news/6630126 | V |
| Hassan et al. 2022: drainage is **combined**; "each neighborhood has a pumping station at its outfall"; data for 17 neighbourhoods = 53% of the urbanised area; city area ~250 km2. 2-year storm fails in 7 neighbourhoods and 6 pump stations (the discussion says 9 and 8, so the paper is inconsistent). Only Imtedad Mostasmreen and Ganoub El Mostasmreen coped with the March 2020 storm. Al Academya El-Fareeya modelled: overflow 17,772 m3/d = 93% of capacity. | https://www.mdpi.com/2073-4441/14/15/2430 | V (first 100k chars) |
| Main trunk direction: natural fall is SE to NW. A 550k m3/day east-Cairo project is said to have a 40 km gravity trunk of 2000-3400 mm. | search snippet of https://www.mobtada.com/economy/1662876/ (page returned 403) | U |
| "11 stations" claim vs 30 | https://lbraly.com/archives/51027 (expert quote, snippet) | U, conflicts with the ministry |
| Where the City Center *station* is | **Not published anywhere I found.** The district: New Cairo authority office "Sector Two, City Center, behind the water station" at **30.0274, 31.4681** (crowd directory). OSM node of the Greater Cairo water company customer-service centre at 30.02597, 31.47047. | V (office), the station itself U |

**OSM (Overpass, bbox 29.95-30.10 N, 31.35-31.60 E; run 2026-12-09):**
- `man_made=pumping_station`: **0**. `man_made=wastewater_plant`: **1**, unnamed, way 527370455 at 29.98397, 31.50665 (probably the 80k plant, not confirmed). `man_made=water_works`: 1, "محطة رفع مياه أبو عويقل" (drinking water), way 391188135 at 29.97957, 31.34893.
- A name regex (رفع|lift|sewage|wastewater|معالجة) found only streets called "Refaat". **No sewer lift station is mapped.**
- `overpass-api.de` answered "permanently banned" for this machine. `https://lz4.overpass-api.de/api/interpreter` worked with a custom User-Agent. `overpass.kumi.systems` and `overpass.private.coffee` returned runtime errors. Set `ox.settings.overpass_endpoint = "https://lz4.overpass-api.de/api"` in osmnx. V

## 4. Egyptian gravity-sewer design parameters
The full texts I could reach: the Susana scan of the **6th edition (1998)** of the Egyptian code for pipelines (https://www.susana.org/downloads?documentID=51714, scanned, no text layer, no Arabic OCR available, so I read pages 31-39 as images). ECP 101 (1997) and the 2010 ECP 102 were blocked or 429/403 (kh.aquaenergyexpo.com, studylib). Later editions may differ. **U for the current edition.**

| Parameter | Value (read from scan, 6th ed.) |
|---|---|
| Design flow, separate sewer < 700 mm | Qmax dry-weather + infiltration; designed **2/3 full**; v >= **0.75 m/s**; at minimum dry flow v >= 0.50 m/s |
| Separate collectors > 700 mm | **3/4 full**; v >= 1.0 m/s; at min dry flow v >= 0.6 m/s |
| Combined sewer < 700 mm | Without rain: half full, v >= 0.6; **with rain** Qmax DWF + Qrain + Qinf: **2/3 full**, v >= **0.75**; min dry flow v >= 0.5 |
| Combined collectors > 700 mm | Designed 2/3 full (velocity line partly illegible) |
| Rain flow | Q = C i A (eq. 19) |
| Runoff coefficient C (table 1-7) | Paved roads/roofs **0.70-0.95**; bare soil 0.10-0.20; residential flat **0.30-0.50**; residential hilly 0.50-0.70; light industry 0.55-0.65; heavy industry 0.60-0.80 |
| Rain intensity if no data | tc = L/(60 Vf) + te, Vf = 0.75 m/s, te = 2-3 min. i = **750/(tc+10)** mm/h for tc 10-20 min; i = **1000/(tc+20)** mm/h for tc 20-120 min |
| Peak dry-weather factor | Qmax = (1 + 14/(4+sqrt(P))) Qav, P in thousands (also 5/P^0.167) |
| Infiltration | Q = alpha d h^(2/3), alpha 5-10; without data use 24-95 m3/day per km of pipe (or 0.46 m3/day per cm of diameter per km, whichever is larger) |
| Industrial / commercial flow | 40-80 / 40-150 m3/ha/day |

Not verified from any Egyptian source: **minimum slope table, minimum diameter, manhole spacing, maximum depth before a lift station, Manning n.** Secondary, non-Egyptian or snippet-only values: min velocity 0.6 m/s and max 3.0 m/s (generic textbooks); Egyptian forum blog says manholes 30 m up to 200 mm and 50 m for 200-300 mm; another source says 40 m under 600 mm (none attributed to the code); an Administrative Capital guideline (Scribd snippet) says min diameter 200 mm, v 0.6-1.5 m/s. All **U**.

Other useful published numbers: New Cairo 24-h rainfall depths 6.75 mm (2-yr) and 12.7 mm (5-yr) (Hassan et al., V); Cairo 7.36 mm (2-yr), 14.80 mm (5-yr), 20.10 mm (10-yr) (Awadallah 2017, snippet only, https://onlinelibrary.wiley.com/doi/10.1155/2017/9496787, U; page returned 403).

**Observation (derived):** the code's design intensity at tc = 10-30 min is about 20-40 mm/h. The 2 Dec reanalysis rain was 0.4-0.6 mm/h, about 50-100x lower. This supports "the failure was the blockage, not the rain."

## 5. Coordinates
| Place | lat, lon | Source | Status |
|---|---|---|---|
| AUC New Cairo campus | **30.0195, 31.5005** (Campus Centre way 1241439434: 30.0190, 31.5006; Library way 502355931: 30.01985, 31.50022; Gate 1 node: 30.02523, 31.49873) | Overpass | V |
| Police Academy | **30.0456, 31.4186** (Nominatim way 35595391); OSM place node 30.04575, 31.41995 | Nominatim | V |
| "South of the Academy" | **30.0271, 31.4315** = OSM place "Ganoob El Akademeya Districts / أحياء جنوب الأكاديمية" (node 2587210662) | Overpass | V |
| Air Force Hospital | **30.0176, 31.4346** (way 198675636); Nominatim node 30.01625, 31.43389 | Overpass/Nominatim | V |
| Public Prosecutor (النائب العام) | **~30.0416, 31.5219**. No OSM feature. Real-estate listings place it at North 90th St x El Nasr St ("كوبري النائب العام"); I computed the OSM intersection of "شارع التسعين الشمالى" and "شارع النصر". | ad snippets + OSM geometry | **U** |
| El-Mostathmerin (المستثمرين) | **~30.0254, 31.4907** = OSM nodes "Investors المستثمرين" (next to the AUC monorail station). The district is larger; low confidence. | Overpass | U |
| City Center district | **~30.0274, 31.4681** (authority office, Sector Two) | https://www.govserv.org/XX/Unknown/307585836103906/ | V page, U as the station location |

GLO-30 ground elevation at these points (5x5 cell mean): AUC 326 m, Investors 310, Prosecutor ~304, City Center ~272, Air Force Hospital 264, South Academy 238, Police Academy 194. V (my computation)

## 6. Validation idea: are the confirmed areas plausibly one station's problem?
Pairwise great-circle distances (my computation from the table above):

| Pair | km |
|---|---|
| South Academy - Air Force Hospital | 1.1 |
| AUC - Investors | 1.1 |
| AUC - Prosecutor | 3.2 |
| AUC - Air Force Hospital | 6.3 |
| Air Force Hospital - Prosecutor | 8.8 |
| South Academy - Prosecutor | 8.9 |
| Police Academy - Prosecutor | 9.8 |
| City Center district to: AUC / Hospital / South Academy / Prosecutor | 3.2 / 3.4 / 3.5 / 5.4 |

Verdict: **plausible, but weaker than the idea suggests.**
- The four areas span ~9-10 km east to west. Hassan et al. say each neighbourhood has its own station at its outfall, so a single compact gravity catchment covering all four is unlikely.
- It is plausible as a **cascade**: the east is higher (AUC 326 m, ~1.0% mean slope down to the hospital at 264 m), and the stations named next to City Center (Investors Extension, South Investors, South of Academy) lie inside this strip. If those stations discharge toward City Center, a blockage there backs water up through all of them.
- So the test should be: the 4 flood points all sit **hydraulically upstream of the City Center station in the derived flow tree, directly or via other stations**. Do not require "same catchment". Also report the opposite: which stations lie *downstream* of City Center (they should not flood).
- The hospital being low relative to AUC (62 m lower over 6.3 km) matches the press claim in docs/01.

## Recommendation

**Approach: DIY "street-graph + DEM + Egyptian-code sizing" generator** (not SWMManywhere, not Pysewer). Describe it as "topology rule borrowed from SWMManywhere/Pysewer (downhill-weighted shortest paths on the street graph), parameters from the Egyptian code and Hassan et al. 2022". 

**Inputs (all keyless):**
- Study bbox (lon_min, lat_min, lon_max, lat_max) = **[31.415, 30.005, 31.525, 30.065]**, about 70.7 km2. It contains all of: Police Academy, Air Force Hospital, AUC, City Center, Investors, Prosecutor (est.).
- DEM: `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E031_00_DEM/Copernicus_DSM_COG_10_N30_00_E031_00_DEM.tif` (47 MB, cache locally; one tile covers the whole bbox).
- Streets: osmnx `graph_from_bbox(..., network_type="drive")`, with `ox.settings.overpass_endpoint="https://lz4.overpass-api.de/api"`; save graphml once and read from disk afterwards.

**Parameters:**
| Parameter | Value | Basis |
|---|---|---|
| Manhole / node spacing | split edges > 60 m | SWMManywhere default (V); the Egyptian value is unverified |
| Ground elevation | bilinear sample, 3x3 median smooth | DSM caveat (V) |
| Design basis | combined sewer, pipe 2/3 full, v >= 0.75 m/s | Egyptian code, read from scan |
| Min dry-weather v | 0.5 m/s | same |
| Min diameter / steps | 0.20 m, then 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5 m | Pysewer defaults (V) |
| Manning n | 0.013 | Pysewer default (V); Egyptian value not verified |
| Min slopes (derived from v 0.75 at 2/3 full, n 0.013) | D 0.2 m: 4.2 permille; 0.3: 2.5; 0.4: 1.7; 0.6: 1.0; 0.8: 0.66; 1.0: 0.49; 1.5: 0.29 | my Manning calculation |
| Min / max trench depth | 1.0 m (assumed) / **6.0 m** | max from Pysewer `tmax` (V); the Egyptian max depth is unverified |
| Lift station rule | when the invert depth would exceed 6.0 m, place a lift station there and restart at min depth | standard practice |
| Runoff | C = 0.30-0.50 residential flat, 0.70-0.95 for road surface, area from node Voronoi cells | Egyptian code table 1-7 |
| Rain | i = 750/(tc+10) (tc <= 20 min), 1000/(tc+20) (20-120 min), Vf 0.75 m/s, te 2-3 min | Egyptian code |
| Dry flow | citywide 300-350k m3/day shared by catchment area | Khattab (V); per-capita and peak factor assumed |
| Station count | k = round(30 x 70.7 / 250) = **8** in the bbox | 30 stations (V) / 250 km2 (V), uniform density assumed |
| City Center station | one of the k, snapped to the street node nearest **30.0274, 31.4681**, 12 pumps | district only (V), station position **assumed** |

**Steps (about 3.5 h):**
1. (20 min) Download the DEM tile and the osmnx graph, cache both.
2. (30 min) Clean the graph, split edges at 60 m, sample elevation per node, smooth.
3. (40 min) Route: every node goes to its steepest-descent neighbour (edge cost = length x downhill-weighted slope). Pick k sinks (local minima, greedy spread, force one near City Center). Assign each node to its sink; catchment = union of node Voronoi cells.
4. (40 min) Accumulate area x C x i plus dry flow upstream; size each pipe from the Manning table; track invert depth; insert extra lift stations on depth > 6 m.
5. (20 min) Station capacity = max upstream Q; City Center = 12 pumps.
6. (30 min) Validation: check the 4 confirmed flood points (and the 2 single-source ones) are upstream of the City Center station; print downstream stations; sensitivity over k = 6, 8, 12.
7. (20 min) Export GeoJSON (nodes, pipes, stations, catchments), each feature with a `basis` field in {OSM, GLO-30, ECP-1998, assumed}.

**Must be labelled "assumed / synthetic" in the UI:**
- The whole network ("Synthetic model, not the HCWW/NUCA network").
- Every lift station position, including City Center (the real one is not public), and the count k.
- Pipe diameters, slopes, depths and manhole positions.
- Max depth 6 m, min depth 1 m, Manning n, dry-flow per capita, peak factor.
- Catchment boundaries, and the direction of station-to-station discharge.
- Prosecutor and Mostathmerin coordinates (approximate).
- What is real and cited: 30 stations, 12 pumps at the station, 1 h to clear, 300-350k m3/day city flow, 80k m3/day plant on the Ain Sokhna road, combined system, SE-to-NW terrain fall, Egyptian code equations.

## Could not verify
- Current Egyptian code (2010 ECP 102 / ECP 101-2005) values: min slopes, min diameter, manhole spacing, max sewer depth, Manning n, per-capita flow. Only the 1998 6th edition was readable, and the digits come from page images.
- Exact location of the City Center lift station, and whether it is fed by the Investors/Academy stations (cascade is inferred).
- Public Prosecutor coordinates (no OSM feature; based on ad text), Mostathmerin district extent.
- SWMManywhere runtime for 70 km2, and whether it works with all-local overrides. The Overture building download hung in my test, so I never saw a successful .inp.
- Pysewer, SewerTris, ASHED: not run. SewerTris/ASHED claims come from a search snippet only.
- The 550k m3/day trunk project (page 403), Awadallah 2017 (403), "11 stations" claim.
- Whether the OSM `wastewater_plant` at 29.984, 31.507 is the 80k m3/day New Cairo plant.
- SWMManywhere paper findings (sensitivity result) were read only from a search summary.

## Addendum (10 Dec 2026): peer-reviewed study of New Cairo's own network

Hassan, B.T., Yassine, M. & Amin, D. (2022). *Comparison of Urbanization, Climate Change, and Drainage Design Impacts on Urban Flashfloods in an Arid Region: Case Study, New Cairo, Egypt.* Water 14(15):2430. https://doi.org/10.3390/w14152430 (CC BY 4.0). The authors had as-built network data from the city authority.

| Finding (section) | Use in Mansoub |
|---|---|
| The system is **combined** (wastewater + stormwater) (2.1) | Our sizing is sanitary + infiltration only, so modelled capacity is a lower bound; recorded in `manifest.system_type`. |
| Each neighborhood has a pump station at its outfall; 17 neighborhoods = 53% of the urbanized area (2.4.3, 3.3) | Corroborates ~30 stations citywide and our k = round(30·A/250). |
| Stations **cascade** station-to-station, from the lowest districts (El-Mirage, El-Banafseg) via Markaz El-Madena to Imtedad El-Mostasmreen, then to a treatment plant that is higher than the whole city (3.3, Fig. 11a) | Supports the downstream-chain diagnosis rule and the disclosed calibration through LS-CITY-CENTER (`manifest.calibration.supported_by`). |
| Elevation 142 m (NW) to 420 m (SE) (2.1) | Consistent with our DEM (169–372 m inside the study box). |
| 70% of the evaluated neighborhoods perform poorly at a 2-year storm; 6 pump stations cannot drain a 2-year storm; 3 cannot even carry dry-weather flow (3.3, 4) | Explains why light rain on 2 Dec could overwhelm one station. |
| The authority relies on mobile pumping units during storms; manholes "exploded with backflow" (2.1) | Matches the dispatch of suction trucks in our plan. |
| Rainfall: 2-yr 6.75 mm/day, 100-yr 38.8 mm/day (Cairo Airport, Table 1); ECP 102 rational coefficients (Table 4) | Reference values if storm sizing is added later. |

**District cascade (Fig. 11a), read by hand into `data/sources/hassan2022_cascade.json`:** Mirage and El-Benafseg → El-Yasmin; El-Yasmin, West El-Yasmin and Ganoub El-Academya Fareeya → **Ganoub El-Academya Ra'esya → Markaz El-Madena (City Center)** → Ganoub El-Mostasmreen → Imtedad El-Mostasmreen → Sokhna treatment plant. A second branch runs Shouaifat / El-Hay El-Rabee / Iskan Nekabat → Mokawlon Arab 1 → Mokawlon Arab 2 → Imtedad. Gharb El-Golf drains to a western plant. Upstream of City Center: Mirage, Benafseg, Yasmin, West Yasmin, both Ganoub El-Academya districts.

Not used: the map is schematic, so we did not copy station coordinates or district boundaries from it.
