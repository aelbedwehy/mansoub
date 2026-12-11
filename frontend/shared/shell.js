import { settings, STATIC_BUILD } from "/static/shared/settings.js";
import { BRAND, setPageTitle } from "/static/shared/brand.js";

const SVG_NS = "http://www.w3.org/2000/svg";

const NAV_ITEMS = Object.freeze([
  { id: "home", label: "Cover", href: "/" },
  { id: "ops", label: "Ops Room", href: "/flood-ops" },
  { id: "lab", label: "Scenario Lab", href: "/lab" },
  { id: "resilyx", label: "Heat Recovery", href: "/resilyx" },
]);

const PAGE_TITLES = Object.freeze({
  home: "",
  ops: "Ops Room",
  lab: "Scenario Lab",
  resilyx: "Heat Recovery · Greater Cairo heat stress",
});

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

// Brand mark: a gauge tile. Water stands at the mark, the red dot is the fault.
function createGaugeMark() {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 32 32");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", "sheet-brand__mark");
  const add = (tag, attrs) => {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    svg.append(node);
  };
  add("rect", { class: "mark-tile", x: 0, y: 0, width: 32, height: 32, rx: 9 });
  add("path", { class: "mark-water", d: "M0 19 C5 16 8 22 13 19 S21 16 26 19 S30 20 32 19 V23 a9 9 0 0 1 -9 9 H9 a9 9 0 0 1 -9 -9 Z" });
  for (const [y, len] of [[7, 8], [11.5, 5], [16, 8]]) {
    add("line", { class: "mark-tick", x1: 7, y1: y, x2: 7 + len, y2: y });
  }
  add("circle", { class: "mark-fault", cx: 24, cy: 9, r: 3.4 });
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
    el("span", { id: labelId, class: "field__label", text: label }),
    group,
  );

  return { element: wrapper, sync };
}

export function buildSettingsBody({ idPrefix = "mansoub-setting", reloadOnDemoToggle = true } = {}) {
  const unsubscribers = [];
  const body = el("div", { class: "drawer-body" });

  // Demo mode: a labelled switch with on/off text (F28)
  const demoSwitchId = `${idPrefix}-demo`;
  const demoLabelId = `${demoSwitchId}-label`;
  const demoSwitch = el(
    "button",
    {
      id: demoSwitchId,
      type: "button",
      class: "switch",
      role: "switch",
      "aria-checked": settings.get("demoMode") ? "true" : "false",
      disabled: STATIC_BUILD,
      "aria-labelledby": demoLabelId,
      "aria-describedby": `${demoSwitchId}-hint`,
    },
    el("span", { class: "switch__track", "aria-hidden": "true" }, el("span", { class: "switch__thumb" })),
    el("span", { class: "switch__state", "aria-hidden": "true" }),
  );

  demoSwitch.addEventListener("click", () => {
    settings.set("demoMode", !settings.get("demoMode"));
    if (reloadOnDemoToggle) {
      window.location.reload();
    }
  });

  unsubscribers.push(
    settings.subscribe("demoMode", (val) => {
      demoSwitch.setAttribute("aria-checked", val ? "true" : "false");
    }),
  );

  body.append(
    el(
      "section",
      { class: "drawer-group", "aria-labelledby": `${idPrefix}-demo-heading` },
      el("h3", { id: `${idPrefix}-demo-heading`, class: "section-label", text: "Stage" }),
      el(
        "div",
        { class: "switch-row" },
        el(
          "div",
          { class: "switch-copy" },
          el("span", { id: demoLabelId, class: "field__label", text: "Demo mode" }),
          el("p", {
            id: `${demoSwitchId}-hint`,
            class: "field__hint",
            text: STATIC_BUILD
              ? "This public copy runs on recorded data."
              : "Plays bundled fixtures and local map tiles with no network at all. Turn it on before the venue Wi-Fi lets you down. Switching reloads the page.",
          }),
        ),
        demoSwitch,
      ),
    ),
  );

  // Motion and council pace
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

  body.append(
    el(
      "section",
      { class: "drawer-group", "aria-labelledby": `${idPrefix}-playback-heading` },
      el("h3", { id: `${idPrefix}-playback-heading`, class: "section-label", text: "Playback" }),
      motionControl.element,
      paceControl.element,
      el("p", {
        class: "drawer-note",
        text: "Saved in this browser. Map basemap, layers and colours live in each map's Workbench.",
      }),
    ),
  );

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

/** mountShell({page: "home"|"ops"|"lab"|"resilyx", mainId}) inserts the sheet header and Settings. */
export function mountShell({ page = "ops", mainId = "main" } = {}) {
  if (activeShellInstance) {
    activeShellInstance.destroy();
    activeShellInstance = null;
  }

  const unsubscribers = [];
  if (page in PAGE_TITLES) setPageTitle(PAGE_TITLES[page]);

  // Ensure a landmark target exists for the skip link.
  const mainTarget =
    document.getElementById(mainId) || document.querySelector("main");
  if (mainTarget && !mainTarget.id) {
    mainTarget.id = mainId;
  }

  // Pages on the sheet shell bring their own skip link to #margin; older pages get one here.
  const pageSkipLink = document.querySelector("body > .skip-link");
  const skipTarget = document.getElementById("margin") ? "margin" : mainTarget?.id || mainId;
  const skipLink = pageSkipLink
    ? null
    : el("a", {
        class: "skip-link",
        href: `#${skipTarget}`,
        text: skipTarget === "margin" ? "Skip to controls" : "Skip to content",
      });

  // Bilingual lockup with the gauge-tick mark (F52)
  const brand = el(
    "a",
    { class: "sheet-brand", href: "/", "aria-label": `${BRAND.name}, cover sheet` },
    createGaugeMark(),
    el("span", { class: "sheet-brand__en", text: BRAND.name }),
    el("span", { class: "sheet-brand__ar", lang: "ar", dir: "rtl", text: BRAND.nameAr }),
  );

  // Primary navigation
  const nav = el("nav", {
    class: "sheet-nav",
    "aria-label": "Primary navigation",
  });
  for (const item of NAV_ITEMS) {
    nav.append(
      el("a", {
        class: "sheet-nav-link",
        href: item.href,
        text: item.label,
        "aria-current": item.id === page ? "page" : undefined,
      }),
    );
  }

  // Mode badge: always visible (F26)
  const modeText = el("span");
  const modeWhere = el("span", { class: "mode-chip__where" });
  const modeBadge = el(
    "span",
    { class: "mode-chip", role: "status" },
    el("span", { class: "mode-chip__dot", "aria-hidden": "true" }),
    el("span", {}, modeText, modeWhere),
  );
  const syncMode = (demo) => {
    modeBadge.dataset.mode = demo ? "demo" : "live";
    modeText.textContent = STATIC_BUILD ? "Recorded" : demo ? "Demo" : "Live";
    modeWhere.textContent = STATIC_BUILD ? " · offline-ready" : demo ? " · offline" : " · online";
  };
  syncMode(settings.get("demoMode"));
  unsubscribers.push(settings.subscribe("demoMode", syncMode));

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
    el("span", { class: "sheet-settings-trigger__text", text: "Settings" }),
  );

  const header = el(
    "header",
    { class: "sheet-header", dataset: { shell: "header" } },
    brand,
    nav,
    el("div", { class: "sheet-header-actions" }, modeBadge, settingsTrigger),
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

  if (pageSkipLink) {
    pageSkipLink.after(header);
  } else {
    document.body.prepend(skipLink, header);
  }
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
      skipLink?.remove();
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
