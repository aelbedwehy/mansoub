/* Mansoub zero-network demo transport (design section 3).
 * Classic (non-module) script: MUST be loaded first before any other script
 * so window.fetch is wrapped before page modules execute. */
(function initMansoubDemo() {
  "use strict";

  const SETTINGS_KEY = "mansoub.settings.v1";
  const MANIFEST_URL = "/static/demo/manifest.json";
  const FIXTURE_BASE = "/static/demo/";
  const PACE_SCALES = {
    fast: 0.4,
    normal: 1.0,
    cinematic: 1.8,
  };

  /* ---------- Settings & URL sync ---------- */

  function readSettings() {
    try {
      const raw = window.localStorage.getItem(SETTINGS_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch (_err) {
      return {};
    }
  }

  function writeSettings(next) {
    try {
      window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(next));
    } catch (_err) {
      /* Storage may be unavailable in restricted contexts; proceed in-memory. */
    }
  }

  function resolveDemoMode() {
    const stored = readSettings();
    // Static public build (meta injected by tools/static/build_static.py): always on.
    if (document.querySelector('meta[name="mansoub-static"]')) {
      if (stored.demoMode !== true) {
        writeSettings({ ...stored, demoMode: true });
      }
      return true;
    }
    const params = new URLSearchParams(window.location.search);
    const param = params.get("demo");
    if (param === "1" || param === "true") {
      if (stored.demoMode !== true) {
        writeSettings({ ...stored, demoMode: true });
      }
      return true;
    }
    if (param === "0" || param === "false") {
      if (stored.demoMode !== false) {
        writeSettings({ ...stored, demoMode: false });
      }
      return false;
    }
    return Boolean(stored.demoMode);
  }

  function getCouncilPaceScale() {
    const stored = readSettings();
    const pace = typeof stored.councilPace === "string" ? stored.councilPace : "normal";
    return Object.hasOwn(PACE_SCALES, pace) ? PACE_SCALES[pace] : 1.0;
  }

  /* ---------- Pure-JS SHA-256 (synchronous, works on HTTP without crypto.subtle) ---------- */

  const SHA256_K = new Uint32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ]);

  function sha256Hex(text) {
    const bytes = new TextEncoder().encode(text);
    const bitLen = bytes.length * 8;
    const padLen = ((bytes.length + 9 + 63) >> 6) << 6;
    const buf = new Uint8Array(padLen);
    buf.set(bytes);
    buf[bytes.length] = 0x80;
    const view = new DataView(buf.buffer);
    view.setUint32(padLen - 8, Math.floor(bitLen / 0x100000000), false);
    view.setUint32(padLen - 4, bitLen >>> 0, false);

    let h0 = 0x6a09e667;
    let h1 = 0xbb67ae85;
    let h2 = 0x3c6ef372;
    let h3 = 0xa54ff53a;
    let h4 = 0x510e527f;
    let h5 = 0x9b05688c;
    let h6 = 0x1f83d9ab;
    let h7 = 0x5be0cd19;

    const w = new Uint32Array(64);
    for (let offset = 0; offset < padLen; offset += 64) {
      for (let i = 0; i < 16; i += 1) {
        w[i] = view.getUint32(offset + i * 4, false);
      }
      for (let i = 16; i < 64; i += 1) {
        const s0 = ((w[i - 15] >>> 7) | (w[i - 15] << 25)) ^ ((w[i - 15] >>> 18) | (w[i - 15] << 14)) ^ (w[i - 15] >>> 3);
        const s1 = ((w[i - 2] >>> 17) | (w[i - 2] << 15)) ^ ((w[i - 2] >>> 19) | (w[i - 2] << 13)) ^ (w[i - 2] >>> 10);
        w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
      }
      let a = h0;
      let b = h1;
      let c = h2;
      let d = h3;
      let e = h4;
      let f = h5;
      let g = h6;
      let h = h7;
      for (let i = 0; i < 64; i += 1) {
        const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
        const ch = (e & f) ^ (~e & g);
        const temp1 = (h + S1 + ch + SHA256_K[i] + w[i]) >>> 0;
        const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
        const maj = (a & b) ^ (a & c) ^ (b & c);
        const temp2 = (S0 + maj) >>> 0;
        h = g;
        g = f;
        f = e;
        e = (d + temp1) >>> 0;
        d = c;
        c = b;
        b = a;
        a = (temp1 + temp2) >>> 0;
      }
      h0 = (h0 + a) >>> 0;
      h1 = (h1 + b) >>> 0;
      h2 = (h2 + c) >>> 0;
      h3 = (h3 + d) >>> 0;
      h4 = (h4 + e) >>> 0;
      h5 = (h5 + f) >>> 0;
      h6 = (h6 + g) >>> 0;
      h7 = (h7 + h) >>> 0;
    }

    return [h0, h1, h2, h3, h4, h5, h6, h7]
      .map((v) => v.toString(16).padStart(8, "0"))
      .join("");
  }

  /* ---------- Canonical JSON & deterministic helpers ---------- */

  function canonicalValue(val) {
    if (val === null || typeof val !== "object") {
      return val;
    }
    if (Array.isArray(val)) {
      return val.map(canonicalValue);
    }
    const out = {};
    const keys = Object.keys(val).sort();
    for (const k of keys) {
      if (val[k] !== undefined) {
        out[k] = canonicalValue(val[k]);
      }
    }
    return out;
  }

  function canonicalJson(val) {
    return JSON.stringify(canonicalValue(val));
  }

  function bodyHash16(parsedBody) {
    return sha256Hex(canonicalJson(parsedBody)).slice(0, 16);
  }

  function deterministicLatencyMs(seedKey) {
    const hex = sha256Hex(seedKey).slice(0, 8);
    const num = Number.parseInt(hex, 16);
    return 150 + (num % 251);
  }

  function abortError() {
    if (typeof DOMException === "function") {
      return new DOMException("The operation was aborted.", "AbortError");
    }
    const err = new Error("The operation was aborted.");
    err.name = "AbortError";
    return err;
  }

  function sleepWithSignal(ms, signal) {
    if (signal && signal.aborted) {
      return Promise.reject(abortError());
    }
    if (ms <= 0) {
      return Promise.resolve();
    }
    return new Promise((resolve, reject) => {
      const timer = window.setTimeout(() => {
        if (signal) signal.removeEventListener("abort", onAbort);
        resolve();
      }, ms);
      function onAbort() {
        window.clearTimeout(timer);
        reject(abortError());
      }
      if (signal) {
        signal.addEventListener("abort", onAbort, { once: true });
      }
    });
  }

  /* ---------- Lab preset matching & nearest fallback ---------- */

  function roundCoord(n) {
    return typeof n === "number" && Number.isFinite(n) ? Math.round(n * 1e5) / 1e5 : n;
  }

  function normalizeShape(shape) {
    if (!shape || typeof shape !== "object") return null;
    if (shape.kind === "circle") {
      return {
        kind: "circle",
        lat: roundCoord(Number(shape.lat)),
        lon: roundCoord(Number(shape.lon)),
        radius_m: Math.round(Number(shape.radius_m) * 10) / 10,
      };
    }
    if (shape.kind === "polygon" && Array.isArray(shape.ring)) {
      return {
        kind: "polygon",
        ring: shape.ring.map((pt) => [roundCoord(Number(pt[0])), roundCoord(Number(pt[1]))]),
      };
    }
    return canonicalValue(shape);
  }

  function normalizeHazardForEquality(h) {
    if (!h || typeof h !== "object") return null;
    const base = { type: h.type };
    if (h.type === "rain") {
      base.shape = normalizeShape(h.shape);
      base.intensity_mm_h = Math.round(Number(h.intensity_mm_h) * 100) / 100;
      base.duration_min = Math.round(Number(h.duration_min) * 100) / 100;
    } else if (h.type === "station_fault") {
      base.station_id = String(h.station_id || "");
      base.capacity_pct = Math.round(Number(h.capacity_pct) * 100) / 100;
    } else if (h.type === "power_outage") {
      base.shape = normalizeShape(h.shape);
      base.duration_min = Math.round(Number(h.duration_min) * 100) / 100;
      base.backup_pct = Math.round(Number(h.backup_pct) * 100) / 100;
    } else {
      return canonicalValue(h);
    }
    return base;
  }

  function hazardSignature(hazards) {
    if (!Array.isArray(hazards)) return "";
    const parts = hazards.map((h) => canonicalJson(normalizeHazardForEquality(h))).sort();
    return JSON.stringify(parts);
  }

  function shapeCentroid(shape) {
    if (!shape || typeof shape !== "object") return null;
    if (shape.kind === "circle" && Number.isFinite(Number(shape.lat)) && Number.isFinite(Number(shape.lon))) {
      return [Number(shape.lon), Number(shape.lat)];
    }
    if (shape.kind === "polygon" && Array.isArray(shape.ring) && shape.ring.length > 0) {
      let sx = 0;
      let sy = 0;
      for (const pt of shape.ring) {
        sx += Number(pt[0]) || 0;
        sy += Number(pt[1]) || 0;
      }
      return [sx / shape.ring.length, sy / shape.ring.length];
    }
    return null;
  }

  function summarizeHazards(hazards) {
    const list = Array.isArray(hazards) ? hazards : [];
    const types = new Set();
    const stations = new Set();
    let rainCount = 0;
    let maxIntensity = 0;
    let maxDuration = 0;
    let lonSum = 0;
    let latSum = 0;
    let geoCount = 0;
    for (const h of list) {
      if (!h || typeof h !== "object") continue;
      if (h.type) types.add(h.type);
      if (h.type === "rain") {
        rainCount += 1;
        maxIntensity = Math.max(maxIntensity, Number(h.intensity_mm_h) || 0);
        maxDuration = Math.max(maxDuration, Number(h.duration_min) || 0);
      } else if (h.type === "station_fault" && h.station_id) {
        stations.add(String(h.station_id));
      } else if (h.type === "power_outage") {
        maxDuration = Math.max(maxDuration, Number(h.duration_min) || 0);
      }
      const c = shapeCentroid(h.shape);
      if (c) {
        lonSum += c[0];
        latSum += c[1];
        geoCount += 1;
      }
    }
    return {
      count: list.length,
      types,
      stations,
      rainCount,
      maxIntensity,
      maxDuration,
      centroid: geoCount > 0 ? [lonSum / geoCount, latSum / geoCount] : null,
    };
  }

  function hazardDistance(a, b) {
    const sa = summarizeHazards(a);
    const sb = summarizeHazards(b);

    const allTypes = new Set([...sa.types, ...sb.types]);
    let sharedTypes = 0;
    for (const t of sa.types) {
      if (sb.types.has(t)) sharedTypes += 1;
    }
    const typeDist = allTypes.size > 0 ? 1 - sharedTypes / allTypes.size : 0;

    let stationPenalty = 0;
    if (sa.stations.size > 0 || sb.stations.size > 0) {
      const allSt = new Set([...sa.stations, ...sb.stations]);
      let sharedSt = 0;
      for (const s of sa.stations) {
        if (sb.stations.has(s)) sharedSt += 1;
      }
      stationPenalty = 1 - sharedSt / allSt.size;
    }

    const intensityDist = Math.abs(sa.maxIntensity - sb.maxIntensity) / 60;
    const countDist = Math.abs(sa.rainCount - sb.rainCount) / 3;
    const durationDist = Math.abs(sa.maxDuration - sb.maxDuration) / 120;

    let geoDist = 0;
    if (sa.centroid && sb.centroid) {
      const dLon = sa.centroid[0] - sb.centroid[0];
      const dLat = sa.centroid[1] - sb.centroid[1];
      geoDist = Math.hypot(dLon, dLat) / 0.1;
    }

    return typeDist * 3.0 + stationPenalty * 2.5 + intensityDist * 1.2 + countDist * 1.0 + geoDist * 0.8 + durationDist * 0.4;
  }

  function matchLabPreset(manifest, pathname, parsedBody) {
    const presets = Array.isArray(manifest && manifest.lab_presets) ? manifest.lab_presets : [];
    if (presets.length === 0) return null;

    const isCouncil = pathname === "/api/v1/lab/council";
    const hazards = parsedBody && Array.isArray(parsedBody.hazards) ? parsedBody.hazards : null;
    if (!hazards || hazards.length === 0) return null;

    const sig = hazardSignature(hazards);
    for (const preset of presets) {
      if (hazardSignature(preset.hazards) === sig) {
        const file = isCouncil ? preset.council_file : preset.simulate_file;
        return {
          file,
          url: FIXTURE_BASE + file,
          contentType: isCouncil ? "application/x-ndjson" : "application/json",
          stream: isCouncil,
          presetId: preset.id,
          fallbackPreset: null,
          fallbackPresetName: null,
        };
      }
    }

    let best = presets[0];
    let bestDist = Infinity;
    for (const preset of presets) {
      const dist = hazardDistance(hazards, preset.hazards);
      if (dist < bestDist) {
        bestDist = dist;
        best = preset;
      }
    }
    const file = isCouncil ? best.council_file : best.simulate_file;
    return {
      file,
      url: FIXTURE_BASE + file,
      contentType: isCouncil ? "application/x-ndjson" : "application/json",
      stream: isCouncil,
      presetId: best.id,
      fallbackPreset: best.id,
      fallbackPresetName: best.name || best.id,
    };
  }

  /* ---------- Core fixture matcher ---------- */

  function parseBodyInput(body) {
    if (body === undefined || body === null || body === "") return null;
    if (typeof body === "string") {
      try {
        return JSON.parse(body);
      } catch (_err) {
        return null;
      }
    }
    if (typeof body === "object") return body;
    return null;
  }

  function matchFixture(manifest, rawUrl, body, explicitMethod) {
    if (!manifest || typeof manifest !== "object") return null;

    let parsedUrl;
    try {
      parsedUrl = new URL(String(rawUrl), window.location.href);
    } catch (_err) {
      return null;
    }
    if (parsedUrl.origin !== window.location.origin || !parsedUrl.pathname.startsWith("/api/")) {
      return null;
    }

    const parsedBody = parseBodyInput(body);
    const method = (explicitMethod || (parsedBody !== null ? "POST" : "GET")).toUpperCase();
    const pathname = parsedUrl.pathname;
    const routes = manifest.routes || {};

    if (method === "POST" && (pathname === "/api/v1/lab/simulate" || pathname === "/api/v1/lab/council")) {
      return matchLabPreset(manifest, pathname, parsedBody);
    }

    if (parsedBody !== null) {
      const key = method + " " + pathname + "#" + bodyHash16(parsedBody);
      if (Object.hasOwn(routes, key)) {
        const entry = routes[key];
        return {
          file: entry.file,
          url: FIXTURE_BASE + entry.file,
          contentType: entry.content_type || "application/json",
          stream: Boolean(entry.stream),
          presetId: entry.preset_id || null,
          fallbackPreset: null,
          fallbackPresetName: null,
        };
      }

      if (method === "POST" && pathname === "/api/v1/resilyx/runs" && Array.isArray(manifest.resilyx_runs)) {
        // Recorded grid covers severity x backup profile x crews; budget/horizon/seed snap to defaults.
        let best = null;
        let bestDist = Infinity;
        for (const run of manifest.resilyx_runs) {
          const i = run.input;
          const dist =
            (i.severity === parsedBody.severity ? 0 : 100) +
            (i.backup_profile === parsedBody.backup_profile ? 0 : 50) +
            Math.abs(i.crews - Number(parsedBody.crews));
          if (dist < bestDist) {
            bestDist = dist;
            best = run;
          }
        }
        if (best) {
          return {
            file: best.file,
            url: FIXTURE_BASE + best.file,
            contentType: "application/json",
            stream: false,
            presetId: null,
            fallbackPreset: null,
            fallbackPresetName: null,
          };
        }
      }

      if (method === "POST" && pathname === "/api/v1/incidents/diagnose" && Array.isArray(parsedBody.reports)) {
        const texts = parsedBody.reports.map((r) => (r && typeof r.text === "string" ? r.text.trim() : ""));
        const textKey = sha256Hex(JSON.stringify(texts)).slice(0, 16);
        const byTexts = manifest.diagnose_by_texts || {};
        if (Object.hasOwn(byTexts, textKey)) {
          const entry = byTexts[textKey];
          return {
            file: entry.file,
            url: FIXTURE_BASE + entry.file,
            contentType: entry.content_type || "application/json",
            stream: false,
            presetId: null,
            fallbackPreset: null,
            fallbackPresetName: null,
          };
        }
      }
    }

    const plainKey = method + " " + pathname;
    if (Object.hasOwn(routes, plainKey)) {
      const entry = routes[plainKey];
      return {
        file: entry.file,
        url: FIXTURE_BASE + entry.file,
        contentType: entry.content_type || "application/json",
        stream: Boolean(entry.stream),
        presetId: entry.preset_id || null,
        fallbackPreset: null,
        fallbackPresetName: null,
      };
    }

    return null;
  }

  /* ---------- Activation ---------- */

  // Live-API build (injected by tools/static/build_static.py --live-api): requests
  // go to the live same-origin API (Pages Function proxy) unless the user has
  // switched demo mode on; unreachable API (network error / 502/503/504) falls
  // back to the recorded fixture. Without this meta behaviour is unchanged.
  const liveFallback = Boolean(document.querySelector('meta[name="mansoub-live-fallback"]'));

  const demoOn = resolveDemoMode();
  let manifestData = null;
  let manifestPromise = null;

  const nativeFetch = window.fetch.bind(window);

  if (!demoOn && !liveFallback) {
    window.MANSOUB_DEMO = {
      on: false,
      ready: Promise.resolve(null),
      fixtureFor() {
        return null;
      },
    };
    return;
  }

  function loadManifest() {
    if (manifestData) return Promise.resolve(manifestData);
    if (!manifestPromise) {
      manifestPromise = (async () => {
        try {
          const res = await nativeFetch(MANIFEST_URL);
          if (!res.ok) throw new Error("Demo manifest HTTP " + res.status);
          const data = await res.json();
          manifestData = data;
          return data;
        } catch (err) {
          manifestPromise = null;
          throw err;
        }
      })();
    }
    return manifestPromise;
  }

  // Kick off eager manifest load so fixtureFor() is ready promptly.
  const readyPromise = loadManifest().then(
    (data) => data,
    () => null,
  );

  function buildHeaders(match) {
    const headers = new Headers({
      "Content-Type": match.contentType,
      "X-Demo-Mode": "1",
    });
    if (match.fallbackPreset) {
      headers.set("X-Demo-Fallback", match.fallbackPreset);
    }
    if (match.fallbackPresetName) {
      headers.set("X-Demo-Fallback-Name", match.fallbackPresetName);
    }
    if (match.stream) {
      headers.set("Cache-Control", "no-cache");
    }
    return headers;
  }

  function buildNdjsonStream(rawText, signal) {
    const lines = rawText.split("\n").filter((line) => line.trim().length > 0);
    const records = lines.map((line) => JSON.parse(line));
    const encoder = new TextEncoder();
    const scale = getCouncilPaceScale();
    let cancelled = false;

    return new ReadableStream({
      async start(controller) {
        try {
          for (let i = 0; i < records.length; i += 1) {
            if (cancelled) return;
            if (signal && signal.aborted) {
              controller.error(abortError());
              return;
            }
            const rec = records[i];
            const delayMs = Math.round((Number(rec.delay_ms) || 0) * scale);
            if (delayMs > 0) {
              await sleepWithSignal(delayMs, signal);
            }
            if (cancelled) return;
            if (signal && signal.aborted) {
              controller.error(abortError());
              return;
            }
            const eventObj = rec.event !== undefined ? rec.event : rec;
            controller.enqueue(encoder.encode(JSON.stringify(eventObj) + "\n"));
          }
          if (!cancelled) {
            controller.close();
          }
        } catch (err) {
          if (cancelled) return;
          controller.error(err);
        }
      },
      cancel() {
        cancelled = true;
      },
    });
  }

  function isRequestLike(input) {
    return Boolean(
      input &&
        typeof input === "object" &&
        typeof input.url === "string" &&
        typeof input.clone === "function",
    );
  }

  async function extractRequestDetails(input, init) {
    const isReq = isRequestLike(input);
    const rawUrl = isReq ? input.url : String(input);
    const method = ((init && init.method) || (isReq ? input.method : "GET")).toUpperCase();
    const signal = (init && init.signal) || (isReq ? input.signal : undefined);

    let bodyText = null;
    if (init && init.body !== undefined && init.body !== null) {
      bodyText = typeof init.body === "string" ? init.body : String(init.body);
    } else if (isReq && method !== "GET" && method !== "HEAD") {
      try {
        bodyText = await input.clone().text();
      } catch (_err) {
        bodyText = null;
      }
    }
    return { rawUrl, method, signal, bodyText };
  }

  async function serveFixture(match, signal, latencyMs) {
    if (!match) {
      await sleepWithSignal(latencyMs, signal);
      return new Response(JSON.stringify({ detail: "Not available in demo mode" }), {
        status: 503,
        statusText: "Service Unavailable",
        headers: {
          "Content-Type": "application/json",
          "X-Demo-Mode": "1",
        },
      });
    }

    const fixtureRes = await nativeFetch(match.url, { signal });
    if (!fixtureRes.ok) {
      console.warn("[mansoub-demo] Fixture file missing:", match.url);
      return new Response(JSON.stringify({ detail: "Not available in demo mode" }), {
        status: 503,
        statusText: "Service Unavailable",
        headers: {
          "Content-Type": "application/json",
          "X-Demo-Mode": "1",
        },
      });
    }

    const rawText = await fixtureRes.text();
    await sleepWithSignal(latencyMs, signal);

    if (match.stream) {
      const stream = buildNdjsonStream(rawText, signal);
      return new Response(stream, {
        status: 200,
        statusText: "OK",
        headers: buildHeaders(match),
      });
    }

    return new Response(rawText, {
      status: 200,
      statusText: "OK",
      headers: buildHeaders(match),
    });
  }

  // Live-fallback mode: flip the shell.js header badge (rendered as .mode-chip
  // with .mode-chip__where) to "Recorded · server busy" once a request falls
  // back to fixtures. Best-effort DOM update; no shell.js changes needed.
  function markServerBusy() {
    try {
      const badge = document.querySelector(".mode-chip");
      if (!badge || badge.dataset.serverBusy === "1") {
        return;
      }
      badge.dataset.serverBusy = "1";
      badge.dataset.mode = "demo";
      const where = badge.querySelector(".mode-chip__where");
      if (where) {
        if (where.previousElementSibling) {
          where.previousElementSibling.textContent = "Recorded";
        }
        where.textContent = " · server busy";
      }
    } catch (_err) {
      /* Badge update is decorative; the fixture response still stands. */
    }
  }

  function isFallbackStatus(status) {
    return status === 502 || status === 503 || status === 504;
  }

  // Live-first transport (--live-api build): try the live API, fall back to
  // the recorded fixture demo mode would serve when the server is unreachable.
  if (!demoOn && liveFallback) {
    window.fetch = async function mansoubLiveFetch(input, init) {
      const isReq = isRequestLike(input);
      const rawUrl = isReq ? input.url : String(input);
      let parsedUrl;
      try {
        parsedUrl = new URL(rawUrl, window.location.href);
      } catch (_err) {
        return nativeFetch(input, init);
      }

      if (parsedUrl.origin !== window.location.origin || !parsedUrl.pathname.startsWith("/api/")) {
        return nativeFetch(input, init);
      }

      let liveRes = null;
      let liveFailed = false;
      try {
        liveRes = await nativeFetch(input, init);
      } catch (_err) {
        liveFailed = true;
      }

      if (!liveFailed && liveRes && !isFallbackStatus(liveRes.status)) {
        return liveRes;
      }
      if (liveRes && liveRes.body && typeof liveRes.body.cancel === "function") {
        try {
          await liveRes.body.cancel();
        } catch (_err) {
          /* Ignore; we are replacing the body with the fixture. */
        }
      }

      const { method, signal, bodyText } = await extractRequestDetails(input, init);
      let manifest = null;
      try {
        manifest = await loadManifest();
      } catch (_err) {
        manifest = null;
      }
      const match = matchFixture(manifest, parsedUrl.href, bodyText, method);
      const delayKey = method + " " + parsedUrl.pathname + "|" + (bodyText || "");
      const latencyMs = deterministicLatencyMs(delayKey);
      if (!match) {
        if (liveFailed) {
          throw new TypeError("Failed to fetch");
        }
        return liveRes;
      }
      markServerBusy();
      return serveFixture(match, signal, latencyMs);
    };

    window.MANSOUB_DEMO = {
      on: false,
      ready: readyPromise,
      fixtureFor(url, body, method) {
        return matchFixture(manifestData, url, body, method);
      },
    };
    return;
  }

  window.fetch = async function mansoubDemoFetch(input, init) {
    const isReq = isRequestLike(input);
    const rawUrl = isReq ? input.url : String(input);
    let parsedUrl;
    try {
      parsedUrl = new URL(rawUrl, window.location.href);
    } catch (_err) {
      return nativeFetch(input, init);
    }

    if (parsedUrl.origin !== window.location.origin || !parsedUrl.pathname.startsWith("/api/")) {
      return nativeFetch(input, init);
    }

    const { method, signal, bodyText } = await extractRequestDetails(input, init);
    const manifest = await loadManifest();
    const match = matchFixture(manifest, parsedUrl.href, bodyText, method);
    const delayKey = method + " " + parsedUrl.pathname + "|" + (bodyText || "");
    const latencyMs = deterministicLatencyMs(delayKey);

    if (!match) {
      console.warn("[mansoub-demo] No fixture for", method, parsedUrl.pathname);
    }
    return serveFixture(match, signal, latencyMs);
  };

  window.MANSOUB_DEMO = {
    on: true,
    ready: readyPromise,
    fixtureFor(url, body, method) {
      return matchFixture(manifestData, url, body, method);
    },
  };
})();
