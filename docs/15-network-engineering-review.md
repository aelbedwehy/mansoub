# Engineering review: synthetic New Cairo sewer network (2026-12-09)

Panel: sanitary-sewer design engineer (Egyptian practice), GIS/hydrology modeller, skeptical judge.
Scope: `openspec/changes/new-cairo-network/design.md` (its final "Revision after research" section) and the generator in `tools/network/build_network.py` as of 19:45 on 2026-12-09. The generator was read but not edited, and it had not produced output when this review was written.

**Labels**
- **VERIFIED:** I opened the source in this session and saw the number. The URL is given.
- **DOC11:** marked V in `docs/11-drainage-network-research.md` by the earlier researcher. I did not reopen it.
- **JUDGEMENT:** our engineering choice, an inference, or arithmetic on sourced numbers.

## 1. Engineering patterns (Egypt and region)

### 1.1 Layout
- **Gravity sewers run under street centrelines.** They branch from the heads of the network toward a trunk on the main axis, and the trunk ends at a lift station at the local low point. JUDGEMENT (standard practice; also the topology rule in SWMManywhere/Pysewer, DOC11).
- **New Cairo is laid out as neighbourhood-scale gravity systems, each with its own station at its outfall.** The stations pump in a chain toward the treatment plant. "Each neighborhood has a pumping station at its outfall, as the final destination of the total drainage network is a treatment plant located on higher elevation than the entire city". VERIFIED, Hassan et al. 2022: https://www.mdpi.com/2073-4441/14/15/2430/htm
- **Pumping chain direction:** "the pumping network starts at El-Mirage and El-Banafseg areas and ends at Imtedad El-Mostasmreen before discharging to the treatment plant". VERIFIED, same URL (text only; I could not see Figure 11a).
- **Fewer stations are better:** "minimizing the number of pump stations in the system is preferable … due to electricity instability". VERIFIED, same URL.
- **Terrain:** 420 m at the SE boundary down to 142 m at the NW, slopes 0–5°, up to 13° on the west side. VERIFIED, same URL.
- **Trunk scale:** a new gravity line ("خط انحدار") for 550k m³/day runs to the **Gabal El Asfar** plant (north-west). Its parts:
  - 384.3k m³/day of it is from New Cairo areas;
  - 40 km long (12 km pipe-jacked, 28 km open cut);
  - Ø 2000–3400 mm;
  - 217 manholes and shafts, 162 of them on the open-cut length.

  VERIFIED, aleqaria 25 Oct 2026: https://www.aleqaria.com.eg/post/details/355734/ . The 162 open-cut manholes over 28 km work out to about 1 per 170 m on very large trunks (JUDGEMENT, arithmetic).

### 1.2 Combined or separate
- **New Cairo is combined.** "the drainage system in New Cairo is combined". VERIFIED (Hassan, URL above).
- **The 2-year storm already overflows the real network** (3,919 m³/d overflow; March 2020: 17,772 m³/d). VERIFIED (Hassan, Table 8).
- **The real system has no rain capacity worth the name.** Hassan's text says it was designed to handle "wastewater loads and ra[in]…" (cut in my extract), yet it fails at the 2-year storm. A model sized by the full rational method is therefore *better* than reality. JUDGEMENT.

### 1.3 Depth before lifting
- **No Egyptian number found.** Code 102 says drops are built so lines come back toward the surface, but the search snippet gives no number. The ECP 101/102 tables were not reachable: the kh.aquaenergyexpo.com PDFs return an HTML block page to curl, and scribd shows no body.
- Ten States §33.2 sets **no maximum**, only "sufficiently deep to receive wastewater from basements and to prevent freezing". VERIFIED: https://www.health.state.mn.us/communities/environment/water/docs/tenstates/tenstatestan2014.pdf
- Model defaults: SWMManywhere `max_depth` 5 m and Pysewer `tmax` 6 m. DOC11.
- **Use 6.0 m.** JUDGEMENT: deep open cut in New Cairo's rocky desert ground is expensive, so 5–6 m is the usual practical limit. Unsourced.

### 1.4 Lift-station catchment size
- About 30 stations (DOC11, ministry) over about 250 km² city area (VERIFIED, Hassan: "total area of about 250 km²") gives **≈ 8.3 km² per station** as a city-wide average. JUDGEMENT, arithmetic.
- The 250 km² is the *whole* city including undeveloped land, so stations in the built-up core are denser. A plausible built-up range is **3–9 km² per station**. JUDGEMENT.

### 1.5 Manhole spacing
| Source | Value | Status |
|---|---|---|
| Ten States §34.1 | ≤ 120 m for ≤ 375 mm; 150 m for 450–750 mm; up to 185 m with modern cleaning equipment; also at every junction and every change of grade, size or alignment | VERIFIED (Ten States URL) |
| SWMManywhere default `max_street_length` | 60 m | DOC11 |
| Egyptian code 102 table 4-11 / 4-7 | Exists; numbers not seen | not verified |
| Egyptian stormwater code (Sept 2025) | 70–100 m for < 800 mm | search snippet only, garbled; not verified |
| New Cairo trunk to Gabal El Asfar | ≈ 170 m for 2–3.4 m pipes | VERIFIED inputs, JUDGEMENT arithmetic |

**Use: split at 60 m.** It is conservative. A manhole sits at every junction, and the spacing check is ≤ 120/150 m.

### 1.6 Minimum diameter
- **200 mm.** Ten States §33.1: "shall not be less than 8 inches (200 mm)". VERIFIED (Ten States URL).
- Pysewer's smallest diameter is 0.2 m. DOC11.

### 1.7 Minimum slopes and velocities
- **Ten States §33.41:** v_full ≥ 0.6 m/s with Manning n = 0.013. Minimum slopes in m/100 m:
  - 200 mm: 0.40; 250: 0.28; 300: 0.22; 375: 0.15; 450: 0.12; 525: 0.10; 600: 0.08; 750: 0.058; 900: 0.046; 1050: 0.037.
  - Pipes ≥ 1200 mm need v_full ≥ 0.9 m/s.

  VERIFIED (Ten States URL).
- **ECP 1998, combined sewer < 700 mm:** design at 2/3 full with v ≥ 0.75 m/s, and v ≥ 0.5 m/s at minimum dry flow. **Separate sewer > 700 mm:** 3/4 full, v ≥ 1.0 m/s. DOC11 (read from a scan).
- **An Egyptian forum lists minimum slopes:** 8″ 0.00325, 12″ 0.0022, 24″ 0.001. Search snippet only, not verified.
- **Generator's slopes:** 0.75 m/s at 2/3 full with n = 0.013 gives 4.2‰ for 200 mm, 2.45‰ for 300 mm, 0.97‰ for 600 mm and 0.29‰ for 1500 mm. JUDGEMENT (my Manning calculation, which agrees with DOC11).
  - Up to 1050 mm these are at or above Ten States.
  - At 1500 mm, 0.29‰ is **below** the Ten States rule for ≥ 1200 mm (0.51‰ for 0.9 m/s full).
- **Pressure pipes in New Cairo:** 2.13–2.28 m/s in the SewerGEMS model. VERIFIED (Hassan, Table 8).

### 1.8 Peak factors
- **Harmon (Ten States):** Qpeak/Qavg = (18+√P)/(4+√P), P in thousands. VERIFIED (Ten States Fig. 1).
- **ECP 1998:** 1 + 14/(4+√P), P in thousands. DOC11 (scan). This is algebraically **the same formula**, so the Egyptian and US practice agree. JUDGEMENT, algebra.
- **At treatment-plant scale, JICA uses peak = daily average × 1.5** (Greater Cairo, Abu Rawash study). VERIFIED: https://openjicareport.jica.go.jp/pdf/11973310.pdf

### 1.9 Per-capita flow and city flow
- **City flow:** 300–350k m³/day. DOC11 (Khattab, aldawla24).
- **Treatment capacity:** a 250,000 m³/day BOT plant for New Cairo (VERIFIED, IFC: https://www.ifc.org/content/dam/ifc/doc/2010/2010-egypt-new-cairo-wastewater-ppp-brief.pdf), plus the 80,000 m³/day older plant (DOC11). That makes 330k m³/day, which matches the 300–350k figure. JUDGEMENT, arithmetic.
- **Population:** 550,000 in 2010, forecast about 3 million by 2029 (VERIFIED, IFC). The target is 4 million (VERIFIED, Hassan).
- **Ten States design flow:** 380 L/cap/day including normal infiltration. VERIFIED (Ten States §11.243).
- **ECP for new cities:** 280–300 L/cap/day water, with sewage ≈ 80% of water. Search snippets only, not verified.
- **Recommendation:** use the measured 325k m³/day shared by area. Use per-capita figures only to get P for the peak factor, taking an equivalent of 0.25 m³/cap/day. JUDGEMENT.

### 1.10 Terrain data
- **Copernicus GLO-30 is a DSM.** DOC11; the file name says so.
- **SRTM 1″ was flown 11–22 Feb 2000** (VERIFIED: https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1). New Cairo was established in 2000 (VERIFIED, Hassan), so SRTM shows mostly **pre-construction ground**. It is a useful cross-check against building bias in GLO-30, though grading since 2000 limits it. JUDGEMENT.

## 2. Critique of the current plan (ranked by impact on realism and defensibility)

Total fix budget: about 1 hour. The minutes are estimates.

1. **Design flow is storm-sized and exceeds the formula's range (high).**
   - **The problem:** `design_flow` applies `C·i·A` to the whole upstream area with C = 0.55. For a 70 km² outlet at tc ≈ 120 min, i ≈ 7.1 mm/h, which gives **≈ 76 m³/s**. The area-scaled average dry flow is **≈ 1.06 m³/s**, so the design flow is about 70× larger.
   - Trunks then hit the 1.5 m cap and get flagged `capacity_exceeded`, and station capacities come out in tens of m³/s.
   - The ECP intensity formula is defined only for tc of 10–120 min. Trunks over about 5 km exceed that.
   - **Why it hurts:** it also contradicts the sourced fact that the real network overflows at the 2-year storm (Hassan). A judge sees a network bigger than reality, and the story "the network can't take rain" disappears.
   - **Fix (20 min):** size the pipes for the sanitary peak: `Q = PF(P)·Q_avg_share + infiltration`, with `PF = 1 + 14/(4+√P)` and P = Q_avg/0.25 m³ per day, in thousands. Then report rain separately as a ratio per station, rain demand ÷ station capacity (2-year intensity, tc clamped to ≤ 120 min). If a combined allowance is wanted, apply rain to road area only, with C = 0.85 and a road share of about 0.3, and clamp tc.
2. **The footprint claim is physically weak for the high-ground points (high, defensibility).**
   - **The heights (DOC11):** City Center ≈ 272 m. AUC is 326 m and the Prosecutor area ≈ 304 m, so they are 30–55 m *above* the station. The South Academy is 238 m and the Air Force Hospital 264 m, both *below* it.
   - **What a blockage does:** a blocked station surcharges its lowest manholes first. Backflow cannot lift 30–55 m. So the South Academy and the hospital (pumped into City Center) are plausible backflow victims, but AUC and the Prosecutor area are not.
   - **The pumping chain points the other way:** Hassan says it *ends* at Imtedad El-Mostasmreen, the east side near AUC. AUC's own station is therefore more likely *downstream* of City Center in the chain. The test passes only if AUC is in City Center's own *gravity* catchment.
   - **Fix (10 min, docs/manifest only):**
     - Keep the check, but word it as "drains through LS-CITY-CENTER", not "flooded by backflow from it".
     - Add the height of each point above the station to the manifest; the checker reports it as I03.
     - In the UI, explain that AUC and Prosecutor flooding is most likely local runoff with nowhere to go, while the low points flood from surcharge.
     - Do not tune parameters to make AUC pass.
3. **The City Center anchor is an office, not a low point (high).**
   - `30.0274, 31.4681` is the authority office "behind the water station" (DOC11). Lift stations sit at terrain lows.
   - Forcing the station onto the nearest street node can put it on a slope. It then captures almost nothing by gravity, and a nearby sink takes the flow.
   - **Fix (15 min):**
     - Place `LS-CITY-CENTER` at the lowest street node, or the largest terrain sink, within **1.0 km** of the anchor.
     - Record the miss distance and the node's elevation percentile in the manifest.
     - Label it "station at the terrain low point nearest the City Center district (assumed)".
4. **DSM building bias (medium-high).**
   - A 3×3 median (90 m) on GLO-30 still sits on roof height wherever buildings fill more than half the window, which is common in compounds.
   - The result is false ridges and pits along streets, and it drives the pit-fill threshold.
   - **Fix (20 min):**
     - Before the median, run a 3×3 **minimum** filter (a grey opening), which biases toward street level.
     - Then, as a validation line, sample SRTM 1″ (keyless skadi URL in DOC11) at the street nodes and report the median and p95 of GLO-30 − SRTM. A p95 above about 8 m means residual building bias.
5. **Voronoi catchments claim desert and compounds (medium).**
   - Cells of edge nodes reach the bbox border, and gated compounds are missing from `network_type="drive"`.
   - The result is too much catchment area (which also inflates the rainfall term) and landmarks "inside" catchments that are really desert.
   - **Fix (10 min):** intersect each dissolved catchment with a 150–200 m buffer around the street edges. Landmarks outside become `outside_network`.
6. **The station count uses whole-city density (medium).**
   - `k = round(30·70.7/250) = 8` assumes the 30 stations are spread over 250 km² *including* undeveloped land. The bbox is mostly built-up, and Hassan says there is one station per neighbourhood. So 8 is a floor, not a target.
   - **Fix (5 min):** keep k = 8 but run and report k ∈ {8, 12}. Accept a station count within 0.6–2.0× of the formula; the checker's M07 does this.
7. **Large-collector velocity rule (low-medium).**
   - The generator applies 0.75 m/s at 2/3 full to every diameter. For D > 700 mm the ECP scan gives v ≥ 1.0 m/s, and Ten States gives ≥ 0.9 m/s full for ≥ 1200 mm.
   - With fix 1 in place, few pipes exceed 700 mm, so the impact is small.
   - **Fix (5 min):** use `MIN_VELOCITY = 0.75 if D <= 0.7 else 1.0` in `manning_smin`.
8. **The routing rule differs from the stated rule (low-medium).**
   - The revision says "edge cost `length × downhill-weighted slope`", which is the SWMManywhere/Pysewer shortest-path idea. The code uses a greedy steepest-descent successor.
   - Greedy descent zigzags on near-flat blocks and does not put trunks on the main axes (90th Street, the Mohamed Naguib axis).
   - **Fix (30–40 min, optional):** after stations are fixed, run Dijkstra from each station over its catchment's edges with cost `L·(1 + 20·max(0, rise/L))·(0.8 if highway ∈ {trunk, primary, secondary} else 1)`, and take each node's path as its sewer. If there is no time, change the design text to say "steepest descent" so the doc matches the code.
9. **The output size breaks the spec (process).** `pipes_detail.geojson` covers every 60 m street segment, which is likely more than 5 MB on its own, while the spec says all of `data/new_cairo/` must be under 3 MB. The generator only shrinks it above 8 MB.
   - **Fix:** amend `docs/12`. Contract files stay ≤ 3 MB, and the detail files go ≤ 8 MB each in `data/new_cairo/detail/`. Alternatively, drop properties the UI does not draw.
10. **Force-main sizing (low).** Diameter is set by served street length. Size it from station capacity instead, at about 1.5–2.0 m/s (Hassan reports 2.1–2.3 m/s in pressure pipes): `D = √(4Q/(π·1.8))`, rounded up to a step. 5 min.
11. **TP-MAIN (note, no fix).**
    - The OSM plant at 29.984, 31.507 is about 2.3 km south of the bbox, on higher ground. That matches Hassan's "treatment plant … on higher elevation than the entire city".
    - The new 550k m³/day gravity line to Gabal El Asfar (north-west) will reverse part of the city's flow direction once built. Mention it as "future state, not modelled".

## 3. Final parameter table

| Parameter | Value | Unit | Basis | Status |
|---|---|---|---|---|
| Study area | lon 31.415–31.525, lat 30.005–30.065 (≈ 70.7) | km² | design revision | JUDGEMENT |
| Ground model | GLO-30, 3×3 min then 3×3 median, bilinear | – | DSM caveat | DOC11 + JUDGEMENT |
| Manhole spacing | split ≤ 60; check ≤ 120 (≤ 375 mm) / 150 (450–750 mm) | m | SWMManywhere; Ten States §34.1 | DOC11; VERIFIED |
| Min diameter | 200 | mm | Ten States §33.1 | VERIFIED |
| Diameter steps | 200, 250, 300, 400, 500, 600, 800, 1000, 1500 | mm | Pysewer | DOC11 |
| Manning n | 0.013 | – | Ten States §33.41 | VERIFIED |
| Design fill, D ≤ 700 mm | 2/3 full, v ≥ 0.75 | m/s | ECP 1998 scan | DOC11 |
| Design velocity, D > 700 mm | ≥ 1.0 (3/4 full) | m/s | ECP 1998 scan (separate sewer) | DOC11 |
| Min slope 200 / 300 / 600 / 1000 mm | 4.2 / 2.45 / 0.97 / 0.49 (generator); Ten States floor 4.0 / 2.2 / 0.8 / ≈ 0.4 | ‰ | Manning calc; Ten States §33.41 | JUDGEMENT; VERIFIED |
| Min cover | 1.0 (1.5 preferred for house connections) | m | none found | JUDGEMENT |
| Max invert depth before a lift | 6.0 | m | Pysewer `tmax`; no Egyptian value found | DOC11 + JUDGEMENT |
| Base station count | k = round(30·A/250) = 8, sensitivity 12 | – | 30 stations; 250 km² | DOC11; VERIFIED (250 km²) |
| City Center station | lowest street node ≤ 1.0 km from 30.0274, 31.4681; 12 pumps | – | district point; pump count | DOC11; position JUDGEMENT |
| Dry-weather average | 325,000 shared by area over 250 km² | m³/day | Khattab; IFC 250k + 80k | DOC11; VERIFIED (250k) |
| Peak factor | 1 + 14/(4+√P), P in thousands, P = Q_avg/0.25 | – | Harmon / Ten States = ECP | VERIFIED (Ten States) / DOC11 |
| Infiltration | 24–95 per km of pipe; use 50 | m³/day/km | ECP 1998 scan | DOC11 + JUDGEMENT |
| Rain (diagnostic only) | i = 750/(tc+10) for tc ≤ 20, else 1000/(tc+20); tc clamped ≤ 120 min; C = 0.85 on roads only | mm/h | ECP 1998 scan | DOC11 + JUDGEMENT |
| Force-main velocity | 1.5–2.0 | m/s | Hassan: 2.1–2.3 modelled | VERIFIED (Hassan) + JUDGEMENT |
| Catchment clip | 150–200 m buffer around streets | m | – | JUDGEMENT |
| TP-MAIN | OSM way 527370455 at 29.984, 31.507 | – | OSM; plant higher than city (Hassan) | DOC11; VERIFIED (Hassan) |

## 4. Validation checks

Implemented in `tools/network_review/check_network.py`. Run it with `.venv/bin/python tools/network_review/check_network.py`. It exits 1 if any must-pass check fails and 2 if there is no output yet.

**Must-pass (M)**

| Code | Check | Pass threshold |
|---|---|---|
| M01 | Contract files present (stations, catchments, pipes, landmarks, manifest) | all 5 |
| M02 | Every catchment `station_id` exists | 100% |
| M03 | Every lift station's `downstream_id` chain is acyclic, has no dangling id, and ends at a `treatment_plant` | 100% |
| M04 | Every landmark is in exactly 1 catchment polygon, or is flagged `outside_network` | 100% |
| M05 | `LM-AUC`, `LM-POLICE-SOUTH` and `LM-PROS` drain through `LS-CITY-CENTER` (own catchment or downstream chain), recomputed from the polygons, not read from the manifest | 3/3 |
| M06 | `LS-CITY-CENTER` has `pumps == 12` and is `sourced` with a URL | yes |
| M07 | Lift-station count vs `30·A/250` | 0.6–2.0× |
| M08 | Diameter never decreases downstream (outgoing ≥ incoming at each node; station nodes exempt) | 0 violations |
| M09 | Gravity pipes meeting the Ten States minimum slope for their diameter (linear between table sizes; > 1050 mm uses v_full 0.9 m/s) | ≥ 95% |
| M10 | Manhole depth ≤ 6.0 m (+0.05 m tolerance) except within 5 m of a lift station | 0 violations |
| M11 | Total design inflow to stations (sum of terminal gravity flows) ÷ area-scaled average dry flow (325k m³/day × A_catchments/250) | 0.8–10× |
| M12 | Total size of `data/new_cairo/` (spec) | ≤ 3 MB |
| M13 | Every feature and landmark has `provenance` ∈ {sourced, derived, assumed} and a non-empty `source` | 100% |

**Advisory (A), printed but they don't fail the run:**
- A01: the manifest `footprint_check.pass` agrees with M05.
- A02: station count within 0.8–1.4×.
- A03: median manhole depth 1.5–4.5 m, with none under 1 m of cover.
- A04: at most 5% of pipes have flow above their 2/3-full capacity.
- A05: manhole spacing ≤ 120/150 m.
- A06: the M11 ratio is 1.2–4×, the sanitary band. Above 4× means rain-dominated sizing.

**Info (I):**
- I01: the single-source landmarks `LM-MOST` and `LM-HOSPITAL`, and whether they are upstream.
- I02: the stations upstream and downstream of City Center.
- I03: the ground height of each flood point relative to City Center.

**Why these thresholds**
- **M11:** the 10× ceiling allows a modest combined allowance. A ratio near 70× is the storm-sizing problem in §2.1.
- **M07:** the wide band reflects that k = 8 is a floor (§2.6).
- **M09:** the 95% allows a few large trunks where rounding or the >1050 mm rule bites.

## 5. One-slide explanation

**English**
- The real New Cairo sewer map is not public. We **derive a plausible one** from OpenStreetMap streets and Copernicus 30 m terrain, using the method of published tools (SWMManywhere, Pysewer).
- Pipes follow streets downhill. Pipe sizes, slopes and depths follow Egyptian-code and Ten States rules, and a lift station is added wherever a pipe would go deeper than 6 m.
- **Sourced facts:** about 30 lift stations, the City Center station and its 12 pumps, a combined system, 300–350k m³/day of city flow, and terrain falling from SE to NW.
- **Assumed:** every station position (City Center included), every pipe, the catchment edges and the pumping order. The map says "synthetic model".
- **Validation:** 13 automatic engineering checks. The reported flood areas are tested against the model, not drawn into it. AUC and the Prosecutor area sit 30–55 m above the station, so their flooding was likely local runoff rather than backflow.

**العربي**
- خريطة الصرف الحقيقية للتجمع مش منشورة، فإحنا **بنستنتج شبكة معقولة** من شوارع OpenStreetMap وتضاريس Copernicus بدقة 30 متر، بنفس طريقة أدوات منشورة زي SWMManywhere وPysewer.
- المواسير بتمشي تحت الشوارع مع الميل الطبيعي. أقطارها وميولها وأعماقها ماشية على قواعد الكود المصري ومعايير Ten States، وأي ماسورة هتنزل أعمق من 6 متر بنحط قبلها محطة رفع.
- **الحاجات اللي ليها مصدر:** حوالي 30 محطة رفع، ومحطة مركز المدينة وفيها 12 طلمبة، والشبكة مشتركة (صرف وأمطار)، والمدينة بتصرف 300 لـ 350 ألف م³ في اليوم، والأرض بتنزل من الجنوب الشرقي للشمال الغربي.
- **الحاجات اللي افترضناها:** أماكن كل المحطات (ومنها مركز المدينة)، وكل المواسير، وحدود الأحواض، وترتيب الضخ. وعشان كده الخريطة مكتوب عليها "نموذج تقديري".
- **التحقق:** 13 فحص هندسي أوتوماتيك. مناطق الغرق اللي اتبلّغ عنها بنختبرها على النموذج، ومش بنرسمها فيه. الأمريكية والنائب العام أعلى من المحطة بـ 30 لـ 55 متر، فالأرجح إن الغرق عندهم كان من مية المطر اللي ملهاش مخرج، مش من رجوع الصرف.

## 6. Results on generator output

**Not run: the generator had not produced output.** When this review was finished (2026-12-09), `data/new_cairo/` was empty and the checker printed `no generator output yet` and exited 2. The checker's self-test passes: `.venv/bin/python -m pytest tools/network_review -q` gives 6 passed.

**What to expect from the code as read**
- **M12 will likely fail** (pipes_detail size; §2.9).
- **M11 will likely fail** high if the rational term stays on the whole area (§2.1).
- **M05 depends on the anchor and catchment size** (§2.2–2.3).
- **M09 may show a few 1500 mm failures** (§2.7).

Re-run the checker after the generator finishes and paste its table here.

## Could not verify
- **The current Egyptian code (ECP 101/102, 2010+):** minimum slope table, manhole spacing table 4-11, maximum depth, minimum cover, per-capita sewage. The PDFs on kh.aquaenergyexpo.com return an HTML block page, scribd shows no body, arab-eng.org returned HTTP 522, and the UNECE/Aqualia case study and the World Bank P3 brief returned 403. The ECP numbers above rely on the docs/11 reading of the 1998 scan.
- **The ECP per-capita figure** (280–300 L/c/d for new cities) and **the "sewage = 80% of water" rule:** search snippets only.
- **Hassan Figure 11a** (the pumping chain map): text only. Exact station positions and the City Center station location remain unknown.
- **Population of New Cairo today:** sources range from about 0.3M (CAPMAS, snippet) to 3M (decree, snippet).
- **Whether the Gabal El Asfar trunk is in service,** and which districts it will take.
- **Building heights in the bbox, and GLO-30's acquisition years:** not checked. The SRTM-vs-GLO-30 comparison was not run.
