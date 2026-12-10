---
version: 1
slug: "frontend-ops-html"
primary_target: "frontend/ops.html"
related_targets: ["frontend/lab.html","frontend/resilyx.html"]
---

# Surface brief: Mansoub site (Ops Room, Scenario Lab, RESILYX)

Scope: all three pages share one world. Visitor mode: Experience (hackathon judges, projector and 4:30 video; PRODUCT.md). Build path: code-led. Chosen sketch: `docs/design/chosen-sketch-survey-sheet.html` (+ `.png`); its numbers are placeholders.

Audience and job: a judge must grasp "many reports, one cause" and "agents argue with evidence" within a minute, and trust the numbers. Constraints: English UI, demo mode with zero network, map workbench (basemaps, layers, colour-by, saved views, measure), provenance always visible, WCAG AA, projector legibility.

Memorable moment: the consensus lands in the sheet margin as a stamped survey block while the flooded districts fill in survey blue, band by band.

Unresolved: RESILYX's own map is a fictional Greater Cairo schematic, so it takes the sheet frame and margin but not the New Cairo basemap.

## Direction contract

THESIS: Mansoub is the survey sheet an engineer unfolds on the bonnet: New Cairo drawn in survey colours, with the agents' reasoning written in the sheet margin. It refuses the dark smart-city dashboard of neon KPIs and card grids.

OWN-WORLD: Survey cream #F2EEE3 ground, ink #111111, boundary and contour brown #9A5B2E, survey blue ramp #9CC3E6→#2E6FB0→#1D4E85 for water and flood depth, fault red #C3302A (also the 18% grid), ok green #6E9B4F. Square corners, 1.5px ink rules, legend blocks for chips, grid ticks with coordinates on the map frame, no shadows, no rounded cards, no gradients. Archivo (self-hosted) for everything; Archivo condensed width for margin labels; tabular numerals.

STORY: The judge sees the sheet, the flooded districts in blue and the faulty station in red, reads the margin where each agent writes a ruled entry with traced numbers, and watches the stamped consensus name one cause and the fix. In the lab they draw rain onto the sheet and run it themselves.

FIRST VIEWPORT: a 64px sheet header (Mansoub, Ops Room / Scenario Lab / RESILYX, demo badge, Settings). The left two-thirds is the map sheet, with a 34px sheet title over a full-bleed map framed by red grid ticks. The right third is the margin column, with the primary action (Run 2 Dec replay / Convene council) as a solid ink button at its top, then ruled entries. The map's bottom margin holds the scale bar, legend blocks and source line.

FORM: The Survey Sheet, position 1 of 7 on the ordered list (IMPECCABLE'S PICK). seed:7568cd00c772dbee. Signature interaction: stamping the consensus block into the margin. Motion grammar: 180 ms, pipes drawn by ink stroke, flood filling by depth band, never bounce.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
