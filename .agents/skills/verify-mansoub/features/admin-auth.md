# Admin console and auth

## Sub-features
- `/login` operator login (JWT + HttpOnly cookie)
- `/admin` GIS admin console (add nodes from an OSM search, edit edges), admin-only
- `POST /api/v1/auth/register|login|logout`, `GET /api/v1/auth/me`

## How to get to it (user POV)
"Sign In" in the Command Center header.

## Driving it with curl and screenshots
`scripts/screenshot.sh "$RUN_DIR" "$EVID" /login login`.
Proof of protection is at the API, not the page. `GET /admin` returns **200 with the static shell by design** (observed 2026-12-08). The data calls must reject anonymous users: `curl -s -o /dev/null -w '%{http_code}' -X POST "$API/api/v1/nodes" -H 'content-type: application/json' -d '{}'` should return 401 or 403, and `GET "$API/api/v1/auth/me"` should return 401. These were not yet executed in the bootstrap run.

## Gotchas
- The plan is to hide this for the hackathon demo (docs/10-transformation-plan.md step 1). Update this file when that lands.
