## ADDED Requirements

### Requirement: The map never leaves the view
On every page with a map or plate, the map SHALL stay visible while the user scrolls the margin column. On desktop, the margin column SHALL be the only element that scrolls. Below 900 px, the map SHALL be sticky under the header.

#### Scenario: Scroll the Ops margin on a projector
- **WHEN** the Ops Room is open at 1920×1080 after the replay and the user scrolls the margin to its end
- **THEN** the document does not scroll and the whole map stays inside the viewport

#### Scenario: Scroll on a phone
- **WHEN** the Lab is open at 390×844 and the user scrolls down through the parameters
- **THEN** the map stays visible under the header

### Requirement: Calibrated simulation parameters
The Lab SHALL load parameter defaults and ranges from `GET /api/v1/lab/model`, SHALL send only the parameters the user changed, and SHALL offer a reset to the calibrated values.

#### Scenario: Touching a parameter keeps the calibration
- **WHEN** the `dec2-replay` preset is loaded and the user moves runoff C from 0.50 to 0.55
- **THEN** the simulation still floods districts that drain through City Center, and no other parameter is sent

### Requirement: Connected pages
The cover sheet at `/` SHALL link to all three pages. Ops SHALL link to `/lab?preset=dec2-replay`. The Lab consensus SHALL link to `/flood-ops?autoplay=1`. `/?autoplay=1` SHALL still run the Ops replay.

#### Scenario: From diagnosis to experiment
- **WHEN** the Ops replay finishes and the user follows "Test this in the Scenario Lab"
- **THEN** the Lab opens with the 2 Dec hazards loaded and not yet run
