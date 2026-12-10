// Scenario Lab smoke check (ui-polish P4). Usage:
//   NODE_PATH=/tmp/shots-tool/node_modules node verification/lab/lab-check.cjs http://127.0.0.1:8064 [outdir]
// Asserts: a station capacity change auto-simulates and updates the results;
// drawing a rain cell adds a hazard that floods; at 1920 the document never
// scrolls and the map stays in view while the margin scrolls.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");

const exe = process.env.CHROME || process.env.HOME + "/Library/Caches/ms-playwright/chromium-1255/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing";
const base = process.argv[2] || "http://127.0.0.1:8064";
const out = process.argv[3];

(async () => {
  const browser = await chromium.launch({ executablePath: exe });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(base + "/lab?preset=dec2-replay", { waitUntil: "networkidle" });
  await page.waitForFunction(() => window.__labMetrics.simCount >= 1);
  const before = await page.evaluate(() => ({ n: window.__labMetrics.simCount, flooded: window.__labMetrics.flooded, delta: document.querySelector("#delta-strip").textContent }));
  assert.equal(before.flooded, 14, "2 Dec preset should flood 14 districts");

  // 1. Restore City Center to 100%: the flood should disappear without clicking Simulate.
  await page.fill("#cap-LS-CITY-CENTER", "100");
  await page.press("#cap-LS-CITY-CENTER", "Tab");
  await page.waitForFunction((n) => window.__labMetrics.simCount > n, before.n);
  const after = await page.evaluate(() => ({ flooded: window.__labMetrics.flooded, delta: document.querySelector("#delta-strip").textContent, status: document.querySelector("#run-status").textContent }));
  assert.equal(after.flooded, 0, "restoring City Center should leave every district dry");
  assert.notEqual(after.delta, before.delta, "Δ strip should update");
  assert.match(after.status, /Up to date/);
  const verdict = await page.locator(".mwb-verdict, [class*='verdict']").first().textContent().catch(() => "");
  assert.match(verdict || "", /No district floods/, "verdict line should explain the dry result");

  // 2. Trucks: lowering the fleet changes nothing in the flood but is sent (F1: only changed fields).
  const sent = [];
  page.on("request", (r) => { if (r.url().endsWith("/api/v1/lab/simulate")) sent.push(r.postDataJSON()); });
  await page.fill("#param-trucks", "10");
  await page.press("#param-trucks", "Tab");
  await page.waitForFunction(() => document.querySelector("#run-status").textContent.startsWith("Up to date"));
  await page.waitForTimeout(400);
  const last = sent.at(-1);
  assert.equal(last.trucks_available, 10);
  assert.equal(last.params, undefined, "untouched model parameters must not be sent (F1)");

  // 3. Draw-tool smoke: a rain cell drawn mid-map floods with the default values (F3).
  await page.click("#reset-btn");
  await page.fill("#cap-LS-CITY-CENTER", "100");
  await page.press("#cap-LS-CITY-CENTER", "Tab");
  await page.click('[aria-label="Remove hazard R1"]');
  await page.click('.lab-tool[data-tool="rain-circle"]');
  const box = await page.locator("#map-mount").boundingBox();
  const cx = box.x + box.width * 0.35, cy = box.y + box.height * 0.45;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.move(cx + 40, cy, { steps: 4 });
  await page.mouse.up();
  await page.waitForFunction(() => document.querySelectorAll(".lab-hazard").length === 1);
  await page.waitForFunction(() => document.querySelector("#run-status").textContent.startsWith("Up to date"));
  await page.waitForTimeout(500);
  const drawn = await page.evaluate(() => window.__labMetrics.flooded);
  assert.ok(drawn > 0, "a new rain cell should flood at least one district, got " + drawn);

  // 4. Layout: the document never scrolls and the map stays in view.
  await page.locator("#margin").evaluate((m) => { m.scrollTop = m.scrollHeight; });
  await page.mouse.wheel(0, 3000);
  await page.waitForTimeout(300);
  const layout = await page.evaluate(() => {
    const r = document.querySelector("#map-mount").getBoundingClientRect();
    const m = document.querySelector("#margin");
    return { docScroll: document.scrollingElement.scrollHeight - innerHeight, y: window.scrollY, mapTop: r.top, mapBottom: r.bottom, marginScrolled: m.scrollTop > 0 };
  });
  assert.ok(layout.docScroll <= 0 && layout.y === 0, "document must not scroll: " + JSON.stringify(layout));
  assert.ok(layout.mapTop >= 0 && layout.mapBottom <= 1080, "map must stay in view: " + JSON.stringify(layout));
  assert.ok(layout.marginScrolled, "the margin is the scroller");
  if (out) await page.screenshot({ path: out + "/check-drawn-cell-1920.png" });

  assert.deepEqual(errors, [], "page errors");
  await browser.close();
  console.log("lab-check ok", JSON.stringify({ before: before.flooded, after: after.flooded, drawn, layout }));
})().catch((e) => { console.error("lab-check FAILED:", e.message); process.exit(1); });
