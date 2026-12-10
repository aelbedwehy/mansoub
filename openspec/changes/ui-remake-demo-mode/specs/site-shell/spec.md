## ADDED Requirements

### Requirement: One visual world across the site
Ops Room, Scenario Lab and RESILYX SHALL share one design system (`frontend/shared/tokens.css`, `shell.css`) and one shell (top nav, settings drawer, demo badge), built to the direction contract in `.impeccable/surfaces/`.

#### Scenario: Same vocabulary
- **WHEN** a judge moves between the three pages
- **THEN** navigation, buttons, chips, panels, type and colour roles are identical in shape and meaning

#### Scenario: Projector legibility
- **WHEN** any page is shown at 1920×1080
- **THEN** body text is at least 16 px, key numbers at least 28 px, and all text meets WCAG AA contrast

### Requirement: Settings drawer
Every page SHALL open a Settings drawer from the shell with: demo mode, motion (system / reduced / full), council pace (fast / normal / cinematic), and map defaults (basemap, labels, colour-by). Settings persist in `localStorage`.

#### Scenario: Keyboard
- **WHEN** the user opens Settings with the keyboard
- **THEN** focus moves into the drawer, Esc closes it and returns focus to the trigger
