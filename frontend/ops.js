/* Mansoub operations room — English LTR UI. Plain ES, no build step.
 * Never assign API/user text through innerHTML: textContent only. */
"use strict";

/* All English UI copy lives here. */
const T = {
  replay: "Run 2 Dec replay",
  replaying: "Running…",
  modeWaiting: "Ready",
  modeAgent: "Agent",
  modeRules: "Rules",
  modeReplay: "Recorded",
  noLocation: "No location",
  reconstructedLabel: "Reconstructed from news",
  realLabel: "Real report",
  triageError: "Could not analyze the report. Please try again.",
  networkError: "Could not load the drainage network — refresh the page and try again.",
  zoomIn: "Zoom in",
  zoomOut: "Zoom out",
  tooltipFault: "Suspected fault",
  severity: {
    ankle: "Ankle-deep",
    tire: "Tire-deep",
    knee: "Knee-deep",
    car_seat: "Car-seat-deep",
    unknown: "Unknown",
  },
  hypothesis: {
    station_fault: "Lift station fault",
    local_blockage: "Local blockage",
    insufficient_evidence: "Insufficient evidence",
  },
  traceTools: {
    get_reports: "Read reports",
    catchment_of: "Locate catchment",
    station_status: "Inspect station",
    stations_upstream_of: "Check upstream",
    submit_diagnosis: "Submit diagnosis",
    guardrail: "Guardrail check",
  },
  traceReport: "Report",
  traceCatchment: "catchment",
  traceNoCatchment: "no catchment",
  traceUpstream: "upstream stations:",
  traceNone: "none",
  traceDrains: "reports drain through it",
  traceGuardrail: "Guardrail rejected agent proposal:",
  traceReportsRead: "Reports read:",
  traceSubmit: "Submitted diagnosis:",
  provenance: {
    sourced: "Sourced",
    derived: "Derived",
    assumed: "Assumed",
    reconstructed: "Reconstructed",
    real: "Sourced",
    calibrated: "Calibrated",
  },
  provenanceShort: {
    calibrated: "Calibrated",
  },
  planCrew: "Dispatch maintenance crew:",
  planConfidence: "confidence",
  planNoCrew: "No suction truck allocation currently scheduled.",
  arOriginalSummary: "Agent's original (Arabic)",
  evalTitle: "Report triage accuracy",
  evalNone: "No evaluation run yet.",
  evalSmall: "Not enough scored reports.",
  evalOnN: "Based on",
  evalInsufficientNoun: "labelled reports",
  evalLlmOff: "Agent was not enabled in this run.",
  evalLabelPrefix: "Labelled by:",
  evalLabelHuman: "human annotators",
  evalLabelAI: "two independent AI models",
  evalMethodNote: "See evaluation method",
  evalMethodDoc: "docs/13-eval-method.md",
  evalKappaPrefix: "Labeller agreement",
  evalPlaceWord: "location",
  evalSevWord: "depth",
  planTable: ["Location", "Suction trucks", "Priority"],
  assumptionsTitle: "Assumptions",
  assumptionLabels: {
    TRUCKS_AVAILABLE: "Available suction trucks",
    severity_ranks: "Depth severity ranks",
    severity_weight: "Water depth weight",
    report_weight: "Report count weight",
    critical_bonus: "Critical facility bonus",
    critical_radius_m: "Critical facility radius (m)",
  },
  pumps: "Pumps",
  location: "Location",
  kind: "Type",
  kindStation: "Lift station",
  kindPlant: "Treatment plant",
  critical: "Critical",
  catchmentPrefix: "Catchment",
  detailPipe: "Drainage pipe",
  detailManhole: "Manhole",
  pipeLabels: {
    diameter: "Diameter (mm)",
    slope: "Slope",
    depth: "Depth (m)",
    flow: "Flow",
  },
};

const SEVERITY_SET = new Set(["ankle", "tire", "knee", "car_seat", "unknown"]);
const ARABIC_CHAR_RE = /[\u0600-\u06FF\u0750-\u077F]/;
const REPLAY_INCIDENT = "2026-12-02";
/* 1 sim-minute = 0.35 s; trace steps every 150 ms: replay ends in ~9 s. */
const REPLAY_MIN_MS = 350;
const STEP_CATCHMENT_MS = 800;
const STEP_STATION_MS = 800;
const STEP_PLAN_MS = 800;
const TRACE_STEP_MS = 150;
const DETAIL_MIN_ZOOM = 15;

/* Leaflet setStyle colours come from the CSS tokens; hexes are the fallback. */
let LINE_COLOR = "#8b98a9";
let FAULT_COLOR = "#ff5a5a";

const state = {
  map: null,
  canvasRenderer: null,
  layers: { catchments: null, stations: null, landmarks: null, pins: null, trucks: null },
  trunkLayer: null,
  detailLayer: null,
  manholesLayer: null,
  showTrunks: true,
  showDetail: true,
  showManholes: true,
  detailData: null,
  detailPromise: null,
  catchmentLayerById: new Map(),
  stationMarkerById: new Map(),
  stationPropsById: new Map(),
  landmarkById: new Map(),
  catchmentPropsById: new Map(),
  reports: [],
  timers: [],
  replayToken: 0,
  localSeq: 0,
};

/* ---------- tiny DOM helpers (textContent only) ---------- */

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function fmtNum(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return String(value);
  return value.toLocaleString("en-US");
}

function fmtPct(confidence) {
  if (typeof confidence !== "number" || !Number.isFinite(confidence)) return "";
  return fmtNum(Math.round(confidence * 100)) + "%";
}

function cleanEnglishName(value) {
  if (typeof value !== "string") return "";
  const trimmed = value.trim();
  if (!trimmed || ARABIC_CHAR_RE.test(trimmed)) return "";
  return trimmed;
}

function stationNameEn(stationId) {
  const props = state.stationPropsById.get(stationId);
  return (props && cleanEnglishName(props.name_en)) || String(stationId);
}

function landmarkNameEn(lm, fallbackId) {
  if (lm) {
    const direct = cleanEnglishName(lm.name_en);
    if (direct) return direct;
    if (Array.isArray(lm.aliases)) {
      for (const alias of lm.aliases) {
        const clean = cleanEnglishName(alias);
        if (clean) return clean;
      }
    }
    if (lm.id) return String(lm.id);
  }
  return fallbackId ? String(fallbackId) : "";
}

function catchmentNameEn(props) {
  if (!props) return "";
  const direct = cleanEnglishName(props.name_en);
  if (direct) return direct;
  return props.id ? T.catchmentPrefix + " " + props.id : T.catchmentPrefix;
}

/* Outlined provenance pill; sources become links when they are URLs.
 * Unknown values render as a neutral chip with the raw value, never crash.
 * Pass short=true where space is tight (table cells, feed meta). */
function chip(provenance, source, short) {
  const key = provenance === "real" ? "real" : provenance;
  const node = el("span", "chip");
  if (Object.hasOwn(T.provenance, key)) {
    const label = short && T.provenanceShort[key] ? T.provenanceShort[key] : T.provenance[key];
    node.classList.add("chip-" + (key === "real" ? "sourced" : key));
    if ((key === "sourced" || key === "calibrated") && typeof source === "string" && /^https?:\/\//.test(source)) {
      const link = el("a", null, label);
      link.href = source;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      node.appendChild(link);
    } else {
      node.textContent = label;
    }
  } else {
    node.classList.add("chip-unknown");
    node.textContent = String(provenance);
  }
  return node;
}

function later(ms, fn, token) {
  const id = window.setTimeout(() => {
    if (token === undefined || token === state.replayToken) fn();
  }, ms);
  state.timers.push(id);
  return id;
}

function stationVisual(marker) {
  const root = marker.getElement();
  return root ? root.querySelector(".station-marker, .plant-marker") : null;
}

function resetMapOverlays() {
  for (const layer of state.catchmentLayerById.values()) {
    layer.setStyle({ color: LINE_COLOR, weight: 1 });
  }
  for (const marker of state.stationMarkerById.values()) {
    const visual = stationVisual(marker);
    if (visual) visual.classList.remove("station-fault");
    marker.unbindTooltip();
  }
  if (state.layers.trucks) state.layers.trucks.clearLayers();
  if (state.map) state.map.closePopup();
}

/* Public for live re-diagnosis: wipe the old diagnosis, keep pins + feed. */
function resetDiagnosisOverlays() {
  resetMapOverlays();
}

function clearReplay() {
  state.replayToken += 1;
  for (const id of state.timers) window.clearTimeout(id);
  state.timers = [];
  resetMapOverlays();
  if (state.layers.pins) state.layers.pins.clearLayers();
  renderTrace([]);
  renderPlan(null, null);
  const errBox = document.getElementById("map-error");
  errBox.hidden = true;
}

function readCssColors() {
  try {
    const cs = getComputedStyle(document.documentElement);
    const line = cs.getPropertyValue("--line").trim();
    const fault = cs.getPropertyValue("--fault").trim();
    if (line) LINE_COLOR = line;
    if (fault) FAULT_COLOR = fault;
  } catch (err) {
    /* keep the hex fallbacks */
  }
}

/* ---------- map ---------- */

function toggleLayer(layer, on) {
  if (!layer || !state.map) return;
  if (on) {
    if (!state.map.hasLayer(layer)) layer.addTo(state.map);
  } else {
    state.map.removeLayer(layer);
  }
}

/* Detail data (17 MB) is fetched only once the user actually zooms to
 * street level with a detail layer enabled, then built lazily per layer. */
function refreshDetailLayers() {
  if (!state.map) return;
  const close = state.map.getZoom() >= DETAIL_MIN_ZOOM;
  const wantDetail = state.showDetail && close;
  const wantManholes = state.showManholes && close;
  if ((wantDetail || wantManholes) && !state.detailData && !state.detailPromise) {
    state.detailPromise = fetch("/api/v1/network/detail")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        state.detailData = data && data.pipes ? data : null;
        state.detailPromise = null;
        refreshDetailLayers();
      })
      .catch(() => {
        state.detailPromise = null;
      });
    return;
  }
  if (!state.detailData) {
    toggleLayer(state.detailLayer, false);
    toggleLayer(state.manholesLayer, false);
    return;
  }
  if (wantDetail) {
    if (!state.detailLayer) buildDetailPipes(state.detailData);
    toggleLayer(state.detailLayer, true);
  } else {
    toggleLayer(state.detailLayer, false);
  }
  if (wantManholes) {
    if (!state.manholesLayer) buildManholes(state.detailData);
    toggleLayer(state.manholesLayer, true);
  } else {
    toggleLayer(state.manholesLayer, false);
  }
}

function applyLayerVisibility() {
  toggleLayer(state.trunkLayer, state.showTrunks);
  refreshDetailLayers();
}

function initMap() {
  readCssColors();
  state.map = L.map("map", { zoomControl: true, zoomSnap: 0.25 }).setView([30.022, 31.47], 12);
  state.canvasRenderer = L.canvas({ padding: 0.5 });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  }).addTo(state.map);
  const zin = document.querySelector(".leaflet-control-zoom-in");
  if (zin) {
    zin.title = T.zoomIn;
    zin.setAttribute("aria-label", T.zoomIn);
  }
  const zout = document.querySelector(".leaflet-control-zoom-out");
  if (zout) {
    zout.title = T.zoomOut;
    zout.setAttribute("aria-label", T.zoomOut);
  }
  state.layers.pins = L.layerGroup().addTo(state.map);
  state.layers.trucks = L.layerGroup().addTo(state.map);
  state.trunkLayer = L.layerGroup().addTo(state.map);
  state.map.on("zoomend", refreshDetailLayers);
}

function asFeatures(value) {
  if (!value) return [];
  if (Array.isArray(value)) return value;
  if (value.type === "FeatureCollection" && Array.isArray(value.features)) return value.features;
  return [];
}

/* Landmarks arrive as a gazetteer array or as a FeatureCollection. */
function asLandmarks(value) {
  const features = asFeatures(value);
  if (features.length > 0 && features[0].geometry) {
    return features.map((f) => {
      const props = f.properties || {};
      const coords = (f.geometry && f.geometry.coordinates) || [];
      return {
        id: props.id, name_en: props.name_en, name_ar: props.name_ar, aliases: props.aliases,
        lat: coords[1], lon: coords[0],
        critical: props.critical, provenance: props.provenance, source: props.source,
      };
    });
  }
  return features;
}

function popupRoot() {
  const root = el("div", "ops-popup");
  root.setAttribute("dir", "ltr");
  return root;
}

function addPopupFacts(root, rows) {
  const dl = document.createElement("dl");
  for (const [label, valueNode] of rows) {
    dl.appendChild(el("dt", null, label));
    const dd = document.createElement("dd");
    dd.appendChild(valueNode);
    dl.appendChild(dd);
  }
  root.appendChild(dl);
}

function pipeWeight(props) {
  const d = Number(props.diameter_mm ?? props.diameter ?? 300);
  if (!Number.isFinite(d)) return 2;
  return Math.min(6, Math.max(1.5, d / 250));
}

function pipeStyle(feature) {
  return {
    color: "#9fb3c8",
    weight: pipeWeight((feature && feature.properties) || {}),
    opacity: 0.8,
    renderer: state.canvasRenderer,
  };
}

function pipePopup(feature) {
  const props = (feature && feature.properties) || {};
  const root = popupRoot();
  const title = el("h3", null, props.id || T.detailPipe);
  title.appendChild(el("span", null, " "));
  title.appendChild(chip("derived", props.source));
  root.appendChild(title);
  const rows = [];
  const d = props.diameter_mm ?? props.diameter;
  if (d !== null && d !== undefined) rows.push([T.pipeLabels.diameter, el("span", null, fmtNum(Number(d)))]);
  if (props.slope !== null && props.slope !== undefined) rows.push([T.pipeLabels.slope, el("span", null, fmtNum(Number(props.slope)))]);
  const depth = props.depth_m ?? props.depth;
  if (depth !== null && depth !== undefined) rows.push([T.pipeLabels.depth, el("span", null, fmtNum(Number(depth)))]);
  const flow = props.flow_m3s ?? props.flow;
  if (flow !== null && flow !== undefined) rows.push([T.pipeLabels.flow, el("span", null, fmtNum(Number(flow)))]);
  if (rows.length > 0) addPopupFacts(root, rows);
  return root;
}

function drawNetwork(network) {
  const stations = asFeatures(network.stations);
  const catchments = asFeatures(network.catchments);
  const landmarks = asLandmarks(network.landmarks);
  const pipes = asFeatures(network.pipes);

  state.layers.catchments = L.geoJSON(catchments, {
    style: { color: LINE_COLOR, weight: 1, fillOpacity: 0.08 },
    onEachFeature: (feature, layer) => {
      const props = feature.properties || {};
      if (props.id) state.catchmentLayerById.set(props.id, layer);
      if (props.id) state.catchmentPropsById.set(props.id, props);
      layer.bindPopup(() => {
        const root = popupRoot();
        root.appendChild(el("h3", null, catchmentNameEn(props)));
        addPopupFacts(root, [
          [T.location, chip(props.provenance, props.source)],
        ]);
        return root;
      });
    },
  }).addTo(state.map);

  state.trunkLayer.clearLayers();
  if (pipes.length > 0) {
    L.geoJSON(pipes, {
      style: pipeStyle,
      onEachFeature: (feature, layer) => {
        layer.bindPopup(() => pipePopup(feature));
      },
    }).addTo(state.trunkLayer);
  }

  for (const feature of stations) {
    const props = feature.properties || {};
    const coords = (feature.geometry && feature.geometry.coordinates) || [];
    const lat = coords[1];
    const lon = coords[0];
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    const isPlant = props.kind === "treatment_plant";
    const stationLabel = cleanEnglishName(props.name_en) || props.id;
    const icon = L.divIcon({
      className: "",
      html: '<div class="hit24"><div class="' + (isPlant ? "plant-marker" : "station-marker") + '"></div></div>',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const marker = L.marker([lat, lon], { icon, title: stationLabel, keyboard: true }).addTo(state.map);
    marker.bindPopup(() => {
      const root = popupRoot();
      root.appendChild(el("h3", null, stationLabel));
      const rows = [
        [T.kind, el("span", null, isPlant ? T.kindPlant : T.kindStation)],
        [T.location, chip(props.provenance, props.source)],
      ];
      if (props.pumps !== null && props.pumps !== undefined) {
        const pumpsCell = el("span", null, fmtNum(props.pumps) + " ");
        pumpsCell.appendChild(chip(props.pumps_provenance || props.provenance, props.pumps_source || props.source));
        rows.push([T.pumps, pumpsCell]);
      }
      addPopupFacts(root, rows);
      return root;
    });
    if (props.id) {
      state.stationMarkerById.set(props.id, marker);
      state.stationPropsById.set(props.id, props);
    }
  }

  for (const lm of landmarks) {
    if (!Number.isFinite(lm.lat) || !Number.isFinite(lm.lon)) continue;
    if (lm.id) state.landmarkById.set(lm.id, lm);
    const lmLabel = landmarkNameEn(lm, lm.id);
    const icon = L.divIcon({
      className: "",
      html: '<div class="hit24"><div class="landmark-dot"></div></div>',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const marker = L.marker([lm.lat, lm.lon], { icon, title: lmLabel, keyboard: true }).addTo(state.map);
    marker.bindPopup(() => {
      const root = popupRoot();
      let title = lmLabel;
      if (lm.critical) title += " (" + T.critical + ")";
      root.appendChild(el("h3", null, title));
      addPopupFacts(root, [[T.location, chip(lm.provenance, lm.source)]]);
      return root;
    });
  }

  const all = state.layers.catchments.getBounds();
  for (const marker of state.stationMarkerById.values()) all.extend(marker.getLatLng());
  for (const lm of state.landmarkById.values()) {
    if (Number.isFinite(lm.lat) && Number.isFinite(lm.lon)) all.extend([lm.lat, lm.lon]);
  }
  if (all.isValid()) {
    state.map.fitBounds(all, {
      paddingTopLeft: L.point(20, 20),
      paddingBottomRight: L.point(20, 230),
    });
  }
}

/* Detail pipes + manholes: built lazily from the fetched data, only the
 * layers the toggles ask for. Manholes are canvas circles (no DOM flood). */
function buildDetailPipes(data) {
  if (state.detailLayer) state.map.removeLayer(state.detailLayer);
  state.detailLayer = L.layerGroup();
  for (const feature of asFeatures(data && data.pipes)) {
    const geom = feature.geometry || {};
    if (geom.type !== "LineString" && geom.type !== "MultiLineString") continue;
    L.geoJSON(feature, {
      style: pipeStyle,
      onEachFeature: (f, layer) => {
        layer.bindPopup(() => pipePopup(f));
      },
    }).addTo(state.detailLayer);
  }
}

function buildManholes(data) {
  if (state.manholesLayer) state.map.removeLayer(state.manholesLayer);
  state.manholesLayer = L.layerGroup();
  for (const feature of asFeatures(data && data.manholes)) {
    const coords = ((feature.geometry || {}).coordinates) || [];
    const lat = coords[1];
    const lon = coords[0];
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    const props = feature.properties || {};
    const dot = L.circleMarker([lat, lon], {
      radius: 3,
      color: "#c7d5e3",
      weight: 1,
      fillColor: "#c7d5e3",
      fillOpacity: 0.9,
      renderer: state.canvasRenderer,
      interactive: true,
      keyboard: false,
    });
    dot.bindPopup(() => {
      const root = popupRoot();
      const title = el("h3", null, props.id || T.detailManhole);
      title.appendChild(el("span", null, " "));
      title.appendChild(chip(props.provenance || "derived", props.source));
      root.appendChild(title);
      return root;
    });
    dot.addTo(state.manholesLayer);
  }
}

/* ---------- panels ---------- */

function renderReportItem(item) {
  const li = el("li", "report-item");
  const p = el("p", "report-text");
  const span = el("span", null, item.text);
  span.setAttribute("lang", "ar");
  span.setAttribute("dir", "rtl");
  p.appendChild(span);
  li.appendChild(p);
  const meta = el("div", "report-meta");
  const sev = SEVERITY_SET.has(item.severity) ? item.severity : "unknown";
  if (item.lat !== null && item.lat !== undefined) {
    const dot = el("span", "report-pin-dot pin-sev-" + sev);
    dot.setAttribute("aria-hidden", "true");
    meta.appendChild(dot);
  } else {
    meta.appendChild(el("span", "no-location", T.noLocation));
  }
  meta.appendChild(el("span", null, T.severity[sev]));
  if (item.provenance === "reconstructed") {
    meta.appendChild(el("span", "chip chip-reconstructed", T.reconstructedLabel));
  } else if (item.provenance === "real") {
    meta.appendChild(chip("real", item.source, true));
  } else if (item.provenance === "calibrated") {
    meta.appendChild(chip("calibrated", item.source, true));
  }
  li.appendChild(meta);
  return li;
}

function renderReports() {
  const feed = document.getElementById("reports-feed");
  feed.replaceChildren();
  for (const item of state.reports) feed.appendChild(renderReportItem(item));
  feed.scrollTop = feed.scrollHeight;
  document.getElementById("reports-empty").hidden = state.reports.length > 0;
}

function renderTrace(trace, upto) {
  const list = document.getElementById("trace-list");
  list.replaceChildren();
  const steps = Array.isArray(trace) ? trace.slice(0, upto === undefined ? trace.length : upto) : [];
  for (const step of steps) {
    const li = el("li", "trace-step");
    renderTraceStep(li, step);
    list.appendChild(li);
  }
  list.scrollTop = list.scrollHeight;
  document.getElementById("trace-empty").hidden = steps.length > 0;
}

/* Muted bidi-isolated technical id inside trace sentences. */
function traceId(text) {
  return el("bdi", "trace-id", String(text));
}

/* Each known tool renders an English sentence from its structured fields;
 * anything unknown falls back to the raw result_summary. */
function renderTraceStep(li, step) {
  const tool = step.tool;
  const args = step.args && typeof step.args === "object" ? step.args : {};
  const summary = String(step.result_summary || "");

  if (tool === "catchment_of" && args.report_id) {
    const report = state.reports.find((r) => r.id === args.report_id);
    const catchmentId = (report && report.catchment_id) || null;
    li.appendChild(el("span", null, T.traceReport + " "));
    li.appendChild(traceId(args.report_id));
    if (catchmentId) {
      li.appendChild(el("span", null, " → " + T.traceCatchment + " "));
      li.appendChild(traceId(catchmentId));
      const cprops = state.catchmentPropsById.get(catchmentId);
      const stationId = cprops && cprops.station_id;
      if (stationId) li.appendChild(el("span", null, " (" + stationNameEn(stationId) + ")"));
    } else {
      li.appendChild(el("span", null, ": " + T.traceNoCatchment));
    }
    return;
  }

  if (tool === "station_status" && args.station_id) {
    const m = summary.match(/(\d+)\s+of\s+(\d+)/);
    li.appendChild(el("span", null, stationNameEn(args.station_id) + ": "));
    if (m) {
      li.appendChild(el("span", null, fmtNum(Number(m[1])) + " of " + fmtNum(Number(m[2])) + " " + T.traceDrains));
    } else {
      li.appendChild(traceId(args.station_id));
    }
    return;
  }

  if (tool === "stations_upstream_of" && args.station_id) {
    const m = summary.match(/\[(.*)\]/);
    li.appendChild(el("span", null, stationNameEn(args.station_id) + ": " + T.traceUpstream + " "));
    const ids = m
      ? m[1].split(",").map((s) => s.trim().replace(/^['"]|['"]$/g, "")).filter(Boolean)
      : null;
    if (ids === null) {
      li.appendChild(el("bdi", null, summary));
    } else if (ids.length === 0) {
      li.appendChild(el("span", null, T.traceNone));
    } else {
      ids.forEach((sid, i) => {
        if (i > 0) li.appendChild(el("span", null, ", "));
        const label = stationNameEn(sid);
        if (label !== sid) li.appendChild(el("span", null, label + " "));
        li.appendChild(traceId(sid));
      });
    }
    return;
  }

  if (tool === "guardrail") {
    li.appendChild(el("span", null, T.traceGuardrail + " "));
    if (args.rejected_station) {
      const label = stationNameEn(args.rejected_station);
      if (label !== args.rejected_station) li.appendChild(el("span", null, label + " "));
      li.appendChild(traceId(args.rejected_station));
    } else {
      li.appendChild(el("bdi", null, summary));
    }
    return;
  }

  if (tool === "get_reports") {
    li.appendChild(el("span", null, T.traceReportsRead + " " + fmtNum(state.reports.length)));
    return;
  }

  if (tool === "submit_diagnosis" && args.hypothesis) {
    li.appendChild(el("span", null, T.traceSubmit + " " + (T.hypothesis[args.hypothesis] || String(args.hypothesis))));
    return;
  }

  li.appendChild(el("span", "trace-tool", T.traceTools[tool] || String(tool)));
  li.appendChild(el("span", null, " — "));
  li.appendChild(el("bdi", null, summary));
}

function formatAssumptionValue(param, value) {
  if (param === "severity_ranks" && value && typeof value === "object") {
    return Object.entries(value)
      .map(([sev, rank]) => (T.severity[sev] || sev) + ": " + fmtNum(rank))
      .join(", ");
  }
  if (typeof value === "number") return fmtNum(value);
  if (value && typeof value === "object") {
    return Object.entries(value).map(([k, v]) => k + ": " + fmtNum(v)).join(", ");
  }
  return String(value);
}

function renderPlan(diagnosis, plan) {
  const body = document.getElementById("plan-body");
  body.replaceChildren();
  document.getElementById("plan-empty").hidden = true;
  if (!diagnosis && !plan) {
    document.getElementById("plan-empty").hidden = false;
    return;
  }
  if (diagnosis) {
    const hypo = T.hypothesis[diagnosis.hypothesis] || diagnosis.hypothesis;
    body.appendChild(el("p", "plan-crew", hypo));
    if (diagnosis.method) setModeBadge(diagnosis.method);
    if (diagnosis.station_id) {
      const line = el("p", "plan-crew");
      line.appendChild(el("span", null, T.planCrew + " " + stationNameEn(diagnosis.station_id) + " — " + T.planConfidence + " " + fmtPct(diagnosis.confidence) + " "));
      line.appendChild(chip("derived", null, true));
      body.appendChild(line);
    }
    if (typeof diagnosis.summary_en === "string" && diagnosis.summary_en) {
      body.appendChild(el("p", "plan-explain", diagnosis.summary_en));
    }
  }
  if (plan && Array.isArray(plan.truck_assignments) && plan.truck_assignments.length > 0) {
    const table = document.createElement("table");
    table.className = "plan-table";
    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    for (const h of T.planTable) {
      const th = el("th", null, h);
      th.setAttribute("scope", "col");
      headRow.appendChild(th);
    }
    thead.appendChild(headRow);
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const a of plan.truck_assignments) {
      const tr = document.createElement("tr");
      const lm = state.landmarkById.get(a.location_id);
      tr.appendChild(el("td", null, cleanEnglishName(a.name_en) || landmarkNameEn(lm, a.location_id)));
      const trucksCell = el("td", null, fmtNum(a.trucks) + " ");
      trucksCell.appendChild(chip("derived", null, true));
      tr.appendChild(trucksCell);
      const prioCell = el("td", null, fmtNum(a.priority_score) + " ");
      prioCell.appendChild(chip("derived", null, true));
      tr.appendChild(prioCell);
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    body.appendChild(table);
  } else if (plan) {
    body.appendChild(el("p", "plan-explain", T.planNoCrew));
  }
  if (plan && typeof plan.explanation_en === "string" && plan.explanation_en) {
    body.appendChild(el("p", "plan-explain", plan.explanation_en));
  } else if (plan && typeof plan.explanation === "string" && plan.explanation) {
    body.appendChild(el("p", "plan-explain", plan.explanation));
  }
  const arParts = [];
  if (diagnosis && typeof diagnosis.summary_ar === "string" && diagnosis.summary_ar.trim()) {
    arParts.push(diagnosis.summary_ar.trim());
  }
  if (plan && typeof plan.explanation_ar === "string" && plan.explanation_ar.trim()) {
    arParts.push(plan.explanation_ar.trim());
  }
  if (arParts.length > 0) {
    const details = el("details", "ar-original");
    details.appendChild(el("summary", null, T.arOriginalSummary));
    for (const text of arParts) {
      const p = el("p", "ar-original-text", text);
      p.setAttribute("lang", "ar");
      p.setAttribute("dir", "rtl");
      details.appendChild(p);
    }
    body.appendChild(details);
  }
  if (plan && Array.isArray(plan.assumptions) && plan.assumptions.length > 0) {
    body.appendChild(el("h3", "plan-explain", T.assumptionsTitle));
    const ul = el("ul", "assumptions");
    for (const a of plan.assumptions) {
      const li = document.createElement("li");
      li.appendChild(el("span", null, (T.assumptionLabels[a.parameter] || String(a.parameter)) + ": " + formatAssumptionValue(a.parameter, a.value) + " "));
      li.appendChild(chip(a.source && String(a.source).startsWith("sourced") ? "sourced" : "assumed", a.source));
      ul.appendChild(li);
    }
    body.appendChild(ul);
  }
}

function setModeBadge(method) {
  const badge = document.getElementById("mode-badge");
  if (method === "agent") badge.textContent = T.modeAgent;
  else if (method === "replay") badge.textContent = T.modeReplay;
  else badge.textContent = T.modeRules;
}

/* ---------- evaluation card ---------- */

function fmtPctEn(frac) {
  if (typeof frac !== "number" || !Number.isFinite(frac)) return "";
  return frac.toLocaleString("en-US", { style: "percent" });
}

function fmtKappaEn(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "";
  return value.toLocaleString("en-US", { maximumFractionDigits: 2 });
}

function evalLabelName(value) {
  if (value === "human") return T.evalLabelHuman;
  if (value === "AI") return T.evalLabelAI;
  return String(value);
}

function renderEval(payload) {
  const body = document.getElementById("eval-body");
  if (!body) return;
  body.replaceChildren();
  body.appendChild(el("h3", "eval-title", T.evalTitle));
  if (!payload) {
    body.appendChild(el("p", "empty-note", T.evalNone));
    return;
  }
  const n = payload.n_scored;
  if (typeof n !== "number" || n < 20) {
    body.appendChild(el("p", "empty-note", T.evalSmall));
    if (typeof n === "number") {
      body.appendChild(el("p", "eval-sub", T.evalOnN + " " + fmtNum(n) + " " + T.evalInsufficientNoun));
    }
    return;
  }
  const rules = payload.rules && typeof payload.rules === "object" ? payload.rules : {};
  const llm = payload.llm && typeof payload.llm === "object" ? payload.llm : {};
  const llmOk = llm.status === "ok";
  const head = el("p", "eval-line");
  if (llmOk) {
    head.textContent = "Location accuracy: Agent " + fmtPctEn(llm.location_exact_accuracy)
      + " vs Rules " + fmtPctEn(rules.location_exact_accuracy)
      + " — on " + fmtNum(n) + " real posts";
  } else {
    head.textContent = "Location accuracy (Rules): " + fmtPctEn(rules.location_exact_accuracy)
      + " — on " + fmtNum(n) + " real posts";
  }
  body.appendChild(head);
  const chipLine = el("p", "eval-line");
  chipLine.appendChild(chip("real"));
  body.appendChild(chipLine);
  if (!llmOk) {
    body.appendChild(el("p", "eval-sub", T.evalLlmOff));
  }
  const sev = el("p", "eval-line");
  if (llmOk) {
    sev.textContent = "Depth accuracy: Agent " + fmtPctEn(llm.severity_accuracy)
      + " vs Rules " + fmtPctEn(rules.severity_accuracy);
  } else {
    sev.textContent = "Depth accuracy (Rules): " + fmtPctEn(rules.severity_accuracy);
  }
  body.appendChild(sev);
  const agreement = payload.agreement && typeof payload.agreement === "object" ? payload.agreement : {};
  body.appendChild(el("p", "eval-line",
    T.evalKappaPrefix + " — " + T.evalPlaceWord + ": " + fmtKappaEn(agreement.place_kappa)
    + ", " + T.evalSevWord + ": " + fmtKappaEn(agreement.severity_kappa)));
  body.appendChild(el("p", "eval-sub",
    T.evalLabelPrefix + " " + evalLabelName(payload.labelled_by)
    + " — " + T.evalMethodNote + " (" + T.evalMethodDoc + ")"));
}

async function loadEval() {
  try {
    const res = await fetch("/api/v1/eval/latest");
    if (res.status === 404) {
      renderEval(null);
      return;
    }
    if (!res.ok) return;
    renderEval(await res.json());
  } catch (err) {
    /* Leave the card empty; replay still works. */
  }
}

/* ---------- map overlays for replay / live ---------- */

function addPin(item) {
  if (!Number.isFinite(item.lat) || !Number.isFinite(item.lon)) return;
  const sev = SEVERITY_SET.has(item.severity) ? item.severity : "unknown";
  const icon = L.divIcon({
    className: "",
    html: '<div class="pin pin-sev-' + sev + '"></div>',
    iconSize: [12, 12],
  });
  L.marker([item.lat, item.lon], { icon, title: item.text, keyboard: false }).addTo(state.layers.pins);
}

function highlightCatchments(ids) {
  for (const id of ids || []) {
    const layer = state.catchmentLayerById.get(id);
    if (layer) layer.setStyle({ color: FAULT_COLOR, weight: 2 });
  }
}

function markFaultStation(stationId) {
  if (!stationId) return;
  const marker = state.stationMarkerById.get(stationId);
  if (!marker) return;
  const visual = stationVisual(marker);
  if (visual) visual.classList.add("station-fault");
  if (!marker.getTooltip()) {
    marker.bindTooltip(T.tooltipFault, {
      permanent: true,
      direction: "top",
      className: "fault-tip",
      opacity: 1,
    });
  }
}

function showTrucks(assignments) {
  for (const a of assignments || []) {
    if (!Number.isFinite(a.lat) || !Number.isFinite(a.lon)) continue;
    const lm = state.landmarkById.get(a.location_id);
    const icon = L.divIcon({
      className: "",
      html: '<div class="truck-badge"></div>',
      iconSize: null,
    });
    const marker = L.marker([a.lat, a.lon], {
      icon,
      keyboard: false,
      title: cleanEnglishName(a.name_en) || landmarkNameEn(lm, a.location_id),
    }).addTo(state.layers.trucks);
    const node = marker.getElement();
    if (node) node.replaceChildren(el("div", "truck-badge", "🚛 " + fmtNum(a.trucks)));
  }
}

/* ---------- replay ---------- */

function replayPayloadToItems(payload) {
  /* Reports carry t_offset_min plus triage fields, nested under `triage`. */
  return (payload.reports || []).map((r, i) => {
    const tri = r.triage && typeof r.triage === "object" ? r.triage : r;
    return {
      id: r.id || tri.report_id || ("R-" + (i + 1)),
      text: r.text || "",
      t_offset_min: r.t_offset_min || 0,
      provenance: r.provenance || tri.provenance || "assumed",
      source: r.source || tri.source,
      severity: tri.severity || "unknown",
      landmark_id: tri.landmark_id || null,
      lat: tri.lat !== undefined ? tri.lat : null,
      lon: tri.lon !== undefined ? tri.lon : null,
      catchment_id: tri.catchment_id || null,
    };
  }).sort((a, b) => a.t_offset_min - b.t_offset_min);
}

function setReplayButton(running) {
  const btn = document.getElementById("replay-btn");
  btn.disabled = running;
  btn.textContent = running ? T.replaying : T.replay;
}

async function runReplay() {
  setReplayButton(true);
  clearReplay();
  document.body.dataset.replayDone = "";
  const token = state.replayToken;
  let payload;
  try {
    const res = await fetch("/api/v1/incidents/replay", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ incident: REPLAY_INCIDENT }),
    });
    if (!res.ok) throw new Error("replay " + res.status);
    payload = await res.json();
  } catch (err) {
    const errBox = document.getElementById("map-error");
    errBox.textContent = T.triageError;
    errBox.hidden = false;
    if (token === state.replayToken) setReplayButton(false);
    return;
  }
  if (token !== state.replayToken) return;

  const items = replayPayloadToItems(payload);
  state.reports = items;
  const diagnosis = payload.diagnosis || null;
  const plan = payload.plan || null;
  const trace = (diagnosis && diagnosis.trace) || [];
  if (diagnosis && diagnosis.method) setModeBadge(diagnosis.method);

  /* 1. Reports drop onto the map at t_offset_min * 0.35 s. */
  const feed = document.getElementById("reports-feed");
  feed.replaceChildren();
  document.getElementById("reports-empty").hidden = true;
  let lastT = 0;
  for (const item of items) {
    const at = (item.t_offset_min || 0) * REPLAY_MIN_MS;
    lastT = Math.max(lastT, at);
    later(at, () => {
      feed.appendChild(renderReportItem(item));
      feed.scrollTop = feed.scrollHeight;
      addPin(item);
    }, token);
  }

  /* 2-4. Catchments, then station fault, then plan + trace. */
  const affected = (diagnosis && diagnosis.affected_catchments) || [];
  const stationId = diagnosis && diagnosis.station_id;
  const assignments = (plan && plan.truck_assignments) || [];

  later(lastT + STEP_CATCHMENT_MS, () => highlightCatchments(affected), token);
  later(lastT + STEP_CATCHMENT_MS + STEP_STATION_MS, () => {
    markFaultStation(stationId);
    renderTrace(trace, 0);
    document.getElementById("trace-empty").hidden = trace.length > 0;
  }, token);

  const traceStart = lastT + STEP_CATCHMENT_MS + STEP_STATION_MS;
  trace.forEach((step, i) => {
    later(traceStart + (i + 1) * TRACE_STEP_MS, () => renderTrace(trace, i + 1), token);
  });

  const planAt = traceStart + trace.length * TRACE_STEP_MS + STEP_PLAN_MS;
  later(planAt, () => {
    renderPlan(diagnosis, plan);
    showTrucks(assignments);
    document.body.dataset.replayDone = "1";
    setReplayButton(false);
  }, token);
}

/* ---------- live entry ---------- */

async function submitLive(text) {
  const input = document.getElementById("live-input");
  const btn = document.getElementById("live-submit");
  const errBox = document.getElementById("live-error");
  const value = (text !== undefined ? text : input.value).trim();
  if (!value) return false;
  btn.disabled = true;
  errBox.hidden = true;
  input.setAttribute("aria-invalid", "false");
  try {
    const triRes = await fetch("/api/v1/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: value }),
    });
    if (!triRes.ok) throw new Error("triage " + triRes.status);
    const tri = await triRes.json();
    const item = {
      id: tri.report_id || ("LIVE-" + (state.localSeq + 1)),
      text: value,
      t_offset_min: 0,
      provenance: tri.provenance || "assumed",
      source: tri.source,
      severity: tri.severity || "unknown",
      landmark_id: tri.landmark_id || null,
      lat: tri.lat !== undefined ? tri.lat : null,
      lon: tri.lon !== undefined ? tri.lon : null,
      catchment_id: tri.catchment_id || null,
    };
    /* Commit to the screen only once the re-diagnosis succeeds. */
    const nextReports = [...state.reports, item];
    const diagRes = await fetch("/api/v1/incidents/diagnose", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reports: nextReports.map((r) => ({ id: r.id, text: r.text })) }),
    });
    if (!diagRes.ok) throw new Error("diagnose " + diagRes.status);
    const diag = await diagRes.json();
    state.localSeq += 1;
    state.reports = nextReports;
    renderReports();
    addPin(item);
    resetDiagnosisOverlays();
    renderTrace((diag.diagnosis && diag.diagnosis.trace) || []);
    renderPlan(diag.diagnosis || null, diag.plan || null);
    highlightCatchments((diag.diagnosis && diag.diagnosis.affected_catchments) || []);
    markFaultStation(diag.diagnosis && diag.diagnosis.station_id);
    if (state.layers.trucks) state.layers.trucks.clearLayers();
    showTrucks(diag.plan && diag.plan.truck_assignments);
    input.value = "";
    return true;
  } catch (err) {
    errBox.textContent = T.triageError;
    errBox.hidden = false;
    input.setAttribute("aria-invalid", "true");
    return false;
  } finally {
    btn.disabled = false;
  }
}

/* ---------- boot ---------- */

function wireLayerToggle(id, apply) {
  const box = document.getElementById(id);
  if (box) {
    box.addEventListener("change", () => apply(box.checked));
  }
}

function wireControls() {
  document.getElementById("replay-btn").addEventListener("click", runReplay);
  document.getElementById("live-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitLive();
  });
  const toggle = document.getElementById("legend-toggle");
  toggle.addEventListener("click", () => {
    const legend = document.getElementById("legend");
    const hidden = legend.hidden;
    legend.hidden = !hidden;
    toggle.setAttribute("aria-expanded", String(hidden));
  });
  wireLayerToggle("toggle-trunks", (on) => {
    state.showTrunks = on;
    applyLayerVisibility();
  });
  wireLayerToggle("toggle-detail", (on) => {
    state.showDetail = on;
    refreshDetailLayers();
  });
  wireLayerToggle("toggle-manholes", (on) => {
    state.showManholes = on;
    applyLayerVisibility();
  });
}

async function loadNetwork() {
  const errBox = document.getElementById("map-error");
  try {
    const res = await fetch("/api/v1/network");
    if (!res.ok) throw new Error("network " + res.status);
    const network = await res.json();
    drawNetwork(network);
    errBox.hidden = true;
    refreshDetailLayers();
  } catch (err) {
    errBox.textContent = T.networkError;
    errBox.hidden = false;
  }
}

async function main() {
  initMap();
  wireControls();
  loadEval();
  await loadNetwork();
  const params = new URLSearchParams(window.location.search);
  if (params.get("debug") === "station") {
    const first = state.stationMarkerById.get("LS-CITY-CENTER") || state.stationMarkerById.values().next().value;
    if (first) first.openPopup();
  }
  if (params.get("autoplay") === "1") {
    runReplay();
  }
}

/* Test hook for headless verification: resolves true on success. */
window.__mansoub = { submit: submitLive, replay: runReplay };

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", main);
} else {
  main();
}
