/* Mansoub Scenario Lab: hazards, simulation parameters, auto-simulate and the
 * streamed five-agent council, on the shared sheet shell (ui-polish P4).
 * Plain ES module, no build step. Dynamic text goes through textContent /
 * TextNode only (never innerHTML). */
import { mountShell, showToast } from "/static/shared/shell.js";
import { createWorkbench } from "/static/shared/map.js";

const MAX_HZ = 12;
const PULSE_MS = 1500;
const AUTO_MS = 300;
const BASELINE_ID = "dec2-replay";
const STEPS = [0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200];
const REF_RAIN = { value: 6, label: "2 Dec 6 mm/h" };
// F3: 60 mm/h for 90 min over a 2 km radius floods districts at all 25 grid
// points of the real network (P4 sweep through simulate, 11 Dec 2026).
const NEW_RAIN = { intensity_mm_h: 60, duration_min: 90, min_radius_m: 2000 };
const NEW_OUTAGE = { duration_min: 120, backup_pct: 0, min_radius_m: 2000 };
const PHASES = ["brief", "propose", "challenge", "vote", "consensus"];
const PHASE_MAP = { brief: "brief", propose: "propose", challenge: "challenge", respond: "challenge", draft: "vote", vote: "vote", consensus: "consensus" };
const DEPTH_LBL = { dry: "dry", ankle: "ankle-deep", tire: "tire-deep", knee: "knee-deep", car_seat: "car-seat-deep" };
const AGENT_TOKEN = { hydro: "hydrologist", network: "network", field: "field", auditor: "auditor", commander: "commander" };
const DEF_AGENTS = { hydro: "Hydrologist", network: "Network Engineer", field: "Field Ops Lead", auditor: "Risk Auditor", commander: "Incident Commander" };
const PROV_LBL = { sourced: "Sourced", derived: "Derived", assumed: "Assumed", calibrated: "Calibrated", reconstructed: "Reconstructed" };
const CONST_LBL = { flood_threshold_cm: ["Flood threshold", "cm"], truck_capacity_m3: ["Suction truck capacity", "m³ per shift"] };
const HINTS = {
  "rain-circle": "Drag on the map to draw a rain cell. New cells start at 60 mm/h for 90 min, at least 2 km in radius.",
  "rain-polygon": "Click points for a rain area; click the first point to finish.",
  "outage-circle": "Drag on the map to draw a power outage zone.",
};

// FALLBACK, not the source of truth: a copy of GET /api/v1/lab/model taken on
// 11 Dec 2026. Used only when that endpoint is unavailable (demo mode without
// a /model fixture). Refresh it if ScenarioParams or the manifest changes.
const MODEL_FALLBACK = {
  params: [
    { name: "runoff_c", label: "Share of rain that becomes runoff", default: 0.5, min: 0.1, max: 0.95, scale: "linear", provenance: "assumed", note: "Rational-method urban runoff coefficient C" },
    { name: "base_flow_fraction", label: "Dry-weather sewage, share of station capacity", default: 0.4, min: 0, max: 1, scale: "linear", provenance: "assumed", note: "Dry-weather sanitary flow as a fraction of local station capacity (combined system)" },
    { name: "ponding_fraction", label: "Share of district area where water ponds", default: 0.0008, min: 0.0005, max: 0.2, scale: "log", provenance: "calibrated", note: "Fraction of catchment area where sewer surcharge ponds; calibrated with inlet_capture to the 2 Dec replay" },
    { name: "inlet_capture", label: "Share of runoff entering the sewer", default: 0.012, min: 0.005, max: 1, scale: "log", provenance: "calibrated", note: "Calibrated so that the 2 Dec light rain alone overloads no station." },
  ],
  stations: [
    { id: "LS-CITY-CENTER", name_en: "City Center lift station", capacity_lps: 473.21, provenance: "derived" },
    { id: "LS-D01", name_en: "Lift station D01", capacity_lps: 242.37, provenance: "derived" },
    { id: "LS-D02", name_en: "Lift station D02", capacity_lps: 334.85, provenance: "derived" },
    { id: "LS-D03", name_en: "Lift station D03", capacity_lps: 293.84, provenance: "derived" },
    { id: "LS-D04", name_en: "Lift station D04", capacity_lps: 487.47, provenance: "derived" },
    { id: "LS-D05", name_en: "Lift station D05", capacity_lps: 486.0, provenance: "derived" },
    { id: "LS-D06", name_en: "Lift station D06", capacity_lps: 258.25, provenance: "derived" },
    { id: "LS-D07", name_en: "Lift station D07", capacity_lps: 413.42, provenance: "derived" },
  ],
  trucks_available: { default: 25, min: 0, max: 200, provenance: "sourced", note: "Suction-truck fleet cap; 25 is the Youm7-reported fleet" },
  constants: [
    { name: "flood_threshold_cm", value: 3, provenance: "assumed", note: "Minimum ponding depth (cm) counted as ankle-deep flooding" },
    { name: "truck_capacity_m3", value: 30, provenance: "assumed", note: "Assumed suction-truck removal capacity per shift (m3)" },
  ],
};

const S = {
  wb: null, net: new Map(), model: null, presets: [], presetId: "", hazards: [], caps: {}, params: {}, trucks: null,
  tool: null, draw: null, baseline: null, last: null, simSeq: 0, simAbort: null, autoTimer: 0, simCount: 0,
  abort: null, lastPhase: null, lastRound: null, voted: new Set(), lastEntry: new Map(), pendingTools: new Map(),
  queue: [], rafId: 0, msgCount: 0, follow: true, autoplayDone: false, agents: null,
  geo: new Map(), problems: [], showAll: false, prevention: null,
};

const $ = (id) => document.getElementById(id);
const qa = (s) => document.querySelectorAll(s);
const fin = (v) => typeof v === "number" && Number.isFinite(v);
const fmt = (v, d) => (fin(v) ? v.toFixed(d) : "—");
const pct = (v) => (fin(v) ? Math.round(v <= 1 ? v * 100 : v) + "%" : "—");
const r6 = (n) => Math.round(n * 1e6) / 1e6;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const sleep = (ms) => new Promise((r) => window.setTimeout(r, ms));
const feats = (v) => (Array.isArray(v) ? v : (Array.isArray(v?.features) ? v.features : []));
const strs = (v) => (Array.isArray(v) ? v.filter((x) => typeof x === "string") : []);
const stName = (id) => S.net.get(id)?.name_en || S.model?.stations.find((s) => s.id === id)?.name_en || id;
const stShort = (id) => stName(id).replace(/ lift station$/i, "").replace(/^Lift station /i, "");
const isDemo = () => Boolean(window.MANSOUB_DEMO?.on);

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

// Icons are cloned from <template id="lab-icons"> in lab.html (static markup, no data).
const icon = (name) => document.getElementById("lab-icons").content.querySelector('[data-icon="' + name + '"]').cloneNode(true);
const ICON_MINUS = "minus";
const ICON_PLUS = "plus";
const ICON_CLOSE = "close";
const ICON_RESET = "reset";

const provChip = (p) => el("span", "chip chip-" + (PROV_LBL[p] ? p : "assumed"), PROV_LBL[p] || "Assumed");

function showErr(msg) {
  $("lab-error-text").textContent = msg || "";
  $("lab-error").hidden = !msg;
}

function apiErr(st, body) {
  if (st === 429) return "Too many runs in a minute. Wait a moment; the last result stays on the map.";
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) return body.detail.slice(0, 3).map((d) => (Array.isArray(d.loc) ? d.loc.slice(1).join(".") + ": " : "") + (d.msg || "invalid")).join("; ");
  return "Request failed (HTTP " + st + ").";
}

function demoNote(res) {
  const name = res.headers.get("X-Demo-Fallback-Name");
  const tuned = Object.keys(S.params).length > 0 || S.trucks !== null;
  const msg = name ? "Demo mode: no recording for this exact scenario, showing the nearest preset (" + name + ")."
    : isDemo() && tuned ? "Demo mode replays recorded runs: parameter and truck changes need the live engine." : "";
  $("demo-note-text").textContent = msg;
  $("demo-note").hidden = !msg;
}

/* ─── Parameter rows ─────────────────────────────────────────────────── */

const fmtNum = (v) => (Math.abs(v) >= 100 || Number.isInteger(v) ? String(Math.round(v * 100) / 100) : String(Number(v.toPrecision(Math.abs(v) < 0.1 ? 2 : 3))));
const nearStep = (v) => STEPS.reduce((bi, s, i) => (Math.abs(s - v) < Math.abs(STEPS[bi] - v) ? i : bi), 0);

/* One .param-row: label, technical name, number field, slider, and for model
 * parameters a provenance chip, changed dot and per-row reset. */
function paramRow(o) {
  const scale = o.scale || "linear";
  const toT = scale === "log" ? (v) => Math.round(1000 * (Math.log10(v) - Math.log10(o.min)) / (Math.log10(o.max) - Math.log10(o.min)))
    : scale === "steps" ? nearStep : (v) => v;
  const fromT = scale === "log" ? (t) => Number((10 ** (Math.log10(o.min) + (t / 1000) * (Math.log10(o.max) - Math.log10(o.min)))).toPrecision(2))
    : scale === "steps" ? (i) => STEPS[i] : (t) => t;
  const num = Object.assign(document.createElement("input"), { type: "number", className: "input", id: o.id, min: String(o.min), max: String(o.max), step: o.numStep || "any" });
  num.inputMode = "decimal";
  const rng = Object.assign(document.createElement("input"), { type: "range", className: "slider" });
  Object.assign(rng, scale === "log" ? { min: "0", max: "1000", step: "1" } : scale === "steps" ? { min: "0", max: String(STEPS.length - 1), step: "1" } : { min: String(o.min), max: String(o.max), step: String(o.step || "any") });
  rng.setAttribute("aria-label", o.label + (scale === "log" ? " (log scale)" : ""));
  const label = el("label", "param-row__label", o.label);
  label.htmlFor = o.id;
  const row = el("div", "param-row", el("div", "param-row__head", label, o.tech && el("span", "param-row__name", o.tech)));
  const aside = el("div", "param-row__aside");
  if (o.prov) aside.appendChild(provChip(o.prov));
  const slide = el("div", "param-row__slider", rng);
  if (o.tick) {
    const tick = el("span", "lab-tick", o.tick.label);
    tick.style.setProperty("--at", String(toT(o.tick.value) / (STEPS.length - 1)));
    tick.setAttribute("aria-hidden", "true");
    slide.appendChild(tick);
    slide.classList.add("has-tick");
  }
  row.append(aside, slide, el("div", "param-row__value", el("span", "input-unit", num, o.unit && el("span", "input-unit__suffix", o.unit))));
  const set = (v, from) => {
    const val = clamp(v, o.min, o.max);
    if (from !== num) num.value = fmtNum(val);
    if (from !== rng) rng.value = String(toT(val));
    rng.setAttribute("aria-valuetext", fmtNum(val) + (o.unit ? " " + o.unit : ""));
    if (o.def !== undefined) row.dataset.changed = String(Math.abs(val - o.def) > 1e-9);
    return val;
  };
  rng.addEventListener("input", () => o.onSet(set(fromT(Number(rng.value)), rng)));
  num.addEventListener("change", () => {
    const v = Number(num.value);
    if (num.value === "" || !fin(v)) { set(o.value()); return; }
    o.onSet(set(v));
  });
  if (o.def !== undefined) {
    const dot = el("span", "param-row__dot");
    dot.title = "Changed from the default";
    aside.append(dot, btn("btn btn--ghost btn--icon param-row__reset", icon(ICON_RESET), () => o.onSet(set(o.def)), "Reset " + o.label + " to " + fmtNum(o.def)));
  }
  if (o.note) row.title = o.note;
  set(o.value());
  return row;
}

/* ─── Simulation parameters panel ───────────────────────────────────── */

function renderModelPanel() {
  const m = S.model;
  const advanced = m.params.map((p) => paramRow({
    id: "param-" + p.name, label: p.label, tech: p.name, min: p.min, max: p.max, step: p.scale === "linear" ? 0.01 : undefined,
    scale: p.scale, def: p.default, prov: p.provenance, note: p.note,
    value: () => S.params[p.name] ?? p.default,
    onSet: (v) => { if (Math.abs(v - p.default) < 1e-9) delete S.params[p.name]; else S.params[p.name] = v; changed(false); },
  }));
  $("advanced-rows").replaceChildren(...advanced);
  const t = m.trucks_available;
  $("trucks-row").replaceChildren(paramRow({
    id: "param-trucks", label: "Suction trucks available", tech: "trucks_available", unit: "trucks", min: t.min, max: t.max, step: 1, numStep: "1",
    def: t.default, prov: t.provenance, note: t.note,
    value: () => S.trucks ?? t.default,
    onSet: (v) => { const n = Math.round(v); S.trucks = n === t.default ? null : n; changed(false); },
  }));
  $("constants-list").replaceChildren(...m.constants.map((c) => {
    const [lbl, unit] = CONST_LBL[c.name] || [c.name, ""];
    const dd = el("dd", null, el("span", "lab-num", fmtNum(Number(c.value)) + " " + unit), provChip(c.provenance));
    const dt = el("dt", null, lbl);
    dt.title = c.note || "";
    return el("div", null, dt, dd);
  }));
  const prov = m.stations[0]?.provenance || "derived";
  $("stations-prov").replaceWith(Object.assign(provChip(prov), { id: "stations-prov" }));
  renderCapacity();
}

function renderCapacity() {
  $("capacity-body").replaceChildren(...S.model.stations.map((st) => {
    const val = S.caps[st.id] ?? 100;
    const input = Object.assign(document.createElement("input"), { type: "number", className: "input", id: "cap-" + st.id, min: "0", max: "100", step: "5", value: String(val) });
    input.setAttribute("aria-label", stName(st.id) + " working capacity, percent");
    const setCap = (v) => {
      const n = clamp(Math.round(v), 0, 100);
      if (n < 100 && (S.caps[st.id] ?? 100) >= 100 && hazardCount() >= MAX_HZ) { showErr("A scenario holds at most 12 hazards; remove one first."); input.value = "100"; return; }
      if (n >= 100) delete S.caps[st.id]; else S.caps[st.id] = n;
      input.value = String(n);
      tr.classList.toggle("is-fault", n < 100);
      changed(true);
    };
    input.addEventListener("change", () => setCap(fin(Number(input.value)) && input.value !== "" ? Number(input.value) : 100));
    const name = el("th", null, el("span", "lab-capacity__name", stShort(st.id)), el("span", "lab-capacity__id", st.id));
    name.scope = "row";
    const tr = el("tr", val < 100 ? "is-fault" : null, name, el("td", "num lab-num", fmt(st.capacity_lps, 0)),
      el("td", "num", el("span", "lab-step",
        btn("btn btn--ghost lab-step__btn", icon(ICON_MINUS), () => setCap((S.caps[st.id] ?? 100) - 10), "Lower " + stShort(st.id) + " capacity by 10%"),
        el("span", "input-unit", input, el("span", "input-unit__suffix", "%")),
        btn("btn btn--ghost lab-step__btn", icon(ICON_PLUS), () => setCap((S.caps[st.id] ?? 100) + 10), "Raise " + stShort(st.id) + " capacity by 10%"))));
    tr.dataset.station = st.id;
    tr.addEventListener("mouseenter", () => S.wb?.highlight?.({ stations: [st.id] }, true));
    tr.addEventListener("mouseleave", () => S.wb?.highlight?.({ stations: [st.id] }, false));
    return tr;
  }));
}

/* ─── Hazards ────────────────────────────────────────────────────────── */

const faultList = () => (S.model?.stations || []).filter((st) => (S.caps[st.id] ?? 100) < 100);
const hazardCount = () => S.hazards.length + faultList().length;

function clearTool() {
  if (S.draw) { try { S.draw.disable(); } catch { /* already off */ } S.draw = null; }
  S.tool = null;
  for (const b of qa(".lab-tool")) b.setAttribute("aria-pressed", "false");
  $("draw-hint").hidden = true;
}

function activateTool(tool) {
  if (hazardCount() >= MAX_HZ) { showErr("A scenario holds at most 12 hazards; remove one first."); return; }
  showErr("");
  if (S.tool === tool) { clearTool(); return; }
  clearTool();
  if (!S.wb) return;
  S.tool = tool;
  document.querySelector('.lab-tool[data-tool="' + tool + '"]')?.setAttribute("aria-pressed", "true");
  $("draw-hint").replaceChildren(el("span", null, HINTS[tool] || ""), btn("btn btn--ghost lab-hint__cancel", "Cancel", clearTool));
  $("draw-hint").hidden = false;
  const shapeOptions = { color: tool.startsWith("outage") ? "#8C5500" : "#2E6FB0", weight: 2, fillOpacity: 0.15 };
  S.draw = tool.endsWith("circle") ? new L.Draw.Circle(S.wb.map, { shapeOptions, showRadius: true }) : new L.Draw.Polygon(S.wb.map, { shapeOptions, allowIntersection: false });
  S.draw.enable();
}

function nextId(pre) {
  const used = new Set(S.hazards.map((h) => h.id));
  let n = 1;
  while (used.has(pre + n)) n += 1;
  return pre + n;
}

function onDrawn(ev) {
  if (!S.tool || !ev.layer) return;
  const outage = S.tool.startsWith("outage");
  let shape = null;
  if (ev.layerType === "circle") {
    const ll = ev.layer.getLatLng();
    const minR = outage ? NEW_OUTAGE.min_radius_m : NEW_RAIN.min_radius_m;
    shape = { kind: "circle", lat: r6(ll.lat), lon: r6(ll.lng), radius_m: clamp(Math.round(ev.layer.getRadius()), minR, 10000) };
  } else if (ev.layerType === "polygon") {
    const raw = ev.layer.getLatLngs();
    const ring = (Array.isArray(raw[0]) ? raw[0] : raw).slice(0, 200).map((ll) => [r6(ll.lng), r6(ll.lat)]);
    if (ring.length < 3) { showErr("An area needs at least 3 points."); clearTool(); return; }
    shape = { kind: "polygon", ring };
  }
  if (shape && hazardCount() < MAX_HZ) {
    S.hazards.push(outage ? { id: nextId("P"), type: "power_outage", shape, ...pick(NEW_OUTAGE, ["duration_min", "backup_pct"]) }
      : { id: nextId("R"), type: "rain", shape, ...pick(NEW_RAIN, ["intensity_mm_h", "duration_min"]) });
    renderHazards();
    changed(true);
  }
  clearTool();
}

const pick = (o, keys) => Object.fromEntries(keys.map((k) => [k, o[k]]));

const hzLabel = (h) => (h.type === "rain" ? h.id + " · " + h.intensity_mm_h + " mm/h" : h.id + " · outage, " + h.backup_pct + "% backup");

function renderShapes() {
  if (!S.wb) return;
  // Rain is water, not a fault: a dashed survey-blue outline, so red stays the fault's.
  S.rainLayer = S.rainLayer || L.layerGroup().addTo(S.wb.map);
  S.rainLayer.clearLayers();
  const rainSty = { color: "#1D4E85", weight: 2, dashArray: "8 6", fill: false, interactive: false };
  for (const h of S.hazards) {
    if (h.type !== "rain") continue;
    const lyr = h.shape.kind === "circle" ? L.circle([h.shape.lat, h.shape.lon], { ...rainSty, radius: h.shape.radius_m })
      : L.polygon(h.shape.ring.map((pt) => [pt[1], pt[0]]), rainSty);
    lyr.addTo(S.rainLayer);
    // Label on the north edge: the centre of a city-wide cell sits on the fault station.
    const b = lyr.getBounds();
    L.tooltip({ permanent: true, direction: "top", className: "mwb-label", opacity: 1 })
      .setLatLng([b.getNorth(), b.getCenter().lng]).setContent(el("span", null, hzLabel(h))).addTo(S.rainLayer);
  }
  S.wb.setHazards(S.hazards.filter((h) => h.type === "power_outage").map((h) => (h.shape.kind === "circle"
    ? { id: h.id, lat: h.shape.lat, lon: h.shape.lon, radius_m: h.shape.radius_m, label: hzLabel(h) }
    : { id: h.id, polygon: h.shape.ring.map((pt) => [pt[1], pt[0]]) })));
  const worst = faultList().sort((a, b) => S.caps[a.id] - S.caps[b.id])[0];
  S.wb.setFault?.(worst ? worst.id : null, worst ? { capacityPct: S.caps[worst.id] } : undefined);
}

function hazardCard(h) {
  const rain = h.type === "rain";
  const meta = h.shape.kind === "polygon" ? h.shape.ring.length + "-point area" : "circle";
  const rows = [];
  const upd = (key) => (v) => { h[key] = v; changed(true); };
  if (rain) {
    rows.push(paramRow({ id: "hz-int-" + h.id, label: "Intensity", unit: "mm/h", min: 0.5, max: 200, scale: "steps", tick: REF_RAIN, value: () => h.intensity_mm_h, onSet: upd("intensity_mm_h") }));
  } else {
    rows.push(paramRow({ id: "hz-bkp-" + h.id, label: "Backup power", unit: "%", min: 0, max: 100, step: 5, numStep: "5", value: () => h.backup_pct, onSet: upd("backup_pct") }));
  }
  rows.push(paramRow({ id: "hz-dur-" + h.id, label: "Duration", unit: "min", min: 5, max: 720, step: 5, numStep: "5", value: () => h.duration_min, onSet: upd("duration_min") }));
  if (h.shape.kind === "circle") {
    rows.push(paramRow({ id: "hz-rad-" + h.id, label: "Radius", unit: "m", min: 50, max: 10000, step: 50, numStep: "50", value: () => h.shape.radius_m,
      onSet: (v) => { h.shape.radius_m = Math.round(v); changed(true); } }));
  }
  const del = btn("btn btn--ghost lab-hazard__del", icon(ICON_CLOSE), () => { S.hazards = S.hazards.filter((x) => x.id !== h.id); renderHazards(); changed(true); }, "Remove hazard " + h.id);
  return el("li", "lab-hazard",
    el("div", "lab-hazard__head", el("span", "chip " + (rain ? "lab-chip-rain" : "chip-warn"), rain ? "Rain" : "Power outage"),
      el("span", "lab-hazard__id", h.id), el("span", "lab-hazard__meta", meta), del),
    ...rows);
}

function renderHazards() {
  $("hazard-list").replaceChildren(...S.hazards.map(hazardCard));
  $("hazard-empty").hidden = S.hazards.length > 0;
  renderShapes();
}

/* Every edit lands here: count, buttons, map shapes, then auto-simulate. */
function changed(scenarioEdit) {
  if (scenarioEdit && S.presetId) { S.presetId = ""; $("preset-select").value = ""; $("sheet-scenario").textContent = "Custom scenario"; syncQuick(); }
  const n = hazardCount();
  $("hazard-count").textContent = n + " / " + MAX_HZ;
  $("simulate-btn").disabled = $("council-btn").disabled = n === 0;
  for (const b of qa(".lab-tool")) b.disabled = n >= MAX_HZ;
  renderShapes();
  markCouncilStale();
  scheduleSim();
}

function payload() {
  const faults = faultList().map((st, i) => ({ id: "F" + (i + 1), type: "station_fault", station_id: st.id, capacity_pct: S.caps[st.id] }));
  const out = {
    name: S.presets.find((p) => p.id === S.presetId)?.name || "Custom scenario",
    hazards: [...S.hazards.map((h) => (h.type === "rain"
      ? { id: h.id, type: "rain", shape: h.shape, intensity_mm_h: h.intensity_mm_h, duration_min: h.duration_min }
      : { id: h.id, type: "power_outage", shape: h.shape, duration_min: h.duration_min, backup_pct: h.backup_pct })), ...faults],
  };
  // F1: send only what the user changed; the engine fills calibrated defaults.
  if (Object.keys(S.params).length) out.params = { ...S.params };
  if (S.trucks !== null) out.trucks_available = S.trucks;
  return out;
}

function cloneShape(shape) {
  const out = { ...shape };
  if (Array.isArray(shape.ring)) out.ring = shape.ring.map((pt) => [...pt]);
  return out;
}

function applyPreset(id) {
  const p = S.presets.find((x) => x.id === id);
  if (!p) return false;
  clearTool(); showErr("");
  S.presetId = p.id;
  $("preset-select").value = p.id;
  $("sheet-scenario").textContent = p.name;
  S.hazards = p.hazards.filter((h) => h.type !== "station_fault").map((h) => ({ ...h, shape: cloneShape(h.shape) }));
  S.caps = Object.fromEntries(p.hazards.filter((h) => h.type === "station_fault").map((h) => [h.station_id, h.capacity_pct]));
  renderHazards();
  if (S.model) renderCapacity();
  changed(false);
  syncQuick();
  return true;
}

function resetAll() {
  S.params = {};
  S.trucks = null;
  if (S.model) renderModelPanel();
  applyPreset(BASELINE_ID);
}

/* ─── Simulate ───────────────────────────────────────────────────────── */

function scheduleSim() {
  window.clearTimeout(S.autoTimer);
  if (hazardCount() === 0) { clearResults(); return; }
  if (S.last) S.wb?.setStale?.(true);
  $("run-status").textContent = "out of date, updating";
  S.autoTimer = window.setTimeout(runSimulate, AUTO_MS);
}

async function postSim(body, signal) {
  const r = await fetch("/api/v1/lab/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
  return { r, body: await r.json().catch(() => null) };
}

async function runSimulate() {
  window.clearTimeout(S.autoTimer);
  if (hazardCount() === 0) { clearResults(); return false; }
  const seq = ++S.simSeq;
  S.simAbort?.abort();
  const ctrl = new AbortController();
  S.simAbort = ctrl;
  $("run-status").textContent = "simulating…";
  try {
    const { r, body } = await postSim(payload(), ctrl.signal);
    if (seq !== S.simSeq) return false;
    if (!r.ok) { showErr(apiErr(r.status, body)); $("run-status").textContent = "out of date"; return false; }
    showErr("");
    demoNote(r);
    applyEngine(body);
    S.simCount += 1;
    $("run-status").textContent = "up to date";
    return true;
  } catch (err) {
    if (err?.name !== "AbortError") { showErr("Network error while running the simulation."); $("run-status").textContent = "out of date"; }
    return false;
  }
}

async function loadBaseline() {
  const p = S.presets.find((x) => x.id === BASELINE_ID);
  if (!p) return;
  try {
    const { r, body } = await postSim({ name: p.name, hazards: p.hazards });
    if (r.ok && body) { S.baseline = body; if (S.last) renderDelta(S.last); }
  } catch { /* the Δ strip stays hidden */ }
}

function clearResults() {
  S.last = null;
  S.wb?.setFlood({ depthByCatchment: {}, rainByCatchment: {}, loadByStation: {} });
  S.wb?.setStale?.(false);
  S.wb?.setVerdict?.("Nothing to simulate · draw rain or lower a station's capacity");
  $("delta-strip").hidden = true;
  $("problems").hidden = true;
  S.problems = [];
  $("run-status").textContent = "not run yet";
}

const floodedOf = (eng) => (Array.isArray(eng?.catchments) ? eng.catchments.filter((c) => c?.depth_class && c.depth_class !== "dry") : []);

function paintMap(eng, pred) {
  const depthByCatchment = {};
  const rainByCatchment = {};
  const loadByStation = {};
  const rows = eng?.catchments || (pred?.flooded || []).map((f) => ({ id: f.catchment_id, depth_class: f.depth_class, depth_cm: f.depth_cm }));
  for (const c of rows) {
    if (!c?.id) continue;
    if (c.depth_class && c.depth_class !== "dry" && fin(c.depth_cm)) depthByCatchment[c.id] = c.depth_cm / 100;
    if (fin(c.rain_mm_h)) rainByCatchment[c.id] = c.rain_mm_h;
  }
  // A failed station reports load_ratio null: paint it as overloaded.
  for (const s of eng?.stations || []) if (s?.id) loadByStation[s.id] = fin(s.load_ratio) ? s.load_ratio : 2;
  S.wb?.setFlood({ depthByCatchment, rainByCatchment, loadByStation }, { source: "modelled" });
}

function peakStation(eng) {
  const sts = Array.isArray(eng?.stations) ? eng.stations : [];
  return sts.reduce((best, s) => (!best || (fin(s.load_ratio) ? s.load_ratio : Infinity) > (fin(best.load_ratio) ? best.load_ratio : Infinity) ? s : best), null);
}

const loadTxt = (s) => (!s ? "—" : fin(s.load_ratio) ? fmt(s.load_ratio, 2) + "×" : "failed");

function verdictText(eng) {
  const fl = floodedOf(eng).sort((a, b) => b.depth_cm - a.depth_cm);
  if (fl.length) {
    const w = fl[0];
    return fl.length + (fl.length === 1 ? " district" : " districts") + " with standing water · worst " + (DEPTH_LBL[w.depth_class] || w.depth_class) + ", "
      + Math.round(w.depth_cm) + " cm" + (eng.root_cause_station ? " · cause " + stShort(eng.root_cause_station) : "");
  }
  const top = peakStation(eng);
  return "No district floods · highest load " + (top ? stShort(top.id) + " " + loadTxt(top) : "—") + " · add a station fault or ≥60 mm/h";
}

function applyEngine(eng) {
  S.last = eng;
  paintMap(eng, null);
  S.wb?.setStale?.(false);
  S.wb?.setVerdict?.(verdictText(eng));
  renderDelta(eng);
  renderResults(eng);
  renderProblems(eng);
}

function metrics(eng) {
  const fl = floodedOf(eng);
  const top = peakStation(eng);
  return {
    flooded: fl.length,
    worst: fl.reduce((m, c) => Math.max(m, c.depth_cm || 0), 0),
    load: top ? (fin(top.load_ratio) ? top.load_ratio : Infinity) : 0,
    trucks: eng?.totals?.trucks_needed ?? 0,
  };
}

function renderDelta(eng) {
  const strip = $("delta-strip");
  if (!S.baseline) { strip.hidden = true; return; }
  const a = metrics(eng);
  const b = metrics(S.baseline);
  const cell = (label, val, base, txt, d) => {
    const diff = val - base;
    const same = Math.abs(diff) < 1e-9 || (val === Infinity && base === Infinity);
    const sign = diff > 0 ? "+" : "−";
    const dtxt = same ? "same as 2 Dec" : !fin(diff) ? (val === Infinity ? "station failed" : "") : sign + fmt(Math.abs(diff), d) + " vs 2 Dec";
    return el("div", "lab-delta__cell" + (same ? "" : diff > 0 ? " is-up" : " is-down"),
      el("span", "lab-delta__label", label), el("span", "lab-delta__value lab-num", txt), el("span", "lab-delta__diff", dtxt));
  };
  strip.replaceChildren(el("p", "lab-delta__title", "Δ vs baseline (2 Dec, calibrated)"),
    el("div", "lab-delta__grid",
      cell("Flooded districts", a.flooded, b.flooded, String(a.flooded), 0),
      cell("Worst depth", a.worst, b.worst, fmt(a.worst, 1) + " cm", 1),
      cell("Peak station load", a.load, b.load, a.load === Infinity ? "failed" : fmt(a.load, 2) + "×", 2),
      cell("Trucks needed", a.trucks, b.trucks, String(a.trucks), 0)));
  strip.hidden = false;
}

function mkTable(cls, hdrs, rows) {
  return el("table", cls,
    el("thead", null, el("tr", null, ...hdrs.map((h) => Object.assign(el("th", null, h), { scope: "col" })))),
    el("tbody", null, ...rows));
}

function renderResults(eng) {
  const tot = eng?.totals || {};
  const fl = floodedOf(eng);
  $("results-kpis").textContent = fl.length + " flooded · " + fmt(tot.overflow_m3, 0) + " m³ overflow";
  const sts = Array.isArray(eng?.stations) ? eng.stations : [];
  // F49: full-width bars on a 0–2× scale with the 1.0× capacity line at the middle.
  $("stations-load").replaceChildren(...(sts.length ? sts.map((s) => {
    const r = fin(s.load_ratio) ? s.load_ratio : null;
    const fill = el("span", "lab-load__fill");
    fill.style.setProperty("--w", String(r === null ? 1 : Math.min(1, r / 2)));
    const bar = el("span", "lab-load__bar", fill, el("span", "lab-load__cap"));
    bar.setAttribute("aria-hidden", "true");
    const row = el("div", "lab-load" + (r === null || r > 1 ? " is-over" : ""), el("span", "lab-load__name", stShort(s.id)), bar,
      el("span", "lab-load__val lab-num", r === null ? "failed" : fmt(r, 2) + "×"));
    row.title = (s.name_en || s.id) + ": inflow " + fmt(s.inflow_lps, 0) + " L/s, working capacity " + fmt(s.effective_capacity_lps, 0) + " L/s";
    return row;
  }) : [el("p", "lab-note", "No station results returned.")]), el("p", "lab-load__legend", "Line = design capacity (1.0×). Right edge = 2.0×."));

  $("catchments-table-wrap").replaceChildren(fl.length ? mkTable("lab-table", ["District", "Depth", "Rain", "First flood"], fl.map((c) => {
    const tr = el("tr", null, el("td", null, c.id), el("td", "lab-num", (DEPTH_LBL[c.depth_class] || c.depth_class) + " · " + fmt(c.depth_cm, 1) + " cm"),
      el("td", "lab-num", fin(c.rain_mm_h) ? fmt(c.rain_mm_h, 1) + " mm/h" : "—"),
      el("td", "lab-num", c.time_to_flood_min != null ? c.time_to_flood_min + " min" : "—"));
    hoverLink(tr, { catchments: [c.id] });
    return tr;
  })) : el("p", "lab-note", "Every district stays dry in this scenario."));

  const atRisk = Array.isArray(eng?.landmarks) ? eng.landmarks.filter((lm) => lm?.critical && lm.depth_class && lm.depth_class !== "dry") : [];
  $("critical-wrap").hidden = atRisk.length === 0;
  $("critical-sites-list").replaceChildren(...atRisk.map((lm) => el("li", null, el("span", "lab-ar", lm.name_en || lm.id), " · " + (DEPTH_LBL[lm.depth_class] || lm.depth_class))));

  const asmp = Array.isArray(eng?.assumptions) ? eng.assumptions : [];
  $("assumptions-list").replaceChildren(...(asmp.length
    ? asmp.map((a) => { const li = el("li", null, el("span", "lab-asm__name", a.name || "param"), el("span", "lab-num", String(a.value)), provChip(a.provenance)); li.title = a.note || ""; return li; })
    : [el("li", null, "No assumptions reported.")]));
}

/* ─── Problems panel, quick scenarios and result actions ─────────────── */

const DEPTH_RANK = { ankle: 1, tire: 2, knee: 3, car_seat: 4 };
const PROBLEM_ROWS = 8;
const hasRefs = (r) => (r?.catchments?.length || 0) + (r?.stations?.length || 0) > 0;

/* Everything below is derived from the simulate response; nothing is hardcoded. */
function collectProblems(eng) {
  const out = [];
  for (const s of Array.isArray(eng?.stations) ? eng.stations : []) {
    const failed = s.status === "failed" || !fin(s.load_ratio);
    const working = fin(s.effective_capacity_lps) && fin(s.capacity_lps) && s.capacity_lps > 0 ? s.effective_capacity_lps / s.capacity_lps : 1;
    const faulty = working < 0.999;
    const over = failed || s.load_ratio > 1;
    if (!over && !faulty) continue;
    const bits = [];
    if (failed) bits.push("failed, not pumping");
    else if (over) bits.push("overloaded");
    if (faulty && !failed) bits.push("working at " + Math.round(working * 100) + "% capacity");
    out.push({ kind: "station", sev: failed ? 1000 : 300 + (faulty ? 100 - working * 100 : 0) + (fin(s.load_ratio) ? s.load_ratio * 20 : 0),
      title: stShort(s.id), detail: bits.join(", "), value: failed ? "failed" : fmt(s.load_ratio, 2) + "×", refs: { stations: [s.id] } });
  }
  for (const c of floodedOf(eng)) {
    out.push({ kind: "district", depth: c.depth_class, sev: (DEPTH_RANK[c.depth_class] || 1) * 100 + (c.depth_cm || 0) / 10,
      title: c.id, detail: (DEPTH_LBL[c.depth_class] || c.depth_class) + (c.time_to_flood_min != null ? ", floods after " + c.time_to_flood_min + " min" : ""),
      value: fmt(c.depth_cm, 1) + " cm", refs: { catchments: [c.id] } });
  }
  const need = eng?.totals?.trucks_needed;
  const have = S.trucks ?? S.model?.trucks_available?.default ?? eng?.totals?.trucks_assigned;
  if (fin(need) && fin(have) && need > have) {
    out.push({ kind: "trucks", sev: 150, title: "Suction trucks short by " + (need - have), detail: need + " needed, " + have + " available",
      value: "−" + (need - have), refs: { catchments: (eng.dispatch || []).map((d) => d.catchment_id).filter(Boolean) } });
  }
  return out.sort((a, b) => b.sev - a.sev);
}

function problemRow(p) {
  const sw = el("span", "lab-prob__sw" + (p.kind === "district" ? " chip-depth-" + String(p.depth).replace("_", "-") : " is-" + p.kind));
  sw.setAttribute("aria-hidden", "true");
  const b = el("button", "lab-prob", sw,
    el("span", "lab-prob__text", el("span", "lab-prob__title", p.title), el("span", "lab-prob__detail", p.detail)),
    el("span", "lab-prob__val lab-num", p.value));
  b.type = "button";
  if (hasRefs(p.refs)) {
    b.setAttribute("aria-label", p.title + ", " + p.detail + ", " + p.value + ". Show on the map.");
    hoverLink(b, p.refs);
    b.addEventListener("click", () => flyTo(p.refs));
  } else b.disabled = true;
  return el("li", null, b);
}

function renderFixLine() {
  const box = $("problems-fix");
  const cons = $("consensus-block");
  const prev = S.prevention && !cons.hidden && !cons.dataset.stale ? S.prevention : null;
  const lead = el("p", "lab-problems__fix-title", "What would fix it");
  if (!prev) { box.replaceChildren(lead, el("p", "lab-note", "Convene the council to compute the minimum station restoration (min_fix) for this scenario.")); return; }
  const fixes = Array.isArray(prev.fixes) ? prev.fixes.filter((f) => f?.station_id) : [];
  box.replaceChildren(lead, fixes.length
    ? el("ul", "lab-list", ...fixes.map((fx) => hoverLink(el("li", null, "Restore " + stShort(fx.station_id) + " from " + pct(fx.from_pct) + " to " + pct(fx.to_pct) + " capacity"), { stations: [fx.station_id] })))
    : el("p", "lab-note", prev.possible === false ? "Fixing stations alone cannot prevent this flood: the rain exceeds full capacity." : "No station change needed."));
}

function renderProblems(eng) {
  S.problems = collectProblems(eng);
  const n = S.problems.length;
  $("problems").hidden = false;
  $("problems").dataset.clear = String(n === 0);
  $("problems-count").textContent = String(n);
  const shown = S.showAll ? S.problems : S.problems.slice(0, PROBLEM_ROWS);
  $("problems-list").replaceChildren(...(n ? shown.map(problemRow) : [el("li", "lab-note", "No problems: every district stays dry and no station is over capacity.")]));
  const more = $("problems-more");
  more.hidden = n <= PROBLEM_ROWS;
  more.textContent = S.showAll ? "Show top " + PROBLEM_ROWS : "Show all " + n;
  more.setAttribute("aria-expanded", String(S.showAll));
  renderFixLine();
  $("zoom-btn").disabled = !problemRefs().length;
}

const problemRefs = () => S.problems.filter((p) => p.kind === "district").flatMap((p) => p.refs.catchments);

function boundsOf(refs) {
  const pts = [];
  for (const id of refs.catchments || []) {
    const f = S.geo.get(id);
    if (f) { const b = L.geoJSON(f).getBounds(); if (b.isValid()) pts.push(b.getSouthWest(), b.getNorthEast()); }
  }
  for (const id of refs.stations || []) { const st = S.net.get(id); if (st) pts.push([st.lat, st.lon]); }
  return pts.length ? L.latLngBounds(pts) : null;
}

function flyTo(refs) {
  const b = boundsOf(refs);
  if (!b || !S.wb) return;
  S.wb.map.flyToBounds(b, { padding: [48, 48], maxZoom: 15, duration: 0.6 });
  S.wb.pulse?.(refs, PULSE_MS);
}

function scenarioSummary() {
  const eng = S.last;
  const name = S.presets.find((p) => p.id === S.presetId)?.name || "Custom scenario";
  const hz = S.hazards.map(hzLabel).concat(faultList().map((st) => stShort(st.id) + " at " + S.caps[st.id] + "% capacity"));
  const over = (eng.stations || []).filter((s) => s.status === "overloaded" || s.status === "failed");
  const top = peakStation(eng);
  const t = eng.totals || {};
  return name + " (" + hz.join("; ") + "): " + verdictText(eng).replace(/ · /g, ", ") + ". "
    + over.length + " of " + (eng.stations || []).length + " lift stations overloaded" + (top ? ", peak " + stShort(top.id) + " " + loadTxt(top) : "") + ". "
    + fmt(t.overflow_m3, 0) + " m³ overflow, " + (t.trucks_needed ?? "—") + " suction trucks needed, " + (t.critical_sites_at_risk ?? 0) + " critical sites at risk.";
}

async function copyText(text, okTitle, okMsg) {
  try {
    await navigator.clipboard.writeText(text);
    showToast({ title: okTitle, message: okMsg, tone: "ok" });
  } catch {
    showToast({ title: "Could not copy", message: "The browser blocked clipboard access.", tone: "fault" });
  }
}

function downloadScenario() {
  const doc = { exported_at: new Date().toISOString(), preset: S.presetId || null, scenario: payload(), result: S.last };
  const url = URL.createObjectURL(new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: "mansoub-scenario-" + (S.presetId || "custom") + ".json" });
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  showToast({ title: "Scenario downloaded", message: a.download, tone: "ok" });
}

function shareLink() {
  const base = window.location.origin + "/lab";
  if (S.presetId) return copyText(base + "?preset=" + encodeURIComponent(S.presetId), "Link copied", "Opens the " + (S.presets.find((p) => p.id === S.presetId)?.name || S.presetId) + " preset.");
  return copyText(base, "Lab link copied", "Custom scenarios cannot be linked yet: this opens the baseline. Use Download scenario to keep yours.");
}

function clearMap() {
  clearTool();
  S.hazards = [];
  S.caps = {};
  S.showAll = false;
  renderHazards();
  if (S.model) renderCapacity();
  S.presetId = "";
  $("preset-select").value = "";
  $("sheet-scenario").textContent = "Empty scenario";
  changed(false);
  syncQuick();
  showToast({ title: "Map cleared", message: "All hazards and station faults removed.", tone: "info" });
}

function renderQuick() {
  const row = $("quick-row");
  const items = S.presets.map((p) => {
    const [head, ...rest] = p.name.split(/\s+[—–-]\s+/);
    const b = el("button", "lab-quick__btn", el("span", "lab-quick__name", head), rest.length > 0 && el("span", "lab-quick__sub", rest.join(" · ")));
    b.type = "button";
    b.dataset.preset = p.id;
    b.addEventListener("click", async () => { S.showAll = false; if (applyPreset(p.id)) await runSimulate(); });
    return b;
  });
  const clear = el("button", "lab-quick__btn lab-quick__btn--clear", el("span", "lab-quick__name", "Clear map"), el("span", "lab-quick__sub", "Remove all hazards"));
  clear.type = "button";
  clear.addEventListener("click", clearMap);
  row.replaceChildren(...items, clear);
  syncQuick();
}

function syncQuick() {
  for (const b of qa(".lab-quick__btn[data-preset]")) b.setAttribute("aria-pressed", String(b.dataset.preset === S.presetId));
}

/* F18: anything naming a catchment or station lights it on the map. */
function hoverLink(node, refs) {
  const on = () => S.wb?.highlight?.(refs, true);
  const off = () => S.wb?.highlight?.(refs, false);
  node.addEventListener("mouseenter", on);
  node.addEventListener("mouseleave", off);
  node.addEventListener("focusin", on);
  node.addEventListener("focusout", off);
  return node;
}

/* ─── Council ────────────────────────────────────────────────────────── */

function setStepper(phase) {
  const idx = PHASE_MAP[phase] ? PHASES.indexOf(PHASE_MAP[phase]) : -1;
  for (const step of qa("#phase-stepper li")) {
    const si = PHASES.indexOf(step.dataset.phase);
    step.classList.toggle("is-done", idx >= 0 && si < idx);
    step.classList.toggle("is-active", si === idx);
    if (si === idx) step.setAttribute("aria-current", "step"); else step.removeAttribute("aria-current");
  }
}

function agentOf(id) {
  const name = S.agents?.get(id)?.name || DEF_AGENTS[id] || String(id || "Agent");
  return { id, name, model: S.agents?.get(id)?.model || "", token: AGENT_TOKEN[id] || "auditor" };
}

function showTyping(id) {
  const line = $("typing-line");
  if (!id) { line.hidden = true; return; }
  line.replaceChildren(agentOf(id).name + " is writing", el("span", "lab-typing__dots"));
  line.hidden = false;
}

const voteLine = (d, reason) => el("p", "lab-vote",
  el("span", "chip " + (d === "agree" ? "chip-ok" : "chip-fault"), d === "agree" ? "Agrees" : "Objects"), reason && el("span", null, reason));

function refChip(kind, id) {
  const refs = kind === "c" ? { catchments: [id] } : { stations: [id] };
  const b = btn("chip lab-ref", kind === "c" ? id : stShort(id), () => S.wb?.pulse(refs, PULSE_MS), (kind === "c" ? "Show district " : "Show station ") + id + " on the map");
  return hoverLink(b, refs);
}

function refLinks(refs) {
  const links = [...strs(refs?.catchments).map((id) => refChip("c", id)), ...strs(refs?.stations).map((id) => refChip("s", id))];
  return links.length ? el("div", "lab-refs", ...links) : null;
}

function proposalNode(p) {
  if (!p || typeof p !== "object") return null;
  const kv = [
    Array.isArray(p.flooded) && ["Flooded", p.flooded.length + " districts"],
    p.root_cause_station && ["Root cause", stShort(p.root_cause_station)],
    p.worst?.catchment_id && ["Worst", p.worst.catchment_id],
    p.first_flood_min != null && ["First flood", p.first_flood_min + " min"],
    typeof p.confidence === "number" && ["Confidence", pct(p.confidence)],
  ].filter(Boolean);
  return el("dl", "lab-proposal", ...kv.map(([k, v]) => el("div", null, el("dt", null, k), el("dd", "lab-num", v))));
}

const initials = (name) => name.split(/\s+/).slice(0, 2).map((w) => w.charAt(0).toUpperCase()).join("");

function entryNode(ev) {
  const a = agentOf(ev.agent);
  const ini = el("span", "lab-initials", initials(a.name));
  ini.setAttribute("aria-hidden", "true");
  const tools = S.pendingTools.get(ev.agent) || [];
  S.pendingTools.delete(ev.agent);
  const foot = el("div", "lab-entry__foot",
    ...tools.map((t) => el("p", "lab-tool-line", el("span", "chip", t.name || "tool"), t.summary && el("span", null, t.summary))),
    ev.verified === false && el("p", null, el("span", "chip chip-warn", "Unverified number")),
    proposalNode(ev.proposal),
    // The statement usually repeats the vote reason; show the reason only when it adds something.
    ev.vote?.decision && voteLine(ev.vote.decision, typeof ev.text === "string" && ev.text.includes(ev.vote.reason || "") ? null : ev.vote.reason),
    refLinks(ev.refs));
  const node = el("article", "margin-entry",
    el("header", "margin-entry__head lab-entry__head", ini,
      el("span", "lab-who", el("span", "margin-entry__who", a.name), a.model && el("span", "lab-who__model", a.model))),
    typeof ev.text === "string" && ev.text && el("p", "margin-entry__statement", ev.text),
    foot);
  node.dataset.agent = a.token;
  S.lastEntry.set(ev.agent, foot);
  return node;
}

function stampNodes(ev) {
  const p = ev.prediction && typeof ev.prediction === "object" ? ev.prediction : {};
  const fl = (p.flooded || []).filter((f) => f?.catchment_id);
  const worst = fl.reduce((w, f) => (!w || (f.depth_cm || 0) > (w.depth_cm || 0) ? f : w), null);
  // F19: say "standing water" and name the depth; "14 districts flood" oversold 7 cm.
  const headline = fl.length
    ? fl.length + (fl.length === 1 ? " district" : " districts") + " with standing water · worst " + (DEPTH_LBL[worst.depth_class] || worst.depth_class) + ", " + Math.round(worst.depth_cm) + " cm"
    : "No district floods";
  const root = p.root_cause_station;
  const fixes = Array.isArray(p.prevention?.fixes) ? p.prevention.fixes.filter((f) => f?.station_id) : [];
  const key = (k, v) => el("div", "key-number", el("dt", "key-number__label", k), el("dd", "key-number__value", v));
  // F18: the map does not label catchment IDs, so list only the deepest few and let the button show all.
  const deepest = [...fl].sort((x, y) => (y.depth_cm || 0) - (x.depth_cm || 0)).slice(0, 6);
  const chips = deepest.map((f) => {
    const c = el("button", "chip chip-depth-" + String(f.depth_class || "dry").replace("_", "-"), f.catchment_id);
    c.type = "button";
    c.setAttribute("aria-label", "Show district " + f.catchment_id + ", " + (DEPTH_LBL[f.depth_class] || "") + " " + fmt(f.depth_cm, 1) + " cm");
    c.addEventListener("click", () => S.wb?.pulse({ catchments: [f.catchment_id] }, PULSE_MS));
    return hoverLink(c, { catchments: [f.catchment_id] });
  });
  const allBtn = fl.length > 1 && hoverLink(btn("btn btn--ghost lab-all", (fl.length > deepest.length ? "Deepest " + deepest.length + " · show all " : "Show all ") + fl.length + " on the map", () => S.wb?.pulse({ catchments: fl.map((f) => f.catchment_id) }, PULSE_MS * 2)), { catchments: fl.map((f) => f.catchment_id) });
  const link = el("a", "cross-link", "See how the agent found it from residents' reports →");
  link.href = "/flood-ops?autoplay=1";
  return [
    el("p", "section-label", "Council prediction" + (ev.agreement ? " · " + ev.agreement + " agree" : "")),
    el("h3", "stamp__headline", headline),
    el("dl", "key-row lab-keys",
      key("Root cause", root ? stShort(root) : "None found"),
      key("First flooding", p.first_flood_min != null ? p.first_flood_min + " min" : "None"),
      key("Trucks assigned", p.trucks_assigned != null ? String(p.trucks_assigned) : "—"),
      key("Council confidence (engine + sensitivity)", typeof p.confidence === "number" ? pct(p.confidence) : "—")),
    fl.length > 0 && el("div", "lab-flooded", ...chips, allBtn),
    p.prevention && el("div", "lab-prevent", el("h4", "lab-sub", "How to prevent it"),
      fixes.length
        ? el("ul", "lab-list", ...fixes.map((fx) => hoverLink(el("li", null, "Restore " + stShort(fx.station_id) + " from " + pct(fx.from_pct) + " to " + pct(fx.to_pct) + " capacity"), { stations: [fx.station_id] })))
        : el("p", "lab-note", p.prevention.possible === false ? "Fixing stations alone cannot prevent this flood: the rain exceeds full capacity." : "No station change needed.")),
    el("p", "lab-stale-note", "The scenario changed after this prediction. Convene the council again to update it."),
    link,
  ].filter(Boolean);
}

function markCouncilStale() {
  const block = $("consensus-block");
  if (!block.hidden) { block.dataset.stale = "true"; renderFixLine(); }
}

function resetCouncil() {
  Object.assign(S, { lastPhase: null, lastRound: null, voted: new Set(), lastEntry: new Map(), pendingTools: new Map(), queue: [], msgCount: 0, follow: true });
  if (S.rafId) { window.cancelAnimationFrame(S.rafId); S.rafId = 0; }
  $("council-feed").replaceChildren();
  $("council-empty").hidden = true;
  $("consensus-block").hidden = true;
  S.prevention = null;
  delete $("consensus-block").dataset.stale;
  showTyping(null); setStepper(null);
}

const schedFlush = () => { if (!S.rafId) S.rafId = window.requestAnimationFrame(flush); };

function handle(ev, add) {
  if (ev.type === "session") {
    $("council-mode").textContent = ev.mode === "llm" ? "Live models" : ev.mode === "scripted" ? "Scripted agents" : String(ev.mode || "Active");
    S.agents = new Map((Array.isArray(ev.agents) ? ev.agents : []).filter((a) => a?.id).map((a) => [a.id, { name: a.name, model: a.model }]));
  } else if (ev.type === "phase") {
    setStepper(ev.phase);
    if (ev.phase && (ev.phase !== S.lastPhase || ev.round !== S.lastRound)) { S.lastPhase = ev.phase; S.lastRound = ev.round; }
  } else if (ev.type === "typing") {
    showTyping(ev.agent);
  } else if (ev.type === "tool") {
    const list = S.pendingTools.get(ev.agent) || [];
    list.push({ name: ev.name, summary: ev.summary });
    S.pendingTools.set(ev.agent, list);
  } else if (ev.type === "message") {
    showTyping(null); add(entryNode(ev)); S.msgCount += 1;
    if (ev.vote?.decision) S.voted.add(ev.agent + ":" + ev.round);
    const refs = { catchments: strs(ev.refs?.catchments), stations: strs(ev.refs?.stations) };
    if (refs.catchments.length || refs.stations.length) S.wb?.pulse(refs, PULSE_MS);
  } else if (ev.type === "vote") {
    showTyping(null);
    // Votes arrive inside the agent's message and as a standalone event; show once.
    const key = ev.agent + ":" + S.lastRound;
    if (!S.voted.has(key)) {
      S.voted.add(key);
      const meta = S.lastEntry.get(ev.agent);
      if (meta) meta.appendChild(voteLine(ev.decision, ev.reason));
      else add(entryNode({ agent: ev.agent, text: ev.reason || "", vote: { decision: ev.decision } }));
    }
  } else if (ev.type === "consensus") {
    showTyping(null); setStepper("consensus");
    $("council-mode").textContent = "Consensus";
    const block = $("consensus-block");
    const floods = (ev.prediction?.flooded || []).length > 0;
    block.className = "stamp " + (floods ? "stamp--fault" : "stamp--ok");
    block.replaceChildren(...stampNodes(ev));
    delete block.dataset.stale;
    block.hidden = false;
    S.prevention = ev.prediction?.prevention || null;
    if (ev.engine) applyEngine(ev.engine); else { paintMap(null, ev.prediction || null); renderFixLine(); }
    const refs = { catchments: [], stations: strs([ev.prediction?.root_cause_station]) };
    if (refs.stations.length) S.wb?.pulse(refs, PULSE_MS * 2);
    if (S.follow) window.requestAnimationFrame(() => block.scrollIntoView({ block: "nearest", behavior: "smooth" }));
  } else if (ev.type === "error") {
    showTyping(null);
    showErr("Council error: " + (ev.message || "the session stopped."));
  }
}

function flush() {
  S.rafId = 0;
  const batch = S.queue;
  S.queue = [];
  const frag = document.createDocumentFragment();
  for (const ev of batch) if (ev && typeof ev.type === "string") handle(ev, (n) => frag.appendChild(n));
  const last = frag.lastChild;
  if (last) {
    $("council-feed").appendChild(frag);
    if (S.follow) last.scrollIntoView({ block: "nearest" });
  }
}

function abortCouncil() {
  if (S.abort) { S.abort.abort(); S.abort = null; }
  showTyping(null);
}

async function runCouncil() {
  if (hazardCount() === 0) return false;
  abortCouncil(); showErr(""); resetCouncil();
  const ctrl = new AbortController();
  S.abort = ctrl;
  $("council-btn").querySelector(".btn-label").textContent = "Restart council";
  $("council-mode").textContent = "Convening";
  let sawDone = false;
  let sawCons = false;
  try {
    const r = await fetch("/api/v1/lab/council", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" }, body: JSON.stringify(payload()), signal: ctrl.signal });
    if (!r.ok) { showErr(apiErr(r.status, await r.json().catch(() => null))); return false; }
    if (!r.body?.getReader) { showErr("This browser cannot stream the council."); return false; }
    demoNote(r);
    const rdr = r.body.getReader();
    const dec = new TextDecoder("utf-8");
    let buf = "";
    const push = (line) => {
      if (!line.trim()) return;
      let ev;
      try { ev = JSON.parse(line); } catch { return; }
      if (!ev || typeof ev !== "object") return;
      if (ev.type === "done") sawDone = true;
      if (ev.type === "consensus") sawCons = true;
      S.queue.push(ev); schedFlush();
    };
    for (;;) {
      const { value, done } = await rdr.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const lines = buf.split("\n");
      buf = lines.pop() || "";
      lines.forEach(push);
    }
    push(buf + dec.decode());
    if (!sawDone && !ctrl.signal.aborted) showErr("The council stream ended before a decision.");
    return sawCons;
  } catch (err) {
    if (err?.name !== "AbortError") showErr("Connection lost during the council session.");
    return false;
  } finally {
    if (S.abort === ctrl) { S.abort = null; $("council-btn").querySelector(".btn-label").textContent = "Convene council"; showTyping(null); }
  }
}

/* ─── Boot ───────────────────────────────────────────────────────────── */

async function runAutoplay(presetId) {
  const p = S.presets.find((x) => x.id === presetId);
  if (!p) { showErr("Unknown autoplay preset: " + presetId); return; }
  applyPreset(p.id);
  await runSimulate();
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) await sleep(400);
  await runCouncil();
  S.autoplayDone = true;
  document.body.dataset.autoplayDone = "1";
}

function wireControls() {
  $("preset-select").addEventListener("change", (ev) => { if (ev.target.value) applyPreset(ev.target.value); });
  $("reset-btn").addEventListener("click", resetAll);
  for (const b of qa(".lab-tool")) b.addEventListener("click", () => activateTool(b.dataset.tool));
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && S.tool) clearTool(); });
  $("simulate-btn").addEventListener("click", () => runSimulate());
  $("problems-more").addEventListener("click", () => { S.showAll = !S.showAll; if (S.last) renderProblems(S.last); });
  $("zoom-btn").addEventListener("click", () => {
    const ids = problemRefs();
    if (ids.length) flyTo({ catchments: ids }); else showToast({ title: "Nothing to zoom to", message: "No district has standing water.", tone: "info" });
  });
  $("copy-btn").addEventListener("click", () => { if (S.last) copyText(scenarioSummary(), "Summary copied", "Scenario and result, one paragraph."); });
  $("download-btn").addEventListener("click", () => { if (S.last) downloadScenario(); });
  $("share-btn").addEventListener("click", shareLink);
  $("council-btn").addEventListener("click", runCouncil);
  // Stop following the council once the reader scrolls the margin themselves.
  for (const t of ["wheel", "touchmove"]) $("margin").addEventListener(t, () => { if (S.abort) S.follow = false; }, { passive: true });
}

async function loadModel() {
  try {
    const r = await fetch("/api/v1/lab/model");
    if (!r.ok) throw new Error("HTTP " + r.status);
    S.model = await r.json();
  } catch {
    S.model = MODEL_FALLBACK;
    $("model-source").textContent = (isDemo() ? "Demo mode: " : "The model endpoint is unavailable: ") + "parameter defaults are the built-in copy of the 11 Dec 2026 engine.";
    $("model-source").hidden = false;
  }
  renderModelPanel();
}

async function loadPresets() {
  try {
    const r = await fetch("/api/v1/lab/presets");
    if (!r.ok) throw new Error("HTTP " + r.status);
    const raw = await r.json();
    const list = Array.isArray(raw) ? raw : Array.isArray(raw?.presets) ? raw.presets : [];
    S.presets = list.filter((p) => p?.id && Array.isArray(p.hazards)).map((p) => ({ id: p.id, name: p.name || p.id, hazards: p.hazards }));
    for (const p of S.presets) $("preset-select").appendChild(Object.assign(el("option", null, p.name), { value: p.id }));
    renderQuick();
  } catch { showErr("Could not load the presets. You can still draw hazards."); }
}

async function loadNetwork() {
  try {
    const r = await fetch("/api/v1/network");
    if (!r.ok) throw new Error("HTTP " + r.status);
    const net = await r.json();
    for (const f of feats(net.stations)) {
      const p = f.properties || {};
      const [lon, lat] = f.geometry?.coordinates || [];
      if (p.id && fin(lat) && fin(lon)) S.net.set(p.id, { ...p, lat, lon });
    }
    for (const f of feats(net.catchments)) if (f?.properties?.id) S.geo.set(f.properties.id, f);
    const lifts = [...S.net.values()].filter((s) => s.kind !== "treatment_plant").length;
    $("sheet-stats").textContent = feats(net.catchments).length + " districts · " + lifts + " lift stations · modelled depth (engine)";
    S.wb = createWorkbench($("map-mount"), { page: "lab", network: net });
    // The margin already holds the controls: start with the workbench panel folded.
    $("map-mount").querySelector('.mwb-drawer-toggle[aria-expanded="true"]')?.click();
    const bounds = L.geoJSON(feats(net.catchments)).getBounds();
    window.requestAnimationFrame(() => { S.wb.map.invalidateSize(); if (bounds.isValid()) S.wb.map.fitBounds(bounds, { padding: [24, 24] }); });
    S.wb.map.on(L.Draw.Event.CREATED, onDrawn);
    S.wb.map.on("draw:drawstop", () => { if (S.tool) clearTool(); });
    // Clicking a station on the map jumps to its capacity row.
    S.wb.on("select", (sel) => { if (sel.kind === "station") $("cap-" + sel.id)?.focus(); });
  } catch {
    $("sheet-stats").textContent = "Unable to load the New Cairo drainage network.";
  }
}

window.__labMetrics = {
  get messageCount() { return S.msgCount; },
  get autoplayDone() { return S.autoplayDone; },
  get simCount() { return S.simCount; },
  get flooded() { return S.last ? floodedOf(S.last).length : null; },
  get trucksNeeded() { return S.last?.totals?.trucks_needed ?? null; },
};

async function main() {
  mountShell({ page: "lab" });
  wireControls();
  await Promise.all([loadNetwork(), loadPresets(), loadModel()]);
  const q = new URLSearchParams(window.location.search);
  const auto = q.get("autoplay");
  void loadBaseline();
  if (auto) { await runAutoplay(auto); return; }
  // ?preset=<id> loads a preset without convening the council; the engine still runs.
  if (!applyPreset(q.get("preset") || BASELINE_ID)) applyPreset(BASELINE_ID);
}

await main();
