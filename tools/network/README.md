# New Cairo drainage network generator

DIY street-graph + DEM + Egyptian-code sizing generator (see
`docs/11-drainage-network-research.md`). It runs once on a developer machine
and writes `data/new_cairo/` following `docs/12-data-contract.md`.

## Run

```bash
uv pip install --python .venv/bin/python -r tools/network/requirements.txt
.venv/bin/python tools/network/build_network.py --help
.venv/bin/python tools/network/build_network.py --out data/new_cairo
.venv/bin/python tools/network/build_network.py --out data/new_cairo --offline  # warm cache only
```

Raw downloads (OSM graph cache, DEM tile, Overpass/Nominatim caches) go to
`data/raw/` (git-ignored). A second run with a warm cache produces
byte-identical outputs except the manifest timestamp.

## Inputs

- OSM streets via osmnx (`network_type="drive"`, bbox lon 31.415–31.525,
  lat 30.005–30.065 ≈ 70.7 km²), Overpass via
  `https://lz4.overpass-api.de/api` (fallback `overpass.kumi.systems`),
  because overpass-api.de banned this machine.
- Copernicus GLO-30 DEM COG tile N30 E031 (keyless, AWS open data).
- Nominatim (≤1 req/s, `User-Agent: mansoub-hackathon/1.0`) for the extra
  gazetteer places; fixture-id coordinates come from the research table.
- Overpass `amenity=hospital` for hospitals and `man_made=wastewater_plant`
  for the treatment plant.

## Method (one slide)

Pipes follow streets downhill. Pipe sizes, slopes and depths follow Egyptian-code
and Ten States rules (sanitary peak: PF·average + infiltration; storm kept as a
reported ratio only), and a lift station is added wherever a pipe would go
deeper than 6 m. Catchments are unions of node Voronoi cells clipped to a
175 m street buffer. The footprint check means the reported areas *drain through*
City Center — AUC and the Prosecutor area sit 30–55 m above it, so their
flooding was most likely local runoff with no outlet, while the low points fit
surcharge from the blocked station.

## Outputs (`data/new_cairo/`)

- `stations.geojson`, `catchments.geojson`, `pipes.geojson` (trunks + force
  mains), `pipes_detail.geojson` (gravity runs: collinear consecutive segments
  with identical diameter/station merged), `manholes.geojson` (street-graph
  junctions), `landmarks.json`, `manifest.json` — see `docs/12-data-contract.md`.

## Honesty labels

- `sourced`: City Center station name + 12 pumps (Youm7), OSM/Nominatim
  coordinates with OSM URLs, research counts (30 stations, 325k m³/day).
- `derived`: network geometry, diameters, slopes, inverts from the method.
- `assumed`: tuning parameters, the exact station positions, the Ain Sokhna
  fallback plant, approximate Prosecutor/Mostathmerin coordinates.
- The whole output is synthetic: the real HCWW/NUCA network is not public.

Never move a landmark to satisfy calibration. The footprint check is
hydraulically-upstream-of-City-Center (own catchment or via `downstream_id`
chain) — no catchment merging, no hand edits. On failure the generator still
writes its outputs with `footprint_check.pass: false` and stops for a human.

## Calibration (data assimilation of the official account)

The terrain-only model sends every station straight to the treatment plant, so
none of the three officially reported flood areas drains through City Center.
That result is kept verbatim in the manifest as `footprint_check_uncalibrated`
— it was not tuned away.

The official account (Youm7 + Masrawy, 2 Dec 2026) says these areas flooded
*because the City Center station was blocked*. The generator assimilates that
account explicitly: the lift stations whose catchments contain `LM-AUC`,
`LM-POLICE-SOUTH` or `LM-PROS` pump to `LS-CITY-CENTER` (force mains re-routed
along the shortest street path and re-sized from station peak flow). Every
other station keeps the terrain rule, and no geometry is moved or redrawn.

Re-routed force mains and the affected stations carry
`provenance: calibrated` with the official-account source; everything else
stays `derived` / `sourced`. "Drains through City Center" does not mean the
high areas (AUC, Prosecutor, +30–55 m) were flooded by backflow — their
flooding was most likely local runoff with no outlet.
