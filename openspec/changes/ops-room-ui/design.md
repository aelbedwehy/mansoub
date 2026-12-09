# Design: ops-room-ui

## Context

- **API (from `incident-diagnosis`):** response shapes are in that change's `design.md` §6 and in its specs. The network may be the test fixture until `new-cairo-network` lands, so the page must not hardcode station ids. It reads them from `/api/v1/network`.
- **Old page:** `frontend/index.html` + `app.js` (3,400 lines, English, Miami). We do not touch them beyond moving their route to `/cascade`.
- **Existing assets:** Leaflet 1.9.4 from unpkg is already used.

## Goals / Non-Goals

**Goals:**
- One screen that tells the 2 Dec story in under 20 seconds.
- Honest labels throughout.
- Arabic that reads naturally.

**Non-Goals:**
- A framework or a build step.
- Reusing `app.js`.
- Theming toggles.
- A mobile-first layout.

## Decisions

### 1. A separate page, with no build
`frontend/ops.html`, `ops.css` and `ops.js` are plain ES (no modules needed), loaded from `/static/`. The target is ≤ 700 lines of JS. **Never assign user or report text through `innerHTML`.** Use `textContent` and `document.createElement` for anything that came from the API.

### 2. Routing
- In `main.py`, `GET /` returns `ops.html`.
- A new `GET /cascade` returns `index.html`.
- Search `frontend/app.js` and `index.html` for hard links to `/`. Change them to `/cascade` only where the old page links to *itself*.

### 3. Visual direction: night operations-room cartography
This is a control room on a rainy night: dark map, calm panels, and colour used only as meaning.

**Tokens** (CSS custom properties in `ops.css`):
- **Surfaces:**
  - `--bg` `oklch(18% 0.02 250)`
  - `--panel` `oklch(22% 0.02 250)`
  - `--line` `oklch(32% 0.02 250)`
  - `--text` `oklch(94% 0.01 250)`
  - `--muted` `oklch(72% 0.02 250)`
- **Water depth (severity), a sequential blue ramp:**

  | Token | Value | Label |
  | --- | --- | --- |
  | `--sev-ankle` | `oklch(80% 0.08 230)` | ankle |
  | `--sev-tire` | `oklch(68% 0.12 235)` | tire |
  | `--sev-knee` | `oklch(56% 0.15 245)` | knee |
  | `--sev-seat` | `oklch(45% 0.17 255)` | car seat |
  | `--sev-unknown` | `oklch(60% 0.02 250)` | unknown |

  Depth reads as "darker = deeper".
- **Fault:** `--fault` `oklch(63% 0.2 25)`, red. Used only for the diagnosed station and its catchments' outline.
- **Plan / action:** `--action` `oklch(78% 0.14 85)`, amber, for the trucks.
- **Provenance chips:** outlined pills with **no fill colour**, so they never compete with the semantic colours. Each chip has a different border style:

  | Chip | Border |
  | --- | --- |
  | `مصدر` | solid |
  | `مشتق` | dashed |
  | `افتراض` | dotted |
  | `معاد بناؤه` | double |

**Typography:**
- IBM Plex Sans Arabic, weights 400 and 600, `font-display: swap`.
- Use `font-variant-numeric: tabular-nums` in the plan table.
- Numbers are shown with `toLocaleString('ar-EG')`.
- Scale: 13 / 15 / 18 / 24 px. The header title is 24/600.

**Layout** (CSS grid, `dir="rtl"`):
- A 56 px header:
  - brand «منسوب — غرفة عمليات التجمع»;
  - the replay button (primary, amber);
  - the mode badge;
  - the legend toggle;
  - a link to `/cascade`.
- The body is a 400 px side panel on the right (the first column in RTL), with the map filling the rest.
- The panel stacks three sections, each with a sticky heading:
  1. «البلاغات», with the input on top;
  2. «تفكير الوكيل», the trace;
  3. «خطة التحرك».

**Map:**
- **Basemap:** CARTO `dark_all` raster tiles, with attribution, no key.
- **Layers, from bottom to top:**
  1. catchments (fill opacity 0.08, stroke `--line`);
  2. pipes, if present (0.35 opacity, 1 px);
  3. stations (14 px squares; the plant is a hexagon via a CSS clip-path divIcon);
  4. landmarks (6 px dots);
  5. report pins (12 px circles filled with the severity colour, with a white 1.5 px ring).
- **Fault state:** the station square turns `--fault` and pulses once (scale 1 → 1.3 → 1, 600 ms, transform only). Its catchments get a `--fault` 2 px outline.
- **Trucks:** an amber badge «🚛 ٥» anchored at each location.

**Motion:**
- Only `transform` and `opacity`.
- Pins drop in with 180 ms ease-out (`translateY(-8px)` → 0, opacity 0 → 1).
- With `prefers-reduced-motion`, there is no transition.

### 4. The replay clock
- The replay calls the API once, then schedules steps with `setTimeout` at `t_offset_min * 500 ms`.
- After the last report, wait 800 ms, then show the catchment highlight. Wait another 800 ms for the station fault, and another 800 ms for the plan.
- The trace panel reveals the trace steps one per 250 ms after the station step.
- Clicking replay again clears all timers and layers first.

### 5. Live entry
1. The input POSTs to `/api/v1/triage`, then adds the report to the on-screen list.
2. The page then POSTs every on-screen report text to `/api/v1/incidents/diagnose` and re-renders the diagnosis and the plan.
3. While a request is in flight, the button is disabled. Errors show «تعذّر تحليل البلاغ، حاول تاني» inline, and the existing state is kept.

### 6. Arabic copy
All strings live in one `const T = {…}` at the top of `ops.js`. Severity labels:

| Severity | Label |
| --- | --- |
| `ankle` | «لحد الكعب» |
| `tire` | «لحد الكاوتش» |
| `knee` | «لحد الركبة» |
| `car_seat` | «لحد كراسي العربية» |
| `unknown` | «عمق غير معروف» |

Hypothesis labels:
- `station_fault`: «عطل في محطة رفع»
- `local_blockage`: «انسداد موضعي»
- `insufficient_evidence`: «البلاغات غير كافية»

### 7. Verification
Use the existing verify-mansoub `screenshot.sh` (headless Chrome) for screenshots at 1440×900 and 768×1024. The replay end state is captured by adding the `?autoplay=1` query param. It starts the replay on load and sets `document.body.dataset.replayDone="1"` when finished. Chrome's `--virtual-time-budget` makes the screenshot wait for it.

## Risks / Trade-offs

- **[The fixture network looks fake on the map]:** the provenance chips say «افتراض». The real generated network replaces it when `new-cairo-network` lands, with no UI change.
- **[CARTO tiles rate-limit or are blocked]:** the map still works with no tiles. Catchments and stations are vector layers.
- **[Arabic shaping in Leaflet popups]:** popups inherit `dir="rtl"` from a wrapper element with `dir="rtl"` set explicitly.

## Migration Plan

`/` changes meaning. Anyone who bookmarked the old page uses `/cascade`. Rollback is reverting the route lines.
