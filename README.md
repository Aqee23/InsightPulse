# InsightPulse

Social-media **competitive-intelligence** platform. Track your competitors'
Instagram, TikTok, YouTube and X accounts, collect their posts, run AI analysis,
and surface benchmarks, recommendations and content ideas — all in one dashboard.

## Features

- **Competitor tracking** — organize competitors and their social accounts
- **Live data collection** — real followers, posts and engagement via a
  third-party provider (Apify) for Instagram / TikTok / YouTube / X
- **AI content analysis** — sentiment, tone, content type, hooks, CTAs per post
- **Benchmarking** — compare competitors' engagement, followers and trends
- **Recommendations, AI Hook Generator, Stop/Start/Continue strategies**
- **Executive dashboard & reports** with charts and CSV/PDF export
- **Multi-user** — each account has its own isolated workspace (JWT auth)

## Tech stack

| Layer | Tech |
|---|---|
| Backend | FastAPI · SQLAlchemy 2.0 · Alembic · PostgreSQL · JWT (bcrypt) |
| Frontend | React 19 · TypeScript · Vite · Tailwind v4 · shadcn/ui (Base UI) · React Query · Recharts |
| Data | Apify (live social scraping); deterministic mock for local dev |
| Infra | Docker / docker-compose · nginx (prod) |

## Quick start

### Option A — Docker (recommended, one command)

Requires **Docker Desktop**. From the repo root:

```bash
cp .env.prod.example .env
```

Edit `.env` and set:
- `POSTGRES_PASSWORD` — any strong password
- `JWT_SECRET_KEY` — generate: `python -c "import secrets; print(secrets.token_hex(32))"`
- `APIFY_API_TOKEN` — your Apify token for **real** data, **or** set
  `USE_MOCK_PROVIDER=true` for a **mock demo** (no external accounts needed)

Then:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Open **http://localhost** → register → add a competitor → connect an account → Sync.
Postgres, migrations, backend and frontend all come up together (nginx serves the SPA
and proxies `/api`).

### Option B — Local development

See the step-by-step in [CLAUDE.md](CLAUDE.md#setup--run--step-by-step). In short:

```bash
docker compose up -d                                              # Postgres (port 5433)
cd backend && cp .env.example .env                                # then set secrets/token
python -m venv .venv && .venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/alembic.exe upgrade head
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```
```bash
cd frontend && npm install && npm run dev -- --port 5174 --strictPort
```
Open **http://localhost:5174**.

## Configuration

Data source is chosen by environment (see [docs/providers.md](docs/providers.md)):

| `USE_MOCK_PROVIDER` | Credentials | Result |
|---|---|---|
| `true` (dev only) | — | Deterministic **mock** data |
| `false` | `APIFY_API_TOKEN` set | **Real** data (IG / TikTok / YouTube / X) |
| `false` | missing | Clear `503` error — never fake data |

Facebook and LinkedIn are mock-only. Instagram is fully verified against real Apify
output; other platforms' field mappings are best-effort (adjust in
`backend/app/infrastructure/providers/sources/apify_source.py` if needed).

## Testing

```bash
cd backend && .venv/Scripts/python.exe -m pytest -q      # ~265 tests
cd frontend && npx tsc -b && npx eslint . && npx vite build
```

## Project structure

```
insightpulse/
├── backend/            FastAPI app (hexagonal: domain / application / infrastructure)
│   ├── app/            entities, services, repositories, providers, API routers
│   ├── alembic/        database migrations
│   ├── tests/          pytest suite
│   └── Dockerfile
├── frontend/           React + Vite SPA
│   ├── src/            features, pages, components, router
│   └── Dockerfile      (multi-stage → nginx)
├── docs/               provider system + architecture docs
├── docker-compose.yml          dev (Postgres only)
├── docker-compose.prod.yml     full production stack
├── CLAUDE.md           project guide (setup, architecture, gotchas)
└── README.md
```

## Documentation

- [CLAUDE.md](CLAUDE.md) — setup, architecture, conventions, gotchas
- [docs/providers.md](docs/providers.md) — the social-data provider system in depth

## Deployment

Deploy the Docker stack (Option A) to any host with Docker (a cloud VM, Render,
Railway, etc.), point a domain at it, and put it behind HTTPS. Required secrets:
`POSTGRES_PASSWORD`, `JWT_SECRET_KEY` (≥ 32 chars — production refuses to start
otherwise), and `APIFY_API_TOKEN` (or `USE_MOCK_PROVIDER=true` for a demo).
