# WindConfig AI Copilot

Local AI copilot for wind farm contract and turbine configuration management.

This project is designed as a resume-ready, local-first full-stack application. It models contract cards, turbine configuration, production periods, alarm categories, availability settings, draft saves, publishing, and AI-assisted review.

The project uses synthetic domain-inspired data only. It does not use proprietary company data.

## Live Deployment

* **App URL:** [https://windconfigaicopilot.vercel.app/](https://windconfigaicopilot.vercel.app/) (Vercel Services: Vite frontend + FastAPI serverless backend + Neon PostgreSQL + Gemini 3.5 Flash-Lite RAG)

## Milestone Status

- **Complete:** Milestones 1–9 & Availability Configuration Workflow (A1–A8 + Clone AV Config): PostgreSQL domain model, GUID-scoped AV config versioning with OCC, 4-step shadcn/ui wizard, deterministic readiness/overlap validation, Playwright E2E, Okapi BM25 RAG (`97.6% Recall@4` on 42 answerable eval questions), Gemini API integration with per-IP rate limiting, GitHub Actions CI, and Vercel deployment.

## Tech Stack

Frontend:
- React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query

Backend & Data:
- FastAPI, Pydantic, SQLAlchemy, Alembic, `uv`, PostgreSQL (Docker locally / Neon in production)

AI & RAG:
- Pure-Python Okapi BM25 retriever over 15 domain Markdown documents (`docs/knowledge/*.md`)
- Google Gemini API (`gemini-3.5-flash-lite`) with graceful offline fallback and per-IP sliding-window rate limiting

Testing & CI:
- `pytest` (24 backend tests), Playwright E2E, ESLint + TypeScript checks, GitHub Actions CI

## Project Structure

```txt
WindConfig_AI_Copilot/
  backend/
    app/
      api/v1/
      core/
      schemas/
      main.py
    tests/
    pyproject.toml
    Dockerfile
  frontend/
    src/
      components/
      pages/
      lib/
    package.json
    Dockerfile
  docs/
  infra/
  docker-compose.yml
```

## Local Development

### Prerequisites

Install these locally:
- Node.js 20 or newer
- npm
- Python 3.12
- uv
- Docker Desktop

### Backend

From `backend`:

```bash
uv sync
uv run alembic upgrade head
uv run python -m app.db.seed
uv run fastapi dev app/main.py
```

Health endpoint:

```txt
http://localhost:8000/api/v1/health
```

### Frontend

From `frontend`:

```bash
npm install
npm run dev
```

Frontend URL:

```txt
http://localhost:5173
```

### Docker Compose

From the project root:

```bash
docker compose up --build
```

This starts:
- PostgreSQL on port `5432`
- Backend on port `8000`
- Frontend on port `5173`

On backend startup, the container applies the Alembic migrations and seeds six
synthetic demo contracts, with contract-specific turbines, alarm categories
and configurations. Restarting the stack does not duplicate that seed data.
An upgrade keeps the original fleets and saved versions; use a separate fresh
database to see the expanded demo fleets without deleting the original data.

Available backend endpoints:

```txt
GET    /api/v1/health
GET    /api/v1/catalog
GET    /api/v1/users
GET    /api/v1/contracts
GET    /api/v1/contracts/{contract_id}
GET    /api/v1/contracts/{contract_id}/availability-configurations
POST   /api/v1/contracts/{contract_id}/availability-configurations
GET    /api/v1/contracts/{contract_id}/availability-configurations/{acid}
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/drafts
GET    /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions
GET    /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}
GET    /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/readiness
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/publish
GET    /api/v1/contracts/{contract_id}/availability-configurations/{acid}/diff
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/clone
DELETE /api/v1/contracts/{contract_id}/availability-configurations/{acid}
GET    /api/v1/ai/status
POST   /api/v1/ai/chat
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/ai/summary
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/ai/readiness
POST   /api/v1/contracts/{contract_id}/availability-configurations/{acid}/ai/compare-drafts
```

## Environment

Backend environment variables are documented in `backend/.env.example`.

The default local database URL is:

```txt
postgresql+psycopg://windconfig:windconfig@localhost:5432/windconfig
```

Inside Docker Compose, the backend uses:

```txt
postgresql+psycopg://windconfig:windconfig@postgres:5432/windconfig
```

## Current Demo Flow

1. Open `http://localhost:5173` and select an acting user in the header picker (`X-User-Name`).
2. Browse the six synthetic contract cards, live/expired indicators, and availability configuration carousels.
3. Click **+** (or **Create first configuration**) to launch the 4-step Availability Configuration Wizard:
   - **Step 1 (Basic details):** Set name, calculation type (`TBA`, `YBA`, `RBA`), and effective date range.
   - **Step 2 (Turbines):** Select contract-scoped turbines by group or fleet.
   - **Step 3 (Formula & alarms):** Pick a matching formula and assign alarms to turbines via the collapsible alarm tree.
   - **Step 4 (Details):** Set park availability (%) and low/high wind variants.
4. Click **Save draft** to persist an immutable versioned snapshot (OCC `base_version`), inspect **Version history & diff**, review deterministic readiness errors, and click **Publish**.
5. Run automated tests:
   - Backend: `uv run --extra dev pytest` (or `docker exec windconfig-backend pytest`)
   - Frontend E2E: `npx playwright test` from `frontend/` against the running Docker Compose stack.

## Documentation

Start here:
- `docs/AVAILABILITY_CONFIG_MILESTONES.md` (active work plan and agent handoff)
- `docs/PROJECT_ROADMAP.md`
- `docs/ARCHITECTURE.md`
- `docs/LEARNING_ROADMAP.md`
- `docs/INTERVIEW_STORY.md`
- `docs/SESSION_NOTES.md`
