/* The one place the product name lives. Rename here; the header lockup, the
 * cover hero, document.title and the incident report all read from BRAND.
 * Static <title> text in each HTML file is only a pre-JS fallback. */
export const BRAND = Object.freeze({
  name: "RESILYX Flood Ops",
  nameAr: "عمليات السيول",
  tagline: "Agentic flood operations for New Cairo",
  short: "Many reports, one cause.",
});

/** Set document.title to "<page> · <brand>" (or the brand + tagline for the cover). */
export function setPageTitle(page) {
  document.title = page ? `${page} · ${BRAND.name}` : `${BRAND.name} · ${BRAND.nameAr} — ${BRAND.tagline}`;
}
