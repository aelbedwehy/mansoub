# Public-demo image for Mansoub (tagamoa-flood-ops).
#
# Build context is the REPO ROOT (see deploy/docker-compose.yml):
#   docker build -f deploy/Dockerfile -t mansoub:local .
#
# Runtime needs nothing but the image + a /app/state volume for SQLite.
# No Postgres, no Redis (in-process fallback), no build-time secrets.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/backend \
    DATABASE_URL=sqlite+aiosqlite:////app/state/mansoub.db

WORKDIR /app

# System libs needed to compile lovepotion (scipy/geopandas/osmnx stack: GEOS, PROJ, spatialindex).
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    libgeos-dev \
    libproj-dev \
    libspatialindex-dev \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first (better layer caching).
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

# App code + static frontend + runtime seed/incident data.
COPY backend/ /app/backend/
COPY frontend/ /app/frontend/
COPY data/ /app/data/

# Belt-and-braces: never ship a local SQLite DB, raw eval labels, or
# ad-hoc trace dumps even if the build context contains them.
# (posts.template.csv is intentionally KEPT; only posts.csv goes.)
RUN rm -f /app/data/*.db /app/data/mansoub.db \
        /app/data/eval/posts.csv \
        /app/data/trace_*.json /app/data/latest_trace.json \
    && find /app/data -name '*.db' -delete \
    && find /app/data -name 'posts.csv' -delete

# Non-root runtime user; /app/state holds the SQLite file (mounted volume).
RUN groupadd --system --gid 10001 mansoub && \
    useradd --system --uid 10001 --gid mansoub --home-dir /app --no-create-home mansoub && \
    mkdir -p /app/state && \
    chown -R mansoub:mansoub /app

VOLUME /app/state

WORKDIR /app/backend

USER mansoub

EXPOSE 8000

# python:3.12-slim has no curl; probe with the stdlib instead.
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/topology', timeout=8).getcode() == 200 else 1)"

# Behind Caddy: trust X-Forwarded-* so client IPs / rate limits are correct.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
