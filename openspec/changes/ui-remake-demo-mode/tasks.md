# Tasks

Prerequisite: `scenario-lab-council` work packages A, B and C are merged into `main` (the lab and English pages exist). Parts 1–3 run in parallel against the contracts in design.md; Parts 4–6 run in parallel after 1–3 merge.

## Part 1. Design system + shell (branch `ui/foundation`)

- [ ] 1.0 Self-host Archivo (OFL, woff2, normal + condensed widths) under `frontend/vendor/fonts/` with its licence.
- [ ] 1.1 `frontend/shared/tokens.css` from the direction contract: colour roles, type scale (projector-first), spacing, radii, motion durations/easings, depth classes and agent colours.
- [ ] 1.2 `frontend/shared/shell.css` + `shell.js`: top nav, settings drawer (all section 2 keys), demo badge, base components (button, segmented control, slider, chip incl. provenance chips, panel, toast/notice) with every state.
- [ ] 1.3 `frontend/shared/settings.js` (design section 2) + a tiny browser test page `frontend/shared/_selftest.html` (not linked) that asserts the store.
- [ ] 1.4 A style-guide page `/styleguide` showing every token and component in every state (used by reviewers and Parts 4–6).

## Part 2. Demo mode (branch `ui/demo-mode`)

- [x] 2.1 `frontend/vendor/`: Leaflet 1.9.4 and Leaflet.draw 1.0.4 self-hosted, with licences (fonts belong to Part 1).
- [x] 2.2 `frontend/shared/demo.js` (design section 3).
- [x] 2.3 `tools/demo/build_fixtures.py` + generated `frontend/demo/` (deterministic, under 15 MB) + pytest that it is deterministic and covers every endpoint the three pages call.
- [x] 2.4 Test: no `http(s)://` asset URL outside `map.js` online basemaps; a headless run of each page with demo on and network blocked shows zero non-origin requests.

## Part 3. Map workbench (branch `ui/map-workbench`)

- [ ] 3.1 `tools/basemap/build_offline_basemap.py` → `frontend/basemap/` (streets GeoJSON by class, hillshade PNG + bounds, `catchment_stats.json` with `elev_mean_m`), README with sources and licences.
- [ ] 3.2 `frontend/shared/map.js` + `map.css` (design section 4): basemaps, layer panel, colour-by + legend, saved views, labels, fullscreen, measure.
- [ ] 3.3 A demo page `/map-workbench` (not linked) exercising every control on the real network for review.

## Part 4. Ops Room remake (branch `ui/ops`)

- [ ] 4.1 Rebuild `frontend/ops.*` in the world on `shared/` + the workbench; same API calls, replay timing and `?autoplay=1`.

## Part 5. Scenario Lab remake (branch `ui/lab`)

- [ ] 5.1 Rebuild `frontend/lab.*` in the world on `shared/` + the workbench; keep hazard drawing, council chat, prevention block, `?autoplay=<preset>`.

## Part 6. RESILYX remake (branch `ui/resilyx`)

- [ ] 6.1 Rebuild `frontend/resilyx.*` in the world on `shared/`; keep its flows and tests.

## Part 7. Finish (Claude)

- [ ] 7.1 Merge, full checks, screenshots 1920 / 1440 / 390 in normal and demo mode, Wi-Fi-off run.
- [ ] 7.2 impeccable finish review, fixes, DESIGN.md via the documenter.
