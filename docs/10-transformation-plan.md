# Transformation plan: WeatherFall → Mansoub (منسوب)

Written 2026-12-08. This document maps each part of the fork to the New Cairo rain and flood use case, then lays out a step-by-step build plan with a check after every step.

## Who uses it, and for what

**Primary user (hackathon):** the operations room of the New Cairo City Authority, or any district ops room. During a rain event they need to answer three questions:
1. Where is the water, and how deep is it?
2. **Why** is it there? Many reports often share one root cause, such as a lift station.
3. Where do the limited trucks and crews go first?

**Later users:** compound managers ("move cars out of the basement"), and residents through a public map. These are out of scope for 10 Dec.

## Concept mapping (fork → Mansoub)

| WeatherFall | Mansoub | Notes |
| --- | --- | --- |
| Hazard dropdown (Hurricane, Tsunami…) | **Scenario**: light rain + lift-station blockage (2 Dec replay) / heavy rain / power cut to a lift station | Arabic labels |
| Magnitude L1–L5 | Rain intensity tier (mm/h bands) | We label it as a scenario input, not a measurement |
| Approach trajectory → epicenter | **Which station fails**, or "auto: let the agent diagnose it from reports" | Auto mode is the hero |
| Sectors energy / water / health / transport / comms | **Substation (energy) → lift station → catchment area → road → critical site (hospital, school)** | A real dependency chain that reuses the cascade engine unchanged |
| `battery_backup_hours` / deadline | **Time to critical**: minutes until a road is impassable or a basement floods | Assumed values, labelled |
| Repair crews | **Suction trucks + station maintenance crews** | 2 Dec facts: 40+ machines, 25 suction trucks (Youm7) |
| Emergency budget | Drop it, or turn it into an "equipment availability" figure | Money is not the bottleneck in an ops room |
| "AI rerouted" node state | **Drained / station restored** | |
| SVI (social vulnerability) | **Criticality**: hospital access, schools, population | |
| Engineering / Social / Finance / Supervisor agents | **Station engineer / public safety / equipment officer / ops-room lead** | Arabic personas |
| *(missing)* | **Triage agent**: Egyptian Arabic report → location, depth class, confidence | New |
| *(missing)* | **Diagnosis agent**: clusters reports on the graph → root-cause station + confidence | New, and this is the hero |
| Topology validator (health needs energy + water + comms) | Drainage rules: every catchment drains to a station, every station has power, no cycles | |
| Live incident timeline | Arabic timeline: "محطة مركز المدينة: انسداد جزئي", "جنوب الأكاديمية: المية لحد الكاوتش" | |
| PDF incident report | **Arabic after-action report** for the ops room | Useful to real officials |
| Admin console (add nodes from OSM) | Hidden for 10 Dec; shown at the final as "add a new district" | Scalability story |
| Intro.js tour | An Arabic 5-step tour | |

## Facts vs. assumptions in the seed

| Item | Status |
| --- | --- |
| City Center lift station (محطة رفع مركز المدينة), 1 of ~30, partial blockage, ~1 h, 12 pumps | **Sourced** (Youm7, Masrawy) |
| Areas south of the Academy, in front of AUC, and the Public Prosecutor area | **Sourced by both outlets** |
| Air Force Hospital area (Youm7 only) / المستثمرين (Masrawy only) | **Single-source**, labelled |
| Station coordinates, catchment boundaries, substation feeding the station | **Assumed**, and must be labelled in the UI |
| Time-to-critical values, truck travel speeds | **Assumed** |

## Step-by-step build

Every step ends with a check. We don't move on until the check passes.

| # | Step | Time (with AI coding) | Done when |
| --- | --- | --- | --- |
| 0 | Baseline commit + `mansoub` branch | 15 m | The upstream app runs from a clean checkout |
| 1 | **Clean base:** SQLite, fallback when the key is missing, raise the rate limit for demos, hide login/admin, delete the prod compose and Miami-only dependencies | 2–3 h | A simulation runs with **no** LLM key, and the UI loads |
| 2 | **Move to New Cairo:** map center, a JSON seed of ~12–15 nodes with real lat/lon, new sector names and legend, drainage validator rules | 3–4 h | The map shows the Tagamoa graph and the validator passes |
| 3 | **Arabic RTL:** `dir="rtl"`, an Arabic font, translated UI copy and tour | 2–3 h | A screenshot reads naturally in Arabic |
| 4 | **Re-skin the simulation:** time-to-critical, trucks and crews, Arabic agent personas, switch the LLM to Gemini (OpenAI-compatible) with Groq fallback, response cache | 3 h | The 2 Dec replay floods the right areas and the station recovers at about T+1h |
| 5 | **Hero: reports → triage → diagnosis → dispatch**, with a reports panel and tool calls shown in the trace | 5–6 h | Four Arabic reports lead to a "City Center station" diagnosis and the plan changes on screen |
| 6 | **Evaluation:** a harness comparing the LLM with a regex baseline on 40–80 real posts; a results card in the UI | 2 h code (+ people for collecting and labelling) | The numbers appear in the UI and in the proposal |
| 7 | **Deploy + video + proposal** | 4–5 h | A public demo link opens, the 5-minute video is uploaded, and the form is submitted |

**Total:** about 22–27 hours of code, plus people's work in parallel.

## People's work (in parallel)

- **Abdullah:** the team, the mentor and the dean's letter, and a Gemini API key.
- **Teammates:**
  - Collect 40–80 real public posts and comments about 2 Dec (Facebook/X), anonymize them, and label each one's area and depth.
  - Try to find the real location of the City Center lift station.
- **Everyone:** read the code after each step. At the final on 28 Dec, the judges will ask questions about it.

## Cut if late (in this order)

1. The Arabic tour
2. The PDF report translation
3. The power-cut scenario
4. The live (non-replay) mode

**Never cut:** the hero diagnosis, the Arabic UI, the honesty labels, and the demo link.
