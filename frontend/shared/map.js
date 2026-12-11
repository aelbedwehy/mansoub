/* Mansoub Map Workbench — shared Leaflet module (OpenSpec ui-remake-demo-mode, Part 3).
 *
 * One survey-sheet map for Ops Room and Scenario Lab. No build step: plain ES
 * module served from /static/shared/map.js. Requires Leaflet 1.9.4 as a global
 * `L` (Part 2 self-hosts it under /static/vendor/leaflet/; the dev page falls
 * back to unpkg). Uses CSS custom properties with fallbacks from map.css so the
 * workbench renders standalone before Part 1 tokens land.
 *
 *   import { createWorkbench } from "/static/shared/settings.js"; // settings store
 *   import { createWorkbench } from "/static/shared/map.js";
 *   const wb = createWorkbench(containerEl, { page: "ops", network });
 *
 * `network` is the /api/v1/network payload ({stations, catchments, landmarks,
 * pipes}) plus an optional `detail` promise/value for /api/v1/network/detail
 * ({pipes, manholes}). Basemap choice: `auto` resolves to `offline-streets`
 * in demo mode, and to `offline-streets` everywhere else too — the offline
 * streets ARE the survey sheet, so they are the default in every mode.
 */
import { settings } from "/static/shared/settings.js";
import { BRAND } from "/static/shared/brand.js";

const LAYER_IDS = [
  "catchments",
  "stations",
  "trunk",
  "detail",
  "manholes",
  "landmarks",
  "reports",
  "hazards",
  "flood",
];

const LAYER_META = {
  catchments: { label: "Catchments", hint: "drainage areas", swatch: "fill", color: "#2E6FB0" },
  stations: { label: "Stations", hint: "lift stations + plant", swatch: "sq", color: "#111111" },
  trunk: { label: "Trunk pipes", hint: "main sewers", swatch: "line", color: "#4A443A" },
  detail: { label: "Detail pipes", hint: "zoom 15+", swatch: "line", color: "#8A7F6A" },
  manholes: { label: "Manholes", hint: "zoom 16+", swatch: "sq", color: "#8A7F6A" },
  landmarks: { label: "Landmarks", hint: "named places", swatch: "sq", color: "#6F3E1C" },
  reports: { label: "Reports", hint: "resident pins", swatch: "sq", color: "#2E6FB0" },
  hazards: { label: "Hazards", hint: "lab shapes", swatch: "sq", color: "#C3302A" },
  flood: { label: "Flood result", hint: "depth fill", swatch: "fill", color: "#1D4E85" },
};

const DEFAULT_LAYERS = {
  catchments: { visible: true, opacity: 0.55 },
  stations: { visible: true, opacity: 1 },
  trunk: { visible: true, opacity: 1 },
  detail: { visible: true, opacity: 0.6 },
  manholes: { visible: false, opacity: 1 },
  landmarks: { visible: true, opacity: 1 },
  reports: { visible: true, opacity: 1 },
  hazards: { visible: true, opacity: 1 },
  flood: { visible: true, opacity: 1 },
};

const DETAIL_MIN_ZOOM = 15;
const MANHOLE_MIN_ZOOM = 16;

/* Online basemaps. These URL templates are the ONLY http(s) asset URLs in the
 * frontend; they are never requested while settings.get("demoMode") is true. */
const ONLINE_BASEMAPS = {
  dark: {
    label: "Dark",
    tag: "online",
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    options: {
      maxZoom: 20,
      subdomains: "abcd",
      attribution: "© OpenStreetMap contributors © CARTO",
    },
  },
  light: {
    label: "Light",
    tag: "online",
    url: "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    options: {
      maxZoom: 20,
      subdomains: "abcd",
      attribution: "© OpenStreetMap contributors © CARTO",
    },
  },
  satellite: {
    label: "Satellite",
    tag: "online",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    options: {
      maxZoom: 19,
      attribution: "Imagery © Esri, Maxar, Earthstar Geographics",
    },
  },
  topo: {
    label: "Topo",
    tag: "online",
    url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    options: {
      maxZoom: 17,
      subdomains: "abc",
      attribution: "© OpenStreetMap contributors, SRTM | style © OpenTopoMap (CC-BY-SA)",
    },
  },
};

const OFFLINE_BASEMAPS = {
  "offline-streets": { label: "Survey streets", tag: "offline" },
  "offline-relief": { label: "Terrain relief", tag: "offline" },
  none: { label: "None", tag: "offline" },
};

const BASEMAP_IDS = ["auto", "dark", "light", "satellite", "topo", "offline-streets", "offline-relief", "none"];

const BASEMAP_LABEL = {
  auto: "Auto",
  dark: "Dark",
  light: "Light",
  satellite: "Satellite",
  topo: "Topo",
  "offline-streets": "Survey streets",
  "offline-relief": "Terrain relief",
  none: "None",
};

const COLOR_MODES = ["depth", "load", "elevation", "provenance", "rain"];
const COLOR_LABEL = {
  depth: "Depth",
  load: "Load",
  elevation: "Elevation",
  provenance: "Provenance",
  rain: "Rain",
};

/* Survey-blue depth ramp (ankle → car seat). */
const DEPTH_RAMP = ["#9CC3E6", "#5B9BD5", "#2E6FB0", "#1D4E85"];
const DEPTH_LABELS = ["ankle", "tire", "knee", "car seat"];
const OK_GREEN = "#6E9B4F";
const WARN_AMBER = "#C9822B";
const FAULT_RED = "#C3302A";
const CONTOUR_BROWN = "#9A5B2E";
const NEUTRAL_FILL = "#D8D0BC";

const PROVENANCE_COLOR = {
  sourced: "#2E6FB0",
  derived: "#9A5B2E",
  assumed: "#E9E3D3",
  calibrated: "#C9822B",
  reconstructed: "#C3302A",
  real: "#2E6FB0",
};

const STREET_STYLE = {
  motorway: { color: "#111111", weight: 3 },
  trunk: { color: "#111111", weight: 2.5 },
  primary: { color: "#4A443A", weight: 2 },
  secondary: { color: "#9A5B2E", weight: 1.5 },
  tertiary: { color: "#9A5B2E", weight: 1.1 },
  residential: { color: "#8A7F6A", weight: 0.8 },
  service: { color: "#A89C83", weight: 0.6 },
};

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function svgEl(tag, attrs) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, String(v));
  return node;
}

function clamp01(v) {
  const n = Number(v);
  if (!Number.isFinite(n)) return 0;
  return Math.min(1, Math.max(0, n));
}

function fmtKm(meters) {
  if (!Number.isFinite(meters)) return "—";
  if (meters < 1000) return Math.round(meters) + " m";
  return (meters / 1000).toFixed(meters < 10000 ? 2 : 1) + " km";
}

function fmtCoord(value, isLat) {
  const abs = Math.abs(Number(value));
  const deg = Math.floor(abs);
  const min = Math.round((abs - deg) * 60);
  const hemi = isLat ? (Number(value) >= 0 ? "N" : "S") : Number(value) >= 0 ? "E" : "W";
  return deg + "°" + min + "′" + hemi;
}

function reducedMotion() {
  try {
    const attr = document.documentElement.dataset.motion;
    if (attr === "reduced") return true;
    if (attr === "full") return false;
  } catch {
    /* ignore */
  }
  try {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return false;
  }
}

function readLayers() {
  let stored;
  try {
    stored = settings.get("map.layers");
  } catch {
    stored = null;
  }
  const out = {};
  for (const id of LAYER_IDS) {
    const d = DEFAULT_LAYERS[id];
    const s = stored && stored[id];
    out[id] = {
      visible: s && typeof s.visible === "boolean" ? s.visible : d.visible,
      opacity: s && typeof s.opacity === "number" ? Math.min(1, Math.max(0, s.opacity)) : d.opacity,
    };
  }
  return out;
}

function persistLayers(layers) {
  try {
    settings.set("map.layers", layers);
  } catch {
    /* storage may be unavailable; the map still works */
  }
}

function readViews() {
  try {
    const v = settings.get("map.views");
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

function isDemoMode() {
  try {
    return settings.get("demoMode") === true;
  } catch {
    return false;
  }
}

function resolveBasemap(requested) {
  // Auto = satellite when online; demo mode and the recorded copy stay on offline streets.
  if (requested === "auto" || !BASEMAP_IDS.includes(requested)) return isDemoMode() ? "offline-streets" : "satellite";
  if (isDemoMode() && ONLINE_BASEMAPS[requested]) return "offline-streets";
  return requested;
}

function availableBasemaps() {
  if (isDemoMode()) return ["auto", "offline-streets", "offline-relief", "none"];
  return BASEMAP_IDS;
}

function depthBandColor(depthM) {
  const d = Number(depthM);
  if (!Number.isFinite(d)) return NEUTRAL_FILL;
  if (d < 0.15) return DEPTH_RAMP[0];
  if (d < 0.35) return DEPTH_RAMP[1];
  if (d < 0.6) return DEPTH_RAMP[2];
  return DEPTH_RAMP[3];
}

function loadColor(ratio) {
  const r = Number(ratio);
  if (!Number.isFinite(r)) return NEUTRAL_FILL;
  if (r < 0.7) return OK_GREEN;
  if (r < 0.9) return WARN_AMBER;
  return FAULT_RED;
}

function rainColor(mmH) {
  const r = Number(mmH);
  if (!Number.isFinite(r)) return NEUTRAL_FILL;
  if (r <= 0) return NEUTRAL_FILL;
  if (r < 10) return DEPTH_RAMP[0];
  if (r < 25) return DEPTH_RAMP[1];
  if (r < 50) return DEPTH_RAMP[2];
  return DEPTH_RAMP[3];
}

export function createWorkbench(container, opts) {
  if (!container) throw new Error("createWorkbench: container element is required");
  if (!window.L) throw new Error("createWorkbench: Leaflet (window.L) is not loaded");
  const L = window.L;
  const options = opts || {};
  const page = options.page === "lab" ? "lab" : "ops";

  const wbState = {
    layers: readLayers(),
    basemap: resolveBasemap(safeGet("map.basemap", "auto")),
    colorBy: safeGet("map.colorBy", "depth"),
    labelDensity: safeGet("map.labels", "some"),
    flood: null,
    floodSource: null,
    stale: false,
    faultStationId: null,
    faultPct: null,
    highlightedCatchments: new Set(),
    highlightedStations: new Set(),
    elevStats: null,
    elevPromise: null,
    destroyed: false,
    measuring: false,
    measurePoints: [],
    listeners: new Map(),
    catchmentById: new Map(),
    catchmentProps: new Map(),
    stationById: new Map(),
    stationProps: new Map(),
    stationLoad: new Map(),
    rainByCatchment: new Map(),
    depthByCatchment: new Map(),
    labelMarkers: [],
    reportMarkers: [],
    cullQueued: false,
    pulseTimers: [],
  };
  if (!COLOR_MODES.includes(wbState.colorBy)) wbState.colorBy = "depth";
  if (!["none", "some", "all"].includes(wbState.labelDensity)) wbState.labelDensity = "some";

  function safeGet(key, fallback) {
    try {
      const v = settings.get(key);
      return v === undefined || v === null ? fallback : v;
    } catch {
      return fallback;
    }
  }

  /* ---------- DOM skeleton ---------- */
  container.classList.add("mwb-root");
  container.setAttribute("data-page", page);
  const frame = el("div", "mwb-frame");
  const cornerTL = el("div", "mwb-corner mwb-corner-tl");
  const rulerTop = el("div", "mwb-ruler mwb-ruler-top");
  rulerTop.setAttribute("aria-hidden", "true");
  const cornerTR = el("div", "mwb-corner mwb-corner-tr");
  const rulerLeft = el("div", "mwb-ruler mwb-ruler-left");
  rulerLeft.setAttribute("aria-hidden", "true");
  const stage = el("div", "mwb-stage");
  const mapEl = el("div", "mwb-map");
  mapEl.setAttribute("role", "application");
  mapEl.setAttribute("aria-label", page === "lab" ? "Scenario Lab survey map of New Cairo" : "Ops Room survey map of New Cairo");
  const gridSvg = svgEl("svg", { class: "mwb-grid-svg", "aria-hidden": "true" });
  stage.appendChild(mapEl);
  stage.appendChild(gridSvg);
  const rulerRight = el("div", "mwb-ruler mwb-ruler-right");
  rulerRight.setAttribute("aria-hidden", "true");
  const cornerBL = el("div", "mwb-corner mwb-corner-bl");
  const rulerBottom = el("div", "mwb-ruler mwb-ruler-bottom");
  rulerBottom.setAttribute("aria-hidden", "true");
  const cornerBR = el("div", "mwb-corner mwb-corner-br");
  frame.appendChild(cornerTL);
  frame.appendChild(rulerTop);
  frame.appendChild(cornerTR);
  frame.appendChild(rulerLeft);
  frame.appendChild(stage);
  frame.appendChild(rulerRight);
  frame.appendChild(cornerBL);
  frame.appendChild(rulerBottom);
  frame.appendChild(cornerBR);

  const margin = el("div", "mwb-margin");
  const scaleWrap = el("div", "mwb-scale-wrap");
  const north = el("span", "mwb-north", "N ↑");
  north.setAttribute("aria-label", "North is up");
  const scaleBar = el("div", "mwb-scale-bar");
  const scaleTrack = el("div", "mwb-scale-track");
  const segDark = el("span", "mwb-scale-seg-dark");
  const segLight = el("span", "mwb-scale-seg-light");
  scaleTrack.appendChild(segDark);
  scaleTrack.appendChild(segLight);
  const scaleLabels = el("div", "mwb-scale-labels");
  const scaleZero = el("span", null, "0");
  const scaleEnd = el("span", null, "");
  scaleLabels.appendChild(scaleZero);
  scaleLabels.appendChild(scaleEnd);
  scaleBar.appendChild(scaleTrack);
  scaleBar.appendChild(scaleLabels);
  scaleWrap.appendChild(north);
  scaleWrap.appendChild(scaleBar);
  const marginLegend = el("div", "mwb-margin-legend");
  marginLegend.setAttribute("aria-live", "polite");
  const marginAttr = el("span", "mwb-margin-attr", "");
  margin.appendChild(scaleWrap);
  margin.appendChild(marginLegend);
  margin.appendChild(marginAttr);
  container.appendChild(frame);
  container.appendChild(margin);

  /* ---------- verdict strip + stale tag (frame furniture) ---------- */
  const verdictStrip = el("div", "mwb-verdict");
  verdictStrip.setAttribute("aria-live", "polite");
  verdictStrip.hidden = true;
  stage.appendChild(verdictStrip);
  const staleTag = el("span", "mwb-stale-tag", "Out of date");
  staleTag.hidden = true;
  stage.appendChild(staleTag);

  function setVerdict(text) {
    const value = typeof text === "string" ? text.trim() : "";
    if (!value) {
      verdictStrip.hidden = true;
      verdictStrip.replaceChildren();
      return;
    }
    verdictStrip.replaceChildren(document.createTextNode(value));
    // Re-set the accessible name without touching markup.
    verdictStrip.setAttribute("aria-label", value);
    verdictStrip.hidden = false;
  }

  function setStale(on) {
    wbState.stale = on === true || on === "true";
    staleTag.hidden = !wbState.stale;
    container.classList.toggle("mwb-is-stale", wbState.stale);
    repaintFlood();
  }

  /* ---------- Leaflet map ---------- */
  /* Leaflet zoom lives bottom-left: top-left belongs to the workbench toolbar.
   * On narrow screens (< 900 px) it moves to the bottom-right so it never
   * covers station labels (round-2 mobile fix). */
  function isNarrow() {
    try {
      if (typeof window.matchMedia === "function" && window.matchMedia("(max-width: 899px)").matches) return true;
    } catch {
      /* ignore */
    }
    try {
      if (typeof window.innerWidth === "number" && window.innerWidth < 900) return true;
    } catch {
      /* ignore */
    }
    try {
      if (container && container.clientWidth > 0 && container.clientWidth < 900) return true;
    } catch {
      /* ignore */
    }
    return false;
  }

  const map = L.map(mapEl, { zoomControl: false, zoomSnap: 0.25, attributionControl: false }).setView([30.035, 31.47], 12);
  let zoomControl = L.control.zoom({ position: isNarrow() ? "bottomright" : "bottomleft" });
  zoomControl.addTo(map);
  function placeZoom() {
    const want = isNarrow() ? "bottomright" : "bottomleft";
    let current;
    try {
      current = zoomControl && zoomControl.getPosition ? zoomControl.getPosition() : null;
    } catch {
      current = "unknown";
    }
    if (current === want) return;
    try {
      if (zoomControl) map.removeControl(zoomControl);
    } catch {
      /* not added */
    }
    zoomControl = L.control.zoom({ position: want });
    zoomControl.addTo(map);
  }
  const canvasRenderer = L.canvas({ padding: 0.5 });

  const layerGroups = {};
  for (const id of LAYER_IDS) layerGroups[id] = L.layerGroup();
  // Catchments paint order: flood fill below catchment boundaries.
  layerGroups.flood.addTo(map);

  const onlineTileLayers = {};
  for (const [id, def] of Object.entries(ONLINE_BASEMAPS)) {
    onlineTileLayers[id] = L.tileLayer(def.url, def.options);
  }
  let activeTileLayer = null;
  const offlineGroup = L.layerGroup();
  let hillshadeLayer = null;
  let streetsLayer = null;
  let contoursLayer = null;
  let offlineLoadedFor = null;

  /* Paint order, bottom to top: basemap, flood, catchments, pipes,
   * markers, labels. Leaflet draws vectors in overlayPane, markers in
   * markerPane and permanent tooltips in tooltipPane, so panes already
   * separate markers from labels; this pass orders the vector groups and
   * pins the offline survey sheet underneath everything (B1). */
  const PAINT_ORDER = ["flood", "catchments", "detail", "trunk", "manholes", "reports", "hazards", "landmarks", "stations"];

  function sendOfflineToBack() {
    offlineGroup.eachLayer((child) => {
      const sendBack = (layer) => {
        if (layer && typeof layer.bringToBack === "function") {
          try {
            layer.bringToBack();
          } catch {
            /* a group that is not on the map yet */
          }
        }
      };
      if (child && typeof child.eachLayer === "function") child.eachLayer(sendBack);
      else sendBack(child);
    });
  }

  function fixLayerOrder() {
    sendOfflineToBack();
    for (const id of PAINT_ORDER) {
      const group = layerGroups[id];
      if (!group || !map.hasLayer(group)) continue;
      group.eachLayer((layer) => {
        if (layer && typeof layer.bringToFront === "function") {
          try {
            layer.bringToFront();
          } catch {
            /* markers and canvas paths order via their panes */
          }
        }
      });
    }
  }

  function setAttribution() {
    const id = wbState.basemap;
    let text = "© OpenStreetMap contributors (ODbL) · Copernicus GLO-30";
    if (ONLINE_BASEMAPS[id]) text = ONLINE_BASEMAPS[id].options.attribution + " · network: " + BRAND.name + " derived";
    else if (id === "none") text = BRAND.name + " derived network · no basemap";
    marginAttr.textContent = text;
  }

  function offlineStyle(feature, kind) {
    const props = (feature && feature.properties) || {};
    if (kind === "streets") {
      const cls = STREET_STYLE[props.class] || STREET_STYLE.residential;
      return { color: cls.color, weight: cls.weight, opacity: 0.9, renderer: canvasRenderer, interactive: false };
    }
    if (kind === "landuse") {
      return { color: CONTOUR_BROWN, weight: 1, fillColor: "#DDE4C4", fillOpacity: 0.7, renderer: canvasRenderer, interactive: false };
    }
    const major = props.major === true;
    return { color: CONTOUR_BROWN, weight: major ? 1.2 : 0.6, opacity: major ? 0.85 : 0.6, renderer: canvasRenderer, interactive: false };
  }

  async function ensureOfflineLoaded() {
    if (offlineLoadedFor === wbState.basemap && offlineGroup.getLayers().length > 0) return;
    offlineGroup.clearLayers();
    hillshadeLayer = null;
    streetsLayer = null;
    contoursLayer = null;
    const base = "/static/basemap";
    try {
      if (wbState.basemap === "offline-relief") {
        const meta = await (await fetch(base + "/hillshade.json")).json();
        const bounds = meta.bounds;
        hillshadeLayer = L.imageOverlay(base + "/hillshade.png", bounds, { opacity: 0.95, interactive: false });
        hillshadeLayer.addTo(offlineGroup);
      }
      if (wbState.basemap === "offline-streets" || wbState.basemap === "offline-relief") {
        const [landuse, streets, contours] = await Promise.all([
          fetch(base + "/landuse.geojson").then((r) => (r.ok ? r.json() : null)),
          fetch(base + "/streets.geojson").then((r) => (r.ok ? r.json() : null)),
          fetch(base + "/contours.geojson").then((r) => (r.ok ? r.json() : null)),
        ]);
        if (landuse && landuse.features && landuse.features.length > 0) {
          L.geoJSON(landuse, { style: (f) => offlineStyle(f, "landuse") }).addTo(offlineGroup);
        }
        if (streets && streets.features) {
          streetsLayer = L.geoJSON(streets, { style: (f) => offlineStyle(f, "streets") });
          streetsLayer.addTo(offlineGroup);
        }
        if (contours && contours.features) {
          contoursLayer = L.geoJSON(contours, { style: (f) => offlineStyle(f, "contours") });
          contoursLayer.addTo(offlineGroup);
        }
      }
    } catch {
      /* offline assets are optional; the cream sheet still shows */
    }
    offlineLoadedFor = wbState.basemap;
  }

  async function applyBasemap() {
    const id = resolveBasemap(wbState.basemap);
    wbState.basemap = id;
    if (activeTileLayer && map.hasLayer(activeTileLayer)) map.removeLayer(activeTileLayer);
    activeTileLayer = null;
    if (map.hasLayer(offlineGroup)) map.removeLayer(offlineGroup);
    if (ONLINE_BASEMAPS[id]) {
      activeTileLayer = onlineTileLayers[id];
      activeTileLayer.addTo(map);
      if (streetsLayer || contoursLayer) {
        // Keep the survey ink readable over imagery: streets stay on top.
        ensureOfflineOverlayOverImagery(id);
      }
    } else if (id === "offline-streets" || id === "offline-relief") {
      await ensureOfflineLoaded();
      offlineGroup.addTo(map);
      fixLayerOrder();
    }
    setAttribution();
    syncBasemapButtons();
    try {
      settings.set("map.basemap", wbState.rawBasemap || id);
    } catch {
      /* ignore */
    }
  }

  async function ensureOfflineOverlayOverImagery() {
    // Contours over satellite/topo keep the survey identity on online basemaps.
    try {
      const base = "/static/basemap";
      const contours = await fetch(base + "/contours.geojson").then((r) => (r.ok ? r.json() : null));
      if (contours && contours.features && !wbState.destroyed) {
        L.geoJSON(contours, { style: (f) => offlineStyle(f, "contours") }).addTo(map);
      }
    } catch {
      /* optional */
    }
  }

  function setBasemap(id) {
    if (!BASEMAP_IDS.includes(id)) return;
    wbState.rawBasemap = id;
    wbState.basemap = resolveBasemap(id);
    offlineLoadedFor = null;
    applyBasemap();
  }

  /* ---------- network layers ---------- */
  function catchmentFillColor(props) {
    const id = props.id;
    switch (wbState.colorBy) {
      case "depth": {
        if (wbState.depthByCatchment.has(id)) return depthBandColor(wbState.depthByCatchment.get(id));
        return NEUTRAL_FILL;
      }
      case "load": {
        const stationId = props.station_id;
        if (stationId && wbState.stationLoad.has(stationId)) return loadColor(wbState.stationLoad.get(stationId));
        return NEUTRAL_FILL;
      }
      case "elevation": {
        const stats = wbState.elevStats;
        if (stats && stats[id] && Number.isFinite(stats[id].elev_mean_m)) return elevationColor(stats[id].elev_mean_m);
        return NEUTRAL_FILL;
      }
      case "provenance":
        return PROVENANCE_COLOR[props.provenance] || NEUTRAL_FILL;
      case "rain": {
        if (wbState.rainByCatchment.has(id)) return rainColor(wbState.rainByCatchment.get(id));
        return NEUTRAL_FILL;
      }
      default:
        return NEUTRAL_FILL;
    }
  }

  let elevMin = 0;
  let elevMax = 1;
  function elevationColor(meanM) {
    const t = Math.min(1, Math.max(0, (Number(meanM) - elevMin) / Math.max(1e-6, elevMax - elevMin)));
    // Low = pale cream-blue, high = deep survey blue.
    const stops = ["#E4E9DF", "#9CC3E6", "#2E6FB0", "#1D4E85"];
    const pos = t * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(pos));
    const f = pos - i;
    return mixHex(stops[i], stops[i + 1], f);
  }

  function mixHex(a, b, f) {
    const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
    const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
    const out = pa.map((v, i) => Math.round(v + (pb[i] - v) * f).toString(16).padStart(2, "0"));
    return ("#" + out.join("")).toUpperCase();
  }

  function catchmentStyle(feature) {
    const props = (feature && feature.properties) || {};
    return {
      color: "#4A443A",
      weight: 1,
      fillColor: catchmentFillColor(props),
      fillOpacity: catchmentFillOpacity(),
      renderer: canvasRenderer,
    };
  }

  function hasColorData() {
    switch (wbState.colorBy) {
      case "depth":
        return wbState.depthByCatchment.size > 0;
      case "load":
        return wbState.stationLoad.size > 0;
      case "elevation":
        return !!(wbState.elevStats && Object.keys(wbState.elevStats).length > 0);
      case "provenance":
        return wbState.catchmentById.size > 0;
      case "rain":
        return wbState.rainByCatchment.size > 0;
      default:
        return false;
    }
  }

  function pipeWeight(props) {
    const d = Number(props.diameter_mm ?? props.diameter ?? 300);
    if (!Number.isFinite(d)) return 2;
    return Math.min(6, Math.max(1.5, d / 250));
  }

  function trunkStyle(feature) {
    return {
      color: "#4A443A",
      weight: pipeWeight((feature && feature.properties) || {}),
      opacity: wbState.layers.trunk.opacity,
      renderer: canvasRenderer,
    };
  }

  function emitSelect(kind, id) {
    const bucket = wbState.listeners.get("select");
    if (!bucket) return;
    for (const fn of bucket) {
      try {
        fn({ kind, id });
      } catch {
        /* listener errors never break the map */
      }
    }
  }

  function stationIconHtml(isPlant, status) {
    const cls = isPlant ? "mwb-station-plant" : "mwb-station-sq";
    const extra = status ? " " + status : "";
    return { outer: "mwb-hit", inner: cls + extra };
  }

  function stationStatus(stationId) {
    const ratio = wbState.stationLoad.get(stationId);
    if (ratio === undefined || !Number.isFinite(Number(ratio))) return "";
    const r = Number(ratio);
    if (r >= 0.9) return "is-overloaded";
    if (r >= 0.7) return "is-stressed";
    return "is-ok";
  }

  function drawNetwork(network) {
    const net = network || {};
    const catchments = featuresOf(net.catchments);
    const stations = featuresOf(net.stations);
    const landmarks = landmarkList(net.landmarks);
    const pipes = featuresOf(net.pipes);

    for (const g of Object.values(layerGroups)) g.clearLayers();
    wbState.catchmentById.clear();
    wbState.catchmentProps.clear();
    wbState.stationById.clear();
    wbState.stationProps.clear();
    wbState.labelMarkers = [];
    wbState.reportMarkers = [];
    wbState.labelEntries = [];

    layerGroups.catchments.clearLayers();
    const catchmentLayer = L.geoJSON(catchments, {
      style: catchmentStyle,
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        if (props.id) {
          wbState.catchmentById.set(props.id, layer);
          wbState.catchmentProps.set(props.id, props);
        }
        layer.on("click", () => {
          if (props.id) emitSelect("catchment", props.id);
        });
        layer.bindPopup(() => catchmentPopup(props), { className: "mwb-popup" });
      },
    });
    catchmentLayer.addTo(layerGroups.catchments);
    layerGroups.catchments.addTo(map);

    layerGroups.trunk.clearLayers();
    if (pipes.length > 0) {
      L.geoJSON(pipes, {
        style: trunkStyle,
        onEachFeature: (feature, layer) => {
          layer.bindPopup(() => pipePopup(feature), { className: "mwb-popup" });
        },
      }).addTo(layerGroups.trunk);
    }

    for (const feature of stations) {
      const props = feature.properties || {};
      const coords = (feature.geometry && feature.geometry.coordinates) || [];
      const lat = coords[1];
      const lon = coords[0];
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
      const isPlant = props.kind === "treatment_plant";
      const parts = stationIconHtml(isPlant, stationStatus(props.id));
      const icon = L.divIcon({
        className: "",
        html: '<div class="' + parts.outer + '"><div class="' + parts.inner + '"></div></div>',
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      const marker = L.marker([lat, lon], { icon, title: props.name_en || props.id, keyboard: false });
      marker.bindPopup(() => stationPopup(props), { className: "mwb-popup" });
      marker.on("click", () => {
        if (props.id) emitSelect("station", props.id);
      });
      marker.on("add", applyMarkerTabOrder);
      marker.addTo(layerGroups.stations);
      if (props.id) {
        wbState.stationById.set(props.id, marker);
        wbState.stationProps.set(props.id, props);
      }
      if (props.name_en || props.id) {
        wbState.labelMarkers.push({ marker, group: "stations", kind: "station", stationId: props.id || null, text: String(props.name_en || props.id), nameAr: props.name_ar || null, critical: false });
      }
    }

    for (const lm of landmarks) {
      if (!Number.isFinite(lm.lat) || !Number.isFinite(lm.lon)) continue;
      const dotCls = "mwb-landmark-dot" + (lm.critical ? " is-critical" : "");
      const icon = L.divIcon({
        className: "",
        html: '<div class="mwb-hit"><div class="' + dotCls + '"></div></div>',
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      const marker = L.marker([lm.lat, lm.lon], { icon, title: lm.name_en || lm.id, keyboard: false });
      marker.bindPopup(() => landmarkPopup(lm), { className: "mwb-popup" });
      marker.on("click", () => {
        if (lm.id) emitSelect("landmark", lm.id);
      });
      marker.on("add", applyMarkerTabOrder);
      marker.addTo(layerGroups.landmarks);
      if (!isUnnamed(lm.name_en)) {
        wbState.labelMarkers.push({ marker, group: "landmarks", kind: "landmark", text: String(lm.name_en), nameAr: lm.name_ar || null, critical: false });
      }
    }

    applyLayerVisibility();
    refreshLabels();
    repaintFlood();
    refreshFaultVisual();
    applyMarkerTabOrder();
    fixLayerOrder();
    try {
      const bounds = layerGroups.catchments.getBounds();
      if (bounds && bounds.isValid()) map.fitBounds(bounds, { padding: [24, 24] });
    } catch {
      /* keep default view */
    }
  }

  function featuresOf(value) {
    if (!value) return [];
    if (Array.isArray(value)) return value;
    if (value.type === "FeatureCollection" && Array.isArray(value.features)) return value.features;
    return [];
  }

  function landmarkList(value) {
    const features = featuresOf(value);
    if (features.length > 0 && features[0].geometry) {
      return features.map((f) => {
        const props = f.properties || {};
        const coords = (f.geometry && f.geometry.coordinates) || [];
        return {
          id: props.id,
          name_ar: props.name_ar,
          name_en: props.name_en || props.name_ar,
          lat: coords[1],
          lon: coords[0],
          critical: props.critical,
          provenance: props.provenance,
          source: props.source,
        };
      });
    }
    return features;
  }

  function popupShell(titleText, provenance, source) {
    const root = el("div", "mwb-popup-body");
    const title = el("h3", "mwb-popup-title", titleText);
    const chipNode = provenanceChip(provenance, source);
    if (chipNode) title.appendChild(chipNode);
    root.appendChild(title);
    return root;
  }

  function provenanceChip(provenance, source) {
    const chipNode = el("span", "mwb-chip mwb-chip-" + (provenance || "assumed"));
    const labels = { sourced: "sourced", derived: "derived", assumed: "assumed", calibrated: "calibrated", reconstructed: "reconstructed", real: "sourced" };
    chipNode.textContent = labels[provenance] || String(provenance || "assumed");
    if ((provenance === "sourced" || provenance === "calibrated") && typeof source === "string" && /^https?:\/\//.test(source)) {
      const link = el("a", null, chipNode.textContent);
      link.href = source;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      chipNode.replaceChildren(link);
    }
    return chipNode;
  }

  function popupFacts(root, rows) {
    const dl = el("dl", "mwb-popup-dl");
    for (const [label, value] of rows) {
      dl.appendChild(el("dt", null, label));
      const dd = el("dd");
      if (typeof value === "string") dd.textContent = value;
      else if (value) dd.appendChild(value);
      dl.appendChild(dd);
    }
    root.appendChild(dl);
    return root;
  }

  function catchmentPopup(props) {
    const root = popupShell(props.id || "Catchment", props.provenance, props.source);
    const rows = [];
    if (props.station_id) rows.push(["Drains to", String(props.station_id)]);
    const stats = wbState.elevStats && wbState.elevStats[props.id];
    if (stats) rows.push(["Elevation", stats.elev_mean_m.toFixed(1) + " m mean"]);
    const depth = wbState.depthByCatchment.get(props.id);
    if (depth !== undefined) rows.push(["Flood depth", Number(depth).toFixed(2) + " m"]);
    if (rows.length > 0) popupFacts(root, rows);
    return root;
  }

  function stationPopup(props) {
    const root = popupShell(props.name_en || props.id, props.provenance, props.source);
    const rows = [];
    rows.push(["Kind", props.kind === "treatment_plant" ? "Treatment plant" : "Lift station"]);
    if (props.pumps !== null && props.pumps !== undefined) rows.push(["Pumps", String(props.pumps)]);
    const load = wbState.stationLoad.get(props.id);
    if (load !== undefined) rows.push(["Load", Math.round(Number(load) * 100) + "%"]);
    popupFacts(root, rows);
    return root;
  }

  function landmarkPopup(lm) {
    const root = popupShell(lm.name_en || lm.id, lm.provenance, lm.source);
    if (lm.critical) popupFacts(root, [["Priority", "critical"]]);
    return root;
  }

  function pipePopup(feature) {
    const props = (feature && feature.properties) || {};
    const root = popupShell(props.id || "Pipe", props.provenance || "derived", props.source);
    const rows = [];
    const d = props.diameter_mm ?? props.diameter;
    if (d !== null && d !== undefined) rows.push(["Diameter", String(d) + " mm"]);
    if (props.slope !== null && props.slope !== undefined) rows.push(["Slope", String(props.slope)]);
    if (rows.length > 0) popupFacts(root, rows);
    return root;
  }

  /* ---------- lazy detail + manholes ---------- */
  let detailData = options.detail || null;
  let detailPromise = null;

  function detailSource() {
    if (detailData) return Promise.resolve(detailData);
    if (!detailPromise) {
      detailPromise = fetch("/api/v1/network/detail")
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          detailData = data && data.pipes ? data : null;
          detailPromise = null;
          refreshDetailLayers();
          return detailData;
        })
        .catch(() => {
          detailPromise = null;
          return null;
        });
    }
    return detailPromise;
  }

  function buildDetailPipes(data) {
    layerGroups.detail.clearLayers();
    for (const feature of featuresOf(data && data.pipes)) {
      const geom = feature.geometry || {};
      if (geom.type !== "LineString" && geom.type !== "MultiLineString") continue;
      L.geoJSON(feature, {
        style: { color: "#8A7F6A", weight: 1.5, opacity: wbState.layers.detail.opacity, renderer: canvasRenderer },
        onEachFeature: (f, layer) => {
          layer.bindPopup(() => pipePopup(f), { className: "mwb-popup" });
        },
      }).addTo(layerGroups.detail);
    }
  }

  function buildManholes(data) {
    layerGroups.manholes.clearLayers();
    for (const feature of featuresOf(data && data.manholes)) {
      const coords = (feature.geometry || {}).coordinates || [];
      const lat = coords[1];
      const lon = coords[0];
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
      const props = feature.properties || {};
      const dot = L.circleMarker([lat, lon], {
        radius: 3,
        color: "#8A7F6A",
        weight: 1,
        fillColor: "#8A7F6A",
        fillOpacity: 0.9,
        opacity: wbState.layers.manholes.opacity,
        renderer: canvasRenderer,
        interactive: true,
        keyboard: false,
      });
      dot.bindPopup(() => {
        const root = popupShell(props.id || "Manhole", props.provenance || "derived", props.source);
        return root;
      }, { className: "mwb-popup" });
      dot.addTo(layerGroups.manholes);
    }
  }

  function toggleGroup(id, on) {
    const group = layerGroups[id];
    if (!group) return;
    if (on) {
      if (!map.hasLayer(group)) group.addTo(map);
    } else if (map.hasLayer(group)) {
      map.removeLayer(group);
    }
  }

  function refreshDetailLayers() {
    const zoom = map.getZoom();
    const wantDetail = wbState.layers.detail.visible && zoom >= DETAIL_MIN_ZOOM;
    const wantManholes = wbState.layers.manholes.visible && zoom >= MANHOLE_MIN_ZOOM;
    if ((wantDetail || wantManholes) && !detailData) {
      detailSource();
      toggleGroup("detail", false);
      toggleGroup("manholes", false);
      return;
    }
    if (detailData) {
      if (wantDetail) {
        if (layerGroups.detail.getLayers().length === 0) buildDetailPipes(detailData);
        toggleGroup("detail", true);
      } else {
        toggleGroup("detail", false);
      }
      if (wantManholes) {
        if (layerGroups.manholes.getLayers().length === 0) buildManholes(detailData);
        toggleGroup("manholes", true);
      } else {
        toggleGroup("manholes", false);
      }
    } else {
      toggleGroup("detail", false);
      toggleGroup("manholes", false);
    }
  }

  function applyLayerVisibility() {
    toggleGroup("catchments", wbState.layers.catchments.visible);
    toggleGroup("stations", wbState.layers.stations.visible);
    toggleGroup("trunk", wbState.layers.trunk.visible);
    toggleGroup("landmarks", wbState.layers.landmarks.visible);
    toggleGroup("reports", wbState.layers.reports.visible);
    toggleGroup("hazards", wbState.layers.hazards.visible);
    toggleGroup("flood", wbState.layers.flood.visible && hasFloodPaint());
    refreshDetailLayers();
    applyOpacities();
    fixLayerOrder();
  }

  function applyOpacities() {
    for (const [id, layer] of wbState.catchmentById) {
      void id;
      layer.setStyle({ fillOpacity: catchmentFillOpacity() });
    }
    layerGroups.trunk.eachLayer((l) => {
      if (l.setStyle) l.setStyle({ opacity: wbState.layers.trunk.opacity });
    });
    layerGroups.detail.eachLayer((l) => {
      if (l.setStyle) l.setStyle({ opacity: wbState.layers.detail.opacity });
    });
    for (const [stationId, marker] of wbState.stationById) {
      void stationId;
      const element = marker.getElement();
      if (element) element.style.opacity = String(wbState.layers.stations.opacity);
    }
    repaintFlood();
  }

  /* One flood fill rule on every page: depth ramp at 0.55 fill opacity
   * with a 1.5 px darker outline (F23). Stale results dim to 0.22. */
  const FLOOD_FILL_OPACITY = 0.55;
  const FLOOD_STALE_OPACITY = 0.22;
  const FLOOD_OUTLINE = "#163A63";

  function floodFillOpacity() {
    const base = wbState.stale ? FLOOD_STALE_OPACITY : FLOOD_FILL_OPACITY;
    return base * wbState.layers.flood.opacity;
  }

  // Stale results dim the whole flood picture: the overlay and the
  // catchment fills painted from the same result (F4).
  function catchmentFillOpacity() {
    return wbState.layers.catchments.opacity * (wbState.stale ? 0.4 : 1);
  }

  function hasFloodPaint() {
    return wbState.depthByCatchment.size > 0;
  }

  /* ---------- flood / reports / hazards overlays ---------- */
  function repaintFlood() {
    layerGroups.flood.clearLayers();
    if (!hasFloodPaint()) {
      toggleGroup("flood", false);
      // Still repaint catchment fills for the colour-by mode.
      for (const [id, layer] of wbState.catchmentById) {
        const props = wbState.catchmentProps.get(id) || { id };
        layer.setStyle({ fillColor: catchmentFillColor(props), fillOpacity: catchmentFillOpacity() });
      }
      renderLegend();
      return;
    }
    const affected = [];
    for (const [id, depth] of wbState.depthByCatchment) {
      const layer = wbState.catchmentById.get(id);
      const props = wbState.catchmentProps.get(id) || { id };
      const fill = wbState.colorBy === "depth" ? depthBandColor(depth) : catchmentFillColor(props);
      if (layer) layer.setStyle({ fillColor: wbState.colorBy === "depth" ? fill : catchmentFillColor(props), fillOpacity: catchmentFillOpacity() });
      if (layer) {
        affected.push(
          L.geoJSON(layer.toGeoJSON(), {
            style: { color: FLOOD_OUTLINE, weight: 1.5, fillColor: depthBandColor(depth), fillOpacity: floodFillOpacity(), renderer: canvasRenderer, interactive: false },
          })
        );
      }
    }
    // Repaint catchments without flood data under the active colour-by.
    for (const [id, layer] of wbState.catchmentById) {
      if (wbState.depthByCatchment.has(id)) continue;
      const props = wbState.catchmentProps.get(id) || { id };
      layer.setStyle({ fillColor: catchmentFillColor(props), fillOpacity: catchmentFillOpacity() });
    }
    for (const g of affected) g.addTo(layerGroups.flood);
    toggleGroup("flood", wbState.layers.flood.visible);
    refreshStationStatus();
    renderLegend();
  }

  function refreshStationStatus() {
    for (const [stationId, marker] of wbState.stationById) {
      const element = marker.getElement();
      if (!element) continue;
      const visual = element.querySelector(".mwb-station-sq, .mwb-station-plant");
      if (!visual) continue;
      if (stationId === wbState.faultStationId) {
        visual.classList.remove("is-ok", "is-stressed", "is-overloaded");
        visual.classList.add("is-fault");
        continue;
      }
      visual.classList.remove("is-fault", "is-ok", "is-stressed", "is-overloaded");
      const status = stationStatus(stationId);
      if (status) visual.classList.add(status);
    }
    applyHighlight();
  }

  function normalizeFlood(result) {
    wbState.depthByCatchment = new Map();
    wbState.stationLoad = new Map();
    wbState.rainByCatchment = new Map();
    if (!result || typeof result !== "object") return;
    if (result.depthByCatchment && typeof result.depthByCatchment === "object") {
      for (const [k, v] of Object.entries(result.depthByCatchment)) {
        if (Number.isFinite(Number(v))) wbState.depthByCatchment.set(k, Number(v));
      }
    }
    const loads = result.loadByStation || result.stationLoads || result.loads;
    if (loads && typeof loads === "object") {
      for (const [k, v] of Object.entries(loads)) {
        if (Number.isFinite(Number(v))) wbState.stationLoad.set(k, Number(v));
      }
    }
    const rain = result.rainByCatchment || result.rain_mm_h;
    if (rain && typeof rain === "object") {
      for (const [k, v] of Object.entries(rain)) {
        if (Number.isFinite(Number(v))) wbState.rainByCatchment.set(k, Number(v));
      }
    }
    // Diagnosis shape: affected catchments + faulty station imply mid-band depth.
    if (Array.isArray(result.affected_catchments)) {
      for (const id of result.affected_catchments) {
        if (!wbState.depthByCatchment.has(id)) wbState.depthByCatchment.set(id, 0.4);
      }
      if (result.station_id && !wbState.stationLoad.has(result.station_id)) {
        wbState.stationLoad.set(result.station_id, 1.0);
      }
    }
  }

  function setFlood(result, opts) {
    normalizeFlood(result);
    wbState.flood = result || null;
    const source = opts && (opts.source === "reported" || opts.source === "modelled") ? opts.source : null;
    wbState.floodSource = result ? source : null;
    if (!result) wbState.stale = false;
    if (result) staleTag.hidden = !wbState.stale;
    else staleTag.hidden = true;
    container.classList.toggle("mwb-is-stale", wbState.stale);
    repaintFlood();
  }

  function setReports(reports) {
    layerGroups.reports.clearLayers();
    wbState.reportMarkers = [];
    const list = Array.isArray(reports) ? reports : [];
    for (const item of list) {
      if (!item || !Number.isFinite(item.lat) || !Number.isFinite(item.lon)) continue;
      const sev = ["ankle", "tire", "knee", "car_seat"].includes(item.severity) ? item.severity : "unknown";
      const isTruck = item.kind === "truck";
      const icon = L.divIcon({
        className: "",
        html: '<div class="mwb-hit"><div class="' + (isTruck ? "mwb-truck-dot" : "mwb-report-pin sev-" + sev) + '"></div></div>',
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      const marker = L.marker([item.lat, item.lon], { icon, title: item.text || item.id, keyboard: false });
      marker.bindPopup(() => {
        const root = popupShell(item.id || "Report", item.provenance || "assumed", item.source);
        if (item.text) {
          const p = el("p", null, item.text);
          root.appendChild(p);
        }
        return root;
      }, { className: "mwb-popup" });
      marker.on("click", () => {
        if (item.id) emitSelect("report", item.id);
      });
      marker.on("add", applyMarkerTabOrder);
      marker.addTo(layerGroups.reports);
      const labelText = item.label || item.id || null;
      if (labelText) {
        wbState.reportMarkers.push({
          marker,
          group: "reports",
          kind: isTruck ? "truck" : "report",
          text: String(labelText),
          nameAr: null,
          critical: false,
        });
      }
    }
    applyLayerVisibility();
    refreshLabels();
  }

  function setHazards(hazards) {
    layerGroups.hazards.clearLayers();
    const list = Array.isArray(hazards) ? hazards : [];
    for (const hz of list) {
      if (!hz) continue;
      if (Array.isArray(hz.polygon) && hz.polygon.length >= 3) {
        const poly = L.polygon(hz.polygon, {
          color: FAULT_RED,
          weight: 2,
          fillColor: FAULT_RED,
          fillOpacity: 0.16 * wbState.layers.hazards.opacity,
          renderer: canvasRenderer,
        });
        poly.bindPopup(() => popupShell(hz.id || "Hazard", "assumed"), { className: "mwb-popup" });
        poly.on("click", () => {
          if (hz.id) emitSelect("hazard", hz.id);
        });
        poly.addTo(layerGroups.hazards);
      } else if (Number.isFinite(hz.lat) && Number.isFinite(hz.lon)) {
        const radius = Number.isFinite(Number(hz.radius_m)) ? Number(hz.radius_m) : 500;
        const circle = L.circle([hz.lat, hz.lon], {
          radius,
          color: FAULT_RED,
          weight: 2,
          fillColor: FAULT_RED,
          fillOpacity: 0.16 * wbState.layers.hazards.opacity,
          renderer: canvasRenderer,
        });
        const dotIcon = L.divIcon({
          className: "",
          html: '<div class="mwb-hit"><div class="mwb-hazard-fault"></div></div>',
          iconSize: [24, 24],
          iconAnchor: [12, 12],
        });
        const dot = L.marker([hz.lat, hz.lon], { icon: dotIcon, title: hz.id || "Hazard", keyboard: false });
        dot.on("add", applyMarkerTabOrder);
        dot.bindPopup(() => popupShell(hz.id || "Hazard", "assumed"), { className: "mwb-popup" });
        dot.on("click", () => {
          if (hz.id) emitSelect("hazard", hz.id);
        });
        circle.addTo(layerGroups.hazards);
        dot.addTo(layerGroups.hazards);
        if (hz.label) {
          const tip = L.tooltip({ permanent: true, direction: "top", className: "mwb-label mwb-label-hazard", opacity: 1 }).setContent(String(hz.label));
          dot.bindTooltip(tip);
        }
      }
    }
    applyLayerVisibility();
  }

  /* ---------- highlight (hover-linking from the margin) ---------- */
  function highlight(targets, on) {
    const want = on !== false;
    const t = targets || {};
    const catchments = Array.isArray(t.catchments) ? t.catchments : [];
    const stations = Array.isArray(t.stations) ? t.stations : [];
    if (want) {
      for (const id of catchments) wbState.highlightedCatchments.add(id);
      for (const id of stations) wbState.highlightedStations.add(id);
    } else {
      for (const id of catchments) wbState.highlightedCatchments.delete(id);
      for (const id of stations) wbState.highlightedStations.delete(id);
      if (catchments.length === 0 && stations.length === 0) {
        wbState.highlightedCatchments.clear();
        wbState.highlightedStations.clear();
      }
    }
    applyHighlight();
  }

  function applyHighlight() {
    for (const [id, layer] of wbState.catchmentById) {
      if (layer && layer.setStyle) {
        const hot = wbState.highlightedCatchments.has(id);
        layer.setStyle(hot ? { color: FAULT_RED, weight: 2.5 } : { color: "#4A443A", weight: 1 });
      }
    }
    for (const [stationId, marker] of wbState.stationById) {
      const element = marker.getElement && marker.getElement();
      const visual = element && element.querySelector && element.querySelector(".mwb-station-sq, .mwb-station-plant");
      if (visual) visual.classList.toggle("is-highlighted", wbState.highlightedStations.has(stationId));
    }
  }

  /* ---------- fault station: 28 px red square, ring, FAULT label ---------- */
  function setFault(stationId, opts) {
    const prev = wbState.faultStationId ? wbState.stationById.get(wbState.faultStationId) : null;
    if (prev) {
      const element = prev.getElement && prev.getElement();
      const visual = element && element.querySelector && element.querySelector(".mwb-station-sq, .mwb-station-plant");
      if (visual) visual.classList.remove("is-fault");
    }
    wbState.faultStationId = typeof stationId === "string" && stationId ? stationId : null;
    const rawPct = opts && (opts.capacityPct === 0 || opts.capacityPct) ? Number(opts.capacityPct) : NaN;
    wbState.faultPct = Number.isFinite(rawPct) ? Math.max(0, Math.min(100, Math.round(rawPct))) : null;
    refreshFaultVisual();
    refreshLabels();
    applyMarkerTabOrder();
  }

  function refreshFaultVisual() {
    if (!wbState.faultStationId) return;
    const marker = wbState.stationById.get(wbState.faultStationId);
    if (!marker) return;
    const element = marker.getElement && marker.getElement();
    const visual = element && element.querySelector && element.querySelector(".mwb-station-sq, .mwb-station-plant");
    if (visual) {
      visual.classList.remove("is-ok", "is-stressed", "is-overloaded");
      visual.classList.add("is-fault");
    }
  }

  function faultLabelText() {
    return wbState.faultPct === null ? "FAULT" : "FAULT · " + wbState.faultPct + "% capacity";
  }

  function pulse(targets, ms) {
    if (reducedMotion()) return;
    const duration = Number.isFinite(Number(ms)) ? Number(ms) : 2400;
    const ids = new Set([
      ...((targets && targets.catchments) || []),
      ...((targets && targets.stations) || []),
    ]);
    const added = [];
    for (const id of ids) {
      const layer = wbState.catchmentById.get(id);
      if (layer && layer.setStyle) {
        layer.setStyle({ color: FAULT_RED, weight: 2.5 });
        added.push({ kind: "catchment", id });
      }
      const marker = wbState.stationById.get(id);
      if (marker) {
        const element = marker.getElement();
        const visual = element && element.querySelector(".mwb-station-sq, .mwb-station-plant");
        if (visual) {
          visual.classList.add("is-pulsing");
          added.push({ kind: "station", id });
        }
      }
    }
    const timer = window.setTimeout(() => {
      for (const { kind, id } of added) {
        if (kind === "catchment") {
          const layer = wbState.catchmentById.get(id);
          if (layer && layer.setStyle) layer.setStyle({ color: "#4A443A", weight: 1 });
        } else {
          const marker = wbState.stationById.get(id);
          const element = marker && marker.getElement();
          const visual = element && element.querySelector(".mwb-station-sq, .mwb-station-plant");
          if (visual) visual.classList.remove("is-pulsing");
        }
      }
      applyHighlight();
    }, duration);
    wbState.pulseTimers.push(timer);
  }

  /* ---------- labels ---------- */
  // Priority order, highest first: fault station > stations > trucks >
  // reports > landmarks > catchment ids (F20). Lower-priority labels are
  // dropped rather than overlapped, in screen space.
  const LABEL_PRIORITY = { fault: 100, station: 80, truck: 60, report: 40, landmark: 20, catchment: 10 };
  const UNNAMED_RE = /\d{6,}/;

  // Unnamed landmarks are hidden: empty names or OSM-id names (F21).
  function isUnnamed(name) {
    if (name === null || name === undefined) return true;
    const s = String(name).trim();
    return s === "" || UNNAMED_RE.test(s);
  }

  // Map labels are English only so they stay short and legible on a projector
  // (F22); the Arabic name is kept as the hover title. DOM nodes only.
  function labelContent(text, nameAr) {
    const wrap = el("span", "mwb-label-text", String(text));
    const ar = nameAr === null || nameAr === undefined ? "" : String(nameAr).trim();
    if (ar !== "" && ar !== String(text).trim()) wrap.title = ar;
    return wrap;
  }

  function anchorOf(target, dir) {
    if (dir === "center") {
      try {
        return target.getBounds().getCenter();
      } catch {
        return null;
      }
    }
    try {
      return target.getLatLng();
    } catch {
      return null;
    }
  }

  // Narrow screens (< 900 px): fault label + truck badges (external DOM) +
  // at most 4 station labels. Landmark, report and catchment labels are
  // skipped entirely (round-2 mobile fix).
  function narrowStationPicks(candidates) {
    let center = null;
    try {
      center = map.getCenter();
    } catch {
      center = null;
    }
    const scored = candidates.map((item) => {
      let load = 0;
      try {
        const v = item.stationId ? wbState.stationLoad.get(item.stationId) : undefined;
        if (Number.isFinite(Number(v))) load = Number(v);
      } catch {
        load = 0;
      }
      let dist = Infinity;
      try {
        if (center && item.marker && item.marker.getLatLng) dist = center.distanceTo(item.marker.getLatLng());
      } catch {
        dist = Infinity;
      }
      return { item, load, dist };
    });
    scored.sort((a, b) => {
      if (b.load !== a.load) return b.load - a.load;
      if (a.dist !== b.dist) return a.dist - b.dist;
      const at = a.item.text || "";
      const bt = b.item.text || "";
      return at < bt ? -1 : at > bt ? 1 : 0;
    });
    return scored.slice(0, 4).map((s) => s.item);
  }

  function collectLabelEntries() {
    const entries = [];
    const closeUp = map.getZoom() >= 13;
    const density = wbState.labelDensity;
    const faultId = wbState.faultStationId;
    const narrow = isNarrow();
    if (faultId && wbState.stationById.has(faultId)) {
      entries.push({
        target: wbState.stationById.get(faultId),
        group: "stations",
        kind: "fault",
        priority: LABEL_PRIORITY.fault,
        stationId: faultId,
        text: faultLabelText(),
        nameAr: null,
        dir: "top",
        className: "mwb-label mwb-label-fault mwb-label-fault-station",
      });
    }
    if (narrow) {
      // Fault + up to 4 stations; truck badges are external DOM blockers.
      const candidates = [];
      if (density !== "none") {
        for (const item of wbState.labelMarkers) {
          if (item.kind !== "station") continue;
          if (item.stationId && item.stationId === faultId) continue; // fault label wins
          candidates.push(item);
        }
      }
      for (const item of narrowStationPicks(candidates)) {
        entries.push({
          target: item.marker,
          group: item.group,
          kind: "station",
          priority: LABEL_PRIORITY.station,
          stationId: item.stationId || null,
          text: item.text,
          nameAr: item.nameAr,
          dir: "top",
          className: "mwb-label mwb-label-station",
        });
      }
    } else if (density === "some" || density === "all") {
      for (const item of wbState.labelMarkers) {
        if (item.kind === "station") {
          if (item.stationId && item.stationId === faultId) continue; // fault label wins
          if (density === "some" || closeUp || density === "all") {
            entries.push({
              target: item.marker,
              group: item.group,
              kind: "station",
              priority: LABEL_PRIORITY.station,
              stationId: item.stationId || null,
              text: item.text,
              nameAr: item.nameAr,
              dir: "top",
              className: "mwb-label mwb-label-station",
            });
          }
        } else if (density === "all") {
          entries.push({
            target: item.marker,
            group: item.group,
            kind: "landmark",
            priority: LABEL_PRIORITY.landmark,
            stationId: null,
            text: item.text,
            nameAr: item.nameAr,
            dir: "top",
            className: "mwb-label mwb-label-landmark",
          });
        }
      }
      for (const item of wbState.reportMarkers) {
        if (density !== "all") continue;
        entries.push({
          target: item.marker,
          group: item.group,
          kind: item.kind,
          priority: LABEL_PRIORITY[item.kind] || LABEL_PRIORITY.report,
          stationId: null,
          text: item.text,
          nameAr: item.nameAr,
          dir: "top",
          className: "mwb-label" + (item.kind === "truck" ? " mwb-label-truck" : " mwb-label-report"),
        });
      }
      // Catchment ids at close zoom when "all".
      if (density === "all" && closeUp) {
        for (const [id, layer] of wbState.catchmentById) {
          entries.push({
            target: layer,
            group: "catchments",
            kind: "catchment",
            priority: LABEL_PRIORITY.catchment,
            stationId: null,
            text: id,
            nameAr: null,
            dir: "center",
            className: "mwb-label mwb-label-catchment",
          });
        }
      }
    }
    // One tooltip per target: the highest-priority entry wins.
    const byTarget = new Map();
    for (const entry of entries) {
      const prev = byTarget.get(entry.target);
      if (!prev || entry.priority > prev.priority) byTarget.set(entry.target, entry);
    }
    return [...byTarget.values()];
  }

  function refreshLabels() {
    for (const { marker } of wbState.labelMarkers) {
      try {
        marker.unbindTooltip();
      } catch {
        /* nothing bound */
      }
    }
    for (const { marker } of wbState.reportMarkers) {
      try {
        marker.unbindTooltip();
      } catch {
        /* nothing bound */
      }
    }
    for (const [, layer] of wbState.catchmentById) {
      try {
        layer.unbindTooltip();
      } catch {
        /* nothing bound */
      }
    }
    const entries = collectLabelEntries();
    for (const entry of entries) {
      const tip = L.tooltip({
        permanent: true,
        direction: entry.dir,
        offset: entry.dir === "top" ? L.point(0, -12) : L.point(0, 0),
        className: entry.className,
        opacity: 1,
      }).setContent(labelContent(entry.text, entry.nameAr));
      try {
        entry.target.bindTooltip(tip);
      } catch {
        /* geometry oddity */
      }
    }
    wbState.labelEntries = entries;
    applyLabelCull();
    applyMarkerTabOrder();
    requestCull();
    scheduleLabelCull();
  }

  // Estimated box when the tooltip node cannot be measured yet.
  function estimateBox(entry, point) {
    const w = String(entry.text).length * 7 + 16;
    if (entry.dir === "center") {
      return { x0: point.x - w / 2, y0: point.y - 11, x1: point.x + w / 2, y1: point.y + 11 };
    }
    return { x0: point.x - w / 2, y0: point.y - 40, x1: point.x + w / 2, y1: point.y - 8 };
  }

  function tooltipNode(entry) {
    try {
      const tooltip = entry.target.getTooltip ? entry.target.getTooltip() : null;
      return tooltip && tooltip.getElement ? tooltip.getElement() : null;
    } catch {
      return null;
    }
  }

  // Screen-space collision cull, highest priority first. A lower-priority
  // label is dropped rather than overlapped. Suction-truck badges painted by
  // the Ops page hold the truck slot (priority 60) without any map API.
  // Frame furniture (zoom, toolbar, drawer, verdict) also blocks labels so
  // nothing ever sits under a control (round-2 mobile fix).
  function rectToMapBox(r, mapRect, pad) {
    const p = pad === undefined ? 3 : pad;
    return {
      x0: r.left - mapRect.left - p,
      y0: r.top - mapRect.top - p,
      x1: r.right - mapRect.left + p,
      y1: r.bottom - mapRect.top + p,
    };
  }

  function applyLabelCull() {
    const entries = (wbState.labelEntries || []).slice().sort((a, b) => b.priority - a.priority);
    if (wbState.destroyed) return;
    let size;
    try {
      size = map.getSize();
    } catch {
      size = null;
    }
    let mapRect;
    try {
      mapRect = mapEl.getBoundingClientRect();
    } catch {
      mapRect = null;
    }
    const kept = [];
    if (mapRect) {
      try {
        // Truck badges: Ops paints `.ops-truck`, older builds `.truck-badge`.
        for (const badge of mapEl.querySelectorAll(".truck-badge, .ops-truck")) {
          const r = badge.getBoundingClientRect();
          if (r.width <= 0 || r.height <= 0) continue;
          const box = rectToMapBox(r, mapRect, 3);
          box.priority = LABEL_PRIORITY.truck;
          box.external = true;
          kept.push(box);
        }
        // Lab hazard labels (e.g. "R1 · 6 mm/h") are bound directly by
        // setHazards, outside the label entries. They hold a slot below the
        // trucks so station labels yield to them instead of overlapping.
        for (const badge of mapEl.querySelectorAll(".mwb-label-hazard")) {
          const r = badge.getBoundingClientRect();
          if (r.width <= 0 || r.height <= 0) continue;
          const box = rectToMapBox(r, mapRect, 3);
          box.priority = LABEL_PRIORITY.report;
          box.external = true;
          kept.push(box);
        }
        // Frame furniture blocks every label except the fault label.
        const stageEl = stage || (mapEl && mapEl.parentElement) || null;
        const scope = stageEl || container;
        if (scope && scope.querySelectorAll) {
          const selectors = ".leaflet-control-zoom, .mwb-toolbar, .mwb-drawer-anchor, .mwb-measure-bar, .mwb-verdict, .mwb-stale-tag";
          for (const node of scope.querySelectorAll(selectors)) {
            if (!node || node.hidden) continue;
            let r = null;
            try {
              r = node.getBoundingClientRect();
            } catch {
              r = null;
            }
            if (!r || r.width <= 0 || r.height <= 0) continue;
            // Skip zero-area anchors (e.g. an empty drawer anchor with only
            // an overhanging toggle handled via its own rect below).
            const box = rectToMapBox(r, mapRect, 4);
            // Ignore furniture fully outside the map plate.
            if (box.x1 < 0 || box.y1 < 0) continue;
            if (size && (box.x0 > size.x || box.y0 > size.y)) continue;
            box.priority = LABEL_PRIORITY.fault;
            box.external = true;
            box.furniture = true;
            kept.push(box);
          }
        }
      } catch {
        /* external badges are optional */
      }
    }
    for (const entry of entries) {
      const node = tooltipNode(entry);
      if (!node) continue;
      const groupOn = !entry.group || !layerGroups[entry.group] || map.hasLayer(layerGroups[entry.group]);
      const anchor = anchorOf(entry.target, entry.dir);
      let point = null;
      if (anchor) {
        try {
          point = map.latLngToContainerPoint(anchor);
        } catch {
          point = null;
        }
      }
      if (!groupOn || !point) {
        node.style.display = "none";
        continue;
      }
      let box = null;
      if (mapRect) {
        try {
          const r = node.getBoundingClientRect();
          if (r.width > 0 && r.height > 0) {
            box = { x0: r.left - mapRect.left, y0: r.top - mapRect.top, x1: r.right - mapRect.left, y1: r.bottom - mapRect.top };
          }
        } catch {
          box = null;
        }
      }
      if (!box) box = estimateBox(entry, point);
      // Hide labels that would bleed off the sheet frame.
      if (size && (box.x0 < -4 || box.x1 > size.x + 4 || box.y0 < -4 || box.y1 > size.y + 4)) {
        node.style.display = "none";
        continue;
      }
      let overlaps = false;
      for (const other of kept) {
        if (box.x0 >= other.x1 || box.x1 <= other.x0 || box.y0 >= other.y1 || box.y1 <= other.y0) continue;
        // Entries run highest-priority first, so any overlap with a kept box
        // drops the current label. External blockers (truck badges, zoom and
        // frame furniture) hold their slot against everything except fault.
        if (other.external) {
          if (entry.priority < LABEL_PRIORITY.fault) {
            overlaps = true;
            break;
          }
        } else if (other.priority >= entry.priority) {
          overlaps = true;
          break;
        }
      }
      if (overlaps) {
        node.style.display = "none";
      } else {
        node.style.display = "";
        kept.push({ priority: entry.priority, x0: box.x0 - 3, y0: box.y0 - 3, x1: box.x1 + 3, y1: box.y1 + 1 });
      }
    }
  }

  // rAF-throttled recompute on zoom/move (F20).
  function requestCull() {
    if (wbState.cullQueued || wbState.destroyed) return;
    wbState.cullQueued = true;
    const run = () => {
      wbState.cullQueued = false;
      if (!wbState.destroyed) applyLabelCull();
    };
    if (typeof window.requestAnimationFrame === "function") window.requestAnimationFrame(run);
    else window.setTimeout(run, 16);
  }

  function scheduleLabelCull() {
    // The map may still be animating (fitBounds); re-run until it settles.
    for (const delay of [120, 600]) {
      window.setTimeout(() => {
        if (!wbState.destroyed) requestCull();
      }, delay);
    }
  }

  /* ---------- keyboard: only labelled stations and the fault tab in ---------- */
  function applyMarkerTabOrder() {
    const focusable = new Set();
    for (const entry of wbState.labelEntries || []) {
      if ((entry.kind === "station" || entry.kind === "fault") && entry.stationId) focusable.add(entry.stationId);
    }
    if (wbState.faultStationId) focusable.add(wbState.faultStationId);
    const setTab = (marker, on) => {
      try {
        const node = marker.getElement && marker.getElement();
        if (node) node.setAttribute("tabindex", on ? "0" : "-1");
      } catch {
        /* not on the map */
      }
    };
    for (const [id, marker] of wbState.stationById) setTab(marker, focusable.has(id));
    for (const { marker } of wbState.reportMarkers) setTab(marker, false);
    for (const { marker } of wbState.labelMarkers) {
      if (marker && !wbState.stationById.has(marker)) {
        // Landmark markers: never in the tab order.
        const known = [...wbState.stationById.values()].includes(marker);
        if (!known) setTab(marker, false);
      }
    }
    try {
      layerGroups.hazards.eachLayer((layer) => {
        if (layer && layer.getElement) setTab(layer, false);
      });
    } catch {
      /* hazards optional */
    }
    // Sweep: any marker icon without an explicit order (including layers
    // painted by the host page, like the Ops truck badges) is skipped.
    try {
      for (const node of mapEl.querySelectorAll('.leaflet-marker-icon:not([tabindex])')) {
        node.setAttribute("tabindex", "-1");
      }
    } catch {
      /* DOM not ready */
    }
  }

  function setLabelDensity(density) {
    if (!["none", "some", "all"].includes(density)) return;
    wbState.labelDensity = density;
    try {
      settings.set("map.labels", density);
    } catch {
      /* ignore */
    }
    refreshLabels();
    syncSegButtons(labelSeg, density);
  }

  /* ---------- colour-by + legend ---------- */
  function setColorBy(mode) {
    if (!COLOR_MODES.includes(mode)) return;
    wbState.colorBy = mode;
    try {
      settings.set("map.colorBy", mode);
    } catch {
      /* ignore */
    }
    if (mode === "elevation") ensureElevStats().then(() => repaintFlood());
    else repaintFlood();
    syncSegButtons(colorSeg, mode);
  }

  function ensureElevStats() {
    if (wbState.elevStats) return Promise.resolve(wbState.elevStats);
    if (!wbState.elevPromise) {
      wbState.elevPromise = fetch("/static/basemap/catchment_stats.json")
        .then((res) => (res.ok ? res.json() : {}))
        .then((stats) => {
          wbState.elevStats = stats || {};
          const means = Object.values(wbState.elevStats)
            .map((s) => Number(s.elev_mean_m))
            .filter((n) => Number.isFinite(n));
          if (means.length > 0) {
            elevMin = Math.min(...means);
            elevMax = Math.max(...means);
          }
          wbState.elevPromise = null;
          return wbState.elevStats;
        })
        .catch(() => {
          wbState.elevStats = {};
          wbState.elevPromise = null;
          return {};
        });
    }
    return wbState.elevPromise;
  }

  function legendChips() {
    // Returns {title, chips: [{color, label}], empty: string|null}
    // Narrow screens get short chip text so the margin fits in one row.
    const narrow = isNarrow();
    switch (wbState.colorBy) {
      case "depth": {
        if (!hasColorData()) return { title: "Flood depth", chips: [], empty: "Run a scenario to colour by depth" };
        const title = narrow
          ? "Depth"
          : wbState.floodSource === "reported"
            ? "Reported depth (residents)"
            : wbState.floodSource === "modelled"
              ? "Modelled depth (engine)"
              : "Flood depth (m)";
        if (narrow) {
          return {
            title,
            chips: [
              { color: DEPTH_RAMP[0], label: "ankle" },
              { color: DEPTH_RAMP[1], label: "tire" },
              { color: DEPTH_RAMP[2], label: "knee" },
              { color: DEPTH_RAMP[3], label: "seat" },
            ],
            empty: null,
          };
        }
        return {
          title,
          chips: [
            { color: DEPTH_RAMP[0], label: "< 0.15 ankle" },
            { color: DEPTH_RAMP[1], label: "0.15–0.35 tire" },
            { color: DEPTH_RAMP[2], label: "0.35–0.6 knee" },
            { color: DEPTH_RAMP[3], label: "> 0.6 car seat" },
          ],
          empty: null,
        };
      }
      case "load": {
        if (!hasColorData()) return { title: "Station load", chips: [], empty: "Run a scenario to colour by load" };
        if (narrow) {
          return {
            title: "Load",
            chips: [
              { color: OK_GREEN, label: "<70%" },
              { color: WARN_AMBER, label: "70–90%" },
              { color: FAULT_RED, label: ">90%" },
            ],
            empty: null,
          };
        }
        return {
          title: "Station load",
          chips: [
            { color: OK_GREEN, label: "< 70% ok" },
            { color: WARN_AMBER, label: "70–90% stressed" },
            { color: FAULT_RED, label: "> 90% overloaded" },
          ],
          empty: null,
        };
      }
      case "elevation": {
        if (!hasColorData()) return { title: "Elevation", chips: [], empty: "Run a scenario to colour by elevation" };
        return {
          title: "Mean elevation (m)",
          chips: [
            { color: "#E4E9DF", label: elevMin.toFixed(0) + " low" },
            { color: "#9CC3E6", label: "" },
            { color: "#2E6FB0", label: "" },
            { color: "#1D4E85", label: elevMax.toFixed(0) + " high" },
          ],
          empty: null,
        };
      }
      case "provenance":
        if (narrow) {
          return {
            title: "Source",
            chips: [
              { color: PROVENANCE_COLOR.sourced, label: "sourc." },
              { color: PROVENANCE_COLOR.derived, label: "deriv." },
              { color: PROVENANCE_COLOR.assumed, label: "assum." },
              { color: PROVENANCE_COLOR.calibrated, label: "calib." },
              { color: PROVENANCE_COLOR.reconstructed, label: "recon." },
            ],
            empty: null,
          };
        }
        return {
          title: "Provenance",
          chips: [
            { color: PROVENANCE_COLOR.sourced, label: "sourced" },
            { color: PROVENANCE_COLOR.derived, label: "derived" },
            { color: PROVENANCE_COLOR.assumed, label: "assumed" },
            { color: PROVENANCE_COLOR.calibrated, label: "calibrated" },
            { color: PROVENANCE_COLOR.reconstructed, label: "reconstructed" },
          ],
          empty: null,
        };
      case "rain": {
        if (!hasColorData()) return { title: "Rain intensity", chips: [], empty: "Run a scenario to colour by rain" };
        return {
          title: "Rain (mm/h)",
          chips: [
            { color: DEPTH_RAMP[0], label: "< 10" },
            { color: DEPTH_RAMP[1], label: "10–25" },
            { color: DEPTH_RAMP[2], label: "25–50" },
            { color: DEPTH_RAMP[3], label: "> 50" },
          ],
          empty: null,
        };
      }
      default:
        return { title: "", chips: [], empty: null };
    }
  }

  function renderChipsInto(host, spec) {
    host.replaceChildren();
    const title = el("span", "mwb-legend-title", spec.title);
    host.appendChild(title);
    if (spec.empty) {
      host.appendChild(el("span", "mwb-legend-empty", spec.empty));
      return;
    }
    const wrap = el("span", "mwb-legend-items");
    for (const chipSpec of spec.chips) {
      if (!chipSpec.label) {
        const block = el("span", "mwb-legend-chip mwb-legend-chip-block");
        block.style.backgroundColor = chipSpec.color;
        block.style.borderColor = chipSpec.color;
        block.setAttribute("aria-hidden", "true");
        wrap.appendChild(block);
        continue;
      }
      const chipNode = el("span", "mwb-legend-chip");
      const swatch = el("span", "mwb-swatch");
      swatch.style.backgroundColor = chipSpec.color;
      swatch.style.borderColor = "#111111";
      chipNode.appendChild(swatch);
      chipNode.appendChild(el("span", null, chipSpec.label));
      wrap.appendChild(chipNode);
    }
    host.appendChild(wrap);
  }

  function renderLegend() {
    const spec = legendChips();
    renderChipsInto(marginLegend, spec);
    if (panelLegend) renderChipsInto(panelLegend, spec);
  }

  /* ---------- toolbar, panel, controls ---------- */
  const toolbar = el("div", "mwb-toolbar");
  toolbar.setAttribute("role", "toolbar");
  toolbar.setAttribute("aria-label", "Map tools");

  function toolButton(label, onClick, pressed) {
    const btn = el("button", "mwb-tool-btn", null);
    btn.type = "button";
    const labelSpan = el("span", "mwb-tool-label", label);
    btn.appendChild(labelSpan);
    btn.setAttribute("aria-pressed", pressed ? "true" : "false");
    btn.addEventListener("click", onClick);
    return btn;
  }

  const measureBtn = toolButton("Measure", () => toggleMeasure());
  const fullscreenBtn = toolButton("Fullscreen", () => toggleFullscreen());
  toolbar.appendChild(measureBtn);
  toolbar.appendChild(fullscreenBtn);
  stage.appendChild(toolbar);

  const measureBar = el("div", "mwb-measure-bar");
  measureBar.hidden = true;
  const measureDist = el("span", "mwb-measure-dist", "0 m");
  const measureHint = el("span", "mwb-measure-hint", "Click to add points · Esc ends");
  measureBar.appendChild(measureDist);
  measureBar.appendChild(measureHint);
  stage.appendChild(measureBar);

  const drawerAnchor = el("div", "mwb-drawer-anchor");
  const drawerToggle = el("button", "mwb-drawer-toggle", null);
  drawerToggle.type = "button";
  drawerToggle.setAttribute("aria-expanded", "true");
  drawerToggle.setAttribute("aria-controls", "mwb-panel");
  drawerToggle.appendChild(el("span", null, "Workbench"));
  const drawerChevron = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  drawerChevron.setAttribute("class", "mwb-chevron");
  drawerChevron.setAttribute("viewBox", "0 0 12 8");
  drawerChevron.setAttribute("aria-hidden", "true");
  const chevronPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
  chevronPath.setAttribute("d", "M1 1.5 6 6.5 11 1.5");
  chevronPath.setAttribute("fill", "none");
  chevronPath.setAttribute("stroke", "currentColor");
  chevronPath.setAttribute("stroke-width", "2");
  drawerChevron.appendChild(chevronPath);
  drawerToggle.appendChild(drawerChevron);
  const panel = el("div", "mwb-panel");
  panel.id = "mwb-panel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Map workbench panel");
  drawerToggle.addEventListener("click", () => {
    const open = panel.hidden;
    panel.hidden = !open;
    drawerToggle.setAttribute("aria-expanded", String(open));
    drawerChevron.classList.toggle("is-collapsed", !open);
  });
  drawerAnchor.appendChild(drawerToggle);
  drawerAnchor.appendChild(panel);
  stage.appendChild(drawerAnchor);
  // Narrow screens start with the panel collapsed so the sheet stays visible.
  try {
    if (window.matchMedia("(max-width: 640px)").matches) {
      panel.hidden = true;
      drawerToggle.setAttribute("aria-expanded", "false");
      drawerChevron.classList.add("is-collapsed");
    }
  } catch {
    /* keep the panel open */
  }

  const tabs = el("div", "mwb-tabs");
  tabs.setAttribute("role", "tablist");
  tabs.setAttribute("aria-label", "Workbench sections");
  const panelBody = el("div", "mwb-panel-body");
  panel.appendChild(tabs);
  panel.appendChild(panelBody);

  const sections = {};
  const tabButtons = {};
  const SECTION_IDS = [
    ["base", "Base"],
    ["layers", "Layers"],
    ["colour", "Colour"],
    ["views", "Views"],
  ];
  for (const [id, label] of SECTION_IDS) {
    const tab = el("button", "mwb-tab", label);
    tab.type = "button";
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-selected", id === "base" ? "true" : "false");
    tab.dataset.section = id;
    tab.addEventListener("click", () => showSection(id));
    tab.addEventListener("keydown", (ev) => {
      if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
      ev.preventDefault();
      const order = SECTION_IDS.map(([sid]) => sid);
      let i = order.indexOf(id) + (ev.key === "ArrowRight" ? 1 : -1);
      i = (i + order.length) % order.length;
      tabButtons[order[i]].focus();
      showSection(order[i]);
    });
    tabs.appendChild(tab);
    tabButtons[id] = tab;
    const section = el("div", "mwb-section");
    section.dataset.section = id;
    if (id !== "base") section.hidden = true;
    panelBody.appendChild(section);
    sections[id] = section;
  }

  function showSection(id) {
    for (const [sid, section] of Object.entries(sections)) {
      section.hidden = sid !== id;
      tabButtons[sid].setAttribute("aria-selected", String(sid === id));
    }
  }

  /* Base section: basemap picker with SVG thumbnails. */
  const baseHead = el("h3", "mwb-section-head", "Basemap");
  sections.base.appendChild(baseHead);
  const baseGrid = el("div", "mwb-basemap-grid");
  sections.base.appendChild(baseGrid);
  const baseButtons = {};
  const baseNote = el("p", "mwb-section-note", "");
  sections.base.appendChild(baseNote);

  function basemapThumb(id) {
    const svg = svgEl("svg", { class: "mwb-basemap-thumb", viewBox: "0 0 96 44", "aria-hidden": "true" });
    const bg = { dark: "#1B1B1E", light: "#F2EEE3", satellite: "#3A4A3A", topo: "#E9E3D3", auto: "#F2EEE3", "offline-streets": "#F2EEE3", "offline-relief": "#CBB98F", none: "#FBF9F3" }[id] || "#F2EEE3";
    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 96, height: 44, fill: bg }));
    if (id === "dark") {
      svg.appendChild(svgEl("path", { d: "M6 34 L30 20 L54 28 L90 10", stroke: "#9CC3E6", "stroke-width": 2, fill: "none" }));
    } else if (id === "satellite") {
      svg.appendChild(svgEl("rect", { x: 8, y: 8, width: 30, height: 20, fill: "#5B6B4B" }));
      svg.appendChild(svgEl("rect", { x: 58, y: 16, width: 30, height: 20, fill: "#6E6E5A" }));
    } else if (id === "topo") {
      for (const y of [10, 18, 26, 34]) {
        svg.appendChild(svgEl("path", { d: "M4 " + y + " Q 30 " + (y - 6) + " 48 " + y + " T 92 " + y, stroke: "#9A5B2E", "stroke-width": 1, fill: "none" }));
      }
    } else if (id === "offline-relief") {
      svg.appendChild(svgEl("rect", { x: 0, y: 22, width: 96, height: 22, fill: "#8A7F6A", opacity: 0.5 }));
      svg.appendChild(svgEl("path", { d: "M6 34 L30 20 L54 28 L90 10", stroke: "#111111", "stroke-width": 2, fill: "none" }));
    } else if (id === "none") {
      svg.appendChild(svgEl("path", { d: "M10 10 L86 34 M10 34 L86 10", stroke: "#C3302A", "stroke-width": 2 }));
    } else {
      svg.appendChild(svgEl("path", { d: "M6 38 L6 6 M6 30 L90 30 M6 22 L90 22 M6 14 L90 14", stroke: "#111111", "stroke-width": 1.2 }));
      svg.appendChild(svgEl("path", { d: "M20 6 L20 38 M48 6 L48 38 M76 6 L76 38", stroke: "#C3302A", "stroke-width": 1, opacity: 0.6 }));
    }
    return svg;
  }

  for (const id of BASEMAP_IDS) {
    const btn = el("button", "mwb-basemap-btn", null);
    btn.type = "button";
    btn.setAttribute("aria-pressed", "false");
    btn.appendChild(basemapThumb(id));
    btn.appendChild(el("span", null, BASEMAP_LABEL[id]));
    const tag = (ONLINE_BASEMAPS[id] ? "online" : "offline") + (id === "auto" ? " · auto" : "");
    btn.appendChild(el("span", "mwb-basemap-tag", tag));
    btn.addEventListener("click", () => setBasemap(id));
    baseGrid.appendChild(btn);
    baseButtons[id] = btn;
  }

  function syncBasemapButtons() {
    const visible = new Set(availableBasemaps());
    const current = wbState.rawBasemap || wbState.basemap;
    for (const [id, btn] of Object.entries(baseButtons)) {
      btn.hidden = !visible.has(id);
      // Exactly one pressed state: the requested basemap, not the resolved one.
      btn.setAttribute("aria-pressed", String(current === id));
    }
    baseNote.textContent = isDemoMode()
      ? "Demo mode: offline survey sheet only, zero network requests."
      : "Auto uses the offline survey streets — the sheet itself — in every mode.";
  }

  /* Layers section. */
  const layersHead = el("h3", "mwb-section-head", "Layers");
  sections.layers.appendChild(layersHead);
  const layerList = el("ul", "mwb-layer-list");
  sections.layers.appendChild(layerList);
  const layerControls = {};

  for (const id of LAYER_IDS) {
    const meta = LAYER_META[id];
    const row = el("li", "mwb-layer-row");
    const box = el("input", "mwb-checkbox");
    box.type = "checkbox";
    box.checked = wbState.layers[id].visible;
    box.setAttribute("aria-label", "Show " + meta.label);
    const swatch = el("span", "mwb-swatch" + (meta.swatch === "line" ? " mwb-swatch-line" : ""));
    swatch.style.backgroundColor = meta.color;
    swatch.setAttribute("aria-hidden", "true");
    const nameWrap = el("label", "mwb-layer-name", meta.label);
    const hint = el("span", "mwb-layer-hint", meta.hint);
    nameWrap.appendChild(hint);
    const slider = el("input", "mwb-range");
    slider.type = "range";
    slider.min = "0";
    slider.max = "100";
    slider.step = "5";
    slider.value = String(Math.round(wbState.layers[id].opacity * 100));
    slider.setAttribute("aria-label", meta.label + " opacity percent");
    const pct = el("span", "mwb-pct", slider.value + "%");
    box.addEventListener("change", () => {
      wbState.layers[id].visible = box.checked;
      persistLayers(wbState.layers);
      applyLayerVisibility();
    });
    slider.addEventListener("input", () => {
      wbState.layers[id].opacity = Number(slider.value) / 100;
      pct.textContent = slider.value + "%";
      persistLayers(wbState.layers);
      applyOpacities();
      if (id === "detail" || id === "manholes") refreshDetailLayers();
    });
    row.appendChild(box);
    row.appendChild(swatch);
    row.appendChild(nameWrap);
    row.appendChild(slider);
    row.appendChild(pct);
    layerList.appendChild(row);
    layerControls[id] = { box, slider, pct };
  }

  const labelsHead = el("h3", "mwb-section-head", "Labels");
  sections.layers.appendChild(labelsHead);
  const labelSeg = segControl(["none", "some", "all"], { none: "None", some: "Some", all: "All" }, wbState.labelDensity, (v) => setLabelDensity(v), "Label density");
  sections.layers.appendChild(labelSeg);

  /* Colour section. */
  const colourHead = el("h3", "mwb-section-head", "Colour by");
  sections.colour.appendChild(colourHead);
  const colorSeg = segControl(COLOR_MODES, COLOR_LABEL, wbState.colorBy, (v) => setColorBy(v), "Colour catchments by");
  colorSeg.classList.add("mwb-seg-colour");
  sections.colour.appendChild(colorSeg);
  const panelLegend = el("div", "mwb-panel-legend");
  sections.colour.appendChild(panelLegend);

  function segControl(values, labels, current, onPick, ariaLabel) {
    const wrap = el("div", "mwb-seg");
    wrap.setAttribute("role", "group");
    wrap.setAttribute("aria-label", ariaLabel);
    const buttons = {};
    for (const v of values) {
      const btn = el("button", "mwb-seg-btn", labels[v] || v);
      btn.type = "button";
      btn.dataset.value = v;
      btn.setAttribute("aria-pressed", String(v === current));
      btn.addEventListener("click", () => {
        onPick(v);
        syncSegButtons(wrap, v);
      });
      wrap.appendChild(btn);
      buttons[v] = btn;
    }
    return wrap;
  }

  function syncSegButtons(wrap, value) {
    if (!wrap) return;
    for (const btn of wrap.querySelectorAll("button")) {
      btn.setAttribute("aria-pressed", String(btn.dataset.value === value));
    }
  }

  /* Views section. */
  const viewsHead = el("h3", "mwb-section-head", "Saved views");
  sections.views.appendChild(viewsHead);
  const viewForm = el("div", "mwb-view-form");
  const viewInput = el("input", "mwb-input");
  viewInput.type = "text";
  viewInput.placeholder = "View name…";
  viewInput.setAttribute("aria-label", "New view name");
  viewInput.maxLength = 60;
  const viewSave = el("button", "mwb-btn", "Save view");
  viewSave.type = "button";
  viewSave.addEventListener("click", () => saveView(viewInput.value.trim()));
  viewInput.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter") {
      ev.preventDefault();
      saveView(viewInput.value.trim());
    }
  });
  viewForm.appendChild(viewInput);
  viewForm.appendChild(viewSave);
  sections.views.appendChild(viewForm);
  const viewsList = el("ul", "mwb-views-list");
  sections.views.appendChild(viewsList);
  const viewsEmpty = el("p", "mwb-section-note", "No saved views yet. Frame the story, then save it.");
  sections.views.appendChild(viewsEmpty);

  function snapshotView(name) {
    const center = map.getCenter();
    const layers = {};
    for (const id of LAYER_IDS) layers[id] = { ...wbState.layers[id] };
    return {
      name,
      center: [Number(center.lat.toFixed(5)), Number(center.lng.toFixed(5))],
      zoom: Number(map.getZoom().toFixed(2)),
      basemap: wbState.rawBasemap || wbState.basemap,
      colorBy: wbState.colorBy,
      labels: wbState.labelDensity,
      layers,
    };
  }

  function saveView(name) {
    if (!name) {
      viewInput.focus();
      return;
    }
    const views = readViews();
    const existing = views.findIndex((v) => v.name === name);
    const snap = snapshotView(name);
    if (existing >= 0) views[existing] = snap;
    else views.push(snap);
    try {
      settings.set("map.views", views);
    } catch {
      /* ignore */
    }
    viewInput.value = "";
    renderViews();
  }

  function applyView(view) {
    if (!view) return;
    if (view.basemap) {
      wbState.rawBasemap = view.basemap;
      wbState.basemap = resolveBasemap(view.basemap);
      offlineLoadedFor = null;
    }
    if (view.colorBy && COLOR_MODES.includes(view.colorBy)) wbState.colorBy = view.colorBy;
    if (view.labels && ["none", "some", "all"].includes(view.labels)) wbState.labelDensity = view.labels;
    if (view.layers) {
      for (const id of LAYER_IDS) {
        if (view.layers[id]) wbState.layers[id] = { ...wbState.layers[id], ...view.layers[id] };
      }
      persistLayers(wbState.layers);
    }
    try {
      settings.set("map.colorBy", wbState.colorBy);
      settings.set("map.labels", wbState.labelDensity);
    } catch {
      /* ignore */
    }
    if (Array.isArray(view.center) && Number.isFinite(view.zoom)) {
      map.setView(view.center, view.zoom, { animate: !reducedMotion() });
    }
    applyBasemap().then(() => {
      applyLayerVisibility();
      refreshLabels();
      repaintFlood();
      syncAllControls();
    });
  }

  function renderViews() {
    viewsList.replaceChildren();
    const views = readViews();
    viewsEmpty.hidden = views.length > 0;
    views.forEach((view, index) => {
      const item = el("li", "mwb-view-item");
      const apply = el("button", "mwb-view-apply", view.name);
      apply.type = "button";
      apply.addEventListener("click", () => applyView(view));
      const rename = el("button", "mwb-btn mwb-btn-ghost mwb-view-mini", "Rename");
      rename.type = "button";
      rename.addEventListener("click", () => renameView(item, view, index));
      const del = el("button", "mwb-btn mwb-btn-danger mwb-view-mini", "Delete");
      del.type = "button";
      del.setAttribute("aria-label", "Delete view " + view.name);
      del.addEventListener("click", () => {
        const next = readViews().filter((v) => v.name !== view.name);
        try {
          settings.set("map.views", next);
        } catch {
          /* ignore */
        }
        renderViews();
      });
      item.appendChild(apply);
      item.appendChild(rename);
      item.appendChild(del);
      viewsList.appendChild(item);
    });
  }

  function renameView(item, view, index) {
    void index;
    item.replaceChildren();
    const input = el("input", "mwb-input");
    input.type = "text";
    input.value = view.name;
    input.setAttribute("aria-label", "Rename view");
    input.maxLength = 60;
    const save = el("button", "mwb-btn mwb-view-mini", "Save");
    save.type = "button";
    const cancel = el("button", "mwb-btn mwb-btn-ghost mwb-view-mini", "Cancel");
    cancel.type = "button";
    const commit = () => {
      const next = viewInput.value;
      void next;
      const name = input.value.trim();
      if (name) {
        const views = readViews();
        const found = views.find((v) => v.name === view.name);
        if (found) found.name = name;
        try {
          settings.set("map.views", views);
        } catch {
          /* ignore */
        }
      }
      renderViews();
    };
    save.addEventListener("click", commit);
    input.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") {
        ev.preventDefault();
        commit();
      } else if (ev.key === "Escape") {
        renderViews();
      }
    });
    cancel.addEventListener("click", renderViews);
    item.appendChild(input);
    item.appendChild(save);
    item.appendChild(cancel);
    input.focus();
    input.select();
  }

  function syncAllControls() {
    syncBasemapButtons();
    syncSegButtons(colorSeg, wbState.colorBy);
    syncSegButtons(labelSeg, wbState.labelDensity);
    for (const [id, controls] of Object.entries(layerControls)) {
      controls.box.checked = wbState.layers[id].visible;
      controls.slider.value = String(Math.round(wbState.layers[id].opacity * 100));
      controls.pct.textContent = controls.slider.value + "%";
    }
    renderViews();
  }

  /* ---------- measure tool ---------- */
  let measureLine = null;
  let measureDots = [];

  function toggleMeasure() {
    setMeasuring(!wbState.measuring);
  }

  function setMeasuring(on) {
    wbState.measuring = on;
    measureBtn.setAttribute("aria-pressed", String(on));
    measureBtn.classList.toggle("is-active", on);
    mapEl.classList.toggle("mwb-measuring", on);
    measureBar.hidden = !on && wbState.measurePoints.length === 0;
    if (!on) {
      map.off("click", onMapMeasureClick);
      document.removeEventListener("keydown", onMeasureKey, true);
    } else {
      measureBar.hidden = false;
      map.on("click", onMapMeasureClick);
      document.addEventListener("keydown", onMeasureKey, true);
      mapEl.focus({ preventScroll: true });
    }
    updateMeasure();
  }

  function onMapMeasureClick(ev) {
    if (!wbState.measuring) return;
    wbState.measurePoints.push(ev.latlng);
    updateMeasure();
  }

  function onMeasureKey(ev) {
    if (ev.key === "Escape") {
      ev.stopPropagation();
      if (wbState.measurePoints.length > 0) clearMeasure();
      setMeasuring(false);
      measureBtn.focus();
    }
  }

  function measureMeters() {
    let total = 0;
    for (let i = 1; i < wbState.measurePoints.length; i += 1) {
      total += wbState.measurePoints[i - 1].distanceTo(wbState.measurePoints[i]);
    }
    return total;
  }

  function updateMeasure() {
    if (measureLine) {
      map.removeLayer(measureLine);
      measureLine = null;
    }
    for (const dot of measureDots) map.removeLayer(dot);
    measureDots = [];
    if (wbState.measurePoints.length === 0) {
      measureDist.textContent = "0 m";
      if (!wbState.measuring) measureBar.hidden = true;
      return;
    }
    measureLine = L.polyline(wbState.measurePoints, { color: FAULT_RED, weight: 2, renderer: canvasRenderer, interactive: false }).addTo(map);
    for (const pt of wbState.measurePoints) {
      const dot = L.marker(pt, {
        icon: L.divIcon({ className: "", html: '<div class="mwb-measure-vertex"></div>', iconSize: [8, 8], iconAnchor: [4, 4] }),
        keyboard: false,
        interactive: false,
      }).addTo(map);
      measureDots.push(dot);
    }
    measureDist.textContent = fmtKm(measureMeters());
    measureBar.hidden = false;
  }

  function clearMeasure() {
    wbState.measurePoints = [];
    updateMeasure();
  }

  /* ---------- fullscreen ---------- */
  function toggleFullscreen() {
    if (document.fullscreenElement === container) {
      document.exitFullscreen().catch(() => {
        container.classList.remove("mwb-is-fullscreen");
      });
      return;
    }
    if (container.requestFullscreen) {
      container.requestFullscreen().catch(() => {
        container.classList.add("mwb-is-fullscreen");
      });
    } else {
      container.classList.toggle("mwb-is-fullscreen");
      window.setTimeout(() => map.invalidateSize(), 50);
    }
  }

  document.addEventListener("fullscreenchange", () => {
    if (document.fullscreenElement !== container) container.classList.remove("mwb-is-fullscreen");
    window.setTimeout(() => {
      try {
        map.invalidateSize();
      } catch {
        /* map may be destroyed */
      }
    }, 60);
  });

  /* ---------- sheet frame: red ticks + scale ---------- */
  function niceStep(span, target) {
    const raw = span / Math.max(1, target);
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    for (const m of [1, 2, 2.5, 5, 10]) {
      if (raw <= m * mag) return m * mag;
    }
    return 10 * mag;
  }

  function updateFrame() {
    if (wbState.destroyed) return;
    const bounds = map.getBounds();
    const west = bounds.getWest();
    const east = bounds.getEast();
    const south = bounds.getSouth();
    const northLat = bounds.getNorth();
    rulerTop.replaceChildren();
    rulerBottom.replaceChildren();
    rulerLeft.replaceChildren();
    rulerRight.replaceChildren();
    // Pixel-aware tick culling: no two coordinate labels may overlap and
    // none may touch the frame corners (F47). Guards are in px, not %.
    const rulerW = rulerTop.clientWidth || stage.clientWidth || 600;
    const rulerH = rulerLeft.clientHeight || stage.clientHeight || 400;
    const xGuard = 44;
    const xGap = 76;
    const yGuard = 26;
    const yGap = 30;
    const lonStep = niceStep(east - west, 5);
    let lastX = -Infinity;
    for (let lon = Math.ceil(west / lonStep) * lonStep; lon <= east; lon += lonStep) {
      const xPct = ((lon - west) / Math.max(1e-9, east - west)) * 100;
      const xPx = (xPct / 100) * rulerW;
      // No tick may collide with the frame corner (F47).
      if (xPx < xGuard || xPx > rulerW - xGuard) continue;
      if (xPx - lastX < xGap) continue;
      lastX = xPx;
      for (const ruler of [rulerTop, rulerBottom]) {
        const tick = el("span", "mwb-tick-x");
        tick.style.left = xPct.toFixed(2) + "%";
        tick.appendChild(el("span", null, fmtCoord(lon, false)));
        ruler.appendChild(tick);
      }
    }
    const latStep = niceStep(northLat - south, 4);
    let lastY = -Infinity;
    for (let lat = Math.ceil(south / latStep) * latStep; lat <= northLat; lat += latStep) {
      const yPct = ((northLat - lat) / Math.max(1e-9, northLat - south)) * 100;
      const yPx = (yPct / 100) * rulerH;
      if (yPx < yGuard || yPx > rulerH - yGuard) continue;
      if (yPx - lastY < yGap) continue;
      lastY = yPx;
      const tick = el("span", "mwb-tick-y");
      tick.style.top = yPct.toFixed(2) + "%";
      tick.appendChild(el("span", null, fmtCoord(lat, true)));
      rulerLeft.appendChild(tick);
      // Right frame edge carries ticks only; coordinates live on the left.
      const tickR = el("span", "mwb-tick-y mwb-tick-silent");
      tickR.style.top = yPct.toFixed(2) + "%";
      rulerRight.appendChild(tickR);
    }
    // 18% red survey grid overlay.
    gridSvg.replaceChildren();
    const w = stage.clientWidth || 600;
    const h = stage.clientHeight || 400;
    gridSvg.setAttribute("viewBox", "0 0 " + w + " " + h);
    const cols = 6;
    const rows = 5;
    for (let i = 1; i < cols; i += 1) {
      const x = (w * i) / cols;
      gridSvg.appendChild(svgEl("line", { x1: x, y1: 0, x2: x, y2: h, class: "mwb-grid-line" }));
    }
    for (let j = 1; j < rows; j += 1) {
      const y = (h * j) / rows;
      gridSvg.appendChild(svgEl("line", { x1: 0, y1: y, x2: w, y2: y, class: "mwb-grid-line" }));
    }
    // Scale bar: nice distance for ~100 px on desktop, ~64 px on narrow
    // screens so the margin never overflows the frame at 390 px.
    try {
      const narrowBar = isNarrow();
      const barPx = narrowBar ? 64 : 100;
      const center = map.getCenter();
      const p1 = map.latLngToContainerPoint(center);
      const p2 = L.point(p1.x + barPx, p1.y);
      const metersBar = map.containerPointToLatLng(p1).distanceTo(map.containerPointToLatLng(p2));
      const target = metersBar;
      const mag = Math.pow(10, Math.floor(Math.log10(Math.max(1, target))));
      let nice = mag;
      for (const m of [1, 2, 5, 10]) {
        if (target >= m * mag * 0.7) nice = m * mag;
      }
      const px = Math.min((nice / metersBar) * barPx, narrowBar ? 84 : 180);
      scaleTrack.style.width = px.toFixed(0) + "px";
      scaleEnd.textContent = fmtKm(nice);
    } catch {
      scaleEnd.textContent = "";
    }
  }

  /* ---------- map events ---------- */
  map.on("zoomend", () => {
    refreshDetailLayers();
    refreshLabels();
    updateFrame();
  });
  map.on("moveend", () => {
    updateFrame();
    requestCull();
    scheduleLabelCull();
  });
  // Late-arriving DOM (Ops truck badges, Lab hazard shapes, label tooltips
  // binding after fitBounds) never triggers a map event, so re-cull on any
  // subtree change. requestCull is rAF-throttled, so bursts are cheap.
  let cullObserver = null;
  try {
    if (typeof MutationObserver === "function") {
      cullObserver = new MutationObserver(() => requestCull());
      cullObserver.observe(stage, { childList: true, subtree: true });
    }
  } catch {
    cullObserver = null;
  }
  // Continuous zoom/move recompute the label cull through the rAF throttle.
  map.on("zoom move viewreset", requestCull);
  map.on("resize", updateFrame);
  // Breakpoint crossing (< 900 px) changes the zoom corner, the station cap
  // and the legend short text: re-run everything that depends on width.
  let lastNarrow;
  try {
    lastNarrow = isNarrow();
  } catch {
    lastNarrow = null;
  }
  function onWidthChange() {
    if (wbState.destroyed) return;
    let narrow;
    try {
      narrow = isNarrow();
    } catch {
      return;
    }
    placeZoom();
    if (narrow !== lastNarrow) {
      lastNarrow = narrow;
      refreshLabels();
      repaintFlood();
      updateFrame();
    } else {
      requestCull();
      updateFrame();
    }
  }
  try {
    const mq = window.matchMedia("(max-width: 899px)");
    const onMq = () => onWidthChange();
    if (mq.addEventListener) mq.addEventListener("change", onMq);
    else if (mq.addListener) mq.addListener(onMq);
  } catch {
    /* matchMedia unavailable */
  }
  window.addEventListener("resize", onWidthChange);
  // Late passes: webfont swaps widen labels after the first paint, and no
  // map event fires for that, so re-cull once fonts and tiles settle.
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => {
      if (!wbState.destroyed) requestCull();
    }).catch(() => {
      /* fonts are optional */
    });
  }
  window.setTimeout(() => {
    if (!wbState.destroyed) requestCull();
  }, 1500);
  window.setTimeout(() => {
    if (!wbState.destroyed) requestCull();
  }, 4000);

  /* ---------- public API ---------- */
  const api = {
    map,
    setFlood,
    setReports,
    setHazards,
    setFault,
    highlight,
    setVerdict,
    setStale,
    pulse,
    on(kind, fn) {
      if (kind !== "select" || typeof fn !== "function") return () => {};
      let bucket = wbState.listeners.get("select");
      if (!bucket) {
        bucket = new Set();
        wbState.listeners.set("select", bucket);
      }
      bucket.add(fn);
      return () => {
        bucket.delete(fn);
      };
    },
    destroy() {
      wbState.destroyed = true;
      for (const t of wbState.pulseTimers) window.clearTimeout(t);
      try {
        if (cullObserver) cullObserver.disconnect();
      } catch {
        /* ignore */
      }
      try {
        document.removeEventListener("keydown", onMeasureKey, true);
      } catch {
        /* ignore */
      }
      try {
        map.remove();
      } catch {
        /* already removed */
      }
      container.replaceChildren();
      container.classList.remove("mwb-root");
    },
  };

  /* ---------- boot ---------- */
  wbState.rawBasemap = safeGet("map.basemap", "auto");
  drawNetwork(options.network);
  ensureElevStats().then(() => {
    if (!wbState.destroyed) repaintFlood();
  });
  applyBasemap().then(() => {
    if (!wbState.destroyed) {
      applyLayerVisibility();
      updateFrame();
    }
  });
  syncAllControls();
  updateFrame();
  window.setTimeout(updateFrame, 300);

  return api;
}

export const __internals = {
  LAYER_IDS,
  DEFAULT_LAYERS,
  BASEMAP_IDS,
  COLOR_MODES,
  resolveBasemap,
  depthBandColor,
  loadColor,
  rainColor,
  fmtKm,
  fmtCoord,
};
