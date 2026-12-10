const API = '/api/v1/resilyx';
const MISSING = 'غير متاح';
const numberFormat = new Intl.NumberFormat('ar-EG', { maximumFractionDigits: 2 });
const STATES = {
  ONLINE: 'يعمل', DEGRADED: 'عمل مخفّض', BACKUP: 'على الاحتياطي',
  OFFLINE: 'متوقف', REPAIRING: 'قيد الإصلاح',
};
const SECTORS = {
  ENERGY: 'الطاقة', WATER: 'المياه', HEALTH: 'الصحة',
  TRANSPORT: 'النقل', COMMUNICATIONS: 'الاتصالات',
};
const DATA_CLASSES = {
  verified: 'موثّق', derived: 'مشتق', estimated: 'تقديري',
  synthetic: 'اصطناعي', unknown: 'غير معروف',
};
const PLAN_NAMES = {
  B1: 'الأولوية المباشرة', B2: 'تحسين على النموذج المتاح',
  B3: 'تحسين تحت عدم اليقين', B4: 'وكيل واحد',
  M: 'مقترح الوكلاء', M1: 'مقترح الوكلاء', MULTI_AGENT: 'مقترح الوكلاء',
};
const ROLE_NAMES = {
  infrastructure: 'البنية التحتية', hazard: 'المخاطر', public_impact: 'الأثر العام',
  logistics: 'اللوجستيات', finance: 'الميزانية', commander: 'المنسّق',
};
const FIELD_NAMES = {
  scenario_id: 'السيناريو', severity: 'شدة موجة الحر', seed: 'بذرة المحاكاة',
  horizon_minutes: 'مدة المحاكاة', budget: 'الميزانية', crews: 'عدد فرق الإصلاح', backup_profile: 'الطاقة الاحتياطية',
};
const PHASE_NAMES = {
  analyze: 'تحليل', analysis: 'تحليل', propose: 'مقترح', proposal: 'مقترح',
  validate: 'تحقّق', validation: 'تحقّق', test: 'اختبار', object: 'اعتراض',
  objection: 'اعتراض', revise: 'مراجعة', revision: 'مراجعة', select: 'اختيار',
  selection: 'اختيار', decision: 'قرار',
};
const SOURCE_MODES = { fallback: 'قواعد احتياطية', deterministic: 'قواعد حتمية', cache: 'استجابة مسجّلة', llm: 'نموذج لغوي' };
const EVENT_NAMES = {
  hazard: 'اضطراب مباشر', disruption: 'اضطراب مباشر', direct_disruption: 'اضطراب مباشر',
  heat_stress_outage: 'توقّف مباشر بسبب الحر', dependency_lost: 'فقدان خدمة لازمة',
  dependency_degraded: 'تراجع خدمة لازمة', backup_started: 'تشغيل الاحتياطي',
  backup_expired: 'نفاد الاحتياطي', repair_started: 'بدأ الإصلاح',
  repair_completed: 'اكتمل الإصلاح', service_restored: 'استعادت الخدمة عملها',
};
const PLAN_REASONS = {
  NO_CREWS: 'لا توجد فرق متاحة', INSUFFICIENT_BUDGET: 'الميزانية غير كافية',
  NO_COMPATIBLE_CREW_AND_TIME_WINDOW: 'لا يوجد فريق مناسب ضمن نافذة الوصول والوقت',
  NO_SCHEDULE_SATISFIES_CONSTRAINTS: 'لا يوجد جدول يحقق القيود',
  TOOL_CALL_BUDGET_EXHAUSTED: 'انتهت ميزانية استدعاء الأدوات',
};

const form = document.getElementById('scenario-form');
const inputs = document.getElementById('scenario-fields');
const selector = document.getElementById('scenario-select');
const statusLine = document.getElementById('run-status');
const errorLine = document.getElementById('run-error');
const retry = document.getElementById('reload-scenarios');
const canvas = document.getElementById('network-chart');
const markers = document.getElementById('map-markers');
const inspector = document.getElementById('asset-inspector');
const slider = document.getElementById('time-slider');
const traceMode = document.getElementById('trace-mode');
const timelineList = document.getElementById('timeline-list');
const agentList = document.getElementById('agent-list');
const results = document.getElementById('run-summary');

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

function number(value) {
  return typeof value === 'number' && Number.isFinite(value) ? numberFormat.format(value) : MISSING;
}

function label(value, labels) {
  return labels[value] ?? labels[String(value).toLowerCase()] ?? value ?? MISSING;
}

function metadata(container, pairs) {
  container.replaceChildren(...pairs.map(([title, value]) => {
    const row = node('div');
    const val = node('bdi', value ?? MISSING);
    const term = node('dd');
    term.append(val);
    row.append(node('dt', title), term);
    return row;
  }));
}

function sourceText(source) {
  if (typeof source === 'string') return source;
  return source?.label_ar ?? source?.title ?? source?.label ?? source?.description ?? source?.id ?? MISSING;
}

function showError(message) {
  errorLine.textContent = message ?? '';
  errorLine.hidden = !message;
}

async function api(path, options) {
  const response = await fetch(`${API}${path}`, options);
  const payload = await response.json();
  if (response.ok) return payload;
  if (Array.isArray(payload.detail)) {
    const fields = payload.detail.map((item) => item.loc?.at(-1)).filter(Boolean).map((field) => label(field, FIELD_NAMES)).join('، ');
    throw new Error(fields ? `راجع القيم في الحقول التالية ثم أعد التشغيل: ${fields}` : 'راجع إعدادات السيناريو ثم أعد التشغيل.');
  }
  throw new Error(response.status === 404 ? 'السيناريو المطلوب غير متاح.' : 'تعذّر إتمام الطلب. حاول مرة أخرى.');
}

function selectedAsset(id) {
  return scenario?.assets.find((asset) => asset.id === id);
}

function assetName(id) {
  const asset = selectedAsset(id);
  return asset?.label_ar ?? asset?.label ?? id ?? MISSING;
}

function scenarioName(value) {
  return value.label_ar ?? value.title_ar ?? value.label ?? value.scenario_id;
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
    if (field?.type !== 'number') continue;
    const [min, max] = bounds;
    field.min = min;
    field.max = max;
  }
  document.getElementById('scenario-description').textContent = scenario.description_ar ?? scenario.region_ar ?? scenario.description;
  metadata(document.getElementById('scenario-metadata'), [
    ['النطاق', scenario.region_ar ?? scenario.region], ['معرّف السيناريو', scenario.scenario_id],
    ['إصدار البيانات', scenario.dataset_version],
  ]);
  markerButtons = new Map(scenario.assets.map((asset) => {
    const button = node('button', undefined, 'map-marker');
    button.type = 'button';
    button.dataset.assetId = asset.id;
    button.style.setProperty('--x', `${asset.position.x}%`);
    button.style.setProperty('--y', `${asset.position.y}%`);
    button.append(node('span', assetName(asset.id)), node('strong'));
    button.addEventListener('click', () => {
      assetId = asset.id;
      refreshMap();
    });
    return [asset.id, button];
  }));
  markers.replaceChildren(...markerButtons.values());
  renderRun();
  statusLine.textContent = 'السيناريو جاهز للتشغيل.';
}

async function loadScenarios() {
  inputs.disabled = true;
  retry.hidden = true;
  showError();
  statusLine.textContent = 'جارٍ تحميل السيناريو…';
  try {
    ({ scenarios } = await api('/scenarios'));
    if (!scenarios.length) throw new Error('لا توجد سيناريوهات متاحة حاليًا.');
    selector.replaceChildren(...scenarios.map((entry) => new Option(scenarioName(entry), entry.scenario_id)));
    renderScenario();
    inputs.disabled = false;
  } catch {
    statusLine.textContent = '';
    showError('تعذّر تحميل بيانات السيناريو. أعد المحاولة.');
    retry.hidden = false;
  }
}

function drawNet() {
  const context = canvas.getContext('2d');
  if (!context) return;
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  context.scale(scale, scale);
  context.strokeStyle = '#233449';
  context.lineWidth = 1;
  context.beginPath();
  for (let x = 24; x < width; x += 24) {
    context.moveTo(x, 0);
    context.lineTo(x, height);
  }
  for (let y = 24; y < height; y += 24) {
    context.moveTo(0, y);
    context.lineTo(width, y);
  }
  context.stroke();
  const borderX = width * 0.055;
  const borderY = height * 0.06;
  context.fillStyle = '#1e30405c';
  context.fillRect(borderX, borderY, width - 2 * borderX, height - 2 * borderY);
  context.setLineDash([4, 7]);
  context.strokeStyle = '#597188';
  context.strokeRect(borderX, borderY, width - 2 * borderX, height - 2 * borderY);
  for (const path of scenario?.access_paths ?? []) drawEdge(path.from_asset_id, path.to_asset_id, true);
  for (const edge of scenario?.dependencies ?? []) drawEdge(edge.supplier_id, edge.consumer_id, false);

  function drawEdge(fromId, toId, access) {
    const from = markerButtons.get(fromId);
    const to = markerButtons.get(toId);
    if (!from || !to) return;
    const origin = selectedAsset(fromId).position;
    const end = selectedAsset(toId).position;
    const x1 = origin.x * width / 100;
    const y1 = origin.y * height / 100;
    const x2 = end.x * width / 100;
    const y2 = end.y * height / 100;
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const highlighted = fromId === assetId || toId === assetId;
    const color = access ? '#83b9a8' : highlighted ? '#f4c876' : '#89a9ca';
    context.strokeStyle = color;
    context.globalAlpha = highlighted ? 1 : 0.78;
    context.lineWidth = highlighted ? 2 : 1.4;
    context.setLineDash(access ? [6, 6] : []);
    context.beginPath();
    context.moveTo(x1, y1);
    context.lineTo(x2, y2);
    context.stroke();
    if (!access) {
      const tipX = x1 + (x2 - x1) * 0.61;
      const tipY = y1 + (y2 - y1) * 0.61;
      context.fillStyle = color;
      context.beginPath();
      context.moveTo(tipX, tipY);
      context.lineTo(tipX - 9 * Math.cos(angle - 0.45), tipY - 9 * Math.sin(angle - 0.45));
      context.lineTo(tipX - 9 * Math.cos(angle + 0.45), tipY - 9 * Math.sin(angle + 0.45));
      context.closePath();
      context.fill();
    }
    context.globalAlpha = 1;
  }
}

function refreshMap() {
  const minute = Number(slider.value);
  const states = new Map();
  const direct = new Set();
  for (const event of events) {
    if (event.minute > minute) break;
    states.set(event.asset_id, event.state);
    if (!event.dependency_id && !event.cause_event_id && event.state === 'OFFLINE') direct.add(event.asset_id);
  }
  for (const [id, button] of markerButtons) {
    const state = run ? states.get(id) ?? 'ONLINE' : '';
    button.dataset.state = state;
    button.dataset.direct = String(direct.has(id));
    button.lastElementChild.textContent = state ? label(state, STATES) : label(selectedAsset(id).sector, SECTORS);
    button.setAttribute('aria-pressed', String(id === assetId));
  }
  document.getElementById('minute-label').textContent = number(minute);
  document.getElementById('map-time').textContent = run ? `الدقيقة ${number(minute)}` : 'قبل التشغيل';
  slider.setAttribute('aria-valuetext', `الدقيقة ${number(minute)}`);
  renderInspector(states.get(assetId));
  drawNet();
}

function renderInspector(state) {
  const asset = selectedAsset(assetId);
  if (!asset) {
    inspector.textContent = 'اختر عقدة من المخطط لفحص حالتها واعتمادياتها.';
    return;
  }
  const heading = node('div', undefined, 'inspect-heading');
  heading.append(node('h3', assetName(asset.id)), node('bdi', asset.id, 'monospace'), node('span', label(asset.data_class, DATA_CLASSES), 'badge'));
  const details = node('dl', undefined, 'inspect-data');
  metadata(details, [
    ['القطاع', label(asset.sector, SECTORS)], ['الحالة', run ? label(state ?? 'ONLINE', STATES) : 'قبل التشغيل'],
    ['احتياطي مرجعي بالدقائق', number(asset.backup_minutes)], ['وزن الأثر في النموذج', number(asset.impact_weight)],
    ['مصدر البيانات', sourceText(asset.source)],
  ]);
  const incoming = scenario.dependencies.filter((edge) => edge.consumer_id === asset.id);
  const outgoing = scenario.dependencies.filter((edge) => edge.supplier_id === asset.id);
  const access = scenario.access_paths.filter((path) => path.from_asset_id === asset.id || path.to_asset_id === asset.id);
  const connections = node('div', undefined, 'inspect-links');
  const connectionLabel = (edge, peer) => `${assetName(peer)} · ${label(edge.service, SECTORS)} · ${label(edge.data_class, DATA_CLASSES)} · ${sourceText(edge.source)}`;
  connections.append(
    node('p', `يعتمد على: ${incoming.map((edge) => connectionLabel(edge, edge.supplier_id)).join('، ') || 'لا توجد اعتماديات واردة'}`),
    node('p', `تعتمد عليه: ${outgoing.map((edge) => connectionLabel(edge, edge.consumer_id)).join('، ') || 'لا توجد اعتماديات صادرة'}`),
  );
  if (access.length) {
    const routes = access.map((path) => {
      const peer = path.from_asset_id === asset.id ? path.to_asset_id : path.from_asset_id;
      return `${assetName(peer)} · ${label(path.data_class, DATA_CLASSES)} · ${sourceText(path.source)}`;
    });
    connections.append(node('p', `مسارات وصول: ${routes.join('، ')}`));
  }
  inspector.replaceChildren(heading, details, connections);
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
  row?.querySelector('.moment')?.focus();
}

function eventTitle(event) {
  const title = EVENT_NAMES[event.kind] ?? EVENT_NAMES[String(event.kind).toLowerCase()];
  if (title) return title;
  return event.dependency_id ? 'تغيّر في خدمة لازمة' : label(event.kind, EVENT_NAMES);
}

function renderTrace() {
  const hasRecovery = Boolean(run?.selection?.timeline?.length);
  document.getElementById('trace-mode-field').hidden = !hasRecovery;
  if (!hasRecovery) traceMode.value = 'baseline';
  events = traceMode.value === 'recovery' && hasRecovery ? run.selection.timeline : run?.timeline ?? [];
  const empty = document.getElementById('timeline-empty');
  empty.hidden = events.length > 0;
  empty.textContent = run ? 'لم يسجّل النموذج أي تغيّر في هذا التشغيل.' : 'شغّل المحاكاة لعرض الأحداث.';
  const eventsById = new Map(events.map((event) => [event.id, event]));
  timelineList.replaceChildren(...events.map((event) => {
    const row = node('li');
    row.dataset.eventId = event.id;
    const layout = node('div', undefined, 'timeline-event');
    const time = node('button', `دقيقة ${number(event.minute)}`, 'moment');
    time.type = 'button';
    time.setAttribute('aria-label', `${time.textContent} · ${assetName(event.asset_id)} · ${eventTitle(event)}`);
    time.addEventListener('click', () => setMoment(event));
    const data = node('div', undefined, 'event-data');
    const head = node('p');
    head.append(node('strong', assetName(event.asset_id)), ` · ${label(event.previous_state, STATES)} ← ${label(event.state, STATES)}`);
    const facts = node('p', `${eventTitle(event)} · ${label(event.data_class, DATA_CLASSES)}`, 'event-detail');
    if (event.backup_minutes !== null && event.backup_minutes !== undefined) {
      facts.append(` · احتياطي ${number(event.backup_minutes)} دقيقة`);
    }
    const dependency = scenario.dependencies.find((edge) => edge.id === event.dependency_id);
    if (dependency) facts.append(` · ${label(dependency.service, SECTORS)} من ${assetName(dependency.supplier_id)}`);
    const cause = eventsById.get(event.cause_event_id);
    if (cause) {
      const link = node('button', `السبب: ${assetName(cause.asset_id)}`, 'evidence-link');
      link.type = 'button';
      link.addEventListener('click', () => revealEvent(cause));
      facts.append(link);
    }
    data.append(head, facts);
    layout.append(time, data);
    row.append(layout);
    return row;
  }));
  document.getElementById('map-controls').hidden = !run;
  slider.max = run?.input.horizon_minutes ?? 0;
  if (events.length) setMoment(events[0]);
  else {
    slider.value = 0;
    refreshMap();
  }
}

function renderAgents() {
  const agents = run?.agent_events ?? [];
  const empty = document.getElementById('agents-empty');
  empty.hidden = agents.length > 0;
  empty.textContent = run ? 'لم يسجّل هذا التشغيل ملاحظات للوكلاء.' : 'شغّل المحاكاة لعرض سجل المراجعة.';
  agentList.replaceChildren(...agents.map((event) => {
    const row = node('li');
    const head = node('div', undefined, 'agent-head');
    head.append(node('strong', label(event.role, ROLE_NAMES)), node('span', label(event.phase, PHASE_NAMES), 'badge'));
    const summary = node('p', event.summary_ar ?? event.summary);
    const attribution = [label(event.source, SOURCE_MODES), event.strategy_id].filter(Boolean).join(' · ');
    const source = node('p', attribution, 'agent-meta');
    if (event.evidence_ids?.length) {
      source.append(' · الأدلة ', ...event.evidence_ids.map(evidenceControl));
    }
    row.append(head, summary, source);
    return row;
  }));
}

function evidenceControl(id) {
  const button = node('button', undefined, 'evidence-link');
  button.type = 'button';
  button.append(node('bdi', id));
  button.addEventListener('click', () => {
    const sourceEvent = run.timeline.find((event) => event.id === id);
    const dependency = scenario.dependencies.find((edge) => edge.id === id);
    if (sourceEvent) {
      traceMode.value = 'baseline';
      renderTrace();
      revealEvent(sourceEvent);
    } else if (dependency) {
      assetId = dependency.consumer_id;
      refreshMap();
      inspector.focus();
    } else if (run.strategies.some((plan) => plan.strategy === id)) {
      document.getElementById('recovery-title').focus();
    } else {
      document.getElementById('evidence-title').focus();
    }
  });
  return button;
}

function renderPlans() {
  const plans = run?.strategies ?? [];
  const chosen = run?.selection;
  const selected = plans.find((plan) => plan.strategy === chosen?.strategy_id);
  const panel = document.getElementById('plan-selection');
  const actionsPanel = document.getElementById('plan-actions');
  const table = document.getElementById('plan-table');
  document.getElementById('plan-table-wrap').hidden = !plans.length;
  document.getElementById('recovery-empty').hidden = Boolean(chosen);
  panel.hidden = !chosen;
  actionsPanel.hidden = !selected?.plan?.assignments?.length;
  actionsPanel.replaceChildren();
  table.replaceChildren();
  if (!chosen) return;
  const feasible = chosen.status === 'FEASIBLE' && selected?.status === 'FEASIBLE' && chosen.feasibility?.feasible === true;
  panel.dataset.feasible = String(feasible);
  const title = feasible ? `الخطة المختارة · ${selected.strategy} ${label(selected.strategy, PLAN_NAMES)}` : 'لم تُعثر على خطة قابلة للتنفيذ';
  panel.replaceChildren(node('strong', title), node('p', chosen.reason_ar ?? chosen.reason ?? chosen.status));
  if (!feasible) panel.append(node('bdi', chosen.status, 'monospace'));
  panel.append(node('p', `التعطّل المرجّح بدون خطة إصلاح ${number(run.baseline_metrics.weighted_downtime)}، والخدمات المتوقفة في النهاية ${number(run.baseline_metrics.offline_count)}.`));
  const head = node('thead');
  const headRow = node('tr');
  const measure = node('th', 'المقياس');
  measure.scope = 'col';
  headRow.append(measure);
  for (const plan of plans) {
    const header = node('th');
    header.scope = 'col';
    header.dataset.selected = String(plan === selected);
    header.append(node('bdi', plan.strategy), ' ', label(plan.strategy, PLAN_NAMES));
    headRow.append(header);
  }
  head.append(headRow);
  const body = node('tbody');
  const metric = (key) => (plan) => number(plan.metrics?.[key]);
  const status = (plan) => plan.status === 'FEASIBLE' ? 'قابلة للتنفيذ' : 'لا خطة قابلة للتنفيذ';
  const rows = [
    ['إمكانية التنفيذ', status],
    ['دقائق توقّف مرجّحة بالأثر (الهدف)', metric('weighted_downtime')],
    ['متوسط التوقّف في العينة', metric('mean_downtime')],
    ['متوسط أسوأ عشر العينة', metric('worst_decile_downtime')],
    ['متوسط عينة التقييم المستقلة', (plan) => number(plan.held_out_metrics?.mean_downtime)],
    ['متوسط أسوأ عشر عينة التقييم', (plan) => number(plan.held_out_metrics?.worst_decile_downtime)],
    ['خدمات استعادت عملها', metric('restored_count')],
    ['خدمات متوقفة في النهاية', metric('offline_count')],
    ['التكلفة بالوحدات النموذجية', metric('cost')],
    ['استخدام الفرق بالدقائق', metric('crew_minutes')],
    ['مخالفات القيود', (plan) => Array.isArray(plan.violations) ? number(plan.violations.length) : MISSING],
    ['وقت التخطيط بالمللي ثانية', (plan) => number(plan.planning_ms)],
    ['استدعاءات النموذج اللغوي', (plan) => number(plan.llm_calls)],
    ['رموز النموذج اللغوي', (plan) => number(plan.llm_tokens)],
  ];
  if (plans.some((plan) => Number.isFinite(plan.estimated_api_cost))) {
    rows.push(['تكلفة النموذج اللغوي', (plan) => number(plan.estimated_api_cost)]);
  }
  if (plans.some((plan) => plan.reasons?.length)) {
    rows.push(['سبب تعذّر الخطة', (plan) => plan.reasons?.map((reason) => label(reason, PLAN_REASONS)).join('، ') || '—']);
  }
  for (const [heading, read] of rows) {
    const row = node('tr');
    const titleCell = node('th', heading);
    titleCell.scope = 'row';
    row.append(titleCell, ...plans.map((plan) => node('td', read(plan))));
    body.append(row);
  }
  table.replaceChildren(head, body);
  if (selected?.plan?.assignments?.length) {
    const actions = node('ol');
    actions.append(...selected.plan.assignments.map((assignment) => {
      const from = assignment.repair_starts_minute ?? assignment.start_minute;
      const crews = assignment.crew_ids.map((id) => node('bdi', id));
      const action = node('li', `${assetName(assignment.asset_id ?? assignment.action_id)} · إصلاح من الدقيقة ${number(from)} إلى ${number(assignment.finish_minute)} · الفرق `);
      crews.forEach((crew, index) => action.append(index ? '، ' : '', crew));
      return action;
    }));
    actionsPanel.replaceChildren(node('h3', 'تسلسل الإصلاحات في الخطة المختارة'), actions);
  }
}

function renderProvenance() {
  if (!scenario) return;
  const manifest = run?.manifest;
  const rows = [
    ['تصنيف النموذج', label(scenario.data_class, DATA_CLASSES)],
    ['المصدر', sourceText(scenario.source)],
    ['إصدار مجموعة البيانات', run?.dataset_version ?? scenario.dataset_version],
    ['بصمة مجموعة البيانات', run?.dataset_sha256 ?? scenario.dataset_sha256],
  ];
  if (manifest) {
    rows.push(['البذرة', number(run.seed)], ['نسخة الشيفرة', manifest.code_commit ?? manifest.git_commit],
      ['وقت إنشاء التشغيل', manifest.generated_at ?? manifest.timestamp ?? manifest.created_at],
      ['إصدار المحرك', manifest.engine_version], ['إصدار المحاكاة', manifest.simulation_version],
      ['وضع المراجعة', label(manifest.llm_mode, SOURCE_MODES)]);
  }
  metadata(document.getElementById('provenance-metadata'), rows);
  const evidence = document.getElementById('provenance-body');
  const explanation = node('p', 'مواضع العقد في المخطط نسبية، والاعتماديات ومسارات الوصول والقدرات افتراضات لا تمثّل منشآت فعلية. القيم غير المسجلة تظهر كغير متاحة.');
  const assumptions = scenario.assumptions_ar ?? scenario.assumptions;
  evidence.replaceChildren(explanation);
  if (Array.isArray(assumptions) && assumptions.length) {
    const items = node('ul');
    items.append(...assumptions.map((item) => node('li', `${sourceText(item)} · ${label(item.data_class, DATA_CLASSES)}`)));
    evidence.append(items);
  }
}

function renderRun() {
  results.hidden = !run;
  document.getElementById('exports').hidden = !run;
  document.getElementById('run-id').textContent = run?.run_id ?? '';
  for (const id of ['timeline', 'agents', 'recovery', 'evidence']) {
    document.getElementById(id).dataset.runId = run?.run_id ?? '';
  }
  traceMode.value = 'baseline';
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
    severity: values.get('severity'),
    seed: Number(values.get('seed')),
    horizon_minutes: Number(values.get('horizon_minutes')),
    budget: Number(values.get('budget')),
    crews: Number(values.get('crews')),
    backup_profile: values.get('backup_profile'),
  };
  inputs.disabled = true;
  showError();
  statusLine.textContent = 'جارٍ تشغيل نموذج الخدمات ومقارنة الخطط…';
  try {
    run = await api('/runs', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request),
    });
    renderRun();
    statusLine.textContent = `اكتمل التشغيل · ${number(run.timeline.length)} حدثًا بدون خطة تعافٍ.`;
  } catch (error) {
    statusLine.textContent = run ? 'النتائج المعروضة تخص آخر تشغيل مكتمل.' : '';
    showError(error instanceof TypeError ? 'تعذّر الاتصال بالخادم. أعد التشغيل.' : error.message);
  } finally {
    inputs.disabled = false;
    document.getElementById('run-button').focus();
  }
}

function download(filename, content, type = 'application/json') {
  const blob = new Blob([typeof content === 'string' ? content : JSON.stringify(content, null, 2)], { type });
  const url = URL.createObjectURL(blob);
  const link = node('a');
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
  if (kind === 'timeline') artifact('simulation_trace', { timeline: run.timeline, recovery: run.selection?.timeline });
  else if (kind === 'agents') {
    const lines = run.agent_events.map((event) => JSON.stringify({ run_id, ...event })).join('\n');
    download(`agent_events-${run_id}.jsonl`, `${lines}\n`, 'application/x-ndjson');
  } else if (kind === 'plans') artifact('plan_comparison', { input: run.input, strategies: run.strategies, selection: run.selection });
  else if (kind === 'provenance') artifact('provenance_report', { manifest: run.manifest, scenario });
  else if (kind === 'report') {
    const lines = run.strategies.map((plan) => `- ${plan.strategy} — ${plan.status}`);
    const body = ['# ملخص تشغيل RESILYX', '', `- التشغيل: ${run_id}`, `- السيناريو: ${scenario_id}`,
      `- مجموعة البيانات: ${dataset_version} (${dataset_sha256})`, `- البذرة: ${seed}`,
      `- الأحداث: ${run.timeline.length}`, `- القرار: ${run.selection.reason_ar ?? run.selection.status}`,
      '', '## مقارنة خطط التعافي', '', ...lines,
      '', 'هذه نتائج محاكاة بحثية اصطناعية تخص النموذج المفترض.', ''];
    download(`demo_summary-${run_id}.md`, body.join('\n'), 'text/markdown;charset=utf-8');
  } else download(`demo_run-${run_id}.json`, run);
}

selector.addEventListener('change', renderScenario);
retry.addEventListener('click', loadScenarios);
form.addEventListener('submit', submit);
form.addEventListener('change', () => {
  if (run) statusLine.textContent = 'النتائج المعروضة تخص آخر تشغيل. شغّل المحاكاة لتطبيق التعديلات.';
});
traceMode.addEventListener('change', renderTrace);
slider.addEventListener('input', () => {
  for (const row of timelineList.children) row.dataset.active = 'false';
  refreshMap();
});
document.getElementById('download-run').addEventListener('click', () => exportRun('run'));
document.getElementById('exports').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-export]');
  if (button) exportRun(button.dataset.export);
});
new ResizeObserver(drawNet).observe(canvas);
loadScenarios();
