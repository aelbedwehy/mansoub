/* غرفة عمليات منسوب — Arabic operations room. Plain ES, no build step.
 * Never assign API/report text through innerHTML: textContent only. */
"use strict";

/* All Arabic UI copy lives here. */
const T = {
  replay: "تشغيل إعادة ٢ ديسمبر",
  replaying: "جارٍ التشغيل…",
  modeWaiting: "بانتظار التشغيل",
  modeAgent: "وكيل",
  modeRules: "قواعد",
  modeReplay: "معاد بناؤه",
  noLocation: "بدون موقع",
  reconstructedLabel: "بلاغ مُعاد بناؤه من الأخبار",
  realLabel: "بلاغ حقيقي",
  assumedReport: "افتراض",
  triageError: "تعذّر تحليل البلاغ، حاول تاني",
  networkError: "تعذّر تحميل الشبكة، حاول تحديث الصفحة",
  severity: {
    ankle: "لحد الكعب",
    tire: "لحد الكاوتش",
    knee: "لحد الركبة",
    car_seat: "لحد كراسي العربية",
    unknown: "عمق غير معروف",
  },
  hypothesis: {
    station_fault: "عطل في محطة رفع",
    local_blockage: "انسداد موضعي",
    insufficient_evidence: "البلاغات غير كافية",
  },
  provenance: {
    sourced: "مصدر",
    derived: "مشتق",
    assumed: "افتراض",
    reconstructed: "معاد بناؤه",
    real: "مصدر",
  },
  planCrew: "طاقم الصيانة:",
  planNoCrew: "بدون طاقم صيانة ثابت",
  planConfidence: "الثقة",
  planTable: ["الموقع", "عربيات الشفط", "الأولوية"],
  assumptionsTitle: "الافتراضات",
  sourceLink: "المصدر",
  pumps: "الطلمبات",
  location: "الموقع",
  kind: "النوع",
  kindStation: "محطة رفع",
  kindPlant: "محطة معالجة",
  critical: "حرجة",
};

const SEVERITY_SET = new Set(["ankle", "tire", "knee", "car_seat", "unknown"]);
const REPLAY_INCIDENT = "2026-12-02";
/* 1 simulated minute = 0.5 s; design §4 gaps. */
const REPLAY_MIN_MS = 500;
const STEP_CATCHMENT_MS = 800;
const STEP_STATION_MS = 800;
const STEP_PLAN_MS = 800;
const TRACE_STEP_MS = 250;

const state = {
  map: null,
  layers: { catchments: null, pipes: null, stations: null, landmarks: null, pins: null, trucks: null },
  catchmentLayerById: new Map(),
  stationMarkerById: new Map(),
  stationPropsById: new Map(),
  landmarkById: new Map(),
  catchmentPropsById: new Map(),
  reports: [],
  timers: [],
  replayToken: 0,
  localSeq: 0,
  reducedMotion: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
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
  return value.toLocaleString("ar-EG");
}

function fmtPct(confidence) {
  if (typeof confidence !== "number" || !Number.isFinite(confidence)) return "";
  return fmtNum(Math.round(confidence * 100)) + "٪";
}

/* Outlined provenance pill; sources become links when they are URLs. */
function chip(provenance, source) {
  const key = provenance === "real" ? "real" : (T.provenance[provenance] ? provenance : "assumed");
  const label = T.provenance[key] || T.provenance.assumed;
  const node = el("span", "chip chip-" + (key === "real" ? "sourced" : key));
  if (key === "sourced" && typeof source === "string" && /^https?:\/\//.test(source)) {
    const link = el("a", null, label);
    link.href = source;
    link.target = "_blank";
    link.rel = "noopener";
    node.appendChild(link);
  } else {
    node.textContent = label;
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

function clearReplay() {
  state.replayToken += 1;
  for (const id of state.timers) window.clearTimeout(id);
  state.timers = [];
  if (state.layers.pins) state.layers.pins.clearLayers();
  if (state.layers.trucks) state.layers.trucks.clearLayers();
  for (const layer of state.catchmentLayerById.values()) {
    layer.setStyle({ color: "#8b98a9", weight: 1 });
  }
  for (const marker of state.stationMarkerById.values()) {
    const icon = marker.getElement();
    if (icon && icon.firstChild) icon.firstChild.classList.remove("station-fault");
  }
}

/* ---------- map ---------- */

function initMap() {
  state.map = L.map("map", { zoomControl: true }).setView([30.022, 31.47], 12);
  /* No raster basemap: CARTO dark_all now watermarks keyless tiles with
   * "API KEY REQUIRED", so vectors draw over the dark panel background
   * (the design's own no-tiles fallback). */
  state.layers.pins = L.layerGroup().addTo(state.map);
  state.layers.trucks = L.layerGroup().addTo(state.map);
}

function asFeatures(value) {
  if (!value) return [];
  if (Array.isArray(value)) return value;
  if (value.type === "FeatureCollection" && Array.isArray(value.features)) return value.features;
  return [];
}

/* Landmarks arrive either as a gazetteer array or as a FeatureCollection. */
function asLandmarks(value) {
  const features = asFeatures(value);
  if (features.length > 0 && features[0].geometry) {
    return features.map((f) => {
      const props = f.properties || {};
      const coords = (f.geometry && f.geometry.coordinates) || [];
      return {
        id: props.id, name_ar: props.name_ar, lat: coords[1], lon: coords[0],
        critical: props.critical, provenance: props.provenance, source: props.source,
      };
    });
  }
  return features;
}

function popupRoot() {
  const root = el("div", "ops-popup");
  root.setAttribute("dir", "rtl");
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

function drawNetwork(network) {
  const stations = asFeatures(network.stations);
  const catchments = asFeatures(network.catchments);
  const landmarks = asLandmarks(network.landmarks);
  const pipes = asFeatures(network.pipes);

  state.layers.catchments = L.geoJSON(catchments, {
    style: { color: "#8b98a9", weight: 1, fillOpacity: 0.08 },
    onEachFeature: (feature, layer) => {
      const props = feature.properties || {};
      if (props.id) state.catchmentLayerById.set(props.id, layer);
      if (props.id) state.catchmentPropsById.set(props.id, props);
      layer.bindPopup(() => {
        const root = popupRoot();
        root.appendChild(el("h3", null, props.name_ar || props.id));
        addPopupFacts(root, [
          [T.location, chip(props.provenance, props.source)],
        ]);
        return root;
      });
    },
  }).addTo(state.map);

  if (pipes.length > 0) {
    state.layers.pipes = L.geoJSON(pipes, {
      style: { color: "#8b98a9", weight: 1, opacity: 0.35 },
    }).addTo(state.map);
  }

  for (const feature of stations) {
    const props = feature.properties || {};
    const coords = (feature.geometry && feature.geometry.coordinates) || [];
    const lat = coords[1];
    const lon = coords[0];
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    const isPlant = props.kind === "treatment_plant";
    const icon = L.divIcon({
      className: "",
      html: '<div class="' + (isPlant ? "plant-marker" : "station-marker") + '"></div>',
      iconSize: isPlant ? [16, 16] : [14, 14],
    });
    const marker = L.marker([lat, lon], { icon, title: props.name_ar || props.id, keyboard: true }).addTo(state.map);
    marker.bindPopup(() => {
      const root = popupRoot();
      root.appendChild(el("h3", null, props.name_ar || props.id));
      const rows = [
        [T.kind, el("span", null, isPlant ? T.kindPlant : T.kindStation)],
        [T.location, chip(props.provenance, props.source)],
      ];
      if (props.pumps !== null && props.pumps !== undefined) {
        const pumpsCell = el("span");
        pumpsCell.appendChild(el("span", null, fmtNum(props.pumps) + " "));
        pumpsCell.appendChild(chip(props.provenance, props.source));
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
    const icon = L.divIcon({ className: "", html: '<div class="landmark-dot"></div>', iconSize: [6, 6] });
    const marker = L.marker([lm.lat, lm.lon], { icon, title: lm.name_ar || lm.id, keyboard: true }).addTo(state.map);
    marker.bindPopup(() => {
      const root = popupRoot();
      let title = lm.name_ar || lm.id;
      if (lm.critical) title += " (" + T.critical + ")";
      root.appendChild(el("h3", null, title));
      addPopupFacts(root, [[T.location, chip(lm.provenance, lm.source)]]);
      return root;
    });
  }

  const bounds = state.layers.catchments.getBounds();
  if (bounds.isValid()) state.map.fitBounds(bounds.pad(0.1));
}

/* ---------- panels ---------- */

function renderReportItem(item) {
  const li = el("li", "report-item");
  li.appendChild(el("p", "report-text", item.text));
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
    meta.appendChild(chip("real", item.source));
  }
  li.appendChild(meta);
  return li;
}

function renderReports() {
  const feed = document.getElementById("reports-feed");
  feed.replaceChildren();
  for (const item of state.reports) feed.appendChild(renderReportItem(item));
  document.getElementById("reports-empty").hidden = state.reports.length > 0;
}

function renderTrace(trace, upto) {
  const list = document.getElementById("trace-list");
  list.replaceChildren();
  const steps = Array.isArray(trace) ? trace.slice(0, upto === undefined ? trace.length : upto) : [];
  for (const step of steps) {
    const li = el("li", "trace-step");
    li.appendChild(el("span", "trace-tool", String(step.tool)));
    li.appendChild(el("span", null, " — " + String(step.result_summary || "")));
    list.appendChild(li);
  }
  document.getElementById("trace-empty").hidden = steps.length > 0;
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
    const title = el("p", "plan-crew", hypo);
    body.appendChild(title);
    if (diagnosis.method) setModeBadge(diagnosis.method);
    if (diagnosis.station_id) {
      const props = state.stationPropsById.get(diagnosis.station_id);
      const line = el("p", "plan-crew");
      line.appendChild(el("span", null, T.planCrew + " " + (props ? (props.name_ar || diagnosis.station_id) : diagnosis.station_id) + " "));
      line.appendChild(el("span", null, T.planConfidence + " " + fmtPct(diagnosis.confidence)));
      body.appendChild(line);
    }
  }
  if (plan && Array.isArray(plan.truck_assignments) && plan.truck_assignments.length > 0) {
    const table = document.createElement("table");
    table.className = "plan-table";
    const thead = document.createElement("tr");
    for (const h of T.planTable) thead.appendChild(el("th", null, h));
    table.appendChild(thead);
    for (const a of plan.truck_assignments) {
      const tr = document.createElement("tr");
      const lm = state.landmarkById.get(a.location_id);
      tr.appendChild(el("td", null, a.name_ar || (lm && lm.name_ar) || a.location_id));
      tr.appendChild(el("td", null, fmtNum(a.trucks)));
      tr.appendChild(el("td", null, fmtNum(a.priority_score)));
      table.appendChild(tr);
    }
    body.appendChild(table);
  } else if (plan) {
    body.appendChild(el("p", "plan-explain", T.planNoCrew));
  }
  if (plan && typeof plan.explanation_ar === "string" && plan.explanation_ar) {
    body.appendChild(el("p", "plan-explain", plan.explanation_ar));
  } else if (plan && typeof plan.explanation === "string" && plan.explanation) {
    body.appendChild(el("p", "plan-explain", plan.explanation));
  }
  if (plan && Array.isArray(plan.assumptions) && plan.assumptions.length > 0) {
    body.appendChild(el("h3", "plan-explain", T.assumptionsTitle));
    const ul = el("ul", "assumptions");
    for (const a of plan.assumptions) {
      const li = document.createElement("li");
      const value = typeof a.value === "object" ? JSON.stringify(a.value) : String(a.value);
      li.appendChild(el("span", null, String(a.parameter) + ": " + value + " "));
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

/* ---------- map overlays for replay / live ---------- */

function addPin(item) {
  if (!Number.isFinite(item.lat) || !Number.isFinite(item.lon)) return;
  const sev = SEVERITY_SET.has(item.severity) ? item.severity : "unknown";
  const icon = L.divIcon({
    className: "",
    html: '<div class="pin pin-sev-' + sev + '"></div>',
    iconSize: [12, 12],
  });
  L.marker([item.lat, item.lon], { icon, title: item.text }).addTo(state.layers.pins);
}

function highlightCatchments(ids) {
  for (const id of ids || []) {
    const layer = state.catchmentLayerById.get(id);
    if (layer) layer.setStyle({ color: "#ff5a5a", weight: 2 });
  }
}

function markFaultStation(stationId) {
  if (!stationId) return;
  const marker = state.stationMarkerById.get(stationId);
  if (!marker) return;
  const icon = marker.getElement();
  if (icon && icon.firstChild) icon.firstChild.classList.add("station-fault");
  marker.openPopup();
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
      title: a.name_ar || (lm && lm.name_ar) || a.location_id,
    }).addTo(state.layers.trucks);
    const node = marker.getElement();
    if (node) node.replaceChildren(el("div", "truck-badge", "🚛 " + fmtNum(a.trucks)));
  }
}

/* ---------- replay ---------- */

function replayPayloadToItems(payload) {
  /* Reports carry t_offset_min plus triage fields, flat or nested under `triage`. */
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

async function runReplay() {
  const btn = document.getElementById("replay-btn");
  btn.disabled = true;
  btn.textContent = T.replaying;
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
    btn.disabled = false;
    btn.textContent = T.replay;
    return;
  } finally {
    if (token === state.replayToken) {
      btn.disabled = false;
      btn.textContent = T.replay;
    }
  }
  if (token !== state.replayToken) return;

  const items = replayPayloadToItems(payload);
  state.reports = items;
  const diagnosis = payload.diagnosis || null;
  const plan = payload.plan || null;
  const trace = (diagnosis && diagnosis.trace) || [];

  /* 1. Reports drop onto the map at t_offset_min * 500 ms. */
  const feed = document.getElementById("reports-feed");
  feed.replaceChildren();
  document.getElementById("reports-empty").hidden = true;
  let lastT = 0;
  for (const item of items) {
    const at = (item.t_offset_min || 0) * REPLAY_MIN_MS;
    lastT = Math.max(lastT, at);
    later(at, () => {
      feed.appendChild(renderReportItem(item));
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
  try {
    const triRes = await fetch("/api/v1/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: value }),
    });
    if (!triRes.ok) throw new Error("triage " + triRes.status);
    const tri = await triRes.json();
    state.localSeq += 1;
    const item = {
      id: tri.report_id || ("LIVE-" + state.localSeq),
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
    state.reports.push(item);
    renderReports();
    addPin(item);

    const diagRes = await fetch("/api/v1/incidents/diagnose", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reports: state.reports.map((r) => ({ id: r.id, text: r.text })) }),
    });
    if (!diagRes.ok) throw new Error("diagnose " + diagRes.status);
    const diag = await diagRes.json();
    renderTrace((diag.diagnosis && diag.diagnosis.trace) || []);
    renderPlan(diag.diagnosis || null, diag.plan || null);
    highlightCatchments((diag.diagnosis && diag.diagnosis.affected_catchments) || []);
    markFaultStation(diag.diagnosis && diag.diagnosis.station_id);
    showTrucksRefresh(diag.plan);
    input.value = "";
    return true;
  } catch (err) {
    errBox.textContent = T.triageError;
    errBox.hidden = false;
    return false;
  } finally {
    btn.disabled = false;
  }
}

function showTrucksRefresh(plan) {
  if (state.layers.trucks) state.layers.trucks.clearLayers();
  showTrucks(plan && plan.truck_assignments);
}

/* ---------- boot ---------- */

async function loadNetwork() {
  const errBox = document.getElementById("map-error");
  try {
    const res = await fetch("/api/v1/network");
    if (!res.ok) throw new Error("network " + res.status);
    const network = await res.json();
    drawNetwork(network);
    errBox.hidden = true;
  } catch (err) {
    errBox.textContent = T.networkError;
    errBox.hidden = false;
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
}

async function main() {
  initMap();
  wireControls();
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

/* Test hook for headless verification (task 4.1): resolves true on success. */
window.__mansoub = { submit: submitLive, replay: runReplay };

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", main);
} else {
  main();
}
