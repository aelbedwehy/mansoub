# Tasks

All six parts run in parallel against the contracts in `design.md`. Each part owns its own files. Claude merges the parts, runs every check, screenshots the pages, and runs a second critique.

## P1. Sheet shell, type, controls (branch `polish/shell`; Claude Opus)
- [ ] Self-host the fonts in `frontend/vendor/fonts/` as woff2 with their OFL files: Barlow (400/500/600), Barlow Semi Condensed (500/600), Barlow Condensed (500/600/700), Source Serif 4 (400 and italic 400, optical sizes if available) and Noto Naskh Arabic (400/600). Use Latin subsets plus the Arabic subset. Remove Archivo.
- [ ] Rewrite `frontend/shared/tokens.css` to design §2. Add `[hidden]{display:none!important}`.
- [ ] Add the shell layout from design §1 and the component classes from §2 to `frontend/shared/shell.css`.
- [ ] Update `shell.js` per design §3.
- [ ] Rebuild `frontend/styleguide.html` to show every component in every state.
- [ ] Owns F5, F10, F14–F16, F26–F28, F31, F45, F52, B8, B9, and the shell side of F2 and F13.

## P2. Map label layer (branch `polish/map`; Muse Spark 1.3)
- [x] Implement design §4 in `frontend/shared/map.js` and `map.css`.
- [ ] Owns B1, B6 (map), B7, F9, F20–F23, F29, F30, F47, and the map side of F3, F4 and F6.

## P3. Ops Room (branch `polish/ops`; Claude Opus)
- [x] Rebuild `frontend/ops.*` on the shell:
  - margin in story order: Reports, Trace, Stamp, Plan;
  - each trace step shows tool → input → result → rule check, built from the replay response's trace;
  - replay choreography per F7: reasoning first, then water;
  - one headline with a key-number row (F40);
  - one chip per column (F17);
  - an Evidence drawer for triage accuracy and the legend (F37, F50);
  - one empty-state prompt (F38);
  - mode-badge copy (F25);
  - sources labelled (F6);
  - the Lab link (F51).
- [x] Owns F6–F8, F11 (ops), F17, F25, F37–F40, F46, F50, F51, and the ops side of F2.

## P4. Scenario Lab + model API (branch `polish/lab`; Claude Opus)
- [ ] Backend: add `GET /api/v1/lab/model` and the `trucks_available` input per design §6, with tests.
- [ ] Rebuild `frontend/lab.*` on the shell:
  - the "Simulation parameters" panel from the critique spec;
  - auto-simulate 300 ms after each change;
  - a "Δ vs baseline" strip;
  - stale handling (F4);
  - new rain cells that flood visibly, plus a verdict line (F3);
  - honest consensus copy (F19);
  - hover-linking catchment chips to the map (F18);
  - run-button sublabels (F34);
  - hazard cards with a full border (F32);
  - no mono font (F33);
  - the stepper (F35) and model chips (F36);
  - load bars (F49);
  - the link back to Ops (F51).
- [ ] Owns F1, F3, F4, F11 (lab), F18, F19, F32–F36, F49.

## P5. RESILYX (branch `polish/resilyx`; Muse Spark 1.3)
- [ ] Move `frontend/resilyx.*` into the shell:
  - plate on the left, margin on the right;
  - one Run button;
  - the parameter rows use `.param-row` and `.field`;
  - collapse B2–B4 ties (F42);
  - label the scripted fallback honestly (F42);
  - seed shown without a thousands separator (F41);
  - `nowrap` fix (F43);
  - no node stripes and no overlap on mobile (F44, B10);
  - the "same council method" link (F51).
  - Keep the RESILYX tests green.
- [ ] Owns F12, F41–F44, B10.

## P6. Cover sheet + connections + docs (branch `polish/cover`; Muse Spark 1.3)
- [ ] Add `frontend/home.html|css|js` and the `/` route per design §7, keeping `/?autoplay=1`.
- [ ] Add a decision-log entry.
- [ ] Update the handoff doc pages list.
- [ ] Extend `tools/demo/build_fixtures.py` to record `/api/v1/lab/model`, keeping it tolerant when the endpoint doesn't exist yet.

## Integration (Claude)
- [ ] Merge P1, P2, then P3–P6.
- [ ] Regenerate the demo fixtures.
- [ ] Run the full checks.
- [ ] Take screenshots at 1920, 1440 and 390, in live and demo mode.
- [ ] Run a second impeccable critique, then fix what it finds.
