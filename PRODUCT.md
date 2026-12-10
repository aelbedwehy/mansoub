# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Hackathon judges at the AOU AI Summit 2026 (track: Agentic AI & Autonomous Intelligent Systems). They see Mansoub first in a 4:30 demo video and then live at the final (28–29 Dec 2026, Triumph Luxury Hotel, Cairo), usually on a projector or a laptop held up in front of a panel. They have minutes, not hours, and they judge whether the agentic idea is real, understandable and impressive. They are not New Cairo drainage operators, and the UI is optimised for them (confirmed by Abdullah, 10 Dec 2026).

## Product Purpose

Mansoub (منسوب, "water level") is an agentic flood operations room for New Cairo (Fifth Settlement). On 2 Dec 2026 light rain flooded several districts because one lift station (City Center) was partially blocked; residents' reports from 3–4 places looked unrelated. Mansoub:

1. reads Arabic resident reports and extracts place and water depth;
2. traces each report through a drainage network to the lift station it drains through, with a tool-using agent whose answer is checked by deterministic rules;
3. names the shared fault and plans suction-truck dispatch;
4. (Scenario Lab) lets anyone draw "what if" hazards (rain cells with intensity and duration, station faults, power outages) and watch a five-agent council (Hydrologist, Network Engineer, Field Ops Lead, Risk Auditor, Incident Commander) debate and reach a consensus flood prediction, including the smallest fix that would prevent it.

Success: a judge understands "many reports, one cause" and "agents that argue with evidence" within the first minute, and trusts that the numbers are real.

## Positioning

The agent proposes and deterministic rules decide; every number an agent says must trace to a tool result, and every map element is labelled sourced, derived, assumed, calibrated or reconstructed. Competing flood dashboards show maps; Mansoub shows reasoning that can be checked.

## Operating Context

- Pages: Ops Room (`/flood-ops`, also `/?autoplay=1` for the recorded 2 Dec replay), Scenario Lab (`/lab`), RESILYX (`/resilyx`, a teammate's fictional Greater Cairo heat-stress recovery exercise; `/` currently serves it).
- Demos run on a laptop + projector, possibly with unreliable venue Wi-Fi.
- The demo video is recorded from autoplay URLs with no clicks.
- Stack: FastAPI backend serving vanilla HTML/CSS/JS + Leaflet 1.9.4; no build step; OpenCode Go models for the council, with scripted offline fallback.

## Capabilities and Constraints

- UI language: English, LTR. Arabic appears only as data (residents' reports, the agent's original Arabic summary).
- **Demo mode** (toggle in Settings): every API response comes from bundled fixtures and **zero network requests** happen: no backend calls and no internet (map tiles, fonts and Leaflet are served locally). It must run with Wi-Fi off.
- **Map customisation**: basemap styles (dark / light / satellite / terrain relief / none), per-layer visibility and opacity, colour-by modes (flood depth, station load, elevation, provenance, rain intensity) with a live legend, saved camera views and layer setups, label density, fullscreen and a measure tool.
- Honesty labels (provenance chips) must stay visible; nothing may imply the synthetic network is the real one.
- Accessibility: WCAG AA contrast, keyboard reachable, `prefers-reduced-motion` respected.

## Brand Commitments

- Name: Mansoub / منسوب. No logo asset exists yet.
- Honesty is part of the brand: "we say out loud when the evidence is against us" (decision log 7).

## Evidence on Hand

- Real network data generated from OSM + Copernicus GLO-30: `data/new_cairo/` (36 catchments, 8 stations, 297 pipes, 12,676 detail pipes, 12,684 manholes, 23 landmarks).
- 2 Dec 2026 incident reconstructed from Youm7 and Masrawy: `data/incidents/2026-12-02.json`.
- Hassan, Yassine & Amin (2022) pump cascade: `data/sources/hassan2022_cascade.json`.
- Eval on 27 verified public posts: `data/eval/`.
- No testimonials, users, operators, partners or deployments exist; never invent them.

## Product Principles

1. Show the reasoning, not only the result: the chat, trace and tool calls are the product.
2. Every number is traceable; unverified claims are visibly marked.
3. Works offline on stage: demo mode never depends on the network.
4. One glance tells the story: the first viewport of each page states what is happening and why.
5. Honest by default: provenance and assumptions are always one click away.

## Accessibility & Inclusion

WCAG 2.2 AA contrast; projector legibility (large type, strong contrast at 1080p from the back of a room); full keyboard access; reduced motion honoured.
