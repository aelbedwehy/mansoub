export const SETTINGS_STORAGE_KEY = "mansoub.settings.v1";
export const SETTINGS_EVENT = "mansoub:settings";

// The static (Cloudflare Pages) build injects this meta tag: demo mode is then
// permanently on and cannot be switched off from Settings or ?demo=0.
export const STATIC_BUILD =
  typeof document !== "undefined" && Boolean(document.querySelector('meta[name="mansoub-static"]'));

const DEFAULT_LAYERS = Object.freeze({
  catchments: Object.freeze({ visible: true, opacity: 0.55 }),
  stations: Object.freeze({ visible: true, opacity: 1 }),
  trunk: Object.freeze({ visible: true, opacity: 1 }),
  detail: Object.freeze({ visible: true, opacity: 0.6 }),
  manholes: Object.freeze({ visible: false, opacity: 1 }),
  landmarks: Object.freeze({ visible: true, opacity: 1 }),
  reports: Object.freeze({ visible: true, opacity: 1 }),
  hazards: Object.freeze({ visible: true, opacity: 1 }),
  flood: Object.freeze({ visible: true, opacity: 1 }),
});

const ENUM_VALUES = Object.freeze({
  motion: new Set(["system", "reduced", "full"]),
  councilPace: new Set(["fast", "normal", "cinematic"]),
  "map.basemap": new Set([
    "auto",
    "dark",
    "light",
    "satellite",
    "topo",
    "offline-streets",
    "offline-relief",
    "none",
  ]),
  "map.labels": new Set(["none", "some", "all"]),
  "map.colorBy": new Set(["depth", "load", "elevation", "provenance", "rain"]),
});

function cloneLayers(source) {
  const result = {};
  for (const [id, def] of Object.entries(DEFAULT_LAYERS)) {
    const raw = source && typeof source === "object" ? source[id] : undefined;
    const visible =
      raw && typeof raw.visible === "boolean" ? raw.visible : def.visible;
    const rawOpacity =
      raw && typeof raw.opacity === "number" && Number.isFinite(raw.opacity)
        ? raw.opacity
        : def.opacity;
    const opacity = Math.min(1, Math.max(0, rawOpacity));
    result[id] = { visible, opacity };
  }
  if (source && typeof source === "object") {
    for (const [id, raw] of Object.entries(source)) {
      if (Object.hasOwn(result, id) || !raw || typeof raw !== "object") {
        continue;
      }
      const visible = typeof raw.visible === "boolean" ? raw.visible : true;
      const opacity =
        typeof raw.opacity === "number" && Number.isFinite(raw.opacity)
          ? Math.min(1, Math.max(0, raw.opacity))
          : 1;
      result[id] = { visible, opacity };
    }
  }
  return result;
}

function cloneViews(source) {
  if (!Array.isArray(source)) {
    return [];
  }
  return source
    .filter((entry) => entry && typeof entry === "object")
    .map((entry) => structuredClone(entry));
}

export function createDefaultSettings() {
  return {
    demoMode: false,
    motion: "system",
    councilPace: "normal",
    "map.basemap": "auto",
    "map.labels": "some",
    "map.colorBy": "depth",
    "map.layers": cloneLayers(null),
    "map.views": [],
  };
}

function normalizeValue(key, value, fallback) {
  if (key === "demoMode") {
    if (STATIC_BUILD) {
      return true;
    }
    return typeof value === "boolean" ? value : fallback;
  }
  if (Object.hasOwn(ENUM_VALUES, key)) {
    return ENUM_VALUES[key].has(value) ? value : fallback;
  }
  if (key === "map.layers") {
    return value && typeof value === "object"
      ? cloneLayers(value)
      : cloneLayers(fallback);
  }
  if (key === "map.views") {
    return Array.isArray(value) ? cloneViews(value) : cloneViews(fallback);
  }
  return value === undefined ? fallback : value;
}

function cloneValue(key, value) {
  if (key === "map.layers") {
    return cloneLayers(value);
  }
  if (key === "map.views") {
    return cloneViews(value);
  }
  return value;
}

function readStorage() {
  try {
    const raw = window.localStorage.getItem(SETTINGS_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function writeStorage(state) {
  try {
    window.localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore quota or storage restriction errors (e.g. private browsing).
  }
}

function readDemoQueryParam() {
  try {
    const params = new URLSearchParams(window.location.search);
    const demo = params.get("demo");
    if (demo === "1") {
      return true;
    }
    if (demo === "0") {
      return false;
    }
    return null;
  } catch {
    return null;
  }
}

function applyMotionAttribute(motion) {
  if (typeof document !== "undefined" && document.documentElement) {
    document.documentElement.dataset.motion = motion;
  }
}

const defaults = createDefaultSettings();
const listeners = new Map();

function loadInitialState() {
  const next = createDefaultSettings();
  const stored = readStorage();
  if (stored) {
    for (const key of Object.keys(next)) {
      if (Object.hasOwn(stored, key)) {
        next[key] = normalizeValue(key, stored[key], next[key]);
      }
    }
  }
  const demoOverride = readDemoQueryParam();
  if (STATIC_BUILD) {
    next.demoMode = true;
    writeStorage(next);
  } else if (demoOverride !== null) {
    next.demoMode = demoOverride;
    writeStorage(next);
  }
  applyMotionAttribute(next.motion);
  return next;
}

let state = loadInitialState();

function notify(key, value) {
  const keyListeners = listeners.get(key);
  if (keyListeners) {
    for (const fn of Array.from(keyListeners)) {
      fn(cloneValue(key, value), key);
    }
  }
  const wildcardListeners = listeners.get("*");
  if (wildcardListeners) {
    for (const fn of Array.from(wildcardListeners)) {
      fn(cloneValue(key, value), key);
    }
  }
  if (typeof window !== "undefined" && typeof window.dispatchEvent === "function") {
    window.dispatchEvent(
      new CustomEvent(SETTINGS_EVENT, {
        detail: {
          key,
          value: cloneValue(key, value),
          all: settings.all(),
        },
      }),
    );
  }
}

export const settings = {
  get(key) {
    if (Object.hasOwn(state, key)) {
      return cloneValue(key, state[key]);
    }
    if (Object.hasOwn(defaults, key)) {
      return cloneValue(key, defaults[key]);
    }
    return undefined;
  },

  set(key, value) {
    const fallback = Object.hasOwn(defaults, key) ? defaults[key] : undefined;
    const normalized = normalizeValue(key, value, fallback);
    state[key] = normalized;
    if (key === "motion") {
      applyMotionAttribute(normalized);
    }
    writeStorage(state);
    notify(key, normalized);
    return cloneValue(key, normalized);
  },

  subscribe(key, fn) {
    if (typeof fn !== "function") {
      throw new TypeError("settings.subscribe requires a callback function");
    }
    let set = listeners.get(key);
    if (!set) {
      set = new Set();
      listeners.set(key, set);
    }
    set.add(fn);
    return () => {
      set.delete(fn);
      if (set.size === 0) {
        listeners.delete(key);
      }
    };
  },

  all() {
    const copy = {};
    for (const key of Object.keys(state)) {
      copy[key] = cloneValue(key, state[key]);
    }
    return copy;
  },
};
