# Design: UI polish (contracts between parts)

Read `docs/design/critique-2026-12-11.md` first. Every finding there has an id (F1…, B1…). Each part below lists the ids it owns. The look is set by the direction contract in `.impeccable/surfaces/frontend-ops-html.md` and the type system in the critique.

## 1. Sheet shell (Part P1 owns the CSS; P3–P6 use it)

Markup every page uses:

```html
<body data-page="ops|lab|resilyx|home">
  <!-- mountShell({page}) inserts <header class="sheet-header"> -->
  <a class="skip-link" href="#margin">Skip to controls</a>   <!-- visually hidden until focused -->
  <main class="sheet">
    <section class="sheet-map" aria-label="…">            <!-- title block + map frame + bottom legend -->
      <header class="sheet-titleblock">
        <p class="section-label">…</p>                    <!-- optional, max one -->
        <h1 class="sheet-title">…</h1>
        <p class="sheet-subtitle">…</p>
      </header>
      <div class="sheet-plate">…map or schematic…</div>  <!-- flex: 1 -->
      <footer class="sheet-legend">…</footer>
    </section>
    <aside class="sheet-margin" id="margin" tabindex="-1">  <!-- the only scroller -->
      <section class="margin-section"><h2 class="section-label">Reports</h2>…</section>
    </aside>
  </main>
</body>
```

Behaviour:
- **≥ 900 px:** `.sheet{height:calc(100dvh - var(--header-height)); display:grid; grid-template-columns:minmax(0,1fr) var(--margin-width)}` with `--margin-width: clamp(26rem, 34vw, 40rem)`. `.sheet-map` is a flex column with `overflow:hidden`. `.sheet-margin` has `overflow-y:auto; overscroll-behavior:contain`. The document itself never scrolls.
- **< 900 px:** `.sheet` is a block. `.sheet-map` is `position:sticky; top:var(--header-height); height:48svh; z-index:2`, and the margin flows below it. The map stays visible while the controls scroll.
- No nested scrollers inside `.sheet-margin`.
- `[hidden]{display:none!important}` globally (F5).

## 2. Type and control tokens (P1)

Use the faces and roles in the critique's type system table. The token names are fixed, because the other parts use them:

```
--font-ui: "Barlow"; --font-semi: "Barlow Semi Condensed"; --font-cond: "Barlow Condensed";
--font-serif: "Source Serif 4"; --font-ar: "Noto Naskh Arabic";
--text-title: clamp(2.25rem, 2.3vw, 2.75rem);   /* 44 @1920 */
--text-stamp: clamp(2rem, 2.1vw, 2.5rem);       /* 40 */
--text-key: clamp(2.75rem, 2.9vw, 3.5rem);      /* 56 */
--text-section: 0.9375rem;                      /* 15, caps */
--text-agent-name: 1.0625rem;                   /* 17 */
--text-statement: clamp(1.0625rem, 1vw, 1.1875rem); /* 19 */
--text-body: clamp(1rem, 0.95vw, 1.125rem);     /* 18 */
--text-arabic: clamp(1.1875rem, 1.1vw, 1.3125rem);
--text-caption: 0.9375rem;                      /* 15 */
--text-chip: 0.875rem;                          /* 14 */
--text-map-station: 0.875rem; --text-map-landmark: 0.8125rem; --text-grid: 0.75rem;
--header-height: 4rem; --margin-width: clamp(26rem, 34vw, 40rem); --tap: 44px;
```

Component classes (P1 builds them in `shell.css`; the other parts only use them):
- `.section-label`: the only caps role.
- `.margin-entry` (with `.margin-entry__who`, `__statement`, `__meta`).
- `.stamp` (`--fault` and `--ok` variants).
- `.key-number`.
- `.chip` (sentence case).
- Buttons: `.btn` (`--ink` primary, `--ghost`), plus `.btn__sub` for sublabels.
- `.field` (label, control, hint, error): text input, textarea, number input with unit suffix, and select with an SVG chevron.
- `.switch` (with an on/off text).
- `.slider`: 2 px ink track, square ink thumb, 44 px hit area.
- `.param-row`: label, technical name, number field, slider, provenance chip, changed dot, reset.
- `.segmented`.
- `.drawer`.
- `.notice`.
- `.progress-rule`.

Every control is at least 44 px tall on touch, has a visible focus ring, and covers the hover, active, disabled (not beige: ink at 40% on paper with a dashed border), loading and error states.

## 3. Shell header (P1)

- **Lockup:** "Mansoub منسوب" with a small gauge-tick mark (inline SVG) (F52).
- **Nav:** Cover (`/`), Ops Room (`/flood-ops`), Scenario Lab (`/lab`), RESILYX (`/resilyx`).
- **Mode badge:** always visible: "Live · online" or "Demo · offline" (F26).
- **Settings:** holds only demo mode (a labelled switch), motion and council pace (F27, F28).

## 4. Map label layer (P2: `frontend/shared/map.js`, `map.css`)

- Fix B1 (`offlineGroup.bringToBack`).
- Labels:
  - Priority: fault station > stations > trucks > reports > landmarks (F20).
  - Use screen-space collision avoidance. Drop a lower-priority label rather than overlap it.
  - Station labels use `--font-semi` 600 at 14 px on a paper halo (text-shadow), with no box. Landmark labels are 13 px muted ink, not red (F9).
  - Unnamed landmarks are hidden: any name that is empty or matches `/\d{6,}/` (F21).
  - Names are English-first (`name_en`); Arabic text renders in `--font-ar` (F22).
- **Fault station** (`setFault(stationId, {capacityPct})`): a 28 px red square, a ring, and the label "FAULT · 40% capacity".
- **Flood fill:** depth ramp at 0.55 fill opacity with a 1.5 px darker outline, the same on every page (F23).
- `setFlood(result, {source: "reported"|"modelled"})` adds the source to the legend title ("Reported depth (residents)" / "Modelled depth (engine)") (F6).
- **Text sizes:** grid labels at `--text-grid` (12 px, never smaller, including on mobile), tooltips at 14 px (B7). No tick may collide with the frame corner (F47).
- **Touch targets:** Leaflet zoom, workbench buttons and toggles are at least 44 px on touch (B6). Workbench colour options sit in a 3+2 grid with SVG chevrons (F29).
- **Keyboard:** markers get `tabindex=-1`, except labelled stations and the fault (F30).
- **New API, additive only:**
  - `setFault`;
  - `highlight({catchments, stations}, on)` for hover-linking;
  - `setVerdict(text)`: a one-line verdict strip on the map frame (F3);
  - `setStale(bool)`: dims the flood layer (F4).

## 5. URLs that link the pages (all parts)

- `/lab?preset=<id>` loads a preset without running it. `/lab?autoplay=<id>` loads it and runs it.
- `/flood-ops?autoplay=1` runs the replay.
- Ops, after the stamp: "Test this in the Scenario Lab →" links to `/lab?preset=dec2-replay` (F51).
- Lab, in the consensus stamp: "See how the agent found it from residents' reports →" links to `/flood-ops?autoplay=1`.
- RESILYX margin: "Same council method, different hazard" with a link to `/lab`.
- The cover `/` links all three, in story order.

## 6. Lab model API (P4)

`GET /api/v1/lab/model` returns:

```json
{
  "params": [{"name":"runoff_c","label":"Share of rain that becomes runoff","default":0.5,"min":0.1,"max":0.95,"scale":"linear","provenance":"assumed","note":"…"},
             {"name":"inlet_capture","label":"Share of runoff entering the sewer","default":0.012,"min":0.005,"max":1.0,"scale":"log","provenance":"calibrated","note":"…"},
             {"name":"base_flow_fraction", …}, {"name":"ponding_fraction", "default":0.0008, "scale":"log", …}],
  "stations": [{"id":"LS-CITY-CENTER","name_en":"City Center lift station","capacity_lps":473.21,"provenance":"derived"}],
  "trucks_available": {"default":25,"min":0,"max":200,"provenance":"sourced"},
  "constants": [{"name":"flood_threshold_cm","value":3,"provenance":"assumed"}, {"name":"truck_capacity_m3","value":30,…}]
}
```

Defaults come from `ScenarioParams` and from the existing assumptions, never from hard-coded copies.

`ScenarioInput` gains an optional `trucks_available` (0–200; the default is the environment value), which simulate, council and dispatch use. Simulate requests send only the parameters the user changed (F1).

## 7. Cover sheet (P6)

`GET /` serves `frontend/home.html`, a sheet in the same world:
- the title "Mansoub · New Cairo flood operations";
- one paragraph on 2 Dec 2026: "many reports, one cause";
- three entries in story order:
  1. Ops Room: the agent finds the cause from residents' reports;
  2. Scenario Lab: draw any storm or fault and watch five agents reach a prediction;
  3. RESILYX: the same method on a heat-stress exercise (fictional network);
- a small honesty block on provenance.

`/?autoplay=1` still serves the Ops replay (keep the existing behaviour). Record the change in the decision log.
