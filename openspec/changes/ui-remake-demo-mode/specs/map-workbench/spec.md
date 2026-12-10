## ADDED Requirements

### Requirement: Basemap styles
The map SHALL offer online basemaps (dark, light, satellite, topographic) and offline basemaps (vector streets, terrain relief, none). In demo mode only offline basemaps are offered.

#### Scenario: Switch basemap
- **WHEN** the user picks "Terrain relief" in the basemap picker
- **THEN** the hillshade appears under the network within 500 ms, with its source attribution, and the choice persists after reload

### Requirement: Layers and opacity
Each layer (catchments, stations, trunk pipes, detail pipes, manholes, landmarks, reports, hazards, flood result) SHALL have a visibility toggle and an opacity slider, persisted in settings.

#### Scenario: Fade catchments
- **WHEN** the user sets catchment opacity to 20%
- **THEN** catchment fills render at 20% and stations and pipes are unchanged

### Requirement: Colour-by modes with a live legend
Catchments SHALL be colourable by flood depth, station load, elevation, provenance or rain intensity, with a legend that matches the colours shown.

#### Scenario: Colour by elevation
- **WHEN** the user picks Elevation
- **THEN** catchments are coloured by mean elevation from the DEM and the legend shows the metre range

#### Scenario: No data yet
- **WHEN** the user picks Rain before any scenario ran
- **THEN** catchments paint neutral and the legend says "Run a scenario to colour by rain"

### Requirement: Saved views, labels, fullscreen, measure
The user SHALL be able to save, apply, rename and delete views (camera, layers, colour mode), choose label density (none / some / all), toggle fullscreen and measure distances.

#### Scenario: Restore a view
- **WHEN** the user saves "City Center close-up", changes layers and zoom, then applies the saved view
- **THEN** camera, layers and colour mode return exactly to the saved state

#### Scenario: Measure
- **WHEN** the user measures from City Center station to AUC
- **THEN** the tool shows the straight-line distance in km, and Esc ends the measurement
