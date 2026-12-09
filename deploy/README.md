# Mansoub public-demo deploy notes (Linux VPS + existing Caddy)

All commands run on the server, from the repo root — except the ones in
`deploy/` which run from `deploy/`. Nothing here needs Docker on your laptop.

## 0. One-time server setup

```sh
cp deploy/.env.deploy.example deploy/.env.deploy
# then edit deploy/.env.deploy:
#   SECRET_KEY   <- output of: openssl rand -hex 32   (REQUIRED, >= 32 chars)
#   ALLOWED_ORIGINS=https://<your-real-domain>
# Leave LLM_API_KEY / LLM_MODEL empty unless you want the live LLM gateway.
```

Paste `deploy/Caddyfile.snippet` into the server Caddyfile, replace
`mansoub.example` with the real domain, and reload:

```sh
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy reload
```

## 1. Build

```sh
docker build -f deploy/Dockerfile -t mansoub:demo .
```

## 2. Start

```sh
cd deploy
docker compose up -d --build
```

## 3. Logs

```sh
docker logs -f mansoub_demo
# startup is healthy when you see uvicorn "Application startup complete"
# (a "[WARNING] network data dir ... falling back to fixture" line is
# expected: data/new_cairo is not shipped, the baked-in fixture is used.)
```

## 4. Health check (on the server)

```sh
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8095/api/v1/topology
curl -s http://127.0.0.1:8095/api/v1/topology | head -c 200; echo
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8095/
# plus container health:
docker inspect --format '{{.State.Health.Status}}' mansoub_demo
```

Then open `https://<your-real-domain>/` in a browser (through Caddy).

## 5. Update to a new version

```sh
git pull
docker build -f deploy/Dockerfile -t mansoub:demo .
cd deploy
docker compose up -d
# the SQLite DB lives in the mansoub_state volume and survives the update.
```

## 6. Rollback

```sh
# tag the previous image before updating so you can go back:
docker tag mansoub:demo mansoub:prev          # BEFORE the update
# ... if the new version misbehaves:
docker tag mansoub:prev mansoub:demo
cd deploy && docker compose up -d
```

State rollback (only if the DB itself is the problem — this DELETES demo data):

```sh
cd deploy
docker compose down
docker volume rm mansoub-demo_mansoub_state
docker compose up -d
```

## Pre-flight checklist (before EVERY public deploy)

- [ ] `deploy/.env.deploy` exists on the server, is NOT in git
      (`git status --porcelain --ignored deploy/ | grep env.deploy` shows `!!`),
      and `SECRET_KEY` is a fresh `openssl rand -hex 32` value.
- [ ] `ADMIN_PASSWORD` is NOT set anywhere (no admin account on the demo).
- [ ] No secrets baked into the image:
      `docker history --no-trunc mansoub:demo | grep -i -E 'key|secret|pass'`
      prints nothing, and
      `docker run --rm --env-file deploy/.env.deploy mansoub:demo env | sort`
      shows only the vars from `.env.deploy`.
- [ ] `ALLOWED_ORIGINS` is the real `https://` domain (not localhost, no `*`).
- [ ] Health endpoint returns 200 (section 4) and `/` returns 200.
- [ ] Caddy serves the domain with TLS and the security headers from the
      snippet (`curl -sI https://<domain>/ | grep -i -E 'strict|nosniff|policy|frame'`).
