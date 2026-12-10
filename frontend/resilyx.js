import { mountShell } from "/static/shared/shell.js";

mountShell({ page: "resilyx" });

const API = "/api/v1/resilyx";
const MISSING = "Unavailable";
const SVG_NS = "http://www.w3.org/2000/svg";
const numberFormat = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
const STATES = {
  ONLINE: "Online", DEGRADED: "Degraded", BACKUP: "On backup",
  OFFLINE: "Offline", REPAIRING: "Repairing",
};
const SECTORS = {
  ENERGY: "Energy", WATER: "Water", HEALTH: "Health",
  TRANSPORT: "Transport", COMMUNICATIONS: "Communications",
};
const DATA_CLASSES = {
  verified: "Verified", derived: "Derived", estimated: "Estimated",
  synthetic: "Synthetic", unknown: "Unknown",
};
const PLAN_NAMES = {
  B1: "Direct priority", B2: "Deterministic optimization",
  B3: "Optimization under uncertainty", B4: "Single agent",
  M: "Multi-agent proposal", M1: "Multi-agent proposal", MULTI_AGENT: "Multi-agent proposal",
};
const ROLE_NAMES = {
  infrastructure: "Infrastructure", hazard: "Hazard", public_impact: "Public Impact",
  logistics: "Logistics", finance: "Finance", commander: "Commander",
};
const FIELD_NAMES = {
  scenario_id: "Scenario", severity: "Heatwave severity", seed: "Simulation seed",
  horizon_minutes: "Horizon", budget: "Budget", crews: "Repair crews", backup_profile: "Backup power",
};
const PHASE_NAMES = {
  analyze: "Analysis", analysis: "Analysis", propose: "Proposal", proposal: "Proposal",
  validate: "Validation", validation: "Validation", test: "Test", object: "Objection",
  objection: "Objection", revise: "Revision", revision: "Revision", select: "Selection",
  selection: "Selection", decision: "Decision",
};
const SOURCE_MODES = { fallback: "Fallback rules", deterministic: "Deterministic rules", cache: "Recorded response", llm: "Language model" };
const EVENT_NAMES = {
  hazard: "Direct disruption", disruption: "Direct disruption", direct_disruption: "Direct disruption",
  heat_stress_outage: "Direct heat-stress outage", dependency_lost: "Required service lost",
  dependency_degraded: "Required service degraded", backup_started: "Backup power started",
  backup_expired: "Backup power exhausted", repair_started: "Repair started",
  repair_completed: "Repair completed", service_restored: "Service restored",
};
const PLAN_REASONS = {
  NO_CREWS: "No crews available", INSUFFICIENT_BUDGET: "Insufficient budget",
  NO_COMPATIBLE_CREW_AND_TIME_WINDOW: "No compatible crew within access and time window",
  NO_SCHEDULE_SATISFIES_CONSTRAINTS: "No schedule satisfies the constraints",
  TOOL_CALL_BUDGET_EXHAUSTED: "Tool call budget exhausted",
};

const form = document.getElementById("scenario-form");
const inputs = document.getElementById("scenario-fields");
const runButton = document.getElementById("run-button");
const selector = document.getElementById("scenario-select");
const statusLine = document.getElementById("run-status");
const errorLine = document.getElementById("run-error");
const retry = document.getElementById("reload-scenarios");
const gridSvg = document.getElementById("plate-grid");
const edgesSvg = document.getElementById("plate-edges");
const markers = document.getElementById("map-markers");
const inspector = document.getElementById("asset-inspector");
const slider = document.getElementById("time-slider");
const traceMode = document.getElementById("trace-mode");
const timelineList = document.getElementById("timeline-list");
const agentList = document.getElementById("agent-list");
const results = document.getElementById("run-summary");

let scenarios = [];
let scenario;
let run;
let assetId;
let events = [];
let markerButtons = new Map();

function node(tag, value, className) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = value;
  if (className) element.className = className;
  return element;
}

function svgNode(tag, attrs) {
  const element = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs ?? {})) {
    element.setAttribute(key, String(value));
  }
  return element;
}

function number(value) {
  return typeof value === "number" && Number.isFinite(value) ? numberFormat.format(value) : MISSING;
}

/* Plain integers (seed, minutes, counts): never group with separators (F41). */
function count(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return MISSING;
  return Number.isInteger(value) ? String(value) : numberFormat.format(value);
}

function label(value, labels) {
  return labels[value] ?? labels[String(value).toLowerCase()] ?? value ?? MISSING;
}

function metadata(container, pairs) {
  container.replaceChildren(...pairs.map(([title, value]) => {
    const row = node("div");
    const dt = document.createElement("dt");
    dt.textContent = title;
    const dd = document.createElement("dd");
    dd.textContent = value ?? MISSING;
    row.append(dt, dd);
    return row;
  }));
}

function sourceText(source) {
  if (typeof source === "string") return source;
  return source?.label ?? source?.title ?? source?.description ?? source?.id ?? MISSING;
}

function showError(message) {
  errorLine.textContent = message ?? "";
  errorLine.hidden = !message;
}

function setStatus(message) {
  statusLine.textContent = message;
}

function setBusy(busy) {
  inputs.disabled = busy;
  runButton.disabled = busy;
  runButton.setAttribute("aria-busy", String(busy));
}

async function api(path, options) {
  const response = await fetch(`${API}${path}`, options);
  const payload = await response.json();
  if (response.ok) return payload;
  if (Array.isArray(payload.detail)) {
    const fields = payload.detail.map((item) => item.loc?.at(-1)).filter(Boolean).map((field) => label(field, FIELD_NAMES)).join(", ");
    throw new Error(fields ? `Review the values in these fields and re-run: ${fields}` : "Review the scenario settings and re-run.");
  }
  throw new Error(response.status === 404 ? "The requested scenario is unavailable." : "Request failed. Please try again.");
}

function selectedAsset(id) {
  return scenario?.assets.find((asset) => asset.id === id);
}

function assetName(id) {
  const asset = selectedAsset(id);
  return asset?.label ?? id ?? MISSING;
}

function scenarioName(value) {
  return value.label ?? value.title ?? value.scenario_id;
}

function drawGrid() {
  gridSvg.replaceChildren();
  for (let x = 10; x < 100; x += 10) {
    gridSvg.append(svgNode("line", {
      x1: x, y1: 0, x2: x, y2: 100,
      stroke: "#C3302A", "stroke-opacity": 0.18, "stroke-width": 0.25,
      "vector-effect": "non-scaling-stroke",
    }));
  }
  for (let y = 10; y < 100; y += 10) {
    gridSvg.append(svgNode("line", {
      x1: 0, y1: y, x2: 100, y2: y,
      stroke: "#C3302A", "stroke-opacity": 0.18, "stroke-width": 0.25,
      "vector-effect": "non-scaling-stroke",
    }));
  }
  gridSvg.append(svgNode("rect", {
    x: 4, y: 4, width: 92, height: 92, fill: "none",
    stroke: "#9A5B2E", "stroke-width": 1.5, "vector-effect": "non-scaling-stroke",
  }));
}

function drawEdges() {
  edgesSvg.replaceChildren();
  if (!scenario) return;
  const defs = svgNode("defs", {});
  const arrow = svgNode("marker", {
    id: "rx-arrow", viewBox: "0 0 10 10", refX: 8, refY: 5,
    markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse",
  });
  arrow.append(svgNode("path", { d: "M 0 1 L 9 5 L 0 9 z", fill: "#111111" }));
  defs.append(arrow);
  edgesSvg.append(defs);

  const pos = new Map((scenario.assets ?? []).map((asset) => [asset.id, asset.position]));
  const line = (fromId, toId, access) => {
    const origin = pos.get(fromId);
    const end = pos.get(toId);
    if (!origin || !end) return;
    const highlighted = fromId === assetId || toId === assetId;
    const attrs = {
      x1: origin.x, y1: origin.y, x2: end.x, y2: end.y,
      fill: "none",
      stroke: access ? "#7A441D" : "#111111",
      "stroke-width": highlighted ? 2.4 : 1.4,
      "vector-effect": "non-scaling-stroke",
    };
    if (access) {
      attrs["stroke-dasharray"] = "5 4";
    } else {
      attrs["marker-end"] = "url(#rx-arrow)";
    }
    if (highlighted) attrs.opacity = 1;
    else attrs.opacity = 0.75;
    edgesSvg.append(svgNode("line", attrs));
  };
  for (const path of scenario.access_paths ?? []) line(path.from_asset_id, path.to_asset_id, true);
  for (const edge of scenario.dependencies ?? []) line(edge.supplier_id, edge.consumer_id, false);
}

function renderScenario() {
  scenario = scenarios.find((entry) => entry.scenario_id === selector.value);
  if (!scenario) return;
  run = undefined;
  assetId = undefined;
  events = [];
  for (const [name, value] of Object.entries(scenario.defaults)) {
    const field = form.elements.namedItem(name);
    if (field) field.value = value;
  }
  for (const [name, bounds] of Object.entries(scenario.limits)) {
    const field = form.elements.namedItem(name);
    if (field?.type !== "number") continue;
    const [min, max] = bounds;
    field.min = min;
    field.max = max;
  }
  document.getElementById("scenario-description").textContent = scenario.description ?? scenario.region ?? "";
  document.getElementById("plate-source-line").textContent = `Source: ${sourceText(scenario.source)} · dataset ${scenario.dataset_version ?? MISSING}`;
  metadata(document.getElementById("scenario-metadata"), [
    ["Region", scenario.region], ["Scenario ID", scenario.scenario_id],
    ["Dataset version", scenario.dataset_version],
  ]);
  metadata(document.getElementById("scenario-title-meta"), [
    ["Region", scenario.region], ["Dataset", scenario.dataset_version],
    ["Facilities", count(scenario.assets?.length)],
  ]);
  markerButtons = new Map(scenario.assets.map((asset) => {
    const button = node("button", undefined, "plate-marker");
    button.type = "button";
    button.dataset.assetId = asset.id;
    button.dataset.sector = asset.sector;
    button.style.setProperty("--x", `${asset.position.x}%`);
    button.style.setProperty("--y", `${asset.position.y}%`);
    const sectorLabel = label(asset.sector, SECTORS);
    const parts = [
      node("span", assetName(asset.id), "plate-marker-name"),
      node("span", sectorLabel, "plate-marker-state"),
    ];
    if (assetName(asset.id).toLowerCase() !== sectorLabel.toLowerCase()) {
      parts.push(node("span", sectorLabel, "plate-marker-tag"));
    }
    button.append(...parts);
    button.setAttribute("aria-label", `${assetName(asset.id)}, ${label(asset.sector, SECTORS)}`);
    button.addEventListener("click", () => {
      assetId = asset.id;
      refreshMap();
    });
    return [asset.id, button];
  }));
  markers.replaceChildren(...markerButtons.values());
  drawGrid();
  drawEdges();
  renderRun();
  setStatus("Scenario ready to run.");
}

async function loadScenarios() {
  setBusy(true);
  retry.hidden = true;
  showError();
  setStatus("Loading scenario…");
  try {
    ({ scenarios } = await api("/scenarios"));
    if (!scenarios.length) throw new Error("No scenarios are currently available.");
    selector.replaceChildren(...scenarios.map((entry) => new Option(scenarioName(entry), entry.scenario_id)));
    renderScenario();
    setBusy(false);
  } catch {
    setBusy(false);
    inputs.disabled = true;
    runButton.disabled = true;
    setStatus("");
    showError("Could not load scenario data. Please try again.");
    retry.hidden = false;
  }
}

function refreshMap() {
  const minute = Number(slider.value);
  const states = new Map();
  const direct = new Set();
  for (const event of events) {
    if (event.minute > minute) break;
    states.set(event.asset_id, event.state);
    if (!event.dependency_id && !event.cause_event_id && event.state === "OFFLINE") direct.add(event.asset_id);
  }
  for (const [id, button] of markerButtons) {
    const asset = selectedAsset(id);
    const state = run ? states.get(id) ?? "ONLINE" : "";
    button.dataset.state = state;
    button.dataset.direct = String(direct.has(id));
    const stateLabel = state ? label(state, STATES) : label(asset.sector, SECTORS);
    button.querySelector(".plate-marker-state").textContent = stateLabel;
    button.setAttribute("aria-label", `${assetName(id)}, ${stateLabel}`);
    button.setAttribute("aria-pressed", String(id === assetId));
  }
  document.getElementById("minute-label").textContent = count(minute);
  document.getElementById("map-time").textContent = run ? `Minute ${count(minute)}` : "Before run";
  slider.setAttribute("aria-valuetext", `Minute ${count(minute)}`);
  renderInspector(states.get(assetId));
  drawEdges();
}

function renderInspector(state) {
  const asset = selectedAsset(assetId);
  if (!asset) {
    inspector.textContent = "Select a facility on the plate to inspect its state and dependencies.";
    return;
  }
  inspector.replaceChildren();
  const heading = node("div");
  heading.append(node("h3", assetName(asset.id)), node("p", `ID ${asset.id} · ${label(asset.data_class, DATA_CLASSES)}`));
  const details = document.createElement("dl");
  const pairs = [
    ["Sector", label(asset.sector, SECTORS)],
    ["State", run ? label(state ?? "ONLINE", STATES) : "Before run"],
    ["Reference backup (min)", count(asset.backup_minutes)],
    ["Modeled impact weight", number(asset.impact_weight)],
    ["Data source", sourceText(asset.source)],
  ];
  for (const [title, value] of pairs) {
    const dt = document.createElement("dt");
    dt.textContent = title;
    const dd = document.createElement("dd");
    dd.textContent = value ?? MISSING;
    const pair = document.createElement("div");
    pair.append(dt, dd);
    details.append(pair);
  }
  const incoming = scenario.dependencies.filter((edge) => edge.consumer_id === asset.id);
  const outgoing = scenario.dependencies.filter((edge) => edge.supplier_id === asset.id);
  const access = scenario.access_paths.filter((path) => path.from_asset_id === asset.id || path.to_asset_id === asset.id);
  const connectionLabel = (edge, peer) => `${assetName(peer)} · ${label(edge.service, SECTORS)} · ${label(edge.data_class, DATA_CLASSES)} · ${sourceText(edge.source)}`;
  const links = node("div");
  links.append(
    node("p", `Depends on: ${incoming.map((edge) => connectionLabel(edge, edge.supplier_id)).join(", ") || "No incoming dependencies"}`),
    node("p", `Supplies: ${outgoing.map((edge) => connectionLabel(edge, edge.consumer_id)).join(", ") || "No outgoing dependencies"}`),
  );
  if (access.length) {
    const routes = access.map((path) => {
      const peer = path.from_asset_id === asset.id ? path.to_asset_id : path.from_asset_id;
      return `${assetName(peer)} · ${label(path.data_class, DATA_CLASSES)} · ${sourceText(path.source)}`;
    });
    links.append(node("p", `Access routes: ${routes.join(", ")}`));
  }
  inspector.append(heading, details, links);
}

function setMoment(event) {
  assetId = event.asset_id;
  slider.value = event.minute;
  for (const row of timelineList.children) row.dataset.active = String(row.dataset.eventId === event.id);
  refreshMap();
}

function revealEvent(event) {
  setMoment(event);
  const row = Array.from(timelineList.children).find((item) => item.dataset.eventId === event.id);
  row?.querySelector(".rx-entry-minute")?.focus();
}

function eventTitle(event) {
  const title = EVENT_NAMES[event.kind] ?? EVENT_NAMES[String(event.kind).toLowerCase()];
  if (title) return title;
  return event.dependency_id ? "Required service change" : label(event.kind, EVENT_NAMES);
}

function renderTrace() {
  const hasRecovery = Boolean(run?.selection?.timeline?.length);
  document.getElementById("trace-mode-field").hidden = !hasRecovery;
  if (!hasRecovery) traceMode.value = "baseline";
  events = traceMode.value === "recovery" && hasRecovery ? run.selection.timeline : run?.timeline ?? [];
  const empty = document.getElementById("timeline-empty");
  empty.hidden = events.length > 0;
  empty.textContent = run ? "The model recorded no state changes in this run." : "Run the simulation to view events.";
  const eventsById = new Map(events.map((event) => [event.id, event]));
  timelineList.replaceChildren(...events.map((event) => {
    const row = node("li");
    row.className = "margin-entry rx-event";
    row.dataset.eventId = event.id;
    const time = node("button", `Min ${count(event.minute)}`, "rx-entry-minute");
    time.type = "button";
    time.setAttribute("aria-label", `${time.textContent} · ${assetName(event.asset_id)} · ${eventTitle(event)}`);
    time.addEventListener("click", () => setMoment(event));
    const content = node("div", undefined, "margin-content");
    const head = node("div", undefined, "margin-head");
    const name = node("strong", assetName(event.asset_id));
    const transition = node("span", `${label(event.previous_state, STATES)} → ${label(event.state, STATES)}`, "margin-meta");
    head.append(name, transition);
    const facts = node("p", `${eventTitle(event)} · ${label(event.data_class, DATA_CLASSES)}`, "rx-entry-detail");
    if (event.backup_minutes !== null && event.backup_minutes !== undefined) {
      facts.append(` · ${count(event.backup_minutes)} min backup`);
    }
    const dependency = scenario.dependencies.find((edge) => edge.id === event.dependency_id);
    if (dependency) facts.append(` · ${label(dependency.service, SECTORS)} from ${assetName(dependency.supplier_id)}`);
    const cause = eventsById.get(event.cause_event_id);
    if (cause) {
      const link = node("button", `Cause: ${assetName(cause.asset_id)}`, "rx-evidence-link");
      link.type = "button";
      link.addEventListener("click", () => revealEvent(cause));
      facts.append(link);
    }
    content.append(head, facts);
    row.append(time, content);
    return row;
  }));
  document.getElementById("map-controls").hidden = !run;
  slider.max = run?.input.horizon_minutes ?? 0;
  if (events.length) setMoment(events[0]);
  else {
    slider.value = 0;
    refreshMap();
  }
}

function renderAgents() {
  const agents = run?.agent_events ?? [];
  const empty = document.getElementById("agents-empty");
  empty.hidden = agents.length > 0;
  empty.textContent = run ? "No agent review entries were recorded for this run." : "Run the simulation to view the review log.";
  agentList.replaceChildren(...agents.map((event) => {
    const row = node("li", undefined, "margin-entry");
    const monogram = node("span", label(event.role, ROLE_NAMES).charAt(0), "margin-monogram");
    monogram.setAttribute("aria-hidden", "true");
    const content = node("div", undefined, "margin-content");
    const head = node("div", undefined, "margin-head");
    head.append(
      node("span", label(event.role, ROLE_NAMES), "margin-role"),
      node("span", `${label(event.phase, PHASE_NAMES)} · ${label(event.source, SOURCE_MODES)}`, "margin-meta"),
    );
    const summary = node("p", event.summary ?? "", "margin-body");
    if (event.strategy_id) {
      summary.append(node("span", ` · ${event.strategy_id}`, "margin-meta"));
    }
    content.append(head, summary);
    if (event.evidence_ids?.length) {
      const source = node("p", undefined, "margin-meta");
      source.append("Evidence ", ...event.evidence_ids.map(evidenceControl));
      content.append(source);
    }
    row.append(monogram, content);
    return row;
  }));
}

function evidenceControl(id) {
  const button = node("button", undefined, "rx-evidence-link");
  button.type = "button";
  button.append(node("span", id));
  button.setAttribute("aria-label", `Show evidence ${id}`);
  button.addEventListener("click", () => {
    const sourceEvent = run.timeline.find((event) => event.id === id);
    const dependency = scenario.dependencies.find((edge) => edge.id === id);
    if (sourceEvent) {
      traceMode.value = "baseline";
      renderTrace();
      revealEvent(sourceEvent);
    } else if (dependency) {
      assetId = dependency.consumer_id;
      refreshMap();
      inspector.focus();
    } else if (run.strategies.some((plan) => plan.strategy === id)) {
      document.getElementById("recovery-title").focus();
    } else {
      document.getElementById("evidence-title").focus();
    }
  });
  return button;
}

/* Strategy rows shown in the comparison. Scripted-mode rows (LLM calls,
 * tokens, planning time) are intentionally absent: the page states
 * "Scripted policies · no LLM calls in this exercise" instead (F42). */
function planRows() {
  const metric = (key) => (plan) => number(plan.metrics?.[key]);
  const heldOut = (key) => (plan) => number(plan.held_out_metrics?.[key]);
  const status = (plan) => (plan.status === "FEASIBLE" ? "Feasible" : "No feasible plan");
  const rows = [
    ["Feasibility", status],
    ["Impact-weighted outage minutes (objective)", metric("weighted_downtime")],
    ["Mean sample outage", metric("mean_downtime")],
    ["Worst-decile sample outage", metric("worst_decile_downtime")],
    ["Held-out mean outage", heldOut("mean_downtime")],
    ["Held-out worst-decile outage", heldOut("worst_decile_downtime")],
    ["Services restored", (plan) => count(plan.metrics?.restored_count)],
    ["Services offline at end", (plan) => count(plan.metrics?.offline_count)],
    ["Cost (model credits)", (plan) => count(plan.metrics?.cost)],
    ["Crew utilization (min)", (plan) => count(plan.metrics?.crew_minutes)],
    ["Constraint violations", (plan) => (Array.isArray(plan.violations) ? count(plan.violations.length) : MISSING)],
  ];
  return rows;
}

/* B2–B4 collapse: when they tie on every displayed outcome, show one column (F42). */
function tieColumns(plans) {
  const rows = planRows();
  const byStrategy = new Map(plans.map((plan) => [plan.strategy, plan]));
  const group = ["B2", "B3", "B4"].map((key) => byStrategy.get(key));
  const comparable = (plan) => rows.map(([, read]) => read(plan)).join(" ‖ ");
  if (group.every(Boolean) && group.map(comparable).every((text) => text === comparable(group[0]))) {
    const merged = { key: "B2–B4", header: "B2–B4 · tie on every outcome", members: group };
    return plans.flatMap((plan) => {
      if (plan.strategy === "B2") return [merged];
      if (plan.strategy === "B3" || plan.strategy === "B4") return [];
      return [{ key: plan.strategy, header: `${plan.strategy} · ${label(plan.strategy, PLAN_NAMES)}`, members: [plan] }];
    });
  }
  return plans.map((plan) => ({
    key: plan.strategy, header: `${plan.strategy} · ${label(plan.strategy, PLAN_NAMES)}`, members: [plan],
  }));
}

function renderPlans() {
  const plans = run?.strategies ?? [];
  const chosen = run?.selection;
  const selected = plans.find((plan) => plan.strategy === chosen?.strategy_id);
  const panel = document.getElementById("plan-selection");
  const actionsPanel = document.getElementById("plan-actions");
  const table = document.getElementById("plan-table");
  document.getElementById("plan-table-wrap").hidden = !plans.length;
  document.getElementById("recovery-empty").hidden = Boolean(chosen);
  panel.hidden = !chosen;
  actionsPanel.hidden = !selected?.plan?.assignments?.length;
  actionsPanel.replaceChildren();
  table.replaceChildren();
  if (!chosen) return;
  const feasible = chosen.status === "FEASIBLE" && selected?.status === "FEASIBLE" && chosen.feasibility?.feasible === true;
  const stamp = node("div", undefined, feasible ? "stamp stamp--ok" : "stamp stamp--fault");
  stamp.dataset.feasible = String(feasible);
  stamp.dataset.stamped = "true";
  stamp.append(
    node("p", feasible ? "Selected schedule" : "No feasible schedule", "section-label"),
    node("p", feasible ? `${selected.strategy} · ${label(selected.strategy, PLAN_NAMES)}` : chosen.reason ?? chosen.status, "stamp__headline"),
    node("p", feasible ? chosen.reason ?? chosen.status : `Status ${chosen.status}`, "stamp__detail"),
    node("p", `Weighted downtime without recovery: ${number(run.baseline_metrics.weighted_downtime)} · services offline at horizon end: ${count(run.baseline_metrics.offline_count)}`, "stamp__foot"),
  );
  panel.replaceChildren(stamp);
  const columns = tieColumns(plans);
  const isSelected = (column) => column.members.includes(selected);
  const head = node("thead");
  const headRow = node("tr");
  const measure = node("th", "Metric");
  measure.scope = "col";
  headRow.append(measure);
  for (const column of columns) {
    const header = node("th");
    header.scope = "col";
    header.dataset.selected = String(isSelected(column));
    header.append(node("span", column.header));
    headRow.append(header);
  }
  head.append(headRow);
  const body = node("tbody");
  for (const [heading, read] of planRows()) {
    const row = node("tr");
    const titleCell = node("th", heading);
    titleCell.scope = "row";
    row.append(titleCell, ...columns.map((column) => {
      const cell = node("td", read(column.members[0]));
      cell.dataset.selected = String(isSelected(column));
      return cell;
    }));
    body.append(row);
  }
  if (plans.some((plan) => plan.reasons?.length)) {
    const row = node("tr");
    const titleCell = node("th", "Infeasibility reason");
    titleCell.scope = "row";
    row.append(titleCell, ...columns.map((column) => {
      const reasons = column.members.flatMap((plan) => plan.reasons ?? []).map((reason) => label(reason, PLAN_REASONS));
      const unique = [...new Set(reasons)];
      const cell = node("td", unique.join(", ") || "—");
      cell.dataset.selected = String(isSelected(column));
      return cell;
    }));
    body.append(row);
  }
  table.replaceChildren(head, body);
  if (selected?.plan?.assignments?.length) {
    const actions = node("ol");
    actions.append(...selected.plan.assignments.map((assignment) => {
      const from = assignment.repair_starts_minute ?? assignment.start_minute;
      const crews = assignment.crew_ids.map((id) => node("span", id));
      const action = node("li", `${assetName(assignment.asset_id ?? assignment.action_id)} · repair from minute ${count(from)} to ${count(assignment.finish_minute)} · crews `);
      crews.forEach((crew, index) => action.append(index ? ", " : "", crew));
      return action;
    }));
    actionsPanel.replaceChildren(node("h3", "Repair sequence in selected plan"), actions);
  }
}

function renderProvenance() {
  if (!scenario) return;
  const manifest = run?.manifest;
  const rows = [
    ["Model classification", label(scenario.data_class, DATA_CLASSES)],
    ["Source", sourceText(scenario.source)],
    ["Dataset version", run?.dataset_version ?? scenario.dataset_version],
    ["Dataset checksum", run?.dataset_sha256 ?? scenario.dataset_sha256],
  ];
  if (manifest) {
    rows.push(["Seed", count(run.seed)], ["Code revision", manifest.code_commit ?? manifest.git_commit],
      ["Run timestamp", manifest.generated_at ?? manifest.timestamp ?? manifest.created_at],
      ["Engine version", manifest.engine_version], ["Simulation version", manifest.simulation_version],
      ["Review mode", label(manifest.llm_mode, SOURCE_MODES)]);
  }
  metadata(document.getElementById("provenance-metadata"), rows);
  const evidence = document.getElementById("provenance-body");
  const explanation = node("p", "Node positions on the plate are schematic, and dependencies, access routes, and capacities are synthetic assumptions rather than real facilities. Unrecorded values appear as Unavailable.");
  evidence.replaceChildren(explanation);
  const assumptions = scenario.assumptions;
  if (Array.isArray(assumptions) && assumptions.length) {
    const items = node("ul");
    items.append(...assumptions.map((item) => node("li", `${sourceText(item)} · ${label(item.data_class, DATA_CLASSES)}`)));
    evidence.append(items);
  }
}

function renderRun() {
  results.hidden = !run;
  document.getElementById("exports").hidden = !run;
  document.getElementById("run-id").textContent = run?.run_id ?? "";
  traceMode.value = "baseline";
  renderTrace();
  renderAgents();
  renderPlans();
  renderProvenance();
}

async function submit(event) {
  event.preventDefault();
  const values = new FormData(form);
  const request = {
    scenario_id: selector.value,
    severity: values.get("severity"),
    seed: Number(values.get("seed")),
    horizon_minutes: Number(values.get("horizon_minutes")),
    budget: Number(values.get("budget")),
    crews: Number(values.get("crews")),
    backup_profile: values.get("backup_profile"),
  };
  setBusy(true);
  showError();
  setStatus("Simulating service disruption and comparing schedules…");
  try {
    run = await api("/runs", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request),
    });
    renderRun();
    setStatus(`Run completed · ${count(run.timeline.length)} events without recovery plan.`);
  } catch (error) {
    setStatus(run ? "Displayed results are from the last completed run." : "");
    showError(error instanceof TypeError ? "Could not reach the server. Please try again." : error.message);
  } finally {
    setBusy(false);
    runButton.focus();
  }
}

function download(filename, content, type = "application/json") {
  const blob = new Blob([typeof content === "string" ? content : JSON.stringify(content, null, 2)], { type });
  const url = URL.createObjectURL(blob);
  const link = node("a");
  link.href = url;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
}

function exportRun(kind) {
  if (!run) return;
  const { run_id, dataset_version, dataset_sha256, seed, scenario_id } = run;
  const identity = { run_id, dataset_version, dataset_sha256, seed, scenario_id };
  const artifact = (name, data) => download(`${name}-${run_id}.json`, { ...identity, ...data });
  if (kind === "timeline") artifact("simulation_trace", { timeline: run.timeline, recovery: run.selection?.timeline });
  else if (kind === "agents") {
    const lines = run.agent_events.map((event) => JSON.stringify({ run_id, ...event })).join("\n");
    download(`agent_events-${run_id}.jsonl`, `${lines}\n`, "application/x-ndjson");
  }
  else if (kind === "plans") artifact("plan_comparison", { input: run.input, strategies: run.strategies, selection: run.selection });
  else if (kind === "provenance") artifact("provenance_report", { manifest: run.manifest, scenario });
  else if (kind === "report") {
    const lines = run.strategies.map((plan) => `- ${plan.strategy} — ${plan.status}`);
    const body = ["# RESILYX Run Summary", "", `- Run ID: ${run_id}`, `- Scenario: ${scenario_id}`,
      `- Dataset: ${dataset_version} (${dataset_sha256})`, `- Seed: ${seed}`,
      `- Events: ${run.timeline.length}`, `- Selection: ${run.selection.reason ?? run.selection.status}`,
      "", "## Recovery Plan Comparison", "", ...lines,
      "", "These results come from a synthetic research simulation based on modeled assumptions.", ""];
    download(`demo_summary-${run_id}.md`, body.join("\n"), "text/markdown;charset=utf-8");
  } else download(`demo_run-${run_id}.json`, run);
}

selector.addEventListener("change", renderScenario);
retry.addEventListener("click", loadScenarios);
form.addEventListener("submit", submit);
form.addEventListener("change", () => {
  if (run) setStatus("Displayed results are from the last completed run. Run simulation to apply changes.");
});
traceMode.addEventListener("change", renderTrace);
slider.addEventListener("input", () => {
  for (const row of timelineList.children) row.dataset.active = "false";
  refreshMap();
});
document.getElementById("download-run").addEventListener("click", () => exportRun("run"));
document.getElementById("exports").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-export]");
  if (button) exportRun(button.dataset.export);
});
new ResizeObserver(() => drawEdges()).observe(markers);
loadScenarios();
if (new URLSearchParams(window.location.search).get("autorun") === "1") {
  const _poll = window.setInterval(() => {
    if (selector.options.length && !run && !runButton.disabled) { window.clearInterval(_poll); runButton.click(); }
  }, 100);
}
