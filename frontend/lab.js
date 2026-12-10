/* Mansoub Scenario Lab — Multi-hazard simulator & streamed agent council.
 * Plain ES, no build step. Dynamic text uses textContent/TextNode only (never innerHTML). */
"use strict";

const MAX_HZ = 12;
const PULSE_MS = 1500;
const STEPS = [0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200];
const PHASES = ["brief", "propose", "challenge", "vote", "consensus"];
const PHASE_MAP = { brief: "brief", propose: "propose", challenge: "challenge", respond: "challenge", draft: "vote", vote: "vote", consensus: "consensus" };
const DEPTH_LBL = { dry: "Dry", ankle: "Ankle-deep", tire: "Tire-deep", knee: "Knee-deep", car_seat: "Car-seat-deep" };
const DEPTH_STY = Object.fromEntries(Object.entries({
  dry: ["#4e5a6b", "#252c37", 0.08, 1],
  ankle: ["#7dd3fc", "#7dd3fc", 0.28, 1.5],
  tire: ["#38bdf8", "#0ea5e9", 0.4, 1.5],
  knee: ["#3b82f6", "#2563eb", 0.52, 2],
  car_seat: ["#818cf8", "#4338ca", 0.66, 2.2],
}).map(([k, [color, fillColor, fillOpacity, weight]]) => [k, { color, fillColor, fillOpacity, weight }]));

const DEF_AGENTS = Object.fromEntries(Object.entries({
  hydro: ["Hydrologist", "Rain & runoff", "HY"],
  network: ["Network Engineer", "Station cascade", "NE"],
  field: ["Field Ops Lead", "Dispatch & sites", "FO"],
  auditor: ["Risk Auditor", "Sensitivity check", "RA"],
  commander: ["Incident Commander", "Consensus lead", "IC"],
}).map(([id, [name, role, initials]]) => [id, { id, name, role, model: "", color: "var(--agent-" + id + ")", initials }]));

const UNK_AGENT = { id: "unknown", name: "Unknown agent", role: "", model: "", color: "var(--agent-unknown)", initials: "??" };
const PROV_LBL = { sourced: "Sourced", derived: "Derived", assumed: "Assumed", calibrated: "Calibrated", reconstructed: "Reconstructed" };
const HINTS = {
  "rain-circle": "Drag on map to draw a rain cell.",
  "rain-polygon": "Click points for a rain polygon; click first point to finish.",
  "outage-circle": "Drag on map to draw a power outage zone.",
  "outage-polygon": "Click points for an outage polygon; click first point to finish.",
  "station-fault": "Click any lift station marker on the map to add a fault.",
};

const S = {
  map: null, layers: {}, cLayer: new Map(), cStyle: new Map(), sMarker: new Map(), sProps: new Map(),
  landmarks: new Map(), hLayer: new Map(), presets: [], hazards: [], paramsEdited: false,
  tool: null, draw: null, sim: null, robust: new Map(), agents: new Map(Object.entries(DEF_AGENTS)),
  abort: null, msgCount: 0, lastPhase: null, lastRound: null, timers: new Map(), voted: new Set(),
  queue: [], rafId: 0, firstArr: null, firstRen: null, refsTotal: 0, refsLit: 0, autoplayDone: false,
};

const $ = (id) => document.getElementById(id);
const q = (s) => document.querySelector(s);
const qa = (s) => document.querySelectorAll(s);
const hitOf = (m) => m?.getElement()?.querySelector(".hit24");
const fmt = (v, d) => (typeof v === "number" && Number.isFinite(v) ? (d !== undefined ? v.toFixed(d) : String(v)) : "—");
const pct = (v) => (typeof v === "number" && Number.isFinite(v) ? (v <= 1 ? Math.round(v * 100) : Math.round(v)) + "%" : "—");
const pctInt = (v) => (typeof v === "number" && Number.isFinite(v) ? Math.round(v) + "%" : "—");
const r6 = (n) => Math.round(n * 1e6) / 1e6;
const sleep = (ms) => new Promise((r) => window.setTimeout(r, ms));
const feats = (v) => (Array.isArray(v) ? v : (v?.type === "FeatureCollection" && Array.isArray(v.features) ? v.features : []));
const stName = (p, id) => p?.name_en || p?.name_ar || p?.id || String(id || "");
const lmName = (lm) => lm?.name_en || (Array.isArray(lm?.aliases) && lm.aliases.find((a) => typeof a === "string" && /[A-Za-z]/.test(a))) || lm?.name_ar || lm?.id || "";
const isMob = () => window.matchMedia("(max-width: 900px)").matches;
const divIcon = (html, sz) => L.divIcon({ className: "", html, iconSize: [sz, sz], iconAnchor: [sz / 2, sz / 2] });
const outageStyle = () => ({ color: "#f59e0b", fillColor: "#f59e0b", fillOpacity: 0.16, weight: 2, dashArray: "6 5" });

function el(tag, cls, ...kids) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  for (const k of kids) {
    if (k !== null && k !== undefined && k !== false) n.appendChild(typeof k === "object" && typeof k.nodeType === "number" ? k : document.createTextNode(String(k)));
  }
  return n;
}

function btn(cls, label, fn, aria) {
  const b = el("button", cls, label);
  b.type = "button";
  if (aria) b.setAttribute("aria-label", aria);
  if (fn) b.addEventListener("click", fn);
  return b;
}

function avEl(a, cls) {
  const n = el("span", cls || "avatar", a.initials);
  n.setAttribute("aria-hidden", "true");
  return n;
}

function withColor(node, a) {
  node.style.setProperty("--agent-color", a.color);
  return node;
}

function initials(name, id) {
  const p = String(name || id || "?").trim().split(/\s+/).filter(Boolean);
  return p.length >= 2 ? (p[0][0] + p[1][0]).toUpperCase() : (String(name || id || "??").slice(0, 2).toUpperCase() || "??");
}

function safeColor(tok, fb) {
  if (typeof tok !== "string") return fb;
  const t = tok.trim();
  if (/^--[a-z0-9-]+$/i.test(t)) return "var(" + t + ")";
  return /^var\(--[a-z0-9-]+\)$/i.test(t) || /^#[0-9a-f]{3,8}$/i.test(t) ? t : fb;
}

function agentOf(id) {
  if (!id || typeof id !== "string") return UNK_AGENT;
  return S.agents.get(id) || { id, name: id, role: "", model: "", color: "var(--agent-unknown)", initials: initials(id, id) };
}

function chip(prov, src) {
  const k = String(prov || "assumed").toLowerCase();
  const lbl = PROV_LBL[k] || String(prov || "Assumed");
  if ((k === "sourced" || k === "calibrated") && typeof src === "string" && /^https?:\/\//.test(src)) {
    return el("span", "chip chip-" + k, Object.assign(el("a", null, lbl), { href: src, target: "_blank", rel: "noopener noreferrer" }));
  }
  return el("span", "chip chip-" + (PROV_LBL[k] ? k : "assumed"), lbl);
}

function setStatus(txt, tone) {
  const p = $("session-status");
  if (p) { p.textContent = txt; p.className = "status-pill" + (tone ? " is-" + tone : ""); }
}

function showErr(msg) {
  const b = $("lab-error");
  if (b) { b.textContent = msg || ""; b.hidden = !msg; }
}

function apiErr(st, body) {
  if (st === 429) return "Rate limit reached — wait a moment and try again.";
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) return body.detail.slice(0, 3).map((d) => (Array.isArray(d.loc) ? d.loc.slice(1).join(".") + ": " : "") + (d.msg || "invalid")).join("; ");
  return "Request failed (HTTP " + st + ").";
}

function rainStyle(mmh) {
  const t = Math.log10(Math.min(200, Math.max(0.5, Number(mmh) || 10)) / 0.5) / Math.log10(400);
  const c = t > 0.78 ? "#4f46e5" : t > 0.55 ? "#2563eb" : t > 0.3 ? "#0ea5e9" : "#7dd3fc";
  return { color: c, fillColor: c, fillOpacity: 0.16 + t * 0.32, weight: 2 };
}

function nearStep(v) {
  let bi = 0;
  let bd = Infinity;
  for (let i = 0; i < STEPS.length; i += 1) { const d = Math.abs(STEPS[i] - v); if (d < bd) { bd = d; bi = i; } }
  return bi;
}

function nextId(pre) {
  const used = new Set(S.hazards.map((h) => h.id));
  let n = 1;
  while (used.has(pre + n)) n += 1;
  return pre + n;
}

function mkTable(hdrs, rows) {
  return el("table", "data-table",
    el("thead", null, el("tr", null, ...hdrs.map((h) => Object.assign(el("th", null, h), { scope: "col" })))),
    el("tbody", null, ...rows));
}

function mkPopup(title, rows, action) {
  const dl = el("dl");
  for (const [k, v] of rows) dl.append(el("dt", null, k), el("dd", null, v));
  return el("div", "lab-popup", el("h3", null, title), rows.length > 0 && dl, action);
}

function setTimer(key, ms, fn) {
  if (S.timers.has(key)) window.clearTimeout(S.timers.get(key));
  S.timers.set(key, window.setTimeout(() => { S.timers.delete(key); fn(); }, ms));
}

/* Map & network */

function initMap() {
  S.map = L.map("map", { zoomControl: true, zoomSnap: 0.25 }).setView([30.025, 31.475], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(S.map);
  q(".leaflet-control-zoom-in")?.setAttribute("aria-label", "Zoom in");
  q(".leaflet-control-zoom-out")?.setAttribute("aria-label", "Zoom out");
  S.layers = { pipes: L.layerGroup().addTo(S.map), hazards: L.layerGroup().addTo(S.map), warnings: L.layerGroup().addTo(S.map) };
  S.map.on(L.Draw.Event.CREATED, onDrawn);
  S.map.on("draw:drawstop", () => { if (S.tool && S.tool !== "station-fault") clearTool(); });
}

function drawNetwork(net) {
  S.layers.catchments = L.geoJSON(feats(net.catchments), {
    style: DEPTH_STY.dry,
    onEachFeature: (f, l) => {
      const p = f.properties || {};
      if (p.id) { S.cLayer.set(p.id, l); S.cStyle.set(p.id, DEPTH_STY.dry); }
      l.bindPopup(() => {
        const sc = S.sim?.catchments?.find((c) => c.id === p.id);
        return mkPopup(p.id || "Catchment", [
          ...(p.station_id ? [["Station", p.station_id]] : []),
          ["Source", chip(p.provenance || "derived", p.source)],
          ...(sc ? [
            ["Rain", fmt(sc.rain_mm_h, 1) + " mm/h"], ["Overflow", fmt(sc.overflow_m3, 1) + " m\u00b3"],
            ["Depth", fmt(sc.depth_cm, 1) + " cm (" + (DEPTH_LBL[sc.depth_class] || sc.depth_class) + ")"],
            ...(sc.time_to_flood_min != null ? [["Time to flood", sc.time_to_flood_min + " min"]] : []),
          ] : []),
        ]);
      });
    },
  }).addTo(S.map);

  const pipes = feats(net.pipes);
  if (pipes.length) L.geoJSON(pipes, { style: { color: "#6e8299", weight: 1.5, opacity: 0.45, renderer: L.canvas({ padding: 0.5 }) }, interactive: false }).addTo(S.layers.pipes);

  for (const f of feats(net.stations)) {
    const p = f.properties || {};
    const [lon, lat] = f.geometry?.coordinates || [];
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    const plant = p.kind === "treatment_plant";
    const lbl = stName(p, p.id);
    const icon = divIcon('<div class="hit24"><div class="station-ring"></div><div class="prevention-ring"></div><div class="pulse-halo"></div><div class="' + (plant ? "plant-marker" : "station-marker") + '"></div></div>', 24);
    const m = L.marker([lat, lon], { icon, title: lbl, alt: lbl, keyboard: true }).addTo(S.map);
    m.on("click", () => { if (S.tool === "station-fault" && !plant && p.id) { addFault(p.id); clearTool(); m.closePopup(); } });
    m.bindPopup(() => {
      const ss = S.sim?.stations?.find((s) => s.id === p.id);
      return mkPopup(lbl, [
        ["ID", p.id || "—"], ["Kind", plant ? "Treatment plant" : "Lift station"], ["Source", chip(p.provenance || "derived", p.source)],
        ...(p.downstream_id ? [["Downstream", p.downstream_id]] : []),
        ...(ss ? [
          ["Status", String(ss.status || "—")],
          ["Load", ss.load_ratio == null ? "Failed" : fmt(ss.load_ratio, 2) + "x"],
          ["Inflow / Cap", fmt(ss.inflow_lps, 1) + " / " + fmt(ss.effective_capacity_lps, 1) + " L/s"],
          ["Overflow", fmt(ss.overflow_m3, 1) + " m\u00b3"],
        ] : []),
      ], !plant && p.id ? btn("btn-secondary btn-sm lab-popup-action", "Add station fault", () => { addFault(p.id); m.closePopup(); }) : null);
    });
    if (p.id) { S.sMarker.set(p.id, m); S.sProps.set(p.id, { ...p, lat, lon }); }
  }

  for (const f of feats(net.landmarks)) {
    const p = f.properties || f;
    const [lon, lat] = (f.geometry?.coordinates || [p.lon, p.lat]).map(Number);
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    const lm = { ...p, lat, lon };
    if (lm.id) S.landmarks.set(lm.id, lm);
    const lbl = lmName(lm);
    L.marker([lat, lon], { icon: divIcon('<div class="hit24"><div class="landmark-dot"></div></div>', 24), title: lbl, alt: lbl, keyboard: false })
      .addTo(S.map).bindPopup(() => mkPopup(lbl + (lm.critical ? " (Critical)" : ""), [["Source", chip(lm.provenance || "sourced", lm.source)]]));
  }

  const b = S.layers.catchments.getBounds();
  for (const m of S.sMarker.values()) b.extend(m.getLatLng());
  if (b.isValid()) S.map.fitBounds(b, { padding: [24, 24] });
}

/* Hazards */

function clearTool() {
  if (S.draw) { try { S.draw.disable(); } catch { /* ignore */ } S.draw = null; }
  S.tool = null;
  for (const b of qa(".tool-btn")) b.setAttribute("aria-pressed", "false");
  $("draw-banner").hidden = true;
}

function activateTool(tool) {
  if (S.hazards.length >= MAX_HZ) { showErr("Maximum of 12 hazards reached."); return; }
  showErr("");
  if (S.tool === tool) { clearTool(); return; }
  clearTool();
  S.tool = tool;
  q('.tool-btn[data-tool="' + tool + '"]')?.setAttribute("aria-pressed", "true");
  $("draw-banner-text").textContent = HINTS[tool] || "";
  $("draw-banner").hidden = false;
  if (tool === "station-fault") return;
  const shapeOptions = tool.startsWith("outage") ? outageStyle() : rainStyle(35);
  S.draw = tool.endsWith("circle") ? new L.Draw.Circle(S.map, { shapeOptions, showRadius: true }) : new L.Draw.Polygon(S.map, { shapeOptions, allowIntersection: false });
  S.draw.enable();
}

function onDrawn(ev) {
  if (!S.tool || !ev.layer) return;
  if (S.hazards.length >= MAX_HZ) { showErr("Maximum of 12 hazards reached."); clearTool(); return; }
  let shape = null;
  if (ev.layerType === "circle") {
    const ll = ev.layer.getLatLng();
    shape = { kind: "circle", lat: r6(ll.lat), lon: r6(ll.lng), radius_m: Math.max(50, Math.min(10000, Math.round(ev.layer.getRadius()))) };
  } else if (ev.layerType === "polygon") {
    const raw = ev.layer.getLatLngs();
    const ring = (Array.isArray(raw[0]) ? raw[0] : raw).slice(0, 200).map((ll) => [r6(ll.lng), r6(ll.lat)]);
    if (ring.length < 3) { showErr("Polygon needs at least 3 distinct points."); clearTool(); return; }
    shape = { kind: "polygon", ring };
  }
  if (!shape) return;
  S.hazards.push(S.tool.startsWith("outage")
    ? { id: nextId("P"), type: "power_outage", shape, duration_min: 120, backup_pct: 0 }
    : { id: nextId("R"), type: "rain", shape, intensity_mm_h: 35, duration_min: 60 });
  syncHazards(); clearTool();
}

function addFault(sid) {
  if (S.hazards.length >= MAX_HZ) { showErr("Maximum of 12 hazards reached."); return; }
  S.hazards.push({ id: nextId("F"), type: "station_fault", station_id: sid, capacity_pct: 40 });
  syncHazards();
}

const hzTip = (h) => (h.type === "rain" ? h.intensity_mm_h + " mm/h \u00b7 " + h.duration_min + " min" : h.type === "power_outage" ? h.id + " \u00b7 " + h.backup_pct + "% backup \u00b7 " + h.duration_min + " min" : h.id + " \u00b7 " + h.capacity_pct + "% cap");

function renderShapes() {
  S.layers.hazards.clearLayers();
  S.hLayer.clear();
  const faulted = new Set();
  for (const h of S.hazards) {
    if (h.type === "station_fault" && h.station_id) { faulted.add(h.station_id); continue; }
    if (!h.shape) continue;
    const sty = h.type === "rain" ? rainStyle(h.intensity_mm_h) : outageStyle();
    const lyr = h.shape.kind === "circle" && Number.isFinite(h.shape.lat) && Number.isFinite(h.shape.lon)
      ? L.circle([h.shape.lat, h.shape.lon], { ...sty, radius: h.shape.radius_m || 1000 })
      : h.shape.kind === "polygon" && h.shape.ring?.length >= 3
        ? L.polygon(h.shape.ring.map((pt) => [pt[1], pt[0]]), sty) : null;
    if (lyr) {
      lyr.bindTooltip(el("span", null, hzTip(h)), { permanent: true, direction: "center", className: "hazard-tip", opacity: 1 }).addTo(S.layers.hazards);
      S.hLayer.set(h.id, lyr);
    }
  }
  for (const [sid, m] of S.sMarker) hitOf(m)?.classList.toggle("has-fault-hazard", faulted.has(sid));
}

function updateLive(h) {
  const l = S.hLayer.get(h.id);
  if (!l) return;
  if (h.type === "rain") l.setStyle(rainStyle(h.intensity_mm_h));
  l.setTooltipContent(el("span", null, hzTip(h)));
}

function slider(id, lbl, min, max, step, val, txt, onIn) {
  const l = Object.assign(el("label", null, lbl), { htmlFor: id });
  const o = Object.assign(el("output", "mono-val", txt), { htmlFor: id });
  const inp = Object.assign(document.createElement("input"), { type: "range", id, min: String(min), max: String(max), step: String(step), value: String(val) });
  inp.setAttribute("aria-valuetext", txt);
  inp.addEventListener("input", () => { const t = onIn(Number(inp.value)); o.textContent = t; inp.setAttribute("aria-valuetext", t); });
  return el("div", "slider-field", el("div", "slider-top", l, o), inp);
}

function hazardCard(h) {
  const meta = h.shape?.kind === "circle" ? Math.round(h.shape.radius_m) + "m" : h.shape?.kind === "polygon" ? (h.shape.ring?.length || 0) + " pts" : null;
  const kind = h.type === "rain" ? "Rain" : h.type === "power_outage" ? "Power outage" : "Station fault";
  const li = el("li", "hazard-card hazard-card--" + h.type,
    el("div", "hazard-card-top",
      el("div", "hazard-card-title", el("span", "hazard-id", h.id), el("span", "hazard-kind", kind), meta && el("span", "hazard-meta", meta)),
      btn("hazard-del", "\u00d7", () => { S.hazards = S.hazards.filter((x) => x.id !== h.id); syncHazards(); }, "Remove hazard " + h.id)));

  if (h.type === "rain") {
    li.appendChild(slider("hz-int-" + h.id, "Intensity", 0, STEPS.length - 1, 1, nearStep(h.intensity_mm_h), h.intensity_mm_h + " mm/h", (i) => { h.intensity_mm_h = STEPS[i] ?? 10; updateLive(h); return h.intensity_mm_h + " mm/h"; }));
  } else if (h.type === "power_outage") {
    li.appendChild(slider("hz-bkp-" + h.id, "Backup power", 0, 100, 5, h.backup_pct, h.backup_pct + "%", (v) => { h.backup_pct = v; updateLive(h); return v + "%"; }));
  } else if (h.type === "station_fault") {
    const sel = Object.assign(el("select", "lab-select"), { id: "hz-st-" + h.id });
    const opts = [];
    for (const [id, p] of S.sProps) if (p.kind !== "treatment_plant") opts.push({ id, label: stName(p, id) });
    if (h.station_id && !opts.some((o) => o.id === h.station_id)) opts.unshift({ id: h.station_id, label: h.station_id });
    for (const o of opts) sel.appendChild(Object.assign(el("option", null, o.label + " (" + o.id + ")"), { value: o.id, selected: o.id === h.station_id }));
    sel.addEventListener("change", () => { h.station_id = sel.value; renderShapes(); });
    li.append(el("div", "field-group", Object.assign(el("label", "field-label", "Lift station"), { htmlFor: sel.id }), sel),
      slider("hz-cap-" + h.id, "Effective capacity", 0, 100, 5, h.capacity_pct, h.capacity_pct + "%", (v) => { h.capacity_pct = v; return v + "%"; }));
  }
  if (h.type === "rain" || h.type === "power_outage") {
    li.appendChild(slider("hz-dur-" + h.id, "Duration", 5, 720, 5, h.duration_min, h.duration_min + " min", (v) => { h.duration_min = v; updateLive(h); return v + " min"; }));
  }
  return li;
}

function syncHazards() {
  $("hazard-list").replaceChildren(...S.hazards.map(hazardCard));
  const n = S.hazards.length;
  $("hazard-empty").hidden = n > 0;
  $("hazard-count").textContent = n + " / " + MAX_HZ;
  $("tab-hazards-count").textContent = String(n);
  $("clear-hazards").disabled = $("simulate-btn").disabled = $("council-btn").disabled = n === 0;
  for (const b of qa(".tool-btn")) b.disabled = n >= MAX_HZ;
  renderShapes();
}

function payload() {
  const sel = S.presets.find((p) => p.id === $("preset-select").value);
  const out = {
    name: sel?.name || "Custom scenario",
    hazards: S.hazards.map((h) => (
      h.type === "rain" ? { id: h.id, type: "rain", shape: h.shape, intensity_mm_h: h.intensity_mm_h, duration_min: h.duration_min }
        : h.type === "power_outage" ? { id: h.id, type: "power_outage", shape: h.shape, duration_min: h.duration_min, backup_pct: h.backup_pct }
          : { id: h.id, type: "station_fault", station_id: h.station_id, capacity_pct: h.capacity_pct }
    )),
  };
  if (S.paramsEdited) out.params = { runoff_c: Number($("param-runoff").value), base_flow_fraction: Number($("param-baseflow").value), ponding_fraction: Number($("param-ponding").value) };
  return out;
}

function normPresets(raw) {
  if (!raw) return [];
  if (Array.isArray(raw)) return raw.map((p, i) => ({ id: p.id || "preset-" + i, name: p.name || p.label || p.id || "Preset " + (i + 1), hazards: Array.isArray(p.hazards) ? p.hazards : [] }));
  if (Array.isArray(raw.presets)) return normPresets(raw.presets);
  if (typeof raw === "object") return Object.entries(raw).map(([id, v]) => ({ id, name: v?.name || v?.label || id, hazards: Array.isArray(v) ? v : (Array.isArray(v?.hazards) ? v.hazards : []) }));
  return [];
}

async function loadPresets() {
  try {
    const r = await fetch("/api/v1/lab/presets");
    if (!r.ok) return;
    S.presets = normPresets(await r.json());
    const sel = $("preset-select");
    for (const p of S.presets) sel.appendChild(Object.assign(el("option", null, p.name), { value: p.id }));
  } catch { /* optional */ }
}

const cloneHz = (h) => ({ ...h, shape: h.shape ? { ...h.shape, ring: Array.isArray(h.shape.ring) ? h.shape.ring.map((pt) => [...pt]) : undefined } : undefined });

function applyPreset(id) {
  const p = S.presets.find((x) => x.id === id);
  if (!p) return;
  clearTool(); showErr("");
  $("preset-select").value = p.id;
  S.hazards = p.hazards.map(cloneHz);
  syncHazards();
}

/* Map results & pulses */

function clearPulses() {
  for (const t of S.timers.values()) window.clearTimeout(t);
  S.timers.clear();
  for (const [id, l] of S.cLayer) { l.setStyle(S.cStyle.get(id) || DEPTH_STY.dry); l.getElement?.()?.classList.remove("is-ref-highlighted"); }
  for (const m of S.sMarker.values()) hitOf(m)?.classList.remove("is-pulsing");
}

function pulseCatchment(id) {
  const l = S.cLayer.get(id);
  if (!l) return false;
  l.setStyle({ ...(S.cStyle.get(id) || DEPTH_STY.dry), color: "#f5b841", weight: 3.5, opacity: 1 });
  const elem = l.getElement?.();
  elem?.classList.add("is-ref-highlighted");
  setTimer("c:" + id, PULSE_MS, () => { l.setStyle(S.cStyle.get(id) || DEPTH_STY.dry); elem?.classList.remove("is-ref-highlighted"); });
  return true;
}

function pulseStation(id) {
  const hit = hitOf(S.sMarker.get(id));
  if (!hit) return false;
  hit.classList.add("is-pulsing");
  setTimer("s:" + id, PULSE_MS, () => hit.classList.remove("is-pulsing"));
  return true;
}

function resetMap() {
  clearPulses();
  for (const [id, l] of S.cLayer) { S.cStyle.set(id, DEPTH_STY.dry); l.setStyle(DEPTH_STY.dry); }
  for (const m of S.sMarker.values()) { hitOf(m)?.classList.remove("status-ok", "status-stressed", "status-overloaded", "status-failed", "is-root-cause", "has-prevention-fix"); m.unbindTooltip(); }
  S.layers.warnings.clearLayers();
}

function paintResults(eng, pred) {
  resetMap();
  S.sim = eng || null;
  S.robust.clear();
  for (const f of pred?.flooded || []) if (f?.catchment_id && typeof f.robust === "boolean") S.robust.set(f.catchment_id, f.robust);

  for (const c of eng?.catchments || (pred?.flooded || []).map((f) => ({ id: f.catchment_id, depth_class: f.depth_class, depth_cm: f.depth_cm }))) {
    const l = S.cLayer.get(c.id);
    if (!l) continue;
    const sty = DEPTH_STY[c.depth_class] || DEPTH_STY.dry;
    S.cStyle.set(c.id, sty);
    l.setStyle(sty);
  }

  const root = eng?.root_cause_station || pred?.root_cause_station || null;
  for (const s of eng?.stations || []) {
    const m = S.sMarker.get(s.id);
    const hit = hitOf(m);
    if (hit && s.status) hit.classList.add("status-" + s.status);
    if (m && s.id === root) {
      hit?.classList.add("is-root-cause");
      m.bindTooltip(el("span", null, "Root cause"), { permanent: true, direction: "top", offset: [0, -10], className: "root-tip", opacity: 1 });
    }
  }
  for (const fx of pred?.prevention?.fixes || []) if (fx?.station_id) hitOf(S.sMarker.get(fx.station_id))?.classList.add("has-prevention-fix");

  const atRisk = eng?.landmarks
    ? eng.landmarks.filter((lm) => lm?.critical && lm.depth_class && lm.depth_class !== "dry")
    : (pred?.critical_sites || []).map((s) => (typeof s === "string" ? { id: s, name_en: s, depth_class: "knee", critical: true } : s));

  for (const lm of atRisk) {
    const g = lm && S.landmarks.get(lm.id);
    if (!g || !Number.isFinite(g.lat) || !Number.isFinite(g.lon)) continue;
    const name = lm.name_en || lmName(g);
    L.marker([g.lat, g.lon], { icon: divIcon('<div class="warn-marker">!</div>', 20), title: name + " — at risk", alt: name + " at risk" })
      .bindTooltip(el("span", null, name + " (" + (DEPTH_LBL[lm.depth_class] || lm.depth_class || "at risk") + ")"), { direction: "top", offset: [0, -10], className: "hazard-tip" })
      .addTo(S.layers.warnings);
  }
  renderDrawer(eng, pred, atRisk);
}

/* Results drawer */

function setDrawer(open) {
  $("results-drawer").dataset.open = open ? "true" : "false";
  $("drawer-collapse-btn").textContent = open ? "Collapse" : "Expand";
  $("drawer-collapse-btn").setAttribute("aria-expanded", String(open));
  $("results-toggle").setAttribute("aria-expanded", String(open));
  window.requestAnimationFrame(() => S.map?.invalidateSize());
}

function depthPill(dc) {
  const c = DEPTH_LBL[dc] ? dc : "dry";
  const d = el("span", "depth-dot depth-dot--" + c);
  d.setAttribute("aria-hidden", "true");
  return el("span", "depth-pill", d, DEPTH_LBL[c]);
}

function renderDrawer(eng, pred, atRisk) {
  const kpis = $("results-kpis");
  kpis.replaceChildren();
  const has = Boolean(eng || pred);
  $("results-empty").hidden = has;
  $("results-content").hidden = !has;
  if (!has) { $("results-badge").hidden = $("tab-results-count").hidden = true; return; }

  const tot = eng?.totals || {};
  const fc = typeof tot.flooded_catchments === "number" ? tot.flooded_catchments : (pred?.flooded?.length || 0);
  const trk = tot.trucks_assigned ?? pred?.trucks_assigned;
  const root = eng?.root_cause_station || pred?.root_cause_station || null;
  for (const id of ["results-badge", "tab-results-count"]) { $(id).textContent = String(fc); $(id).hidden = false; }

  const kpi = (l, v, f) => el("span", "kpi-chip" + (f ? " kpi-chip--fault" : ""), l + " ", el("strong", null, v));
  if (typeof tot.overflow_m3 === "number") kpis.appendChild(kpi("Overflow", fmt(tot.overflow_m3, 1) + " m\u00b3", tot.overflow_m3 > 0));
  kpis.appendChild(kpi("Flooded", String(fc), fc > 0));
  if (typeof trk === "number") kpis.appendChild(kpi("Trucks", String(trk), false));
  if (root) kpis.appendChild(kpi("Root cause", root, true));

  const mtd = (v) => el("td", "mono-val", v);
  const sts = Array.isArray(eng?.stations) ? eng.stations : [];
  $("stations-table-wrap").replaceChildren(sts.length ? mkTable(["Station", "Load ratio", "Inflow / Eff cap", "Overflow", "Status", "Causes"], sts.map((s) => {
    const r = typeof s.load_ratio === "number" && Number.isFinite(s.load_ratio) ? s.load_ratio : null;
    const fill = el("div", "load-fill load-fill--" + (s.status || "ok"));
    fill.style.width = (r === null ? 100 : Math.min(100, Math.round(r * 50))) + "%";
    return el("tr", null,
      el("td", null, el("strong", null, s.name_en || s.id), el("span", "muted-meta", " " + s.id)),
      el("td", null, el("div", "load-cell", el("div", "load-track", fill), el("span", "mono-val", r === null ? "FAIL" : fmt(r, 2) + "x"))),
      mtd(fmt(s.inflow_lps, 1) + " / " + fmt(s.effective_capacity_lps, 1) + " L/s"),
      mtd(fmt(s.overflow_m3, 1) + " m\u00b3"),
      el("td", null, el("span", "status-tag status-tag--" + (s.status || "ok"), s.status || "ok")),
      mtd(s.causes?.length ? s.causes.join(", ") : "—"));
  })) : el("p", "empty-note", "No station telemetry returned."));

  const disp = new Map();
  for (const d of eng?.dispatch || []) if (d?.catchment_id) disp.set(d.catchment_id, d.trucks);
  const fl = Array.isArray(eng?.catchments)
    ? eng.catchments.filter((c) => c?.depth_class && c.depth_class !== "dry")
    : (pred?.flooded || []).map((f) => ({ id: f.catchment_id, depth_class: f.depth_class, depth_cm: f.depth_cm }));

  $("catchments-table-wrap").replaceChildren(fl.length ? mkTable(["Catchment", "Depth", "Rain", "Overflow", "First flood", "Trucks", "Sensitivity"], fl.map((c) => {
    const rob = S.robust.has(c.id) ? S.robust.get(c.id) : null;
    return el("tr", null, mtd(c.id),
      el("td", null, depthPill(c.depth_class), typeof c.depth_cm === "number" && el("span", "muted-meta", " " + fmt(c.depth_cm, 1) + " cm")),
      mtd(typeof c.rain_mm_h === "number" ? fmt(c.rain_mm_h, 1) + " mm/h" : "—"),
      mtd(typeof c.overflow_m3 === "number" ? fmt(c.overflow_m3, 1) + " m\u00b3" : "—"),
      mtd(c.time_to_flood_min != null ? c.time_to_flood_min + " min" : "—"),
      mtd(disp.has(c.id) ? String(disp.get(c.id)) : "0"),
      el("td", null, rob === null ? "—" : el("span", "robust-tag" + (rob ? "" : " robust-tag--fragile"), rob ? "Robust" : "Fragile")));
  })) : el("p", "empty-note", "All catchments remain dry under this scenario."));

  $("critical-sites-section").hidden = atRisk.length === 0;
  $("critical-sites-list").replaceChildren(...atRisk.map((lm) => el("li", null, el("strong", null, lm.name_en || lm.id || "Critical site"), lm.catchment_id && el("span", "mono-val", lm.catchment_id), lm.depth_class && depthPill(lm.depth_class))));

  const asmp = Array.isArray(eng?.assumptions) ? eng.assumptions : [];
  $("assumptions-list").replaceChildren(...(asmp.length
    ? asmp.map((a) => el("li", null, el("strong", "mono-val", a.name || "param"), el("span", "mono-val", "= " + String(a.value)), chip(a.provenance || "assumed"), a.note && el("span", "assumption-note", a.note)))
    : [el("li", "assumption-note", "No assumptions reported.")]));
}

/* Simulate */

async function runSimulate(opts) {
  if (!S.hazards.length) return false;
  abortCouncil(); showErr(""); setStatus("Simulating…", "busy");
  $("simulate-btn").disabled = true;
  try {
    const r = await fetch("/api/v1/lab/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload()) });
    const body = await r.json().catch(() => null);
    if (!r.ok) { showErr(apiErr(r.status, body)); setStatus("Simulation error", "error"); return false; }
    paintResults(body, null);
    if (opts?.openDrawer !== false) setDrawer(true);
    setStatus("Simulated", "live");
    return true;
  } catch {
    showErr("Network error while running simulation.");
    setStatus("Simulation error", "error");
    return false;
  } finally {
    $("simulate-btn").disabled = S.hazards.length === 0;
  }
}

/* Council */

function renderRoster(spk) {
  $("agent-roster").replaceChildren(...[...S.agents.values()].map((a) => withColor(el("span", "roster-pill" + (a.id === spk ? " is-speaking" : ""), avEl(a, "avatar avatar-xs"), a.name), a)));
}

function setStepper(phase, round) {
  const idx = PHASE_MAP[phase] ? PHASES.indexOf(PHASE_MAP[phase]) : -1;
  for (const step of qa("#phase-stepper .step")) {
    const si = PHASES.indexOf(step.dataset.phase);
    step.classList.toggle("is-done", idx >= 0 && si < idx);
    step.classList.toggle("is-active", si === idx);
    if (si === idx) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
  }
  if (typeof round === "number" && round > 0) { $("council-round").textContent = "Round " + round; $("council-round").hidden = false; }
}

function showTyping(id) {
  const slot = $("typing-slot");
  if (!id) { slot.hidden = true; renderRoster(null); return; }
  const a = agentOf(id);
  $("typing-avatar").textContent = a.initials;
  withColor($("typing-avatar"), a);
  $("typing-name").textContent = a.name + " is thinking";
  slot.hidden = false;
  renderRoster(a.id);
}

const nearBottom = () => { const f = $("council-feed"); return f.scrollHeight - f.scrollTop - f.clientHeight < 48; };
const voteBadge = (d) => el("span", "vote-badge " + (d === "agree" ? "vote-badge--agree" : "vote-badge--object"), d === "agree" ? "\u2713 Agree" : "\u2717 Object");

function resetCouncil() {
  Object.assign(S, { msgCount: 0, lastPhase: null, lastRound: null, refsTotal: 0, refsLit: 0, queue: [], voted: new Set() });
  if (S.rafId) { window.cancelAnimationFrame(S.rafId); S.rafId = 0; }
  $("council-feed").replaceChildren();
  showTyping(null); setStepper(null, null);
  $("council-round").hidden = $("jump-latest").hidden = $("tab-council-count").hidden = true;
  $("tab-council-count").textContent = "0";
}

function proposalCard(p) {
  if (!p || typeof p !== "object") return null;
  const kvs = [
    Array.isArray(p.flooded) && ["Flooded", p.flooded.length + " catchments"],
    p.worst?.catchment_id && ["Worst", p.worst.catchment_id + " (" + (DEPTH_LBL[p.worst.depth_class] || p.worst.depth_class || "—") + ")"],
    p.root_cause_station && ["Root cause", p.root_cause_station],
    p.first_flood_min != null && ["First flood", p.first_flood_min + " min"],
  ].filter(Boolean);
  return el("div", "proposal-card",
    el("div", "proposal-head", el("span", null, "Proposal"), typeof p.confidence === "number" && el("span", "mono-val", "Conf " + pct(p.confidence))),
    kvs.length > 0 && el("div", "proposal-grid", ...kvs.map(([k, v]) => el("div", "prop-kv", el("span", "prop-k", k), el("span", "prop-v", v)))));
}

function msgNode(ev) {
  const a = agentOf(ev.agent);
  const cRefs = Array.isArray(ev.refs?.catchments) ? ev.refs.catchments.filter((x) => typeof x === "string") : [];
  const sRefs = Array.isArray(ev.refs?.stations) ? ev.refs.stations.filter((x) => typeof x === "string") : [];
  const refBtns = [...cRefs.map((id) => btn("ref-chip", id, () => pulseCatchment(id), "Highlight catchment " + id)), ...sRefs.map((id) => btn("ref-chip", id, () => pulseStation(id), "Highlight station " + id))];
  return withColor(el("article", "chat-msg", avEl(a), el("div", "msg-body",
    el("div", "msg-head", el("span", "msg-name", a.name), a.role && el("span", "msg-role", a.role), a.model && el("span", "model-chip", a.model), ev.source === "fallback" && el("span", "source-chip", "fallback")),
    ev.verified === false && el("span", "unverified-chip", "\u26a0 Unverified number"),
    typeof ev.text === "string" && ev.text.length > 0 && el("p", "msg-text", ev.text),
    proposalCard(ev.proposal),
    ev.vote?.decision && el("div", "vote-row", voteBadge(ev.vote.decision), ev.vote.reason && el("span", "vote-reason", ev.vote.reason)),
    refBtns.length > 0 && el("div", "ref-chips", ...refBtns))), a);
}

function preventionBox(prev) {
  if (!prev || typeof prev !== "object") return null;
  const fixes = Array.isArray(prev.fixes) ? prev.fixes.filter((f) => f?.station_id) : [];
  return el("div", "prevention-box", el("h4", "prevention-title", "How to prevent it"),
    fixes.length
      ? el("ul", "prevention-list", ...fixes.map((fx) => el("li", null, el("span", null, stName(S.sProps.get(fx.station_id), fx.station_id)), el("span", "mono-val", fx.station_id + ": " + pctInt(fx.from_pct) + " \u2192 " + pctInt(fx.to_pct)))))
      : el("p", "empty-note", prev.possible === false ? "Station capacity fixes alone cannot prevent flooding." : "No station capacity adjustment required."));
}

function consensusNode(ev) {
  const p = ev.prediction && typeof ev.prediction === "object" ? ev.prediction : {};
  const metrics = [
    ["Root cause", p.root_cause_station || "None identified"],
    ["First flooding", p.first_flood_min != null ? p.first_flood_min + " min" : "None"],
    ["Trucks assigned", p.trucks_assigned != null ? String(p.trucks_assigned) : "—"],
    ["Confidence", typeof p.confidence === "number" ? pct(p.confidence) : "—"],
  ];
  const fl = (p.flooded || []).filter((f) => f?.catchment_id);
  const card = el("section", "consensus-card",
    el("div", "consensus-head", el("h3", "consensus-title", "Council Consensus"), ev.agreement && el("span", "agreement-pill", ev.agreement + (ev.rounds ? " \u00b7 " + ev.rounds + (ev.rounds === 1 ? " round" : " rounds") : ""))),
    el("div", "consensus-grid", ...metrics.map(([k, v]) => el("div", "consensus-metric", el("span", "consensus-metric-label", k), el("span", "consensus-metric-val", v)))),
    fl.length > 0 && el("div", "consensus-flooded", ...fl.map((f) => {
      const pill = depthPill(f.depth_class);
      pill.appendChild(el("span", "mono-val", f.catchment_id));
      if (typeof f.robust === "boolean") pill.appendChild(el("span", "robust-tag" + (f.robust ? "" : " robust-tag--fragile"), f.robust ? "robust" : "fragile"));
      return pill;
    })),
    preventionBox(p.prevention),
    btn("btn-secondary btn-sm", "Inspect full results", () => { if (isMob()) selectTab("results"); else setDrawer(true); }));
  card.setAttribute("aria-label", "Council consensus prediction");
  return card;
}

const schedFlush = () => { if (!S.rafId) S.rafId = window.requestAnimationFrame(flush); };

function flush() {
  S.rafId = 0;
  if (!S.queue.length) return;
  const batch = S.queue;
  S.queue = [];
  const feed = $("council-feed");
  const pinned = nearBottom();
  const frag = document.createDocumentFragment();
  const refsBatch = [];
  let app = false;
  let cons = null;
  const add = (node) => { frag.appendChild(node); app = true; };

  for (const ev of batch) {
    if (!ev || typeof ev !== "object" || typeof ev.type !== "string") continue;
    if (ev.type === "session") {
      const m = ev.mode === "llm" ? "Live LLM" : ev.mode === "scripted" ? "Scripted" : String(ev.mode || "Active");
      $("council-mode").textContent = m;
      if (Array.isArray(ev.agents) && ev.agents.length) {
        const next = new Map();
        for (const a of ev.agents) {
          if (!a?.id) continue;
          const d = DEF_AGENTS[a.id] || UNK_AGENT;
          next.set(a.id, { id: a.id, name: a.name || d.name, role: a.role || d.role, model: a.model || "", color: safeColor(a.color, d.color), initials: initials(a.name || d.name, a.id) });
        }
        if (next.size) S.agents = next;
      }
      renderRoster(null); setStatus("Council · " + m, "busy");
    } else if (ev.type === "phase") {
      setStepper(ev.phase, ev.round);
      if (ev.phase && (ev.phase !== S.lastPhase || ev.round !== S.lastRound)) {
        S.lastPhase = ev.phase; S.lastRound = ev.round;
        add(el("div", "phase-divider", String(ev.phase).toUpperCase() + (ev.round ? " \u00b7 ROUND " + ev.round : "")));
      }
    } else if (ev.type === "typing") {
      showTyping(ev.agent || "unknown");
    } else if (ev.type === "tool") {
      const a = agentOf(ev.agent);
      add(withColor(el("div", "tool-row", el("span", "tool-name", a.name + " \u00b7 " + (ev.name || "tool")), ev.summary && el("span", "tool-summary", ev.summary)), a));
    } else if (ev.type === "message") {
      showTyping(null); add(msgNode(ev)); S.msgCount += 1;
      if (ev.vote?.decision && typeof ev.agent === "string") S.voted.add(ev.agent + ":" + ev.round);
      if (S.firstRen === null) S.firstRen = performance.now();
      const cs = Array.isArray(ev.refs?.catchments) ? ev.refs.catchments.filter((x) => typeof x === "string") : [];
      const ss = Array.isArray(ev.refs?.stations) ? ev.refs.stations.filter((x) => typeof x === "string") : [];
      if (cs.length || ss.length) refsBatch.push({ cs, ss });
    } else if (ev.type === "vote") {
      showTyping(null);
      const a = agentOf(ev.agent);
      // The stream emits each vote twice: embedded in the agent's message and
      // as a standalone event (the standalone is the only record when the 24-
      // message budget is exhausted). Skip the duplicate when already shown.
      const vk = ev.agent + ":" + S.lastRound;
      if (!S.voted.has(vk)) {
        S.voted.add(vk);
        add(withColor(el("div", "vote-row", avEl(a, "avatar avatar-sm"), voteBadge(ev.decision), el("span", "vote-reason", el("strong", null, a.name + ": "), ev.reason || (ev.decision === "agree" ? "Agreed" : "Objected"))), a));
      }
    } else if (ev.type === "consensus") {
      showTyping(null); setStepper("consensus", ev.rounds);
      add(consensusNode(ev)); cons = ev;
      setStatus("Consensus (" + (ev.agreement || "reached") + ")", "live");
    } else if (ev.type === "error") {
      showTyping(null);
      const box = el("div", "council-error", el("strong", null, "Council error"), ev.message || "An error occurred during the council session.");
      box.setAttribute("role", "alert");
      add(box); setStatus("Council error", "error");
    }
  }

  if (app) {
    feed.appendChild(frag);
    if (S.msgCount) { $("tab-council-count").textContent = String(S.msgCount); $("tab-council-count").hidden = false; }
    if (pinned) { feed.scrollTop = feed.scrollHeight; $("jump-latest").hidden = true; } else $("jump-latest").hidden = false;
  }

  for (const { cs, ss } of refsBatch) {
    S.refsTotal += 1;
    let lit = false;
    for (const id of cs) if (pulseCatchment(id)) lit = true;
    for (const id of ss) if (pulseStation(id)) lit = true;
    if (lit) S.refsLit += 1;
  }
  if (cons) paintResults(cons.engine || null, cons.prediction || null);
}

function abortCouncil() {
  if (S.abort) { S.abort.abort(); S.abort = null; }
  showTyping(null);
}

async function runCouncil() {
  if (!S.hazards.length) return false;
  abortCouncil(); showErr(""); resetCouncil();
  S.firstArr = S.firstRen = null;
  if (isMob()) selectTab("council");

  const ctrl = new AbortController();
  S.abort = ctrl;
  setStatus("Convening council…", "busy");
  $("council-btn").textContent = "Restart council";
  let sawDone = false;
  let sawErr = false;
  let sawCons = false;

  try {
    const r = await fetch("/api/v1/lab/council", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" }, body: JSON.stringify(payload()), signal: ctrl.signal });
    if (!r.ok) { const msg = apiErr(r.status, await r.json().catch(() => null)); showErr(msg); S.queue.push({ type: "error", message: msg }); schedFlush(); return false; }
    if (!r.body?.getReader) { S.queue.push({ type: "error", message: "Streaming is not supported in this browser." }); schedFlush(); return false; }

    const rdr = r.body.getReader();
    const dec = new TextDecoder("utf-8");
    let buf = "";
    const push = (line) => {
      const t = line.trim();
      if (!t) return;
      let ev;
      try { ev = JSON.parse(t); } catch { return; }
      if (!ev || typeof ev !== "object") return;
      if (ev.type === "done") sawDone = true;
      if (ev.type === "error") sawErr = true;
      if (ev.type === "consensus") sawCons = true;
      if (ev.type === "message" && S.firstArr === null) S.firstArr = performance.now();
      S.queue.push(ev); schedFlush();
    };

    while (true) {
      const { value, done } = await rdr.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const lines = buf.split("\n");
      buf = lines.pop() || "";
      for (const l of lines) push(l);
    }
    buf += dec.decode();
    if (buf.trim()) push(buf);

    if (!sawDone && !ctrl.signal.aborted) {
      S.queue.push({ type: "error", message: sawCons ? "Stream closed before final completion signal." : "Stream ended unexpectedly before completion." });
      schedFlush();
    } else if (sawDone && !sawCons && !sawErr) setStatus("Council finished", "live");
    return sawCons;
  } catch (err) {
    if (err?.name === "AbortError") return false;
    S.queue.push({ type: "error", message: "Connection interrupted during council session." });
    schedFlush(); return false;
  } finally {
    if (S.abort === ctrl) { S.abort = null; $("council-btn").textContent = "Convene council"; showTyping(null); }
  }
}

/* Autoplay & controls */

async function runAutoplay(presetId) {
  const p = S.presets.find((x) => x.id === presetId);
  if (!p) return;
  const red = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  $("preset-select").value = p.id;
  S.hazards = []; syncHazards();
  for (const h of p.hazards) { S.hazards.push(cloneHz(h)); syncHazards(); if (!red) await sleep(160); }
  await runSimulate({ openDrawer: false });
  if (!red) await sleep(200);
  await runCouncil();
  S.autoplayDone = true;
  document.body.dataset.autoplayDone = "1";
}

function selectTab(tab) {
  $("workspace").dataset.activeTab = tab;
  for (const b of qa(".mobile-tab")) {
    const on = b.dataset.tab === tab;
    b.classList.toggle("is-active", on);
    b.setAttribute("aria-selected", String(on));
  }
  window.requestAnimationFrame(() => S.map?.invalidateSize());
}

function wireControls() {
  $("preset-select").addEventListener("change", (ev) => { if (ev.target.value) applyPreset(ev.target.value); });
  for (const b of qa(".tool-btn")) b.addEventListener("click", () => activateTool(b.dataset.tool));
  $("draw-cancel-btn").addEventListener("click", clearTool);
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && S.tool) clearTool(); });
  $("clear-hazards").addEventListener("click", () => { abortCouncil(); clearTool(); S.hazards = []; $("preset-select").value = ""; resetMap(); renderDrawer(null, null, []); syncHazards(); setStatus("Ready", ""); });
  $("simulate-btn").addEventListener("click", () => runSimulate());
  $("council-btn").addEventListener("click", runCouncil);
  $("legend-toggle").addEventListener("click", () => { const s = $("legend").hidden; $("legend").hidden = !s; $("legend-toggle").setAttribute("aria-expanded", String(s)); });
  const tog = () => setDrawer($("results-drawer").dataset.open !== "true");
  $("results-toggle").addEventListener("click", tog);
  $("drawer-collapse-btn").addEventListener("click", tog);
  const feed = $("council-feed");
  feed.addEventListener("scroll", () => { if (nearBottom()) $("jump-latest").hidden = true; }, { passive: true });
  $("jump-latest").addEventListener("click", () => { feed.scrollTop = feed.scrollHeight; $("jump-latest").hidden = true; });
  for (const [id, oid, d] of [["param-runoff", "param-runoff-val", 2], ["param-baseflow", "param-baseflow-val", 2], ["param-ponding", "param-ponding-val", 3]]) {
    $(id).addEventListener("input", () => { S.paramsEdited = true; $(oid).textContent = Number($(id).value).toFixed(d); });
  }
  const tabs = Array.from(qa(".mobile-tab"));
  for (let i = 0; i < tabs.length; i += 1) {
    tabs[i].addEventListener("click", () => selectTab(tabs[i].dataset.tab));
    tabs[i].addEventListener("keydown", (ev) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(ev.key)) return;
      ev.preventDefault();
      const n = ev.key === "ArrowRight" ? (i + 1) % tabs.length : ev.key === "ArrowLeft" ? (i - 1 + tabs.length) % tabs.length : ev.key === "Home" ? 0 : tabs.length - 1;
      tabs[n].focus(); selectTab(tabs[n].dataset.tab);
    });
  }
}

async function loadNetwork() {
  try {
    const r = await fetch("/api/v1/network");
    if (!r.ok) throw new Error("HTTP " + r.status);
    drawNetwork(await r.json());
    $("map-error").hidden = true;
  } catch {
    $("map-error").textContent = "Unable to load the New Cairo drainage network.";
    $("map-error").hidden = false;
  }
}

window.__labMetrics = {
  get firstMessageLatencyMs() { return S.firstArr !== null && S.firstRen !== null ? Math.round((S.firstRen - S.firstArr) * 100) / 100 : null; },
  get messageCount() { return S.msgCount; },
  get refsWithMessages() { return S.refsTotal; },
  get refsHighlighted() { return S.refsLit; },
  get autoplayDone() { return S.autoplayDone; },
};

async function main() {
  initMap(); wireControls(); renderRoster(null); syncHazards();
  if (isMob()) { $("legend").hidden = true; $("legend-toggle").setAttribute("aria-expanded", "false"); }
  await Promise.all([loadNetwork(), loadPresets()]);
  const auto = new URLSearchParams(window.location.search).get("autoplay");
  if (auto) await runAutoplay(auto);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", main);
else main();
