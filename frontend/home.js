import { mountShell } from "/static/shared/shell.js";

// Cover sheet: the sheet shell owns the header, nav and settings drawer.
// `page: "home"` matches the design §1 contract; the shell highlights the
// Cover nav item once P1 adds it. The catchment figure is baked into
// home.html at build time (from data/new_cairo/catchments.geojson), so this
// page needs no network and works in demo mode with Wi-Fi off.
mountShell({ page: "home" });
