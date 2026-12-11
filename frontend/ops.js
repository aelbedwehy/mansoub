/* Mansoub Ops Room: the 2 Dec replay on the sheet shell.
 * Margin story order: Run, Reports, Agent trace, Diagnosis stamp, Plan, Evidence.
 * Replay choreography (F7): pins, ink traces, fault, flood by band, stamp.
 * Plain ES module, no build step. API and user text only ever go through
 * textContent, never innerHTML. */
import { mountShell } from "/static/shared/shell.js";
import { createWorkbench } from "/static/shared/map.js";
import { settings } from "/static/shared/settings.js";
import { BRAND } from "/static/shared/brand.js";

/* All English UI copy lives here. */
const T = {
  run: "Run 2 Dec replay",
  runAgain: "Run 2 Dec replay again",
  running: "Replaying 2 Dec",
  modeLive: "Live agent",
  modeScripted: "Scripted replay",
  modeRules: "Rules only",
  modeLiveTitle: "A tool-using agent diagnoses the reports; fixed rules check it before it is shown.",
  modeScriptedTitle: "Demo mode: a recorded agent run, played back with no network.",
  modeRulesTitle: "The agent was unavailable or overruled, so the fixed rules produced this diagnosis.",
  phaseReports: (n, total) => "Reports arriving · " + n + " of " + total,
  phaseTrace: (n, total) => "Agent tracing · step " + n + " of " + total,
  phaseFault: "Naming the shared fault",
  phaseFlood: "Filling reported depth",
  phasePlan: "Planning suction trucks",
  replayError: "Could not load the 2 Dec replay. Check that the server is running, then run it again.",
  networkError: "Could not load the drainage network. Refresh the page to try again.",
  liveEmpty: "Type a report first, in Arabic or English.",
  triageDemo: "This recorded copy only reads the first three reports of the 2 Dec replay. Run the replay, then paste one of those reports here.",
  triageError: "Could not read that report: the server did not answer. Try again in a moment.",
  diagnoseError: "The report was read, but the new diagnosis failed. Try again in a moment.",
  reportWho: (n) => "Report " + n,
  liveWho: (n) => "Your report " + n,
  minutes: (m) => "+" + m + " min",
  noPlace: "Place not found",
  severity: {
    ankle: "Ankle-deep",
    tire: "Tire-deep",
    knee: "Knee-deep",
    car_seat: "Car-seat-deep",
    unknown: "Depth not stated",
  },
  hypothesis: {
    station_fault: "Shared lift station fault",
    local_blockage: "Local blockages, no shared station",
    insufficient_evidence: "Not enough evidence yet",
  },
  check: "Rule check",
  checkGraph: "matches the network graph",
  checkGraphOff: "does not match the network graph",
  checkUnplaced: "not used as evidence",
  checkTelemetry: "no live telemetry, so only reports can show this fault",
  checkPlaced: (placed, total) => placed + " of " + total + " placed on the map",
  checkRules: (n, located, places) =>
    "rules agree · " + n + " of " + located + " placed reports (needs 60%) · " + places + " places (needs 2)",
  checkRulesOff: "rules disagree, so the margin shows the rules' answer",
  guardrailResult: (id) => "agent named " + id + ", rules rejected it",
  accepted: "accepted",
  pumps: (n) => n + " pumps",
  statusUnknown: "status unknown",
  drains: (n, of) => n + " of " + of + " placed reports drain through it",
  none: "none",
  stampConfidence: "Agent diagnosis confidence (from residents' reports)",
  stampConfidenceRules: "Rules diagnosis confidence (from residents' reports)",
  stampThrough: "placed reports drain through it",
  stampPlaces: "separate places",
  arOriginal: "Agent's original (Arabic)",
  planCrew: "Maintenance crew to",
  planHead: ["Place", "Suction trucks", "Priority"],
  planNone: "No suction trucks needed for this diagnosis.",
  planFormula: (a) =>
    "Priority = " + a.severity_weight + " × worst depth + " + a.report_weight + " × reports + " +
    a.critical_bonus + " near a critical site (weights assumed). " + a.trucks + " trucks available.",
  evalIntro: (n, by) =>
    "The agent proposes and fixed rules decide: a diagnosis is shown only when the rules reach the same answer. " +
    "Here is how each reads place and depth on " + n + " real public posts, labelled blind by " + by + ".",
  evalHead: ["Measure", "Agent", "Rules"],
  evalPlace: "Place found exactly",
  evalDepth: "Depth class",
  evalAgentOff: "not run",
  evalKappa: (p, d) =>
    "Labeller agreement (kappa, 0 = chance, 1 = always): place " + p + ", depth " + d + ".",
  evalKappaOneClass: " Depth reads 0 because almost every post gave no depth, so there was nothing to agree on.",
  evalNone: "No evaluation has been run yet.",
  evalSmall: (n) => "Only " + n + " posts are scored so far, too few to report.",
  trucks: (n) => n + (n === 1 ? " truck" : " trucks"),
  claimed: (claim, rules) => "agent claimed " + claim + " · rules allow " + rules,
  problemsLede: (n) => n + (n === 1 ? " problem" : " problems") + " read from this replay, worst first. Select one to find it on the map.",
  sevLabel: { critical: "Critical", high: "High", medium: "Medium", low: "Low" },
  rank: { car_seat: "high", knee: "high", tire: "medium", ankle: "low", unknown: "low" },
  faultTitle: (name) => name + " is failing",
  faultDetail: (pct, ups, n) =>
    (pct === null ? "" : "Pumping at " + pct + "% capacity in the 2 Dec scenario · ") +
    ups + " · " + n + (n === 1 ? " catchment" : " catchments") + " affected",
  upstream: (names) => names.length ? names.length + " upstream stations drain through it (" + names.join(", ") + ")" : "no upstream stations",
  blockageTitle: "Local blockages, no shared station",
  blockageDetail: (n) => n + " catchments affected, each on its own",
  weakTitle: "Not enough evidence for a diagnosis",
  weakDetail: "Add more residents' reports to narrow it down.",
  placeDetail: (sev, n) => sev + " · " + n + (n === 1 ? " report" : " reports"),
  offTitle: (n, of) => n + " of " + of + " placed reports " + (n === 1 ? "does" : "do") + " not drain through the fault",
  offDetail: (places, st) => places + " drains through " + st + " instead, so this fault does not explain it. Check it separately.",
  criticalTitle: (place) => place + " is a critical site",
  criticalNear: (place) => place + ": a critical site is close",
  criticalDetail: (km, trucks) => "Within " + km + " km of a critical site, so it gets a priority bonus · " + trucks + " planned",
  unplacedTitle: (n, of) => n + " of " + of + " reports could not be placed",
  unplacedDetail: (ids) => ids.join(", ") + (ids.length === 1 ? " names" : " name") + " no place we can find, so it is not used as evidence.",
  trucksTitle: (used, avail) => used >= avail ? "All " + avail + " suction trucks are committed" : used + " of " + avail + " suction trucks committed",
  trucksDetail: (n, top, t) => n + " places · most to " + top + " (" + t + ")",
  telemetryTitle: (name) => "No live readings from " + name,
  telemetryDetail: "The fault is inferred from residents' reports only. No pump telemetry confirms it.",
  showMap: "Show on map",
  showReport: "Show report",
  copied: "Summary copied to the clipboard.",
  copyFailed: "Could not copy. Select the text and copy it by hand.",
  downloaded: (name) => "Saved " + name + ".",
};

const SEV_ORDER = ["critical", "high", "medium", "low"];
const SEV_RANK = { car_seat: 4, knee: 3, tire: 2, ankle: 1, unknown: 0 };
const FOCUS_ZOOM = 15;
const TOAST_MS = 3200;

const SEVERITIES = ["ankle", "tire", "knee", "car_seat"];
/* Representative depth (m) per reported band, used only to colour the flood fill. */
const BAND_DEPTH_M = { ankle: 0.1, tire: 0.25, knee: 0.45, car_seat: 0.7 };
const ARABIC_RE = /[\u0600-\u06FF\u0750-\u077F]/;
const REPLAY_INCIDENT = "2026-12-02";
/* Choreography: 1 incident minute = 0.4 s, so the 18 min of reports land in 7.2 s. */
const PIN_MS_PER_MIN = 400;
const TRACE_GAP_MS = 500;
const STEP_MS = 400;
const BEAT_MS = 450;

const state = {
  wb: null,
  layers: null,
  stations: new Map(),
  catchments: new Map(),
  landmarks: new Map(),
  reports: [],
  timers: [],
  token: 0,
  liveSeq: 0,
  catchGeo: new Map(),
  capacity: new Map(),
  problems: [],
  selected: null,
  last: null,
  toastTimer: 0,
};

/* ---------- helpers ---------- */

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function num(text) {
  return el("span", "traced-num", String(text));
}

function idSpan(text) {
  return el("bdi", "ops-id", String(text));
}

function fmtPct(frac) {
  return Number.isFinite(frac) ? Math.round(frac * 100) + "%" : "";
}

function fmtKappa(v) {
  return Number.isFinite(v) ? v.toFixed(2) : "n/a";
}

function $(id) {
  return document.getElementById(id);
}

function reducedMotion() {
  const attr = document.documentElement.dataset.motion;
  if (attr === "reduced") return true;
  if (attr === "full") return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function englishName(value) {
  const s = typeof value === "string" ? value.trim() : "";
  return s && !ARABIC_RE.test(s) ? s : "";
}

function placeName(landmarkId) {
  const lm = state.landmarks.get(landmarkId);
  if (!lm) return landmarkId ? String(landmarkId) : "";
  return englishName(lm.name_en) || (lm.aliases || []).map(englishName).find(Boolean) || String(landmarkId);
}

function stationName(id) {
  const s = state.stations.get(id);
  return (s && englishName(s.name_en)) || String(id);
}

function parseJson(text) {
  try {
    const v = JSON.parse(text);
    return v && typeof v === "object" ? v : null;
  } catch {
    return null;
  }
}

function later(ms, fn, token) {
  state.timers.push(window.setTimeout(() => {
    if (token === state.token) fn();
  }, ms));
}

/* ---------- network graph (the deterministic side of every rule check) ---------- */

/* Lift stations a catchment station drains through, in order (treatment plant excluded). */
function chainFrom(stationId) {
  const chain = [];
  let id = stationId;
  while (id && !chain.includes(id)) {
    const s = state.stations.get(id);
    if (!s || s.kind !== "lift_station") break;
    chain.push(id);
    id = s.downstream_id;
  }
  return chain;
}

function catchmentStation(catchmentId) {
  const c = state.catchments.get(catchmentId);
  return (c && c.station_id) || null;
}

function upstreamOf(stationId) {
  return [...state.stations.keys()].filter((id) => id !== stationId && chainFrom(id).includes(stationId));
}

function sameSet(a, b) {
  const set = new Set(a);
  return a.length === b.length && b.every((x) => set.has(x));
}

/* Reports whose drainage chain passes the diagnosed station, and the places they name. */
function throughStats(diagnosis) {
  const evidence = Array.isArray(diagnosis && diagnosis.evidence) ? diagnosis.evidence : [];
  const target = diagnosis && diagnosis.station_id;
  const through = target ? evidence.filter((ev) => chainFrom(ev.station_id).includes(target)) : [];
  const places = new Set();
  for (const ev of through) {
    const r = state.reports.find((x) => x.id === ev.report_id);
    if (r && r.landmark_id) places.add(r.landmark_id);
  }
  return { n: through.length, located: evidence.length, places: [...places] };
}

/* ---------- reports ---------- */

function toItem(r, i) {
  const tri = r.triage && typeof r.triage === "object" ? r.triage : r;
  return {
    id: r.id || tri.report_id || "R-" + String(i + 1).padStart(3, "0"),
    text: r.text || "",
    t_offset_min: Number(r.t_offset_min) || 0,
    provenance: r.provenance || tri.provenance || "assumed",
    severity: SEVERITIES.includes(tri.severity) ? tri.severity : "unknown",
    landmark_id: tri.landmark_id || null,
    lat: Number.isFinite(tri.lat) ? tri.lat : null,
    lon: Number.isFinite(tri.lon) ? tri.lon : null,
    catchment_id: tri.catchment_id || null,
    live: false,
  };
}

function reportNumber(id) {
  const m = /(\d+)$/.exec(String(id));
  return m ? String(Number(m[1])) : String(id);
}

function renderReport(item) {
  const li = el("li", "margin-entry ops-report");
  li.id = "report-" + item.id;
  const head = el("p", "margin-entry__head");
  const place = item.landmark_id ? placeName(item.landmark_id) : "";
  const who = (item.live ? T.liveWho(reportNumber(item.id)) : T.reportWho(reportNumber(item.id))) + (place ? " · " + place : "");
  head.appendChild(el("span", "margin-entry__who", who));
  if (!item.live) head.appendChild(el("span", "margin-entry__meta", T.minutes(item.t_offset_min)));
  li.appendChild(head);
  const text = el("p", "margin-entry__statement", item.text);
  if (ARABIC_RE.test(item.text)) {
    text.lang = "ar";
    text.dir = "rtl";
  }
  li.appendChild(text);
  const meta = el("p", "margin-entry__foot margin-entry__meta");
  const swatch = el("span", "ops-swatch sev-" + item.severity);
  swatch.setAttribute("aria-hidden", "true");
  meta.append(swatch, T.severity[item.severity]);
  if (item.lat === null) meta.appendChild(el("span", "ops-unplaced", T.noPlace));
  li.appendChild(meta);
  return li;
}

function renderReports() {
  $("reports-feed").replaceChildren(...state.reports.map(renderReport));
  syncSections();
}

/* ---------- trace: tool → input → result → rule check (F8) ---------- */

function stepCall(tool, ...input) {
  const p = el("p", "ops-step__call");
  p.append(el("span", "ops-step__tool", tool), "(");
  for (const part of input) p.append(part);
  p.append(")");
  return p;
}

/* Chains read with arrows; a list of facts about one thing reads with dots. */
function stepResult(parts, sep) {
  const p = el("p", "ops-step__result");
  parts.forEach((part, i) => {
    p.append(i === 0 ? "→ " : sep || " → ", part);
  });
  return p;
}

function stepCheck(ok, text) {
  const p = el("p", "ops-step__check " + (ok === false ? "is-off" : ok ? "is-ok" : "is-note"));
  p.append(el("span", "ops-step__check-label", T.check + ": "), text);
  return p;
}

function traceCatchmentOf(step, result) {
  const rid = step.args && step.args.report_id;
  const report = state.reports.find((r) => r.id === rid);
  const input = [document.createTextNode("report " + reportNumber(rid))];
  const place = report && report.landmark_id ? placeName(report.landmark_id) : "";
  if (place) input.push(document.createTextNode(": " + place));
  /* Agent steps return JSON; the rules trace returns "R-001 -> C-D05-2". */
  const rulesMatch = /->\s*(\S+)/.exec(String(step.result_summary || ""));
  const catchmentId = (result && result.catchment_id) || (rulesMatch && rulesMatch[1] !== "no" ? rulesMatch[1] : null) || (report && report.catchment_id);
  if (!catchmentId) {
    return { input, result: [T.checkUnplaced], ok: null, check: T.noPlace + ", " + T.checkUnplaced, line: null };
  }
  const netStation = catchmentStation(catchmentId);
  const netChain = chainFrom(netStation);
  const chain = (result && Array.isArray(result.drainage_chain)) ? result.drainage_chain : netChain;
  const ok = (!result || !result.station_id || result.station_id === netStation) && sameSet(chain, netChain);
  const parts = [idSpan(catchmentId)];
  chain.forEach((sid, i) => {
    if (i === 0) {
      const s = el("span", null, "drains via ");
      s.appendChild(idSpan(sid));
      parts.push(s);
    } else {
      parts.push(idSpan(sid));
    }
  });
  return {
    input,
    result: parts,
    ok,
    check: ok ? T.checkGraph : T.checkGraphOff,
    line: report && report.lat !== null ? { report, chain } : null,
  };
}

function traceStationStatus(step, result) {
  const sid = step.args && step.args.station_id;
  const parts = [];
  if (result) {
    if (Number.isFinite(result.pumps)) parts.push(num(T.pumps(result.pumps)));
    parts.push(T.statusUnknown);
    return { input: [idSpan(sid)], result: parts, sep: " · ", ok: null, check: T.checkTelemetry };
  }
  const m = /(\d+)\s+of\s+(\d+)/.exec(String(step.result_summary || ""));
  if (m) parts.push(num(T.drains(m[1], m[2])));
  else parts.push(String(step.result_summary || ""));
  const ok = m ? Number(m[1]) / Number(m[2]) >= 0.6 : null;
  return { input: [idSpan(sid)], result: parts, ok, check: ok ? "at least 60% of placed reports" : T.checkTelemetry };
}

function traceUpstream(step, result) {
  const sid = step.args && step.args.station_id;
  let ids = result && Array.isArray(result.upstream_ids) ? result.upstream_ids : null;
  if (!ids) {
    const m = /\[(.*)\]/.exec(String(step.result_summary || ""));
    ids = m ? m[1].split(",").map((s) => s.trim().replace(/^['"]|['"]$/g, "")).filter(Boolean) : [];
  }
  const ok = sameSet(ids, upstreamOf(sid));
  const list = el("span");
  if (ids.length === 0) list.append(T.none);
  ids.forEach((id, i) => {
    if (i > 0) list.append(", ");
    list.append(idSpan(id));
  });
  return { input: [idSpan(sid)], result: [list], ok, check: ok ? T.checkGraph : T.checkGraphOff };
}

function traceSubmit(step, diagnosis) {
  const a = step.args || {};
  const input = [document.createTextNode((T.hypothesis[a.hypothesis] || String(a.hypothesis || "")).toLowerCase())];
  if (a.station_id) input.push(document.createTextNode(", "), idSpan(a.station_id));
  if (Number.isFinite(a.confidence)) {
    /* The step records the agent's raw claim; the stamp is min(claim, rules). Say so when they differ. */
    const claim = fmtPct(a.confidence);
    const final = diagnosis && Number.isFinite(diagnosis.confidence) ? fmtPct(diagnosis.confidence) : claim;
    input.push(document.createTextNode(", "), num(claim === final ? claim : T.claimed(claim, final)));
  }
  const agreed = diagnosis && diagnosis.method === "agent";
  const stats = throughStats(diagnosis);
  const check = agreed && diagnosis.station_id
    ? T.checkRules(stats.n, stats.located, stats.places.length)
    : agreed ? T.accepted : T.checkRulesOff;
  return { input, result: [agreed ? T.accepted : "overruled"], ok: agreed, check };
}

function traceGetReports() {
  const placed = state.reports.filter((r) => r.lat !== null).length;
  return {
    input: [],
    result: [num(state.reports.length + " reports"), num(placed + " with a place")],
    sep: " · ",
    ok: true,
    check: T.checkPlaced(placed, state.reports.length),
  };
}

function buildStep(step, diagnosis) {
  const result = parseJson(String(step.result_summary || ""));
  switch (step.tool) {
    case "get_reports": return traceGetReports();
    case "catchment_of": return traceCatchmentOf(step, result);
    case "station_status": return traceStationStatus(step, result);
    case "stations_upstream_of": return traceUpstream(step, result);
    case "submit_diagnosis": return traceSubmit(step, diagnosis);
    case "guardrail": {
      const rejected = step.args && step.args.rejected_station;
      return { input: [], result: [T.guardrailResult(rejected || "a station")], ok: false, check: T.checkRulesOff };
    }
    default:
      return { input: [], result: [String(step.result_summary || "")], ok: null, check: "not checked" };
  }
}

function renderStep(step, built) {
  const li = el("li", "ops-step");
  li.append(
    stepCall(String(step.tool), ...built.input),
    stepResult(built.result, built.sep),
    stepCheck(built.ok, built.check),
  );
  return li;
}

/* ---------- map overlays ---------- */

function drawTraceLine(line, animate) {
  if (!state.layers || !line) return;
  const pts = [[line.report.lat, line.report.lon]];
  for (const sid of line.chain) {
    const s = state.stations.get(sid);
    if (s && Number.isFinite(s.lat)) pts.push([s.lat, s.lon]);
  }
  if (pts.length < 2) return;
  const poly = window.L.polyline(pts, {
    color: "#111111",
    weight: 1.5,
    opacity: 0.85,
    interactive: false,
    className: "ops-trace-line",
  }).addTo(state.layers.lines);
  const path = poly.getElement && poly.getElement();
  if (!animate || !path || reducedMotion() || typeof path.getTotalLength !== "function") return;
  const len = path.getTotalLength();
  path.style.strokeDasharray = String(len);
  path.style.strokeDashoffset = String(len);
  path.getBoundingClientRect();
  path.classList.add("is-drawing");
  path.style.strokeDashoffset = "0";
  /* Leaflet rewrites the path on zoom; drop the dash once drawn. */
  window.setTimeout(() => {
    path.style.strokeDasharray = "";
    path.style.strokeDashoffset = "";
    path.classList.remove("is-drawing");
  }, 400);
}

function markFault(stationId) {
  if (!state.wb || !stationId) return;
  const pct = state.capacity.get(stationId);
  if (typeof state.wb.setFault === "function") state.wb.setFault(stationId, pct === undefined ? undefined : { capacityPct: pct });
  /* fallback: pre-P2 workbench has no setFault, so pulse the station instead. */
  else state.wb.pulse({ stations: [stationId] }, 2400);
}

/* Max reported depth band per affected catchment; reports with no stated depth add no fill. */
function reportedDepths(diagnosis, reports) {
  const affected = new Set((diagnosis && diagnosis.affected_catchments) || []);
  const out = {};
  for (const r of reports) {
    if (!r.catchment_id || !affected.has(r.catchment_id) || !BAND_DEPTH_M[r.severity]) continue;
    out[r.catchment_id] = Math.max(out[r.catchment_id] || 0, BAND_DEPTH_M[r.severity]);
  }
  return out;
}

/* Water rises band by band: band k caps every catchment at the k-th depth. */
function floodUpTo(depths, bandIndex) {
  if (!state.wb) return;
  const cap = BAND_DEPTH_M[SEVERITIES[bandIndex]];
  const capped = {};
  for (const [id, d] of Object.entries(depths)) capped[id] = Math.min(d, cap);
  state.wb.setFlood({ depthByCatchment: capped }, { source: "reported" });
}

function showTrucks(assignments) {
  if (!state.layers) return;
  state.layers.trucks.clearLayers();
  for (const a of assignments || []) {
    if (!Number.isFinite(a.lat) || !Number.isFinite(a.lon)) continue;
    const icon = window.L.divIcon({ className: "", html: "", iconSize: null });
    const marker = window.L.marker([a.lat, a.lon], {
      icon,
      keyboard: false,
      interactive: false,
      title: placeName(a.location_id),
    }).addTo(state.layers.trucks);
    const node = marker.getElement();
    if (node) node.replaceChildren(el("span", "ops-truck", T.trucks(a.trucks)));
  }
}

function clearMap() {
  if (!state.wb) return;
  state.wb.setFlood(null);
  state.wb.setReports([]);
  if (typeof state.wb.setFault === "function") state.wb.setFault(null);
  state.layers.lines.clearLayers();
  state.layers.trucks.clearLayers();
}

/* ---------- stamp + plan ---------- */

function keyNumber(value, caption) {
  const cell = el("p", "key-number");
  cell.append(el("span", "key-number__value", value), el("span", "key-number__label", caption));
  return cell;
}

function renderStamp(diagnosis) {
  const slot = $("stamp-slot");
  slot.replaceChildren();
  if (!diagnosis) return;
  const fault = diagnosis.hypothesis === "station_fault" && diagnosis.station_id;
  const stamp = el("article", "stamp " + (fault ? "stamp--fault" : "stamp--ok") + " ops-stamp");
  stamp.dataset.stamped = "true";
  stamp.setAttribute("aria-labelledby", "stamp-title");
  const title = el("h3", "stamp__headline", fault ? stationName(diagnosis.station_id) : T.hypothesis[diagnosis.hypothesis] || String(diagnosis.hypothesis));
  title.id = "stamp-title";
  stamp.appendChild(title);
  const row = el("div", "key-row ops-keys");
  const confCaption = diagnosis.method === "agent" ? T.stampConfidence : T.stampConfidenceRules;
  row.appendChild(keyNumber(fmtPct(diagnosis.confidence), confCaption));
  if (fault) {
    const stats = throughStats(diagnosis);
    row.appendChild(keyNumber(stats.n + "/" + stats.located, T.stampThrough));
    row.appendChild(keyNumber(String(stats.places.length), T.stampPlaces));
  }
  stamp.appendChild(row);
  if (diagnosis.summary_en) stamp.appendChild(el("p", "stamp__detail", diagnosis.summary_en));
  if (typeof diagnosis.summary_ar === "string" && diagnosis.summary_ar.trim()) {
    const details = el("details", "ops-ar");
    details.appendChild(el("summary", null, T.arOriginal));
    const p = el("p", "ops-ar__text", diagnosis.summary_ar.trim());
    p.lang = "ar";
    p.dir = "rtl";
    details.appendChild(p);
    stamp.appendChild(details);
  }
  slot.appendChild(stamp);
}

function chip(provenance, label) {
  const known = ["sourced", "derived", "assumed", "calibrated", "reconstructed"];
  const key = known.includes(provenance) ? provenance : "assumed";
  return el("span", "chip chip--" + key, label || key[0].toUpperCase() + key.slice(1));
}

/* One chip for the place column; a mixed column says so ("Sourced, 1 assumed")
 * and takes the colour of its weakest member. */
function placeColumnChip(rows) {
  const counts = new Map();
  for (const a of rows) {
    const p = (state.landmarks.get(a.location_id) || {}).provenance || "assumed";
    counts.set(p, (counts.get(p) || 0) + 1);
  }
  const ranked = [...counts].sort((x, y) => y[1] - x[1]);
  const label = ranked
    .map(([p, n], i) => (i === 0 ? p[0].toUpperCase() + p.slice(1) : n + " " + p))
    .join(", ");
  const weakest = ["assumed", "reconstructed", "calibrated", "derived", "sourced"].find((p) => counts.has(p));
  return chip(weakest || ranked[0][0], label);
}

function assumption(plan, name) {
  const a = (plan.assumptions || []).find((x) => x.parameter === name);
  return a ? a.value : "?";
}

function renderPlan(diagnosis, plan) {
  const body = $("plan-body");
  body.replaceChildren();
  if (!plan) return;
  if (plan.station_crew) {
    const crew = el("p", "ops-plan__crew", T.planCrew + " ");
    crew.appendChild(el("strong", null, stationName(plan.station_crew)));
    body.appendChild(crew);
  }
  const rows = Array.isArray(plan.truck_assignments) ? plan.truck_assignments : [];
  if (rows.length === 0) {
    body.appendChild(el("p", "caption", T.planNone));
  } else {
    const table = el("table", "ops-table");
    const head = el("tr");
    const headChips = [placeColumnChip(rows), chip("derived"), chip("derived")];
    T.planHead.forEach((h, i) => {
      const th = el("th", null, h + " ");
      th.scope = "col";
      th.appendChild(headChips[i]);
      head.appendChild(th);
    });
    table.appendChild(el("thead")).appendChild(head);
    const tbody = el("tbody");
    for (const a of rows) {
      const tr = el("tr");
      tr.append(el("td", null, placeName(a.location_id)), el("td", "is-num", String(a.trucks)), el("td", "is-num", String(a.priority_score)));
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    body.appendChild(table);
    body.appendChild(el("p", "caption", T.planFormula({
      severity_weight: assumption(plan, "severity_weight"),
      report_weight: assumption(plan, "report_weight"),
      critical_bonus: assumption(plan, "critical_bonus"),
      trucks: plan.trucks_available ?? assumption(plan, "TRUCKS_AVAILABLE"),
    })));
  }
  if (plan.explanation_en) body.appendChild(el("p", "ops-plan__explain", plan.explanation_en));
}

/* ---------- sections, mode, progress ---------- */

function syncSections() {
  const hasReports = state.reports.length > 0;
  $("reports-note").hidden = !state.reports.some((r) => r.provenance === "reconstructed");
  $("trace-section").hidden = $("trace-list").childElementCount === 0;
  $("stamp-section").hidden = $("stamp-slot").childElementCount === 0;
  $("plan-section").hidden = $("plan-body").childElementCount === 0;
  $("problems-section").hidden = $("problems-list").childElementCount === 0;
  $("ops-empty").hidden = hasReports;
}

function setMode(method) {
  const badge = $("mode-badge");
  let label = T.modeLive;
  let title = T.modeLiveTitle;
  if (method === "rules") {
    label = T.modeRules;
    title = T.modeRulesTitle;
  } else if (settings.get("demoMode")) {
    label = T.modeScripted;
    title = T.modeScriptedTitle;
  }
  badge.textContent = label;
  badge.title = title;
}

function setRunning(running, sub, frac) {
  const btn = $("replay-btn");
  btn.disabled = running;
  btn.setAttribute("aria-busy", running ? "true" : "false");
  $("replay-label").textContent = running ? T.running : document.body.dataset.replayDone ? T.runAgain : T.run;
  const bar = $("replay-progress");
  bar.hidden = !running;
  const pct = Math.round(Math.max(0, Math.min(1, frac || 0)) * 100);
  $("replay-step").textContent = sub || "";
  $("replay-pct").textContent = pct + "%";
  bar.setAttribute("aria-valuenow", String(pct));
  bar.style.setProperty("--progress", String(pct / 100));
}

function reveal(node, block, instant) {
  if (!node) return;
  node.scrollIntoView({ block: block || "nearest", behavior: instant || reducedMotion() ? "auto" : "smooth" });
}

function resetMargin() {
  state.token += 1;
  for (const id of state.timers) window.clearTimeout(id);
  state.timers = [];
  state.reports = [];
  $("reports-feed").replaceChildren();
  $("trace-list").replaceChildren();
  $("stamp-slot").replaceChildren();
  $("plan-body").replaceChildren();
  clearProblems();
  state.last = null;
  $("replay-error").hidden = true;
  clearMap();
  syncSections();
}

/* ---------- replay choreography (F7) ---------- */

async function runReplay() {
  resetMargin();
  const token = state.token;
  document.body.dataset.replayDone = "";
  setRunning(true, T.phaseReports(0, 8), 0);
  let payload;
  try {
    const res = await fetch("/api/v1/incidents/replay", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ incident: REPLAY_INCIDENT }),
    });
    if (!res.ok) throw new Error("replay " + res.status);
    payload = await res.json();
  } catch {
    if (token !== state.token) return;
    const box = $("replay-error");
    box.textContent = T.replayError;
    box.hidden = false;
    setRunning(false);
    return;
  }
  if (token !== state.token) return;

  const items = (payload.reports || []).map(toItem).sort((a, b) => a.t_offset_min - b.t_offset_min);
  const diagnosis = payload.diagnosis || null;
  const plan = payload.plan || null;
  const trace = (diagnosis && Array.isArray(diagnosis.trace)) ? diagnosis.trace : [];
  if (diagnosis) setMode(diagnosis.method);

  const lastPin = Math.max(0, ...items.map((r) => r.t_offset_min * PIN_MS_PER_MIN));
  const traceStart = lastPin + TRACE_GAP_MS;
  const faultAt = traceStart + trace.length * STEP_MS + BEAT_MS;
  const floodAt = faultAt + BEAT_MS;
  const stampAt = floodAt + SEVERITIES.length * BEAT_MS;
  const planAt = stampAt + BEAT_MS;
  const total = planAt;

  /* 1. Pins drop at their incident offsets; each report enters the margin with its pin. */
  items.forEach((item, i) => {
    const at = item.t_offset_min * PIN_MS_PER_MIN;
    later(at, () => {
      state.reports = items.slice(0, i + 1);
      const li = renderReport(item);
      $("reports-feed").appendChild(li);
      syncSections();
      reveal(li);
      if (state.wb) state.wb.setReports(state.reports);
      setRunning(true, T.phaseReports(i + 1, items.length), at / total);
    }, token);
  });

  /* 2. The agent's steps appear one by one; each traced report draws its ink line. */
  trace.forEach((step, i) => {
    const at = traceStart + i * STEP_MS;
    later(at, () => {
      const built = buildStep(step, diagnosis);
      const li = renderStep(step, built);
      $("trace-list").appendChild(li);
      syncSections();
      reveal(li);
      drawTraceLine(built.line, true);
      setRunning(true, T.phaseTrace(i + 1, trace.length), at / total);
    }, token);
  });

  /* 3. The shared station turns into the fault. */
  later(faultAt, () => {
    markFault(diagnosis && diagnosis.station_id);
    setRunning(true, T.phaseFault, faultAt / total);
  }, token);

  /* 4. Water fills by reported depth band, shallow to deep. */
  const depths = reportedDepths(diagnosis, items);
  SEVERITIES.forEach((_, band) => {
    later(floodAt + band * BEAT_MS, () => {
      floodUpTo(depths, band);
      setRunning(true, T.phaseFlood, (floodAt + band * BEAT_MS) / total);
    }, token);
  });

  /* 5. The stamp lands, then the plan and trucks. */
  later(stampAt, () => {
    renderStamp(diagnosis);
    syncSections();
    reveal($("stamp-section"));
    setRunning(true, T.phasePlan, stampAt / total);
  }, token);
  later(planAt, () => {
    renderPlan(diagnosis, plan);
    showTrucks(plan && plan.truck_assignments);
    state.last = { diagnosis, plan, payload };
    renderProblems(diagnosis, plan);
    syncSections();
    /* Everything is in, so the margin can scroll the problems to the top. */
    reveal($("problems-section"), "start", true);
    document.body.dataset.replayDone = "1";
    setRunning(false);
  }, token);
}

/* ---------- live report entry: triage, then diagnose with every report ---------- */

function showLiveError(message) {
  const box = $("live-error");
  box.textContent = message;
  box.hidden = !message;
  $("live-input").setAttribute("aria-invalid", message ? "true" : "false");
}

async function postJson(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(url + " " + res.status);
  return res.json();
}

async function submitLive(text) {
  const input = $("live-input");
  const btn = $("live-submit");
  const value = (text !== undefined ? text : input.value).trim();
  if (!value) {
    showLiveError(T.liveEmpty);
    return false;
  }
  btn.disabled = true;
  btn.setAttribute("aria-busy", "true");
  showLiveError("");
  let tri;
  try {
    tri = await postJson("/api/v1/triage", { text: value });
  } catch {
    showLiveError(window.MANSOUB_DEMO?.on ? T.triageDemo : T.triageError);
    btn.disabled = false;
    btn.setAttribute("aria-busy", "false");
    return false;
  }
  const item = { ...toItem({ id: "LIVE-" + (state.liveSeq + 1), text: value, triage: tri }, 0), live: true };
  const next = [...state.reports, item];
  try {
    const diag = await postJson("/api/v1/incidents/diagnose", { reports: next.map((r) => ({ id: r.id, text: r.text })) });
    /* Commit to the screen only once the re-diagnosis succeeds. */
    state.token += 1;
    state.liveSeq += 1;
    state.reports = next;
    applyDiagnosis(diag.diagnosis || null, diag.plan || null);
    input.value = "";
    return true;
  } catch {
    showLiveError(T.diagnoseError);
    return false;
  } finally {
    btn.disabled = false;
    btn.setAttribute("aria-busy", "false");
  }
}

/* Instant render of a full diagnosis (live entry), no choreography. */
function applyDiagnosis(diagnosis, plan) {
  setRunning(false);
  renderReports();
  const list = $("trace-list");
  list.replaceChildren();
  state.layers.lines.clearLayers();
  for (const step of (diagnosis && diagnosis.trace) || []) {
    const built = buildStep(step, diagnosis);
    list.appendChild(renderStep(step, built));
    drawTraceLine(built.line, false);
  }
  if (state.wb) {
    state.wb.setReports(state.reports);
    if (typeof state.wb.setFault === "function") state.wb.setFault(null);
    if (diagnosis && diagnosis.station_id) markFault(diagnosis.station_id);
    state.wb.setFlood({ depthByCatchment: reportedDepths(diagnosis, state.reports) }, { source: "reported" });
  }
  if (diagnosis) setMode(diagnosis.method);
  renderStamp(diagnosis);
  renderPlan(diagnosis, plan);
  showTrucks(plan && plan.truck_assignments);
  state.last = { diagnosis, plan, payload: { incident: REPLAY_INCIDENT, diagnosis, plan } };
  renderProblems(diagnosis, plan);
  syncSections();
  reveal($("problems-section"), "start", true);
}

/* ---------- problems found: derived only from the replay response ---------- */

/* Capacity of a faulted station in the 2 Dec scenario (same preset the Lab loads). Optional. */
async function loadCapacity() {
  try {
    const res = await fetch("/api/v1/lab/presets");
    if (!res.ok) return;
    const body = await res.json();
    const preset = (body.presets || []).find((p) => p.id === "dec2-replay");
    for (const h of (preset && preset.hazards) || []) {
      if (h.type === "station_fault" && h.station_id && Number.isFinite(h.capacity_pct)) {
        state.capacity.set(h.station_id, Math.round(h.capacity_pct));
      }
    }
  } catch {
    /* The fault label simply omits the capacity. */
  }
}

function plural(n, one, many) {
  return n + " " + (n === 1 ? one : many);
}

function stationPoint(id) {
  const s = state.stations.get(id);
  return s && Number.isFinite(s.lat) ? [s.lat, s.lon] : null;
}

function groupPlaces(reports) {
  const byPlace = new Map();
  for (const r of reports) {
    if (!r.landmark_id || r.lat === null) continue;
    const g = byPlace.get(r.landmark_id) || { id: r.landmark_id, lat: r.lat, lon: r.lon, n: 0, sev: "unknown", catchments: new Set() };
    g.n += 1;
    if (SEV_RANK[r.severity] > SEV_RANK[g.sev]) g.sev = r.severity;
    if (r.catchment_id) g.catchments.add(r.catchment_id);
    byPlace.set(r.landmark_id, g);
  }
  return [...byPlace.values()].sort((a, b) => SEV_RANK[b.sev] - SEV_RANK[a.sev] || b.n - a.n);
}

function faultProblems(diagnosis) {
  const sid = diagnosis.station_id;
  const affected = diagnosis.affected_catchments || [];
  if (diagnosis.hypothesis === "station_fault" && sid) {
    const ups = upstreamOf(sid);
    const pct = state.capacity.has(sid) ? state.capacity.get(sid) : null;
    const point = stationPoint(sid);
    return [{
      id: "fault",
      sev: "critical",
      title: T.faultTitle(stationName(sid)),
      detail: T.faultDetail(pct, T.upstream(ups.map((id) => stationName(id).replace(/ lift station/i, "").replace(/^Lift station /i, ""))), affected.length),
      view: { points: point ? [point] : [], catchments: affected, stations: [sid, ...ups] },
    }];
  }
  if (diagnosis.hypothesis === "local_blockage") {
    return [{ id: "blockage", sev: "high", title: T.blockageTitle, detail: T.blockageDetail(affected.length), view: { catchments: affected } }];
  }
  return [{ id: "weak", sev: "medium", title: T.weakTitle, detail: T.weakDetail, view: {} }];
}

function placeProblems(reports) {
  return groupPlaces(reports).map((g) => ({
    id: "place-" + g.id,
    sev: T.rank[g.sev],
    title: placeName(g.id),
    detail: T.placeDetail(T.severity[g.sev], g.n),
    view: { points: [[g.lat, g.lon]], catchments: [...g.catchments] },
  }));
}

/* Placed reports whose drainage chain misses the fault: the fault cannot explain them. */
function offFaultProblem(diagnosis, reports) {
  const sid = diagnosis.station_id;
  if (diagnosis.hypothesis !== "station_fault" || !sid) return [];
  const evidence = diagnosis.evidence || [];
  const off = evidence.filter((ev) => !chainFrom(ev.station_id).includes(sid));
  if (off.length === 0) return [];
  const rows = off.map((ev) => reports.find((r) => r.id === ev.report_id)).filter(Boolean);
  const places = [...new Set(rows.map((r) => (r.landmark_id ? placeName(r.landmark_id) : reportNumber(r.id))))];
  const stations = [...new Set(off.map((ev) => ev.station_id))];
  return [{
    id: "off-fault",
    sev: "medium",
    title: T.offTitle(off.length, evidence.length),
    detail: T.offDetail(places.join(", "), stations.map(stationName).join(", ")),
    view: {
      points: rows.filter((r) => r.lat !== null).map((r) => [r.lat, r.lon]),
      catchments: off.map((ev) => ev.catchment_id).filter(Boolean),
      stations,
    },
  }];
}

function criticalProblems(plan) {
  const km = Number(assumption(plan, "critical_radius_m")) / 1000;
  const rows = (plan.truck_assignments || []).filter((a) => (a.reason_codes || []).includes("critical_within_1km"));
  return rows.map((a) => {
    const own = (state.landmarks.get(a.location_id) || {}).critical === true;
    const place = placeName(a.location_id);
    return {
      id: "critical-" + a.location_id,
      sev: "high",
      title: own ? T.criticalTitle(place) : T.criticalNear(place),
      detail: T.criticalDetail(Number.isFinite(km) ? km : 1, T.trucks(a.trucks)),
      view: { points: [[a.lat, a.lon]] },
    };
  });
}

function unplacedProblem(reports) {
  const loose = reports.filter((r) => r.lat === null);
  if (loose.length === 0) return [];
  const ids = loose.map((r) => T.reportWho(reportNumber(r.id)));
  return [{
    id: "unplaced",
    sev: "medium",
    title: T.unplacedTitle(loose.length, reports.length),
    detail: T.unplacedDetail(ids),
    reportId: loose[0].id,
    view: {},
  }];
}

function trucksProblem(plan) {
  const rows = plan.truck_assignments || [];
  if (rows.length === 0) return [];
  const used = rows.reduce((sum, a) => sum + (Number(a.trucks) || 0), 0);
  const avail = Number(plan.trucks_available ?? assumption(plan, "TRUCKS_AVAILABLE"));
  const top = rows.reduce((best, a) => (a.trucks > best.trucks ? a : best), rows[0]);
  return [{
    id: "trucks",
    sev: "medium",
    title: T.trucksTitle(used, Number.isFinite(avail) ? avail : used),
    detail: T.trucksDetail(rows.length, placeName(top.location_id), T.trucks(top.trucks)),
    view: { points: rows.filter((a) => Number.isFinite(a.lat)).map((a) => [a.lat, a.lon]) },
  }];
}

function telemetryProblem(diagnosis) {
  const sid = diagnosis.station_id;
  const step = (diagnosis.trace || []).find((t) => t.tool === "station_status" && t.args && t.args.station_id === sid);
  if (!sid || !step || !/no telemetry/i.test(String(step.result_summary || ""))) return [];
  const point = stationPoint(sid);
  return [{ id: "telemetry", sev: "low", title: T.telemetryTitle(stationName(sid)), detail: T.telemetryDetail, view: { points: point ? [point] : [], stations: [sid] } }];
}

function buildProblems(diagnosis, plan) {
  if (!diagnosis) return [];
  const all = [
    ...faultProblems(diagnosis),
    ...placeProblems(state.reports),
    ...offFaultProblem(diagnosis, state.reports),
    ...(plan ? criticalProblems(plan) : []),
    ...unplacedProblem(state.reports),
    ...(plan ? trucksProblem(plan) : []),
    ...telemetryProblem(diagnosis),
  ];
  /* Stable sort: worst first, then the order above. */
  return all.map((p, i) => ({ p, i })).sort((a, b) => SEV_ORDER.indexOf(a.p.sev) - SEV_ORDER.indexOf(b.p.sev) || a.i - b.i).map((x) => x.p);
}

function viewBounds(view) {
  const L = window.L;
  let bounds = null;
  const include = (ll) => {
    bounds = bounds ? bounds.extend(ll) : L.latLngBounds([ll, ll]);
  };
  for (const pt of (view && view.points) || []) include(pt);
  for (const id of (view && view.catchments) || []) {
    const feature = state.catchGeo.get(id);
    const b = feature ? L.geoJSON(feature).getBounds() : null;
    if (b && b.isValid()) {
      include(b.getSouthWest());
      include(b.getNorthEast());
    }
  }
  for (const id of (view && view.stations) || []) {
    const pt = stationPoint(id);
    if (pt) include(pt);
  }
  return bounds;
}

function flyToView(view, maxZoom) {
  const bounds = state.wb && viewBounds(view);
  if (!bounds || !bounds.isValid()) return false;
  const opts = { padding: [56, 56], maxZoom: maxZoom || FOCUS_ZOOM };
  const map = state.wb.map;
  if (reducedMotion()) map.fitBounds(bounds, opts);
  else map.flyToBounds(bounds, { ...opts, duration: 0.8 });
  return true;
}

function clearSelection() {
  state.selected = null;
  if (state.wb) state.wb.highlight({}, false);
  for (const b of document.querySelectorAll(".ops-problem[aria-pressed='true']")) b.setAttribute("aria-pressed", "false");
}

function clearProblems() {
  clearSelection();
  state.problems = [];
  $("problems-list").replaceChildren();
}

function targetsOf(problem) {
  return { catchments: problem.view.catchments || [], stations: problem.view.stations || [] };
}

function selectProblem(problem, button) {
  clearSelection();
  state.selected = problem.id;
  button.setAttribute("aria-pressed", "true");
  if (problem.reportId) {
    reveal($("report-" + problem.reportId), "center");
    return;
  }
  if (!state.wb) return;
  state.wb.highlight(targetsOf(problem), true);
  flyToView(problem.view, problem.view.catchments && problem.view.catchments.length > 1 ? 14 : FOCUS_ZOOM);
  if (typeof state.wb.pulse === "function") state.wb.pulse(targetsOf(problem), 1800);
  const mapEl = $("ops-workbench");
  if (window.matchMedia("(max-width: 899.98px)").matches && mapEl) mapEl.scrollIntoView({ block: "nearest" });
}

function renderProblem(problem) {
  const li = el("li", "ops-problem-item");
  const btn = el("button", "ops-problem ops-problem--" + problem.sev);
  btn.type = "button";
  btn.setAttribute("aria-pressed", "false");
  const sev = el("span", "ops-problem__sev", T.sevLabel[problem.sev]);
  const body = el("span", "ops-problem__body");
  body.append(el("span", "ops-problem__title", problem.title), el("span", "ops-problem__detail", problem.detail));
  const go = el("span", "ops-problem__go", problem.reportId ? T.showReport : T.showMap);
  go.setAttribute("aria-hidden", "true");
  btn.append(sev, body, go);
  btn.addEventListener("click", () => selectProblem(problem, btn));
  const hover = (on) => {
    if (state.wb && state.selected !== problem.id && !problem.reportId) state.wb.highlight(targetsOf(problem), on);
  };
  btn.addEventListener("pointerenter", () => hover(true));
  btn.addEventListener("pointerleave", () => hover(false));
  btn.addEventListener("focus", () => hover(true));
  btn.addEventListener("blur", () => hover(false));
  li.appendChild(btn);
  return li;
}

function renderProblems(diagnosis, plan) {
  clearProblems();
  state.problems = buildProblems(diagnosis, plan);
  $("problems-list").replaceChildren(...state.problems.map(renderProblem));
  $("problems-count").textContent = state.problems.length ? "· " + state.problems.length : "";
  $("problems-lede").textContent = state.problems.length ? T.problemsLede(state.problems.length) : "";
}

/* ---------- action toolbar: zoom, copy, download, print ---------- */

function showToast(message, ok) {
  const box = $("ops-toast");
  box.textContent = message;
  box.classList.toggle("notice--ok", ok !== false);
  box.classList.toggle("notice--fault", ok === false);
  box.hidden = false;
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => {
    box.hidden = true;
  }, TOAST_MS);
}

function summaryParagraph() {
  const last = state.last;
  if (!last || !last.diagnosis) return "";
  const { diagnosis, plan } = last;
  const parts = [BRAND.name + " incident summary, New Cairo, " + REPLAY_INCIDENT + "."];
  if (diagnosis.summary_en) parts.push(diagnosis.summary_en);
  if (state.problems.length) {
    parts.push("Problems found (" + state.problems.length + "): " + state.problems.map((p) => p.title + " (" + p.detail + ")").join("; ") + ".");
  }
  if (plan && plan.explanation_en) parts.push(plan.explanation_en);
  const rows = (plan && plan.truck_assignments) || [];
  if (rows.length) parts.push("Trucks: " + rows.map((a) => placeName(a.location_id) + " " + a.trucks).join(", ") + ".");
  return parts.join(" ");
}

function traceLines() {
  return [...$("trace-list").children].map((li, i) => {
    const text = (sel) => (li.querySelector(sel) ? li.querySelector(sel).textContent : "");
    return (i + 1) + ". " + text(".ops-step__call") + " " + text(".ops-step__result") + " [" + text(".ops-step__check") + "]";
  });
}

function reportMarkdown() {
  const { diagnosis, plan } = state.last;
  const lines = ["# " + BRAND.name + " incident report: New Cairo, " + REPLAY_INCIDENT, ""];
  lines.push(
    "## Diagnosis", "", (diagnosis.summary_en || "") + " Confidence " + fmtPct(diagnosis.confidence) + ", method: " + diagnosis.method + ".", "",
    "## Problems found (" + state.problems.length + ")", "",
  );
  for (const p of state.problems) lines.push("- **" + T.sevLabel[p.sev] + ": " + p.title + "** " + p.detail);
  lines.push("", "## Reports", "");
  for (const r of state.reports) lines.push("- " + T.reportWho(reportNumber(r.id)) + " (" + T.severity[r.severity] + (r.landmark_id ? ", " + placeName(r.landmark_id) : ", not placed") + "): " + r.text);
  lines.push("", "## Agent trace", "", ...traceLines(), "", "## Plan", "");
  if (plan && plan.explanation_en) lines.push(plan.explanation_en, "");
  for (const a of (plan && plan.truck_assignments) || []) lines.push("- " + placeName(a.location_id) + ": " + T.trucks(a.trucks) + ", priority " + a.priority_score);
  lines.push("", "Network is synthetic (OpenStreetMap streets, Copernicus GLO-30 terrain), not the city's sewer map.");
  return lines.join("\n") + "\n";
}

function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = el("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  showToast(T.downloaded(name), true);
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = el("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    let ok;
    try {
      ok = document.execCommand("copy");
    } catch {
      ok = false;
    }
    area.remove();
    return ok;
  }
}

function onToolClick(ev) {
  const btn = ev.target.closest("[data-action]");
  if (!btn || !state.last) return;
  const fault = state.problems.find((p) => p.id === "fault");
  switch (btn.dataset.action) {
    case "zoom-fault": {
      const sid = state.last.diagnosis && state.last.diagnosis.station_id;
      const pt = sid && stationPoint(sid);
      if (!pt) return showToast("No fault station to zoom to.", false);
      clearSelection();
      if (fault) state.wb.highlight(targetsOf(fault), true);
      flyToView({ points: [pt] }, 14);
      return;
    }
    case "show-all": {
      clearSelection();
      const view = { points: [], catchments: [], stations: [] };
      for (const p of state.problems) {
        view.points.push(...(p.view.points || []));
        view.catchments.push(...(p.view.catchments || []));
        view.stations.push(...(p.view.stations || []));
      }
      flyToView(view, 14);
      return;
    }
    case "copy":
      copyText(summaryParagraph()).then((ok) => showToast(ok ? T.copied : T.copyFailed, ok));
      return;
    case "download-md":
      download("mansoub-incident-" + REPLAY_INCIDENT + ".md", reportMarkdown(), "text/markdown;charset=utf-8");
      return;
    case "download-json":
      download("mansoub-incident-" + REPLAY_INCIDENT + ".json", JSON.stringify({ ...state.last.payload, problems: state.problems.map(({ id, sev, title, detail }) => ({ id, severity: sev, title, detail })) }, null, 2), "application/json");
      return;
    case "print":
      window.print();
      return;
    default:
  }
}

/* ---------- evidence drawer (F37) ---------- */

function renderEval(payload) {
  const body = $("eval-body");
  body.replaceChildren();
  if (!payload) {
    body.appendChild(el("p", "caption", T.evalNone));
    return;
  }
  const n = payload.n_scored;
  if (!Number.isFinite(n) || n < 20) {
    body.appendChild(el("p", "caption", T.evalSmall(Number.isFinite(n) ? n : 0)));
    return;
  }
  const rules = payload.rules || {};
  const llm = payload.llm || {};
  const llmOk = llm.status === "ok";
  body.appendChild(el("p", "ops-eval__intro", T.evalIntro(n, String(payload.labelled_by || "two labellers"))));
  const table = el("table", "ops-table");
  const head = el("tr");
  for (const h of T.evalHead) {
    const th = el("th", null, h);
    th.scope = "col";
    head.appendChild(th);
  }
  table.appendChild(el("thead")).appendChild(head);
  const tbody = el("tbody");
  for (const [label, key] of [[T.evalPlace, "location_exact_accuracy"], [T.evalDepth, "severity_accuracy"]]) {
    const tr = el("tr");
    tr.append(
      el("td", null, label),
      el("td", "is-num", llmOk ? fmtPct(llm[key]) : T.evalAgentOff),
      el("td", "is-num", fmtPct(rules[key])),
    );
    tbody.appendChild(tr);
  }
  table.appendChild(tbody);
  body.appendChild(table);
  const ag = payload.agreement || {};
  const trueCounts = (rules.per_class_counts && rules.per_class_counts.true) || {};
  const oneClass = Object.values(trueCounts).filter((v) => v > 0).length <= 1;
  const kappa = el("p", "caption", T.evalKappa(fmtKappa(ag.place_kappa), fmtKappa(ag.severity_kappa)) +
    (oneClass && ag.severity_kappa === 0 ? T.evalKappaOneClass : ""));
  body.appendChild(kappa);
}

async function loadEval() {
  try {
    const res = await fetch("/api/v1/eval/latest");
    if (res.status === 404) return renderEval(null);
    if (res.ok) renderEval(await res.json());
  } catch {
    /* The drawer stays empty; the replay still works. */
  }
}

/* ---------- boot ---------- */

function features(value) {
  if (Array.isArray(value)) return value;
  return value && Array.isArray(value.features) ? value.features : [];
}

function indexNetwork(network) {
  for (const f of features(network.stations)) {
    const p = f.properties || {};
    const c = (f.geometry && f.geometry.coordinates) || [];
    if (p.id) state.stations.set(p.id, { ...p, lat: c[1], lon: c[0] });
  }
  for (const f of features(network.catchments)) {
    const p = f.properties || {};
    if (p.id) {
      state.catchments.set(p.id, p);
      state.catchGeo.set(p.id, f);
    }
  }
  for (const f of features(network.landmarks)) {
    const p = f.properties || {};
    if (p.id) state.landmarks.set(p.id, p);
  }
}

async function loadNetwork() {
  const box = $("map-error");
  try {
    const res = await fetch("/api/v1/network");
    if (!res.ok) throw new Error("network " + res.status);
    const network = await res.json();
    indexNetwork(network);
    const mount = $("ops-workbench");
    state.wb = createWorkbench(mount, { page: "ops", network });
    state.layers = {
      lines: window.L.layerGroup().addTo(state.wb.map),
      trucks: window.L.layerGroup().addTo(state.wb.map),
    };
    const bounds = window.L.geoJSON(network.catchments).getBounds();
    if (bounds.isValid()) state.wb.map.fitBounds(bounds, { padding: [16, 16] });
    /* First viewport is the sheet, not the workbench panel: start it closed. */
    const toggle = mount.querySelector(".mwb-drawer-toggle");
    if (toggle && toggle.getAttribute("aria-expanded") === "true") toggle.click();
    box.hidden = true;
  } catch {
    box.textContent = T.networkError;
    box.hidden = false;
  }
}

async function main() {
  mountShell({ page: "ops" });
  setMode(null);
  $("replay-btn").addEventListener("click", runReplay);
  $("live-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitLive();
  });
  $("live-input").addEventListener("input", () => {
    if (!$("live-error").hidden) showLiveError("");
  });
  $("problems-section").addEventListener("click", onToolClick);
  loadEval();
  loadCapacity();
  await loadNetwork();
  if (new URLSearchParams(window.location.search).get("autoplay") === "1") runReplay();
}

/* Test hook for headless verification. */
window.__mansoub = { submit: submitLive, replay: runReplay };

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", main);
} else {
  main();
}
