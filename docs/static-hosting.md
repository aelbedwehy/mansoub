# Static hosting (Cloudflare Pages)

The public copy of Mansoub needs no backend. `frontend/shared/demo.js` already answers every
`/api/*` call from recorded fixtures in `frontend/demo/`; the static build just forces that mode on.

## Build

```sh
python3 tools/static/build_static.py        # writes dist/ (gitignored), prints size + largest files
```

`dist/` holds `index.html` (`/`), `flood-ops.html`, `lab.html`, `resilyx.html`, `styleguide.html`
(Pages serves `foo.html` at `/foo`, so query strings such as `/lab?preset=east-cell` work),
`static/` (a copy of `frontend/`), `404.html`, `favicon.ico`, `_headers` and `_redirects`.
`/?autoplay=1` is redirected to `/flood-ops?autoplay=1` by a tiny inline script in the root page.

Every HTML file carries `<meta name="mansoub-static" content="1">`. With it, demo mode is always on:
the Settings switch shows on and disabled ("This public copy runs on recorded data."), `?demo=0` is
ignored, and the header badge reads "Recorded · offline-ready". Without the tag (the FastAPI app) nothing changes.

Left out of the build: the legacy WeatherFall console (`/cascade`, `/login`, `/admin`, redirected to `/`)
and `/map-workbench` (dev page that falls back to unpkg.com). Limits: 25 MiB per file, 20,000 files.

## Preview locally

```sh
npx -y wrangler@4 pages dev dist --port 8788      # then open http://127.0.0.1:8788
```

## Deploy

```sh
npx wrangler@4 pages deploy dist --project-name <name> --branch main
```

## Live API behind a Pages Function proxy (`--live-api`)

The public site at `https://resilyx.elbedwehy.tech` keeps same-origin `/api/*`
calls, but they reach the live Python API on the VPS instead of fixtures.
A Cloudflare Pages Function (`cloudflare/functions/api/[[path]].js`) proxies
every method on `/api/*` to the upstream origin and streams the body back
unbuffered (the council endpoint streams NDJSON):

```sh
python3 tools/static/build_static.py --live-api   # writes dist/ + build/pages/functions/
cd build/pages && npx wrangler@4 pages deploy ../../dist --project-name resilyx --branch main
```

`wrangler` picks up `./functions` from the cwd, so the deploy must run from
`build/pages/` with the built `dist/` as the directory argument.

- With `--live-api` the forced-demo `<meta name="mansoub-static">` is NOT
  injected; `<meta name="mansoub-live-fallback" content="1">` is injected
  instead. `frontend/shared/demo.js` then lets requests go live unless the
  user has switched demo mode on.
- If an `/api/*` request fails (network error or 502/503/504), demo.js serves
  the recorded fixture demo mode would serve and flips the header badge to
  "Recorded · server busy". Any other status (including 4xx) passes through.
- Without the meta (default build) behaviour is unchanged: demo mode is
  forced on and no `/api` call leaves the browser.
- The proxy never forwards cookies.

Environment variables on the Pages project:

| Variable      | Meaning                                                              | Default                              |
|---------------|----------------------------------------------------------------------|--------------------------------------|
| `API_ORIGIN`  | Upstream API origin (scheme + host, no path)                         | `https://resilyx-api.elbedwehy.tech` |
| `PROXY_SECRET`| When set, sent as `X-Resilyx-Proxy` so the VPS can allowlist the proxy | (unset: header omitted)              |

The proxy copies `content-type` and `accept` from the browser request, sets
`X-Forwarded-For` / `X-Real-IP` from `CF-Connecting-IP`, passes the upstream
status and `content-type` back with `Cache-Control: no-store`, and answers
502 `{"detail":"api_unavailable"}` when the upstream is unreachable.

## Live vs recorded

- Live in the browser: all pages, maps (offline basemap in `static/basemap/`, no tile servers), charts, drawing hazards, Settings.
- Recorded (fixtures from the real engine, `tools/demo/build_fixtures.py`): the 2 Dec replay, Lab simulate and council,
  RESILYX runs, triage and diagnosis.
  - Lab with custom hazards plays the nearest recorded preset and says so.
  - RESILYX answers severity, backup profile and crews from a recorded grid; budget, horizon and seed snap to the defaults.
  - Ops "Add a resident's report" only reads the first three recorded replay reports (R-001 to R-003); other text shows a hint instead of a result.
- Regenerate fixtures against the backend with `python tools/demo/build_fixtures.py`, then rebuild.
