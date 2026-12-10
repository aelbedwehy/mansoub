# UI polish after the 11 Dec critique

## Why

The impeccable critique (`docs/design/critique-2026-12-11.md`) scored the site 17/40. The user confirmed the complaints: weak fonts and text fields, the whole page scrolls so the map leaves the view, the three pages don't feel like one site, and the Lab needs many more simulation parameters. One parameter slider is worse than weak: touching it erases the 2 Dec flood (F1).

## What changes

1. **Sheet shell.** All three pages share one viewport-locked layout. The map stays visible and the margin column is the only scroller. On mobile the map is sticky.
2. **Type system and form controls.** Barlow (normal, Semi Condensed and Condensed), Source Serif 4 and Noto Naskh Arabic, all self-hosted, with projector-first sizes. New text fields, number fields, sliders, selects, switches and chips.
3. **Map label layer.** Labels follow a priority order with collision handling. Red is reserved for the fault, names are English-first, unnamed landmarks are hidden, and the map has readable sizes and 44 px targets. This also fixes the `bringToBack` error.
4. **Ops Room.** The margin follows the story order: Reports, Trace, Stamp, Plan. Each trace step shows the tool, its input, its result and the rule check. The replay is choreographed so the reasoning comes before the water. Evidence moves into a drawer. A link opens the same scenario in the Lab.
5. **Scenario Lab.** A full "Simulation parameters" panel: presets, a station capacity table, trucks available, calibrated model parameters with reset, and auto-simulate with a "Δ vs baseline" strip. Results never go stale. New rain cells flood visibly, and a verdict line always appears on the map.
6. **RESILYX** moves into the sheet shell, with honest labels for its scripted mode.
7. **Connected site.** A cover sheet at `/` introduces the three pages and links between them. The Ops and Lab numbers are labelled by source (reported vs modelled, agent vs council).

## Impact

- Frontend: `frontend/shared/*`, `frontend/vendor/fonts/`, `frontend/{ops,lab,resilyx,home}.*`.
- Backend: `GET /api/v1/lab/model` and a `trucks_available` input in `scenario.py` and `lab_api.py`; route `/` → cover sheet.
- Demo fixtures are regenerated after the backend change.
- Decision 32 (RESILYX as the default `/`) is superseded by a cover sheet. RESILYX stays at `/resilyx`.
