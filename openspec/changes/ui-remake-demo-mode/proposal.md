# UI remake, demo mode and map workbench

## Why

The UI is now judged by hackathon judges only, on a projector or in a 4:30 video (PRODUCT.md). The three pages (Ops Room, Scenario Lab, RESILYX) grew separately and do not share one visual world. The venue Wi-Fi is a risk, and the map cannot be adjusted to tell the story at the right moment.

## What changes

1. **One visual world for the whole site.** A shared design system (tokens, type, components, motion) and a shared shell (top nav, settings drawer) applied to all three pages. The direction is chosen through the impeccable decision round and recorded in `.impeccable/surfaces/` as a direction contract; `DESIGN.md` is written from the finished build.
2. **Settings drawer** on every page, persisted in `localStorage`: demo mode, theme intensity / reduced motion override, map defaults, council pace.
3. **Demo mode.** A toggle in Settings. When on, the site makes **zero network requests**: every API call is answered from bundled fixtures with realistic timing; Leaflet, Leaflet.draw and fonts are self-hosted; the basemap is an offline one built from our own OSM extract and the Copernicus DEM. A visible "Demo mode" badge says so. It must work with Wi-Fi off.
4. **Map workbench**, one shared module for Ops Room and Scenario Lab:
   - basemap styles: online (dark, light, satellite, topographic) and offline (vector streets, terrain hillshade, none);
   - a layer panel: visibility and opacity for catchments, stations, trunk pipes, detail pipes, manholes, landmarks, reports, hazards, flood result;
   - colour-by modes for catchments: flood depth, station load, elevation, provenance, rain intensity, each with a live legend;
   - saved views (camera + layers + colour mode) in `localStorage`, label density, fullscreen and a distance measure tool.

## Impact

- New: `frontend/shared/` (tokens, shell, settings, demo transport, map workbench), `frontend/vendor/` (Leaflet 1.9.4, Leaflet.draw 1.0.4, fonts), `frontend/demo/` (fixtures), `frontend/basemap/` (offline basemap assets), `tools/demo/build_fixtures.py`, `tools/basemap/build_offline_basemap.py`.
- Changed: `frontend/ops.*`, `frontend/lab.*`, `frontend/resilyx.*`, static routes in `backend/main.py` only if needed.
- No backend behaviour or API contract changes. Existing tests stay green.
