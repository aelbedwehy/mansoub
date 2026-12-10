# RESILYX repository baseline

- **Audit date** 10 December 2026
- **Target** [`mansoub-team/mansoub` at `0344c925`](https://github.com/mansoub-team/mansoub/commit/0344c925bf710b0b7c4b9705717af1778f5d6916)
- **Default branch** `main`
- **Upstream** [WeatherFall at `c9c27b9c`](https://github.com/roberto3554/WeatherFall/commit/c9c27b9c4ab2306c60d593bd624b76d5a5a6af91)

The upstream commit is the direct parent of Mansoub's first fork commit, `712e2eb136b0966695fe2b6267f450ad14c70199`. It was also the upstream default-branch head when checked. The repository preserves the [WeatherFall MIT license](../../LICENSE) and [original README](../upstream-weatherfall-README.md). The audited checkout was clean before running the existing app and tests.

See the [requirement-to-code map and progress manifest](TRACEABILITY.md), [data inventory](data_inventory.md), and [tracked file inventory](file_inventory.txt).

## Environment and reproduction

The baseline ran on Windows build 26300 using Git `2.56.0.windows.4`, Python `3.12.14`, Node.js `24.20.0`, and npm `11.19.0`. The app used loopback FastAPI, a disposable SQLite database, no LLM key, and the repository's in-process fallback on an unreachable local Redis address. The flood API smoke used recorded agent replay. Python dependencies were resolved from the repository's requirement files. The exact installed versions are recorded locally in `pip-freeze.txt`.

Run from a clean checkout using a local Python 3.12 installation. The example assumes a fresh `./.venv` and unused port `8020`. On Windows, from the repository root:

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
npm ci --no-audit --no-fund
$demoDb = (Join-Path $PWD 'verification/evidence/local-baseline/mansoub.db').Replace('\', '/')
New-Item -ItemType Directory (Split-Path $demoDb) -Force | Out-Null
$env:DATABASE_URL = "sqlite+aiosqlite:///$demoDb"
$env:REDIS_URL = 'redis://127.0.0.1:1/0'
$env:LLM_CACHE_MODE = 'replay'
$env:LLM_MODEL = '!!cliproxy:claude-sonnet-5-5'
Remove-Item Env:LLM_API_KEY, Env:GROQ_API_KEY -ErrorAction SilentlyContinue
& ./.venv/Scripts/python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8020
```

Open `http://127.0.0.1:8020/` for the Arabic ops room and start the 2 December replay. Inspect `http://127.0.0.1:8020/login` and `/openapi.json` separately. The legacy WeatherFall cascade is served at `/cascade`. It uses a separate model from the New Cairo replay. See the [existing startup instructions](../../README.md#quick-start) for the documented `uv` workflow and recorded-agent replay configuration.

## Checks on the unmodified checkout

| Check | Observed result |
| --- | --- |
| `python -m pytest -q backend tools/network tools/network_review` | 133 passed. The installed FastAPI test client emitted one Starlette deprecation warning. |
| `python -m pytest -q backend` with `MANSOUB_DATA_DIR` pointing at `data/new_cairo` | 111 passed with the same deprecation warning. |
| `python tools/network_review/check_network.py` | All 13 mandatory checks passed. Three advisory checks failed (`A03`, `A05` and `A06`). |
| `python -m compileall -q backend` | Passed. |
| `python -m pip check` | No broken requirements found. |
| `npm ci --no-audit --no-fund` | Installed 74 packages from the existing lockfile. |
| `npm run lint` | Passed. |
| `npm run spec:validate` | 9 passed, 0 failed. The existing specs emitted requirement-length warnings. |
| `docker compose config` and stack startup | Passed on GitHub-hosted Ubuntu 24.04 after the separately documented development database correction. |
| GitHub Actions | No tracked `.github/workflows/` in the audited commit. |

## Runtime evidence

| Surface | Observed result |
| --- | --- |
| `/`, `/login`, `/cascade`, `/openapi.json` | All returned HTTP 200. The OpenAPI snapshot contained 24 paths. The login page loaded. An operator sign-in was outside the key-free smoke. |
| `/api/v1/topology` and `/api/v1/topology/validate` | Both returned HTTP 200. The legacy graph contained 12 nodes and 19 edges. Validation returned one warning and zero critical issues. |
| `/api/v1/network` and `/api/v1/eval/latest` | Both returned HTTP 200. The New Cairo model and existing report-triage evaluation loaded. |
| `/api/v1/incidents/replay` | HTTP 200. The recorded agent-mode replay returned eight reconstructed reports, 15 trace steps and a modeled dispatch plan without an LLM key. |
| Legacy synthetic simulation | Dispatch and polling returned HTTP 200. The run completed with seven events, six of which included debate records. |
| Browser replay and screenshots | Edge rendered the login form and displayed the New Cairo model layers. Autoplay completed with eight reports, 15 trace steps, and the dispatch plan visible. No JavaScript errors were reported in the successful run. An earlier isolated attempt failed to resolve the Leaflet CDN at `unpkg.com`; the browser workflow depends on access to that CDN. |

Local verification evidence is under `verification/evidence/2026-12-10-resilyx-baseline/`. It includes `openapi.json`, `api-summary.json`, `legacy-simulate-summary.json`, `browser-recheck-summary.json`, `home-replay-complete.png`, `login-recheck.png`, the dependency snapshot, and the test outputs.

## Docker Compose verification

The unmodified runtime built and started, then the API's actual PostgreSQL connection failed because the driver required TLS and the bundled development PostgreSQL service rejected the upgrade. [Initial workflow run](https://github.com/mansoub-team/mansoub/actions/runs/48633358240).

Commit `7080496966706228da2790f3212f8d88839fa41b` marks the bundled database connection mode explicitly in the development Compose file. The repeat run passed configuration, startup, PostgreSQL from the API container, Redis connectivity, Celery inspection, UI and login routes, topology, and incident replay. The simulation result was verified both through HTTP and through the real worker's `SUCCESS` result in Redis. [Passing workflow and artifacts](https://github.com/mansoub-team/mansoub/actions/runs/48633835991).

## Gate disposition

**M0 / PH-00 passed.** The local browser evidence and the successful Compose run cover the baseline runtime. The initial failure and its correction are preserved in GitHub Actions. The existing New Cairo workflow is described in the [team handoff](../17-team-handoff.md).
