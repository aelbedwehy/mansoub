/* Minimal settings store stub implementing OpenSpec ui-remake-demo-mode design section 2.
 * Replaced by Part 1 (ui/foundation) on merge. */

const STORAGE_KEY = "mansoub.settings.v1";

export const DEFAULT_LAYERS = {
  catchments: { visible: true, opacity: 0.55 },
  stations: { visible: true, opacity: 1 },
  trunk: { visible: true, opacity: 1 },
  detail: { visible: true, opacity: 0.6 },
  manholes: { visible: false, opacity: 1 },
  landmarks: { visible: true, opacity: 1 },
  reports: { visible: true, opacity: 1 },
  hazards: { visible: true, opacity: 1 },
  flood: { visible: true, opacity: 1 },
};

const DEFAULTS = {
  demoMode: false,
  motion: "system",
  councilPace: "normal",
  "map.basemap": "auto",
  "map.labels": "some",
  "map.colorBy": "depth",
  "map.layers": DEFAULT_LAYERS,
  "map.views": [],
};

function cloneValue(value) {
  if (value === null || typeof value !== "object") return value;
  try {
    return structuredClone(value);
  } catch {
    return JSON.parse(JSON.stringify(value));
  }
}

function readStore() {
  const merged = cloneValue(DEFAULTS);
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") {
        for (const [k, v] of Object.entries(parsed)) {
          if (k === "map.layers" && v && typeof v === "object") {
            const layers = cloneValue(DEFAULT_LAYERS);
            for (const [lid, cfg] of Object.entries(v)) {
              if (cfg && typeof cfg === "object") {
                layers[lid] = {
                  visible: typeof cfg.visible === "boolean" ? cfg.visible : (layers[lid]?.visible ?? true),
                  opacity: typeof cfg.opacity === "number" ? cfg.opacity : (layers[lid]?.opacity ?? 1),
                };
              }
            }
            merged[k] = layers;
          } else {
            merged[k] = v;
          }
        }
      }
    }
  } catch {
    /* ignore storage errors in private contexts */
  }
  try {
    const params = new URLSearchParams(window.location.search);
    const demoParam = params.get("demo");
    if (demoParam === "1") merged.demoMode = true;
    else if (demoParam === "0") merged.demoMode = false;
  } catch {
    /* ignore URL parsing errors */
  }
  return merged;
}

const state = readStore();
const listeners = new Map();

function applyMotionAttr(motion) {
  if (typeof document !== "undefined" && document.documentElement) {
    document.documentElement.dataset.motion = String(motion || "system");
  }
}

applyMotionAttr(state.motion);

function persist() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    /* ignore quota/storage errors */
  }
}

export const settings = {
  get(key) {
    if (Object.hasOwn(state, key)) return cloneValue(state[key]);
    if (Object.hasOwn(DEFAULTS, key)) return cloneValue(DEFAULTS[key]);
    return undefined;
  },

  set(key, value) {
    const next = cloneValue(value);
    state[key] = next;
    if (key === "motion") applyMotionAttr(next);
    persist();
    const bucket = listeners.get(key);
    if (bucket) {
      for (const fn of bucket) fn(cloneValue(next));
    }
    const wildcard = listeners.get("*");
    if (wildcard) {
      for (const fn of wildcard) fn(key, cloneValue(next));
    }
    try {
      window.dispatchEvent(new CustomEvent("mansoub:settings", { detail: { key, value: cloneValue(next) } }));
    } catch {
      /* ignore */
    }
  },

  subscribe(key, fn) {
    let bucket = listeners.get(key);
    if (!bucket) {
      bucket = new Set();
      listeners.set(key, bucket);
    }
    bucket.add(fn);
    return () => {
      bucket.delete(fn);
    };
  },

  all() {
    return cloneValue(state);
  },
};
