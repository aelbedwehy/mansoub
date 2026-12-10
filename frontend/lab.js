/* Mansoub Scenario Lab — hazard builder, simulator and streamed agent council
 * on the shared Survey Sheet workbench. Plain ES module, no build step.
 * Dynamic text goes through textContent / TextNode only (never innerHTML). */
import { mountShell } from "/static/shared/shell.js";
import { createWorkbench } from "/static/shared/map.js";

const MAX_HZ = 12;
const PULSE_MS = 1500;
const STEPS = [0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200];
const PHASES = ["brief", "propose", "challenge", "vote", "consensus"];
const PHASE_MAP = { brief: "brief", propose: "propose", challenge: "challenge", respond: "challenge", draft: "vote", vote: "vote", consensus: "consensus" };
const DEPTH_LBL = { dry: "Dry", ankle: "Ankle-deep", tire: "Tire-deep", knee: "Knee-deep", car_seat: "Car-seat-deep" };
const AGENT_COLOR = { hydro: "#2E6FB0", network: "#9A5B2E", field: "#4F7A35", auditor: "#4A443A", commander: "#111111" };
const DEF_AGENTS = {
  hydro: "Hydrologist", network: "Network Engineer", field: "Field Ops Lead", auditor: "Risk Auditor", commander: "Incident Commander",
};
const HINTS = {
  "rain-circle": "Drag on the sheet to draw a rain cell.",
  "rain-polygon": "Click points for a rain area; click the first point to finish.",
  "outage-circle": "Drag on the sheet to draw a power outage zone.",
  "outage-polygon": "Click points for an outage area; click the first point to finish.",
  "station-fault": "Click a lift station on the sheet to add a fault.",
};

const S = {
  wb: null, stations: new Map(), presets: [], hazards: [], paramsEdited: false, tool: null, draw: null,
  abort: null, lastPhase: null, lastRound: null, voted: new Set(), lastEntry: new Map(), pendingTools: new Map(),
  queue: [], rafId: 0, msgCount: 0, autoplayDone: false,
};

const $ = (id) => document.getElementById(id);
const qa = (s) => document.querySelectorAll(s);
const fmt = (v, d) => (typeof v === "number" && Number.isFinite(v) ? v.toFixed(d) : "—");
const pct = (v) => (typeof v === "number" && Number.isFinite(v) ? Math.round(v <= 1 ? v * 100 : v) + "%" : "—");
const pctInt = (v) => (typeof v === "number" && Number.isFinite(v) ? Math.round(v) + "%" : "—");
const r6 = (n) => Math.round(n * 1e6) / 1e6;
const sleep = (ms) => new Promise((r) => window.setTimeout(r, ms));
const feats = (v) => (Array.isArray(v) ? v : (Array.isArray(v?.features) ? v.features : []));
const stName = (id) => S.stations.get(id)?.name_en || id;
const strs = (v) => (Array.isArray(v) ? v.filter((x) => typeof x === "string") : []);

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

function showErr(msg) {
  $("lab-error").textContent = msg || "";
  $("lab-error").hidden = !msg;
}

function apiErr(st, body) {
  if (st === 429) return "Rate limit reached. Wait a moment and try again.";
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) return body.detail.slice(0, 3).map((d) => (Array.isArray(d.loc) ? d.loc.slice(1).join(".") + ": " : "") + (d.msg || "invalid")).join("; ");
  return "Request failed (HTTP " + st + ").";
}

function demoNote(res) {
  const name = res.headers.get("X-Demo-Fallback-Name");
  $("demo-note").textContent = name ? "Demo mode: no recording for this exact scenario, showing the nearest preset (" + name + ")." : "";
  $("demo-note").hidden = !name;
}

/* Hazards */

function clearTool() {
  if (S.draw) { try { S.draw.disable(); } catch { /* already off */ } S.draw = null; }
  S.tool = null;
  for (const b of qa(".tool-btn")) b.setAttribute("aria-pressed", "false");
  $("draw-hint").hidden = true;
}

function activateTool(tool) {
  if (S.hazards.length >= MAX_HZ) { showErr("Maximum of 12 hazards reached."); return; }
  showErr("");
  if (S.tool === tool) { clearTool(); return; }
  clearTool();
  S.tool = tool;
  document.querySelector('.tool-btn[data-tool="' + tool + '"]')?.setAttribute("aria-pressed", "true");
  $("draw-hint").replaceChildren(el("span", null, HINTS[tool] || ""), btn("ref-link", "Cancel", clearTool));
  $("draw-hint").hidden = false;
  if (tool === "station-fault" || !S.wb) return;
  const shapeOptions = { color: tool.startsWith("outage") ? "#8C5500" : "#2E6FB0", weight: 2, fillOpacity: 0.15 };
  S.draw = tool.endsWith("circle") ? new L.Draw.Circle(S.wb.map, { shapeOptions, showRadius: true }) : new L.Draw.Polygon(S.wb.map, { shapeOptions, allowIntersection: false });
  S.draw.enable();
}

function onDrawn(ev) {
  if (!S.tool || !ev.layer) return;
  let shape = null;
  if (ev.layerType === "circle") {
    const ll = ev.layer.getLatLng();
    shape = { kind: "circle", lat: r6(ll.lat), lon: r6(ll.lng), radius_m: Math.max(50, Math.min(10000, Math.round(ev.layer.getRadius()))) };
  } else if (ev.layerType === "polygon") {
    const raw = ev.layer.getLatLngs();
    const ring = (Array.isArray(raw[0]) ? raw[0] : raw).slice(0, 200).map((ll) => [r6(ll.lng), r6(ll.lat)]);
    if (ring.length < 3) { showErr("A polygon needs at least 3 points."); clearTool(); return; }
    shape = { kind: "polygon", ring };
  }
  if (shape && S.hazards.length < MAX_HZ) {
    S.hazards.push(S.tool.startsWith("outage")
      ? { id: nextId("P"), type: "power_outage", shape, duration_min: 120, backup_pct: 0 }
      : { id: nextId("R"), type: "rain", shape, intensity_mm_h: 35, duration_min: 60 });
    syncHazards();
  }
  clearTool();
}

function nextId(pre) {
  const used = new Set(S.hazards.map((h) => h.id));
  let n = 1;
  while (used.has(pre + n)) n += 1;
  return pre + n;
}

function addFault(sid) {
  if (S.hazards.length >= MAX_HZ) { showErr("Maximum of 12 hazards reached."); return; }
  S.hazards.push({ id: nextId("F"), type: "station_fault", station_id: sid, capacity_pct: 40 });
  syncHazards();
}

const hzLabel = (h) => (h.type === "rain" ? h.id + " · " + h.intensity_mm_h + " mm/h"
  : h.type === "power_outage" ? h.id + " · outage " + h.backup_pct + "% backup" : h.id + " · " + h.capacity_pct + "% cap");

function renderShapes() {
  if (!S.wb) return;
  // Rain is water, not a fault: draw it as a dashed survey-blue outline so the
  // shared hazard layer's red stays reserved for outages and station faults.
  S.rainLayer = S.rainLayer || L.layerGroup().addTo(S.wb.map);
  S.rainLayer.clearLayers();
  const rainSty = { color: "#1D4E85", weight: 2, dashArray: "8 6", fill: false, interactive: false };
  for (const h of S.hazards) {
    if (h.type !== "rain" || !h.shape) continue;
    const lyr = h.shape.kind === "circle" ? L.circle([h.shape.lat, h.shape.lon], { ...rainSty, radius: h.shape.radius_m })
      : L.polygon(h.shape.ring.map((pt) => [pt[1], pt[0]]), rainSty);
    lyr.bindTooltip(el("span", null, hzLabel(h)), { permanent: true, direction: "center", className: "mwb-label", opacity: 1 }).addTo(S.rainLayer);
  }
  S.wb.setHazards(S.hazards.filter((h) => h.type !== "rain").map((h) => {
    if (h.type === "station_fault") {
      const st = S.stations.get(h.station_id);
      return st ? { id: h.id, lat: st.lat, lon: st.lon, radius_m: 120, label: hzLabel(h) } : null;
    }
    if (h.shape?.kind === "circle") return { id: h.id, lat: h.shape.lat, lon: h.shape.lon, radius_m: h.shape.radius_m, label: hzLabel(h) };
    if (h.shape?.kind === "polygon") return { id: h.id, polygon: h.shape.ring.map((pt) => [pt[1], pt[0]]) };
    return null;
  }));
}

function slider(id, lbl, min, max, step, val, txt, onIn) {
  const o = Object.assign(el("output", "margin-count", txt), { htmlFor: id });
  const inp = Object.assign(document.createElement("input"), { type: "range", id, min: String(min), max: String(max), step: String(step), value: String(val) });
  inp.setAttribute("aria-valuetext", txt);
  inp.addEventListener("input", () => { const t = onIn(Number(inp.value)); o.textContent = t; inp.setAttribute("aria-valuetext", t); });
  inp.addEventListener("change", renderShapes);
  return el("div", "field", Object.assign(el("label", "field-label", lbl + " ", o), { htmlFor: id }), inp);
}

function nearStep(v) {
  let bi = 0;
  for (let i = 1; i < STEPS.length; i += 1) if (Math.abs(STEPS[i] - v) < Math.abs(STEPS[bi] - v)) bi = i;
  return bi;
}

function hazardCard(h) {
  const meta = h.shape?.kind === "circle" ? Math.round(h.shape.radius_m) + " m radius" : h.shape?.kind === "polygon" ? h.shape.ring.length + " pts" : null;
  const kind = h.type === "rain" ? "Rain" : h.type === "power_outage" ? "Power outage" : "Station fault";
  const li = el("li", "hazard-card hazard-card--" + h.type,
    el("div", "hazard-top", el("span", "hazard-id", h.id), el("span", "hazard-kind", kind), meta && el("span", "hazard-meta", meta),
      btn("hazard-del", "×", () => { S.hazards = S.hazards.filter((x) => x.id !== h.id); syncHazards(); }, "Remove hazard " + h.id)));
  if (h.type === "rain") {
    li.appendChild(slider("hz-int-" + h.id, "Intensity", 0, STEPS.length - 1, 1, nearStep(h.intensity_mm_h), h.intensity_mm_h + " mm/h", (i) => { h.intensity_mm_h = STEPS[i] ?? 10; return h.intensity_mm_h + " mm/h"; }));
  } else if (h.type === "power_outage") {
    li.appendChild(slider("hz-bkp-" + h.id, "Backup power", 0, 100, 5, h.backup_pct, h.backup_pct + "%", (v) => { h.backup_pct = v; return v + "%"; }));
  } else {
    const sel = Object.assign(el("select", "select"), { id: "hz-st-" + h.id });
    const ids = [...S.stations.keys()].filter((id) => S.stations.get(id).kind !== "treatment_plant");
    if (h.station_id && !ids.includes(h.station_id)) ids.unshift(h.station_id);
    for (const id of ids) sel.appendChild(Object.assign(el("option", null, stName(id) + " (" + id + ")"), { value: id, selected: id === h.station_id }));
    sel.addEventListener("change", () => { h.station_id = sel.value; renderShapes(); });
    li.append(el("div", "field", Object.assign(el("label", "field-label", "Lift station"), { htmlFor: sel.id }), sel),
      slider("hz-cap-" + h.id, "Effective capacity", 0, 100, 5, h.capacity_pct, h.capacity_pct + "%", (v) => { h.capacity_pct = v; return v + "%"; }));
  }
  if (h.type !== "station_fault") {
    li.appendChild(slider("hz-dur-" + h.id, "Duration", 5, 720, 5, h.duration_min, h.duration_min + " min", (v) => { h.duration_min = v; return v + " min"; }));
  }
  return li;
}

function syncHazards() {
  $("hazard-list").replaceChildren(...S.hazards.map(hazardCard));
  const n = S.hazards.length;
  $("hazard-empty").hidden = n > 0;
  $("hazard-count").textContent = n + " / " + MAX_HZ;
  $("simulate-btn").disabled = $("council-btn").disabled = n === 0;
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
          : { id: h.id, type: "station_fault", station_id: h.station_id, capacity_pct: h.capacity_pct })),
  };
  if (S.paramsEdited) out.params = { runoff_c: Number($("param-runoff").value), base_flow_fraction: Number($("param-baseflow").value), ponding_fraction: Number($("param-ponding").value) };
  return out;
}

function normPresets(raw) {
  const list = Array.isArray(raw) ? raw : Array.isArray(raw?.presets) ? raw.presets : [];
  return list.map((p, i) => ({ id: p.id || "preset-" + i, name: p.name || p.id || "Preset " + (i + 1), hazards: Array.isArray(p.hazards) ? p.hazards : [] }));
}

async function loadPresets() {
  try {
    const r = await fetch("/api/v1/lab/presets");
    if (!r.ok) return;
    S.presets = normPresets(await r.json());
    for (const p of S.presets) $("preset-select").appendChild(Object.assign(el("option", null, p.name), { value: p.id }));
  } catch { showErr("Could not load presets. You can still draw hazards."); }
}

const cloneHz = (h) => ({ ...h, shape: h.shape ? { ...h.shape, ring: Array.isArray(h.shape.ring) ? h.shape.ring.map((pt) => [...pt]) : undefined } : undefined });

function applyPreset(id) {
  const p = S.presets.find((x) => x.id === id);
  if (!p) return;
  clearTool(); showErr("");
  $("preset-select").value = p.id;
  $("sheet-scenario").textContent = p.name;
  S.hazards = p.hazards.map(cloneHz);
  syncHazards();
}

/* Map results */

function paintMap(eng, pred) {
  const depthByCatchment = {};
  const rainByCatchment = {};
  const loadByStation = {};
  const rows = eng?.catchments || (pred?.flooded || []).map((f) => ({ id: f.catchment_id, depth_class: f.depth_class, depth_cm: f.depth_cm }));
  for (const c of rows) {
    if (!c?.id) continue;
    if (c.depth_class && c.depth_class !== "dry" && Number.isFinite(c.depth_cm)) depthByCatchment[c.id] = c.depth_cm / 100;
    if (Number.isFinite(c.rain_mm_h)) rainByCatchment[c.id] = c.rain_mm_h;
  }
  // A failed station reports load_ratio null: paint it as overloaded.
  for (const s of eng?.stations || []) if (s?.id) loadByStation[s.id] = Number.isFinite(s.load_ratio) ? s.load_ratio : 2;
  S.wb?.setFlood({ depthByCatchment, rainByCatchment, loadByStation });
}

function mkTable(hdrs, rows) {
  return el("table", "data-table",
    el("thead", null, el("tr", null, ...hdrs.map((h) => Object.assign(el("th", null, h), { scope: "col" })))),
    el("tbody", null, ...rows));
}

function renderResults(eng, pred) {
  const tot = eng?.totals || {};
  const fc = typeof tot.flooded_catchments === "number" ? tot.flooded_catchments : (pred?.flooded?.length || 0);
  const root = eng?.root_cause_station || pred?.root_cause_station;
  $("results-kpis").textContent = [fc + " flooded", typeof tot.overflow_m3 === "number" && fmt(tot.overflow_m3, 0) + " m³ overflow", root && "root " + root].filter(Boolean).join(" · ");

  const sts = Array.isArray(eng?.stations) ? eng.stations : [];
  $("stations-table-wrap").replaceChildren(sts.length ? mkTable(["Station", "Load", "Status", "Overflow"], sts.map((s) => {
    const r = Number.isFinite(s.load_ratio) ? s.load_ratio : null;
    const bar = el("span", "load-bar load-bar--" + (s.status || "ok"), el("i"));
    bar.firstChild.style.width = (r === null ? 100 : Math.min(100, Math.round(r * 50))) + "%";
    return el("tr", null, el("td", null, s.name_en || s.id), el("td", null, bar, r === null ? "FAIL" : fmt(r, 2) + "x"),
      el("td", null, s.status || "ok"), el("td", null, fmt(s.overflow_m3, 1) + " m³"));
  })) : el("p", "margin-note", "No station results returned."));

  const fl = Array.isArray(eng?.catchments) ? eng.catchments.filter((c) => c?.depth_class && c.depth_class !== "dry")
    : (pred?.flooded || []).map((f) => ({ id: f.catchment_id, depth_class: f.depth_class, depth_cm: f.depth_cm }));
  $("catchments-table-wrap").replaceChildren(fl.length ? mkTable(["Catchment", "Depth", "Rain", "First flood"], fl.map((c) => el("tr", null,
    el("td", null, c.id), el("td", null, (DEPTH_LBL[c.depth_class] || c.depth_class) + " · " + fmt(c.depth_cm, 1) + " cm"),
    el("td", null, Number.isFinite(c.rain_mm_h) ? fmt(c.rain_mm_h, 1) + " mm/h" : "—"),
    el("td", null, c.time_to_flood_min != null ? c.time_to_flood_min + " min" : "—")))) : el("p", "margin-note", "All catchments stay dry under this scenario."));

  const atRisk = Array.isArray(eng?.landmarks) ? eng.landmarks.filter((lm) => lm?.critical && lm.depth_class && lm.depth_class !== "dry") : [];
  $("critical-wrap").hidden = atRisk.length === 0;
  $("critical-sites-list").replaceChildren(...atRisk.map((lm) => el("li", null, el("strong", null, lm.name_en || lm.id), DEPTH_LBL[lm.depth_class] || lm.depth_class)));

  const asmp = Array.isArray(eng?.assumptions) ? eng.assumptions : [];
  $("assumptions-list").replaceChildren(...(asmp.length
    ? asmp.map((a) => el("li", null, el("strong", null, a.name || "param"), "= " + String(a.value), el("span", "chip chip-" + (a.provenance === "sourced" || a.provenance === "calibrated" ? a.provenance : "assumed"), a.provenance || "assumed")))
    : [el("li", null, "No assumptions reported.")]));
  $("results-block").hidden = false;
}

/* Simulate */

async function runSimulate() {
  if (!S.hazards.length) return false;
  abortCouncil(); showErr("");
  $("simulate-btn").disabled = true;
  try {
    const r = await fetch("/api/v1/lab/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload()) });
    const body = await r.json().catch(() => null);
    if (!r.ok) { showErr(apiErr(r.status, body)); return false; }
    demoNote(r);
    paintMap(body, null);
    renderResults(body, null);
    return true;
  } catch {
    showErr("Network error while running the simulation.");
    return false;
  } finally {
    $("simulate-btn").disabled = S.hazards.length === 0;
  }
}

/* Council */

function setStepper(phase) {
  const idx = PHASE_MAP[phase] ? PHASES.indexOf(PHASE_MAP[phase]) : -1;
  for (const step of qa("#phase-stepper .step")) {
    const si = PHASES.indexOf(step.dataset.phase);
    step.classList.toggle("is-done", idx >= 0 && si < idx);
    step.classList.toggle("is-active", si === idx);
    if (si === idx) step.setAttribute("aria-current", "step"); else step.removeAttribute("aria-current");
  }
}

function agentOf(id) {
  const name = S.agents?.get(id)?.name || DEF_AGENTS[id] || String(id || "Agent");
  return { id, name, model: S.agents?.get(id)?.model || "", color: AGENT_COLOR[id] || "#4A443A" };
}

function showTyping(id) {
  const line = $("typing-line");
  if (!id) { line.hidden = true; return; }
  line.replaceChildren(agentOf(id).name + " is writing", el("span", "dots"));
  line.hidden = false;
}

const voteLine = (d, reason) => el("div", "vote-line",
  el("span", "vote-badge " + (d === "agree" ? "vote-badge--agree" : "vote-badge--object"), d === "agree" ? "✓ Agree" : "✗ Object"),
  reason && el("span", null, reason));

function refLinks(refs) {
  const cs = strs(refs?.catchments);
  const ss = strs(refs?.stations);
  const links = [...cs.map((id) => btn("ref-link", id, () => S.wb?.pulse({ catchments: [id] }, PULSE_MS), "Highlight catchment " + id)),
    ...ss.map((id) => btn("ref-link", id, () => S.wb?.pulse({ stations: [id] }, PULSE_MS), "Highlight station " + id))];
  return links.length ? el("div", "ref-links", ...links) : null;
}

function proposalNode(p) {
  if (!p || typeof p !== "object") return null;
  const kv = [
    Array.isArray(p.flooded) && ["Flooded", p.flooded.length + " catchments"],
    p.root_cause_station && ["Root cause", p.root_cause_station],
    p.worst?.catchment_id && ["Worst", p.worst.catchment_id],
    p.first_flood_min != null && ["First flood", p.first_flood_min + " min"],
  ].filter(Boolean);
  return el("div", "proposal", el("div", "proposal-head", el("span", null, "Proposal"), typeof p.confidence === "number" && el("span", null, "Conf " + pct(p.confidence))),
    ...kv.flatMap(([k, v]) => [el("span", null, k), el("strong", null, v)]));
}

function entryNode(ev) {
  const a = agentOf(ev.agent);
  const ini = el("span", "initial", a.name.charAt(0).toUpperCase());
  ini.style.setProperty("--agent", a.color);
  ini.setAttribute("aria-hidden", "true");
  const tools = S.pendingTools.get(ev.agent) || [];
  S.pendingTools.delete(ev.agent);
  const body = el("div", "entry-body",
    el("div", "entry-head", el("span", "entry-name", a.name), a.model && el("span", "chip", a.model),
      ev.verified === false && el("span", "chip chip-warn", "Unverified number")),
    typeof ev.text === "string" && ev.text && el("p", "entry-text", ev.text),
    ...tools.map((t) => el("div", "tool-line", el("span", "chip tool-what", t.name || "tool"), t.summary && el("span", null, t.summary))),
    proposalNode(ev.proposal),
    ev.vote?.decision && voteLine(ev.vote.decision, ev.vote.reason),
    refLinks(ev.refs));
  const node = el("article", "entry", ini, body);
  S.lastEntry.set(ev.agent, body);
  return node;
}

function stampNode(ev) {
  const p = ev.prediction && typeof ev.prediction === "object" ? ev.prediction : {};
  const fl = (p.flooded || []).filter((f) => f?.catchment_id);
  const root = p.root_cause_station;
  const headline = (fl.length ? fl.length + (fl.length === 1 ? " district floods" : " districts flood") : "No district floods")
    + (root ? " · root cause " + stName(root) : "");
  const fixes = Array.isArray(p.prevention?.fixes) ? p.prevention.fixes.filter((f) => f?.station_id) : [];
  const metric = (k, v) => el("div", "stamp-metric", el("span", "k", k), el("span", "v", v));
  return [
    el("p", "stamp-label", "Prediction" + (ev.agreement ? " · " + ev.agreement : "")),
    el("h2", null, headline),
    el("div", "stamp-grid",
      metric("Root cause", root || "None identified"),
      metric("First flooding", p.first_flood_min != null ? p.first_flood_min + " min" : "None"),
      metric("Trucks", p.trucks_assigned != null ? String(p.trucks_assigned) : "—"),
      metric("Confidence", typeof p.confidence === "number" ? pct(p.confidence) : "—")),
    fl.length > 0 && el("div", "flooded-pills", ...fl.map((f) => el("span", "chip chip-depth-" + String(f.depth_class || "dry").replace("_", "-"), f.catchment_id))),
    p.prevention && el("div", "prevention", el("h3", null, "How to prevent it"),
      fixes.length
        ? el("ul", null, ...fixes.map((fx) => el("li", null, stName(fx.station_id) + " (" + fx.station_id + "): " + pctInt(fx.from_pct) + " → " + pctInt(fx.to_pct))))
        : el("p", "margin-note", p.prevention.possible === false ? "Station capacity fixes alone cannot prevent this flood." : "No station capacity change needed.")),
  ].filter(Boolean);
}

function resetCouncil() {
  Object.assign(S, { lastPhase: null, lastRound: null, voted: new Set(), lastEntry: new Map(), pendingTools: new Map(), queue: [], msgCount: 0 });
  if (S.rafId) { window.cancelAnimationFrame(S.rafId); S.rafId = 0; }
  $("council-feed").replaceChildren();
  $("consensus-block").hidden = true;
  showTyping(null); setStepper(null);
}

const schedFlush = () => { if (!S.rafId) S.rafId = window.requestAnimationFrame(flush); };

function handle(ev, add) {
  if (ev.type === "session") {
    $("council-mode").textContent = ev.mode === "llm" ? "Live LLM" : ev.mode === "scripted" ? "Scripted" : String(ev.mode || "Active");
    S.agents = new Map((Array.isArray(ev.agents) ? ev.agents : []).filter((a) => a?.id).map((a) => [a.id, { name: a.name, model: a.model }]));
  } else if (ev.type === "phase") {
    setStepper(ev.phase);
    if (ev.phase && (ev.phase !== S.lastPhase || ev.round !== S.lastRound)) {
      S.lastPhase = ev.phase; S.lastRound = ev.round;
      $("council-mode").textContent = String(ev.phase).charAt(0).toUpperCase() + String(ev.phase).slice(1) + (ev.round ? " · round " + ev.round : "");
    }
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
    // Votes arrive both inside the agent's message and as a standalone event; show once.
    const key = ev.agent + ":" + S.lastRound;
    if (!S.voted.has(key)) {
      S.voted.add(key);
      const body = S.lastEntry.get(ev.agent);
      if (body) body.appendChild(voteLine(ev.decision, ev.reason));
      else add(entryNode({ agent: ev.agent, text: ev.reason || "", vote: { decision: ev.decision } }));
    }
  } else if (ev.type === "consensus") {
    showTyping(null); setStepper("consensus");
    $("council-mode").textContent = "Consensus";
    $("consensus-block").replaceChildren(...stampNode(ev));
    $("consensus-block").hidden = false;
    paintMap(ev.engine || null, ev.prediction || null);
    renderResults(ev.engine || null, ev.prediction || null);
    const refs = { catchments: [], stations: strs([ev.prediction?.root_cause_station]) };
    if (refs.stations.length) S.wb?.pulse(refs, PULSE_MS * 2);
    window.requestAnimationFrame(() => $("consensus-block").scrollIntoView({ block: "nearest", behavior: "smooth" }));
  } else if (ev.type === "error") {
    showTyping(null);
    showErr("Council error: " + (ev.message || "the session stopped."));
  }
}

function flush() {
  S.rafId = 0;
  const batch = S.queue;
  S.queue = [];
  const feed = $("council-feed");
  const frag = document.createDocumentFragment();
  for (const ev of batch) if (ev && typeof ev.type === "string") handle(ev, (n) => frag.appendChild(n));
  if (frag.childNodes.length) { feed.appendChild(frag); feed.scrollTop = feed.scrollHeight; }
}

function abortCouncil() {
  if (S.abort) { S.abort.abort(); S.abort = null; }
  showTyping(null);
}

async function runCouncil() {
  if (!S.hazards.length) return false;
  abortCouncil(); showErr(""); resetCouncil();
  const ctrl = new AbortController();
  S.abort = ctrl;
  $("council-btn").textContent = "Restart council";
  $("council-mode").textContent = "Convening";
  let sawDone = false;
  let sawCons = false;
  try {
    const r = await fetch("/api/v1/lab/council", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" }, body: JSON.stringify(payload()), signal: ctrl.signal });
    if (!r.ok) { showErr(apiErr(r.status, await r.json().catch(() => null))); return false; }
    if (!r.body?.getReader) { showErr("Streaming is not supported in this browser."); return false; }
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
    if (!sawDone && !ctrl.signal.aborted) showErr("The council stream ended before completion.");
    return sawCons;
  } catch (err) {
    if (err?.name !== "AbortError") showErr("Connection interrupted during the council session.");
    return false;
  } finally {
    if (S.abort === ctrl) { S.abort = null; $("council-btn").textContent = "Convene council"; showTyping(null); }
  }
}

/* Autoplay & wiring */

async function runAutoplay(presetId) {
  const p = S.presets.find((x) => x.id === presetId);
  if (!p) { showErr("Unknown autoplay preset: " + presetId); return; }
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  $("preset-select").value = p.id;
  $("sheet-scenario").textContent = p.name;
  S.hazards = [];
  for (const h of p.hazards) { S.hazards.push(cloneHz(h)); syncHazards(); if (!calm) await sleep(160); }
  await runSimulate();
  if (!calm) await sleep(200);
  await runCouncil();
  S.autoplayDone = true;
  document.body.dataset.autoplayDone = "1";
}

function wireControls() {
  $("preset-select").addEventListener("change", (ev) => { if (ev.target.value) applyPreset(ev.target.value); });
  for (const b of qa(".tool-btn")) b.addEventListener("click", () => activateTool(b.dataset.tool));
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && S.tool) clearTool(); });
  $("simulate-btn").addEventListener("click", () => runSimulate());
  $("council-btn").addEventListener("click", runCouncil);
  for (const [id, oid, d] of [["param-runoff", "param-runoff-val", 2], ["param-baseflow", "param-baseflow-val", 2], ["param-ponding", "param-ponding-val", 3]]) {
    $(id).addEventListener("input", () => { S.paramsEdited = true; $(oid).textContent = Number($(id).value).toFixed(d); });
  }
}

async function loadNetwork() {
  try {
    const r = await fetch("/api/v1/network");
    if (!r.ok) throw new Error("HTTP " + r.status);
    const net = await r.json();
    for (const f of feats(net.stations)) {
      const p = f.properties || {};
      const [lon, lat] = f.geometry?.coordinates || [];
      if (p.id && Number.isFinite(lat) && Number.isFinite(lon)) S.stations.set(p.id, { ...p, lat, lon });
    }
    const lifts = [...S.stations.values()].filter((s) => s.kind !== "treatment_plant").length;
    $("sheet-stats").textContent = feats(net.catchments).length + " catchments · " + lifts + " lift stations";
    S.wb = createWorkbench($("map-mount"), { page: "lab", network: net });
    // The lab margin already holds the controls: start with the workbench panel folded.
    const panelBtn = $("map-mount").querySelector('.mwb-drawer-toggle[aria-expanded="true"]');
    if (panelBtn) panelBtn.click();
    // The sheet settles its size after the shell mounts; refit once it has.
    const bounds = L.geoJSON(feats(net.catchments)).getBounds();
    window.requestAnimationFrame(() => { S.wb.map.invalidateSize(); if (bounds.isValid()) S.wb.map.fitBounds(bounds, { padding: [24, 24] }); });
    S.wb.map.on(L.Draw.Event.CREATED, onDrawn);
    S.wb.map.on("draw:drawstop", () => { if (S.tool && S.tool !== "station-fault") clearTool(); });
    S.wb.on("select", (sel) => {
      if (S.tool !== "station-fault" || sel.kind !== "station" || S.stations.get(sel.id)?.kind === "treatment_plant") return;
      addFault(sel.id); clearTool();
    });
  } catch {
    $("sheet-stats").textContent = "Unable to load the New Cairo drainage network.";
  }
}

window.__labMetrics = {
  get messageCount() { return S.msgCount; },
  get autoplayDone() { return S.autoplayDone; },
};

async function main() {
  mountShell({ page: "lab" });
  wireControls(); syncHazards();
  await Promise.all([loadNetwork(), loadPresets()]);
  renderShapes();
  const auto = new URLSearchParams(window.location.search).get("autoplay");
  if (auto) await runAutoplay(auto);
}

main();
