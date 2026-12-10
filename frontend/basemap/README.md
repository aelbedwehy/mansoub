# Mansoub offline basemap (`frontend/basemap/`)

Pre-built, deterministic cartographic layers for the New Cairo Survey Sheet map workbench (`offline-streets` and `offline-relief` basemaps, plus DEM elevation stats for colour-by elevation). Zero external tile requests are needed when offline or in demo mode.

## Files

- `streets.geojson` — 6409 road polylines grouped by OSM class (`motorway`, `trunk`, `primary`, `secondary`, `tertiary`, `residential`, `service`), clipped to New Cairo, simplified, coordinates rounded to 5 decimal places.
- `landuse.geojson` — 0 park/green/water polygons extracted from the OSM clip (empty FeatureCollection when the local clip contains roads only).
- `hillshade.png` + `hillshade.json` — 936×538 warm survey-sheet hillshade raster with exact Leaflet bounds and embedded PNG provenance.
- `contours.geojson` — 49 smoothed 10 m elevation contours (50 m index contours flagged with `major: true`).
- `catchment_stats.json` — DEM mean/min/max elevation in metres for all 36 catchments.

## Sources and licences

- **Streets & landuse:** © OpenStreetMap contributors, licensed under the [Open Database License (ODbL 1.0)](https://www.openstreetmap.org/copyright). Derived from `data/raw/new_cairo_clip.osm`.
- **Terrain, hillshade, contours & catchment elevations:** Copernicus DEM GLO-30 (30 m Digital Surface Model) © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Derived from `data/raw/copernicus_dem.tif`.

## Rebuild command

```bash
.venv/bin/python tools/basemap/build_offline_basemap.py \
  --osm data/raw/new_cairo_clip.osm \
  --dem data/raw/copernicus_dem.tif \
  --catchments data/new_cairo/catchments.geojson \
  --out frontend/basemap
```

Running the command twice produces byte-identical outputs.
