# InsightPulse — Claude Code project guide

Social-media **competitive-intelligence** SaaS: track competitors' social accounts,
collect their posts, run AI analysis, and surface benchmarks / recommendations /
hooks / dashboards. Monorepo: `backend/` (FastAPI) + `frontend/` (React/Vite),
Postgres via Docker.

## Setup & run — step by step

**Prerequisites:** Docker Desktop, Python 3.10+, Node 20+.

### Step 1 — Start Postgres (Docker)
```bash
cd insightpulse
docker compose up -d
```
Listens on host port **5433** (→ container 5432). Check: `docker compose ps` shows
`insightpulse_db … (healthy)`.

### Step 2 — Backend: create `.env` (first time only)
```bash
cd insightpulse/backend
cp .env.example .env
```
Then edit `backend/.env`:
- Keep the DB defaults (they match docker-compose).
- Quick **mock demo** → set `USE_MOCK_PROVIDER=true`.
- **Real data** → keep `USE_MOCK_PROVIDER=false` and set `APIFY_API_TOKEN=<your token>`.

### Step 3 — Backend: install dependencies (first time / if `.venv` missing)
```bash
cd insightpulse/backend
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

### Step 4 — Backend: apply database migrations
```bash
cd insightpulse/backend
.venv/Scripts/alembic.exe upgrade head
```

### Step 5 — Backend: run the API (127.0.0.1:8010)
```bash
cd insightpulse/backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```
Verify: `curl http://127.0.0.1:8010/health` → `{"status":"ok",...}`. Interactive docs
at `http://127.0.0.1:8010/docs`.

### Step 6 — Frontend: install dependencies (first time only)
```bash
cd insightpulse/frontend
npm install
```

### Step 7 — Frontend: run the dev server (5174, in the CORS allowlist)
```bash
cd insightpulse/frontend
npm run dev -- --port 5174 --strictPort
```
(The API base URL defaults to `http://localhost:8010`; no frontend `.env` needed for
local dev.)

### Step 8 — Open the app
Go to **http://localhost:5174** → **Sign up** → add a competitor → connect an Instagram
account (e.g. `nike`) → **Sync**. A real sync takes **~60–90s** (live scrape) — wait for
it, then the followers/posts appear.

> **Windows/PowerShell:** use `C:\...` paths (not `/c/...`) and `.venv\Scripts\...`; run
> each command on its own line or chain with `;` (PowerShell 5.1 has no `&&`).

## Verifying changes

Backend (test DB `insightpulse_test` is auto-created by fixtures; needs Postgres up):
```bash
cd insightpulse/backend && .venv/Scripts/python.exe -m pytest -q      # ~265 tests
```
Frontend (there is **no** unit-test runner — these are the gates):
```bash
cd insightpulse/frontend && npx tsc -b && npx eslint . && npx vite build
```

## Architecture

- **Backend = hexagonal / clean:** `app/domain` (entities, exceptions) → `app/application`
  (interfaces = ports, services) → `app/infrastructure` (repositories, providers, models).
  SQLAlchemy 2.0 (`Mapped`/`mapped_column`), Alembic migrations, Pydantic schemas,
  JWT auth (access + refresh, bcrypt via passlib).
- **Frontend:** React 19 + TypeScript + Vite + Tailwind v4 + shadcn/ui built on
  **Base UI** (`@base-ui/react`, NOT radix) + React Query + React Router v8 + Recharts
  + Axios. Routes are lazy-loaded (`src/router/index.tsx`).
- **Owner-scoping:** every resource is scoped `user → competitor → social_account → post`.
  Cross-user access returns **404** (never leaks existence).
- **Error envelope:** all API errors are `{"error": {"code","message","details"}}`
  (see `app/api/errors.py`).
- **Dedup:** upserts use unique constraints + `ON CONFLICT DO NOTHING` (re-sync never
  duplicates posts, and does **not** update existing rows).

## Social data providers (important)

Selection lives in `app/infrastructure/providers/registry.py` and is **strict**:
- **`MockSocialProvider`** — deterministic synthetic data, **dev only**, enabled *only*
  via `USE_MOCK_PROVIDER=true` (rejected in production).
- **`RealSocialProvider`** — production; fetches live data via a swappable vendor
  (`SocialDataSource`, currently `ApifyDataSource`). Missing credentials →
  `ProviderNotConfiguredError` → **503** (never fake data).
- Live-capable platforms: **Instagram, TikTok, YouTube, X**. **Facebook/LinkedIn are
  mock-only** (no vendor). Env: `USE_MOCK_PROVIDER`, `SOCIAL_DATA_VENDOR`,
  `APIFY_API_TOKEN`, `SOCIAL_HTTP_TIMEOUT_SECONDS`. See `docs/providers.md`.
- ⚠️ Only the **Instagram** Apify mapper is verified against real actor output;
  TikTok/YouTube/X mappers are best-effort (`sources/apify_source.py` → `_SPECS`).

## Media proxy

`GET /api/v1/media/proxy?url=…` (`app/api/v1/media.py`) fetches whitelisted CDN images
server-side (Instagram/TikTok/etc. block cross-origin hotlinking). Frontend routes
post thumbnails + avatars through it (`src/lib/media.ts`, `PostThumbnail`, `ProfileAvatar`).
Instagram CDN serves the proxy fine; **TikTok CDN blocks server-side fetch** → TikTok
thumbnails can't be shown (graceful placeholder + "watch original" link instead).

## Gotchas (cost real time before)

- **Stale server on 8010:** `uvicorn --reload` can leave an orphaned worker after its
  reloader dies (worker has a different PID). If code changes aren't reflected, kill the
  listener on 8010 (`netstat -ano | findstr :8010` → `taskkill /PID <pid> /T /F`) and
  restart clean — before debugging the code.
- **Real syncs take 60–90s** (live Apify scrape). The frontend sync request timeout is
  set to 120s per-request (`features/social-accounts/api.ts`); the global axios timeout
  is 15s. A sync that "does nothing" is usually still running — wait, then refresh.
- **Instagram signed URLs expire** (hours–days); re-sync refetches fresh ones.

## Deployment

`docker-compose.prod.yml` + `backend/Dockerfile` + `frontend/Dockerfile` (nginx serves
the SPA and proxies `/api`). Required secrets in `.env` (see `.env.prod.example`):
`POSTGRES_PASSWORD`, `JWT_SECRET_KEY` (≥32 chars; prod fails fast otherwise), and
`APIFY_API_TOKEN` for real data (or `USE_MOCK_PROVIDER=true` for a mock demo). Deploy:
`docker compose -f docker-compose.prod.yml up -d --build` → app at `http://localhost`.
