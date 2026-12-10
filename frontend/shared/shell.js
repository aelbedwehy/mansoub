import { settings } from "/static/shared/settings.js";

const SVG_NS = "http://www.w3.org/2000/svg";

const NAV_ITEMS = Object.freeze([
  { id: "ops", label: "Ops Room", href: "/flood-ops" },
  { id: "lab", label: "Scenario Lab", href: "/lab" },
  { id: "resilyx", label: "RESILYX", href: "/resilyx" },
]);

const MOTION_OPTIONS = Object.freeze([
  { value: "system", label: "System" },
  { value: "reduced", label: "Reduced" },
  { value: "full", label: "Full" },
]);

const PACE_OPTIONS = Object.freeze([
  { value: "fast", label: "Fast" },
  { value: "normal", label: "Normal" },
  { value: "cinematic", label: "Cinematic" },
]);

const LABEL_OPTIONS = Object.freeze([
  { value: "none", label: "None" },
  { value: "some", label: "Some" },
  { value: "all", label: "All" },
]);

const BASEMAP_OPTIONS = Object.freeze([
  { value: "auto", label: "Auto (offline in demo)" },
  { value: "offline-streets", label: "Offline streets" },
  { value: "offline-relief", label: "Offline terrain relief" },
  { value: "light", label: "Light cartographic" },
  { value: "dark", label: "Dark cartographic" },
  { value: "satellite", label: "Satellite imagery" },
  { value: "topo", label: "Topographic relief" },
  { value: "none", label: "None (survey cream)" },
]);

const COLOR_BY_OPTIONS = Object.freeze([
  { value: "depth", label: "Flood depth" },
  { value: "load", label: "Station load" },
  { value: "elevation", label: "Elevation" },
  { value: "provenance", label: "Provenance" },
  { value: "rain", label: "Rain intensity" },
]);

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(",");

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [key, value] of Object.entries(attrs)) {
      if (value === undefined || value === null || value === false) {
        continue;
      }
      if (key === "class") {
        node.className = value;
      } else if (key === "text") {
        node.textContent = value;
      } else if (key === "dataset") {
        for (const [dk, dv] of Object.entries(value)) {
          node.dataset[dk] = dv;
        }
      } else if (key === "hidden" && value === true) {
        node.hidden = true;
      } else {
        node.setAttribute(key, String(value));
      }
    }
  }
  for (const child of children) {
    if (child !== null && child !== undefined && child !== false) {
      node.append(child);
    }
  }
  return node;
}

function createSvgIcon(kind, className = "sheet-icon") {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.75");
  svg.setAttribute("stroke-linecap", "square");
  svg.setAttribute("stroke-linejoin", "miter");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", className);

  const add = (tag, attrs) => {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    svg.append(node);
  };

  if (kind === "sliders") {
    add("line", { x1: 3, y1: 5, x2: 17, y2: 5 });
    add("rect", { x: 6, y: 3, width: 4, height: 4, fill: "currentColor" });
    add("line", { x1: 3, y1: 10, x2: 17, y2: 10 });
    add("rect", { x: 11, y: 8, width: 4, height: 4, fill: "currentColor" });
    add("line", { x1: 3, y1: 15, x2: 17, y2: 15 });
    add("rect", { x: 5, y: 13, width: 4, height: 4, fill: "currentColor" });
  } else if (kind === "close") {
    add("line", { x1: 4, y1: 4, x2: 16, y2: 16 });
    add("line", { x1: 16, y1: 4, x2: 4, y2: 16 });
  } else if (kind === "chevron") {
    add("polyline", { points: "5,7.5 10,12.5 15,7.5" });
  } else if (kind === "fault") {
    add("rect", { x: 3, y: 3, width: 14, height: 14 });
    add("line", { x1: 10, y1: 6.5, x2: 10, y2: 10.5 });
    add("line", { x1: 10, y1: 13.2, x2: 10, y2: 13.6 });
  } else if (kind === "ok") {
    add("rect", { x: 3, y: 3, width: 14, height: 14 });
    add("polyline", { points: "6.5,10.2 9,12.7 13.8,7.3" });
  } else if (kind === "warn") {
    add("polygon", { points: "10,3 17.5,16.5 2.5,16.5" });
    add("line", { x1: 10, y1: 8, x2: 10, y2: 11.5 });
    add("line", { x1: 10, y1: 14, x2: 10, y2: 14.3 });
  } else {
    add("rect", { x: 3, y: 3, width: 14, height: 14 });
    add("line", { x1: 10, y1: 6.5, x2: 10, y2: 6.9 });
    add("line", { x1: 10, y1: 9.5, x2: 10, y2: 13.8 });
  }
  return svg;
}

function buildSegmented({ id, label, options, currentValue, onChange }) {
  const labelId = `${id}-label`;
  const group = el("div", {
    class: "segmented",
    role: "radiogroup",
    "aria-labelledby": labelId,
  });

  const buttons = options.map((opt) => {
    const active = opt.value === currentValue;
    const btn = el("button", {
      type: "button",
      class: "segmented-item",
      role: "radio",
      "aria-checked": active ? "true" : "false",
      tabindex: active ? "0" : "-1",
      dataset: { value: opt.value },
      text: opt.label,
    });
    btn.addEventListener("click", () => {
      onChange(opt.value);
    });
    btn.addEventListener("keydown", (event) => {
      const idx = options.findIndex((o) => o.value === opt.value);
      let nextIdx = -1;
      if (event.key === "ArrowRight" || event.key === "ArrowDown") {
        nextIdx = (idx + 1) % options.length;
      } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
        nextIdx = (idx - 1 + options.length) % options.length;
      }
      if (nextIdx >= 0) {
        event.preventDefault();
        onChange(options[nextIdx].value);
        buttons[nextIdx].focus();
      }
    });
    group.append(btn);
    return btn;
  });

  const sync = (nextValue) => {
    for (const btn of buttons) {
      const active = btn.dataset.value === nextValue;
      btn.setAttribute("aria-checked", active ? "true" : "false");
      btn.tabIndex = active ? 0 : -1;
    }
  };

  const wrapper = el(
    "div",
    { class: "field" },
    el("span", { id: labelId, class: "field-label", text: label }),
    group,
  );

  return { element: wrapper, sync };
}

function buildSelect({ id, label, options, currentValue, onChange }) {
  const select = el("select", { id, class: "select" });
  for (const opt of options) {
    const optionEl = el("option", { value: opt.value, text: opt.label });
    if (opt.value === currentValue) {
      optionEl.selected = true;
    }
    select.append(optionEl);
  }
  select.addEventListener("change", () => {
    onChange(select.value);
  });

  const wrap = el(
    "div",
    { class: "select-wrap" },
    select,
    createSvgIcon("chevron", "select-chevron"),
  );

  const wrapper = el(
    "div",
    { class: "field" },
    el("label", { class: "field-label", for: id, text: label }),
    wrap,
  );

  const sync = (nextValue) => {
    select.value = nextValue;
  };

  return {
    element: wrapper,
    sync,
  };
}

export function buildSettingsBody({ idPrefix = "mansoub-setting", reloadOnDemoToggle = true } = {}) {
  const unsubscribers = [];
  const body = el("div", { class: "drawer-body" });

  // Group 1: Demo mode
  const demoSwitchId = `${idPrefix}-demo`;
  const demoSwitch = el(
    "button",
    {
      id: demoSwitchId,
      type: "button",
      class: "switch",
      role: "switch",
      "aria-checked": settings.get("demoMode") ? "true" : "false",
      "aria-describedby": `${demoSwitchId}-hint`,
    },
    el("span", { class: "switch-thumb", "aria-hidden": "true" }),
  );

  demoSwitch.addEventListener("click", () => {
    const next = !settings.get("demoMode");
    settings.set("demoMode", next);
    if (reloadOnDemoToggle) {
      window.location.reload();
    }
  });

  unsubscribers.push(
    settings.subscribe("demoMode", (val) => {
      demoSwitch.setAttribute("aria-checked", val ? "true" : "false");
    }),
  );

  const demoGroup = el(
    "section",
    { class: "drawer-group", "aria-labelledby": `${idPrefix}-demo-heading` },
    el("h3", {
      id: `${idPrefix}-demo-heading`,
      class: "drawer-group-title",
      text: "Offline stage mode",
    }),
    el(
      "div",
      { class: "switch-row" },
      el(
        "div",
        { class: "switch-copy" },
        el("label", { class: "field-label", for: demoSwitchId, text: "Demo mode" }),
        el("p", {
          id: `${demoSwitchId}-hint`,
          class: "field-hint",
          text: "Serves bundled fixtures and local map assets with zero network calls. Toggling reloads the page.",
        }),
      ),
      demoSwitch,
    ),
  );
  body.append(demoGroup);

  // Group 2: Motion & Council pace
  const motionControl = buildSegmented({
    id: `${idPrefix}-motion`,
    label: "Motion",
    options: MOTION_OPTIONS,
    currentValue: settings.get("motion"),
    onChange: (value) => settings.set("motion", value),
  });
  unsubscribers.push(settings.subscribe("motion", motionControl.sync));

  const paceControl = buildSegmented({
    id: `${idPrefix}-pace`,
    label: "Council pace",
    options: PACE_OPTIONS,
    currentValue: settings.get("councilPace"),
    onChange: (value) => settings.set("councilPace", value),
  });
  unsubscribers.push(settings.subscribe("councilPace", paceControl.sync));

  const playbackGroup = el(
    "section",
    { class: "drawer-group", "aria-labelledby": `${idPrefix}-playback-heading` },
    el("h3", {
      id: `${idPrefix}-playback-heading`,
      class: "drawer-group-title",
      text: "Motion and council",
    }),
    motionControl.element,
    paceControl.element,
  );
  body.append(playbackGroup);

  // Group 3: Map defaults
  const basemapControl = buildSelect({
    id: `${idPrefix}-basemap`,
    label: "Basemap",
    options: BASEMAP_OPTIONS,
    currentValue: settings.get("map.basemap"),
    onChange: (value) => settings.set("map.basemap", value),
  });
  unsubscribers.push(settings.subscribe("map.basemap", basemapControl.sync));

  const labelsControl = buildSegmented({
    id: `${idPrefix}-labels`,
    label: "Map labels",
    options: LABEL_OPTIONS,
    currentValue: settings.get("map.labels"),
    onChange: (value) => settings.set("map.labels", value),
  });
  unsubscribers.push(settings.subscribe("map.labels", labelsControl.sync));

  const colorByControl = buildSelect({
    id: `${idPrefix}-colorby`,
    label: "Colour catchments by",
    options: COLOR_BY_OPTIONS,
    currentValue: settings.get("map.colorBy"),
    onChange: (value) => settings.set("map.colorBy", value),
  });
  unsubscribers.push(settings.subscribe("map.colorBy", colorByControl.sync));

  const mapGroup = el(
    "section",
    { class: "drawer-group", "aria-labelledby": `${idPrefix}-map-heading` },
    el("h3", {
      id: `${idPrefix}-map-heading`,
      class: "drawer-group-title",
      text: "Map defaults",
    }),
    basemapControl.element,
    labelsControl.element,
    colorByControl.element,
    el("p", {
      class: "drawer-note",
      text: "Saved locally in this browser. Auto basemap switches to offline streets whenever Demo mode is on.",
    }),
  );
  body.append(mapGroup);

  return {
    element: body,
    destroy() {
      for (const unsub of unsubscribers) {
        unsub();
      }
    },
  };
}

let activeToastRegion = null;

function ensureToastRegion() {
  if (activeToastRegion && activeToastRegion.isConnected) {
    return activeToastRegion;
  }
  const region = el("div", {
    class: "toast-region",
    role: "region",
    "aria-label": "Notifications",
    "aria-live": "polite",
  });
  document.body.append(region);
  activeToastRegion = region;
  return region;
}

export function showToast({ title, message, tone = "info", durationMs = 4500 } = {}) {
  const region = ensureToastRegion();
  const safeTone = ["info", "ok", "warn", "fault"].includes(tone) ? tone : "info";

  const dismissBtn = el(
    "button",
    {
      type: "button",
      class: "notice-dismiss",
      "aria-label": "Dismiss notification",
    },
    createSvgIcon("close", "sheet-icon"),
  );

  const body = el("div", { class: "notice-body" });
  if (title) {
    body.append(el("span", { class: "notice-title", text: title }));
  }
  if (message) {
    body.append(el("span", { text: message }));
  }

  const notice = el(
    "div",
    {
      class: `notice notice-${safeTone}`,
      role: safeTone === "fault" ? "alert" : "status",
    },
    createSvgIcon(safeTone, "notice-icon"),
    body,
    dismissBtn,
  );

  let timer = null;
  const remove = () => {
    if (timer !== null) {
      window.clearTimeout(timer);
      timer = null;
    }
    notice.remove();
  };

  dismissBtn.addEventListener("click", remove);
  region.append(notice);

  if (durationMs > 0) {
    timer = window.setTimeout(remove, durationMs);
  }
  return remove;
}

let activeShellInstance = null;

export function mountShell({ page = "ops", mainId = "main" } = {}) {
  if (activeShellInstance) {
    activeShellInstance.destroy();
    activeShellInstance = null;
  }

  const unsubscribers = [];

  // Ensure a landmark target exists for the skip link.
  const mainTarget =
    document.getElementById(mainId) || document.querySelector("main");
  if (mainTarget && !mainTarget.id) {
    mainTarget.id = mainId;
  }

  const skipLink = el("a", {
    class: "skip-link",
    href: `#${mainId}`,
    text: "Skip to content",
  });

  // Brand wordmark
  const brand = el("a", {
    class: "sheet-brand",
    href: "/flood-ops",
    text: "Mansoub",
  });

  // Primary navigation
  const nav = el("nav", {
    class: "sheet-nav",
    "aria-label": "Primary navigation",
  });
  for (const item of NAV_ITEMS) {
    const link = el("a", {
      class: "sheet-nav-link",
      href: item.href,
      text: item.label,
      "aria-current": item.id === page ? "page" : undefined,
    });
    nav.append(link);
  }

  // Demo badge
  const demoBadge = el(
    "span",
    {
      class: "demo-badge",
      role: "status",
      hidden: !settings.get("demoMode"),
    },
    el("span", { class: "demo-badge-dot", "aria-hidden": "true" }),
    el("span", { text: "Demo mode · offline" }),
  );
  unsubscribers.push(
    settings.subscribe("demoMode", (enabled) => {
      demoBadge.hidden = !enabled;
    }),
  );

  // Settings trigger button
  const drawerId = "mansoub-settings-drawer";
  const settingsTrigger = el(
    "button",
    {
      type: "button",
      class: "sheet-settings-trigger",
      "aria-haspopup": "dialog",
      "aria-expanded": "false",
      "aria-controls": drawerId,
    },
    createSvgIcon("sliders"),
    el("span", { text: "Settings" }),
  );

  const header = el(
    "header",
    { class: "sheet-header", dataset: { shell: "header" } },
    brand,
    nav,
    el("div", { class: "sheet-header-actions" }, demoBadge, settingsTrigger),
  );

  // Settings drawer + backdrop
  const drawerBackdrop = el("div", {
    class: "drawer-backdrop",
    hidden: true,
    dataset: { open: "false" },
  });

  const closeBtn = el(
    "button",
    {
      type: "button",
      class: "drawer-close",
      "aria-label": "Close settings",
    },
    createSvgIcon("close"),
  );

  const drawerHeadingId = "mansoub-settings-title";
  const drawerBodyHandle = buildSettingsBody({
    idPrefix: "mansoub-drawer",
    reloadOnDemoToggle: true,
  });

  const drawer = el(
    "aside",
    {
      id: drawerId,
      class: "settings-drawer",
      role: "dialog",
      "aria-modal": "true",
      "aria-labelledby": drawerHeadingId,
      hidden: true,
      dataset: { open: "false" },
    },
    el(
      "div",
      { class: "drawer-header" },
      el("h2", { id: drawerHeadingId, class: "drawer-title", text: "Settings" }),
      closeBtn,
    ),
    drawerBodyHandle.element,
  );

  const drawerHost = el(
    "div",
    { class: "shell-drawer-host", dataset: { shell: "drawer-host" } },
    drawerBackdrop,
    drawer,
  );

  const toastRegion = ensureToastRegion();

  let isOpen = false;
  let lastFocused = null;
  const savedInertStates = new Map();

  function setBackgroundInert(inertActive) {
    if (inertActive) {
      savedInertStates.clear();
      for (const child of Array.from(document.body.children)) {
        if (child === drawerHost || child === toastRegion) {
          continue;
        }
        savedInertStates.set(child, child.inert);
        child.inert = true;
      }
    } else {
      for (const [child, prevInert] of savedInertStates.entries()) {
        if (child.isConnected) {
          child.inert = prevInert;
        }
      }
      savedInertStates.clear();
    }
  }

  function handleDrawerKeydown(event) {
    if (!isOpen) {
      return;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      closeSettings();
      return;
    }
    if (event.key === "Tab") {
      const focusables = Array.from(
        drawer.querySelectorAll(FOCUSABLE_SELECTOR),
      ).filter((node) => !node.hidden && node.tabIndex >= 0);
      if (focusables.length === 0) {
        event.preventDefault();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (event.shiftKey) {
        if (document.activeElement === first || !drawer.contains(document.activeElement)) {
          event.preventDefault();
          last.focus();
        }
      } else if (document.activeElement === last || !drawer.contains(document.activeElement)) {
        event.preventDefault();
        first.focus();
      }
    }
  }

  function openSettings() {
    if (isOpen) {
      return;
    }
    isOpen = true;
    lastFocused =
      document.activeElement && document.activeElement !== document.body
        ? document.activeElement
        : settingsTrigger;
    drawerBackdrop.hidden = false;
    drawer.hidden = false;
    setBackgroundInert(true);
    settingsTrigger.setAttribute("aria-expanded", "true");
    document.addEventListener("keydown", handleDrawerKeydown);
    window.requestAnimationFrame(() => {
      if (!isOpen) {
        return;
      }
      drawerBackdrop.dataset.open = "true";
      drawer.dataset.open = "true";
      closeBtn.focus();
    });
  }

  function closeSettings() {
    if (!isOpen) {
      return;
    }
    isOpen = false;
    drawerBackdrop.dataset.open = "false";
    drawer.dataset.open = "false";
    settingsTrigger.setAttribute("aria-expanded", "false");
    document.removeEventListener("keydown", handleDrawerKeydown);
    setBackgroundInert(false);
    drawerBackdrop.hidden = true;
    drawer.hidden = true;
    const returnTarget =
      lastFocused && lastFocused.isConnected ? lastFocused : settingsTrigger;
    returnTarget.focus();
  }

  settingsTrigger.addEventListener("click", () => {
    if (isOpen) {
      closeSettings();
    } else {
      openSettings();
    }
  });
  closeBtn.addEventListener("click", closeSettings);
  drawerBackdrop.addEventListener("click", closeSettings);

  document.body.prepend(skipLink, header);
  document.body.append(drawerHost);

  const instance = {
    header,
    drawer,
    openSettings,
    closeSettings,
    showToast,
    destroy() {
      if (isOpen) {
        closeSettings();
      }
      document.removeEventListener("keydown", handleDrawerKeydown);
      drawerBodyHandle.destroy();
      for (const unsub of unsubscribers) {
        unsub();
      }
      skipLink.remove();
      header.remove();
      drawerHost.remove();
      if (activeShellInstance === instance) {
        activeShellInstance = null;
      }
    },
  };

  activeShellInstance = instance;
  return instance;
}
