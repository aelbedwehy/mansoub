# Command Center page

## Sub-features
- Leaflet map with infrastructure nodes and dependency links
- Hazard scenario, magnitude, trajectory, resources panel
- Live Incident Timeline drawer, status counters, sector legend
- Intro.js quick tour (auto on first visit), PDF export button

## How to get to it (user POV)
Open `/` in a browser.

## Driving it with headless Chrome
`scripts/screenshot.sh "$RUN_DIR" "$EVID" / home` (desktop) and `... / home-mobile 390,844`.
Proof: the image shows the map with node icons, the left control panel, and the bottom timeline with "Command Center Ready".

## Gotchas
- The Intro.js tour overlays the first screenshot on a fresh profile. This is expected on first visit.
- Map tiles come from the CARTO CDN, so tiles are blank when offline. Nodes still render.
