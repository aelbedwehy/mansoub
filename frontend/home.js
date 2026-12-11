import { mountShell } from "/static/shared/shell.js";
import { BRAND } from "/static/shared/brand.js";

// Cover: the shell owns header, nav, settings and document.title. The catchment
// figure is baked into home.html (no network, works in demo mode). Brand copy in
// the hero is filled from BRAND so a rename is one edit in shared/brand.js.
mountShell({ page: "home" });
for (const node of document.querySelectorAll("[data-brand]")) {
  const value = BRAND[node.dataset.brand];
  if (value) node.textContent = value;
}
