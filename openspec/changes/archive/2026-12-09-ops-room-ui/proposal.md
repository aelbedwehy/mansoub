# Proposal: ops-room-ui

## Why

Judges will see this project through a 5-minute video and a demo link. Today the landing page is a Miami command center in English. The core loop from `incident-diagnosis` is API-only: Arabic reports, then a station diagnosis, then a dispatch plan.

This change gives that loop an Arabic, RTL operations-room screen. The 2 Dec story has to play out on the map in the first 30 seconds, and every number on screen has to say where it came from.

## What Changes

- **New landing page `/`: غرفة عمليات منسوب.** It is an Arabic RTL page with:
  - a Leaflet map of New Cairo showing catchments, stations, landmarks and pipes when available;
  - a reports feed;
  - an agent trace panel;
  - a dispatch plan panel.
- **Replay button.** It plays the 2 Dec incident:
  1. Reports drop onto the map at their `t_offset_min`, on a compressed clock.
  2. Affected catchments highlight.
  3. The diagnosed station turns red.
  4. The truck allocation appears.
- **Live report box.** The operator types an Arabic report. It is triaged and pinned, and the diagnosis re-runs over all reports on screen.
- **Mode badge.** Shows whether the run used the agent (`agent`), rules (`rules`), or a recorded cache (`replay`). This is honest about what the judge is seeing.
- **Provenance legend and chips.** Every station, catchment and number shows one of: `مصدر`, `مشتق`, `افتراض`, `معاد بناؤه`.
- **Old command center moves to `/cascade`.** It is linked from the ops page as «محاكاة الانهيار المتسلسل». Its content does not change in this change.

**Out of scope:**
- Translating the old cascade page.
- The intro tour.
- PDF export.
- Mobile layouts narrower than 768 px. They stay usable but are not polished.
- Photos.
- Accounts.

**Hackathon criteria served:**
- Presentation & Demo (the video's hero moment).
- Usability for an Arabic-speaking ops room.
- Real-World Impact (the honesty labels).

## Capabilities

### New Capabilities
- `ops-room`: the operator-facing Arabic screen that shows incidents on the drainage network, runs replays and live triage, and displays the diagnosis, trace and plan with provenance.

### Modified Capabilities
None.

## Impact

- **New files:** `frontend/ops.html`, `frontend/ops.js`, `frontend/ops.css`.
- **`backend/main.py`:**
  - `GET /` serves `ops.html`.
  - New `GET /cascade` serves the old `index.html`.
  - The old page's internal links that point to `/` as "home" are updated to `/cascade` only where needed for it to keep working.
- **Consumes:**
  - `GET /api/v1/network`
  - `POST /api/v1/incidents/replay`
  - `POST /api/v1/triage`
  - `POST /api/v1/incidents/diagnose`

  All four come from `incident-diagnosis`.
- **No new runtime dependency.** Leaflet comes from the CDN the page already uses. The font is IBM Plex Sans Arabic from Google Fonts.
