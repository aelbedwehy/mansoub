# Admin console and auth

## Sub-features
- `/login` operator login (JWT + HttpOnly cookie)
- `/admin` GIS admin console (add nodes from an OSM search, edit edges), admin-only
- `POST /api/v1/auth/register|login|logout`, `GET /api/v1/auth/me`

## How to get to it (user POV)
No sign-in entry is shown in the Command Center (removed for the hackathon demo). The login and admin routes remain reachable by direct URL.

## Driving it with curl and screenshots
`scripts/screenshot.sh "$RUN_DIR" "$EVID" /login login`.
Proof of protection is at the API, not the page. `GET /admin` returns **200 with the static shell by design** (observed 2026-12-08). The data calls must reject anonymous users: `curl -s -o /dev/null -w '%{http_code}' -X POST "$API/api/v1/nodes" -H 'content-type: application/json' -d '{}'` should return 401 or 403, and `GET "$API/api/v1/auth/me"` should return 401. No admin account exists unless `ADMIN_PASSWORD` is set at startup.

## Gotchas
- The plan to hide this for the hackathon demo (docs/10-transformation-plan.md step 1) landed in clean-base: the header links are gone, the routes stay.
