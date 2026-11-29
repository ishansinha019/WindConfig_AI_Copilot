# WindConfig AI Copilot

Full-stack contract and availability configuration platform for wind farms. Built with FastAPI, PostgreSQL, React/TypeScript, and a grounded RAG assistant, deployed on Vercel with Neon PostgreSQL.

Live demo: **https://windconfigaicopilot.vercel.app/**

> All wind farms, contracts, turbine fleets, and alarm rules in this repository are synthetic.

---

## Why This Exists

Wind farm service agreements guarantee contractual availability (Time-Based `TBA`, Yield-Based `YBA`, or Revenue-Based `RBA`) across specific turbine fleets, seasonal periods, and alarm exclusions (`GRID`, `MAINT`, `WX`). Managing those rules in spreadsheets or raw config files makes it easy to miss mandatory alarms, reference the wrong site's turbines, or publish overlapping configurations for the same turbine.

WindConfig separates **deterministic correctness** from **AI assistance**:
- **FastAPI + PostgreSQL** own schema validation, optimistic concurrency, overlap checks, and publish gating.
- **Gemini + BM25 RAG** summarize configurations, explain readiness blockers in plain English, compare draft diffs, and answer policy questions with source citations—without ever overriding validation rules.

---

## Architecture & Key Engineering Decisions

| Concern | Decision | Why |
|---|---|---|
| **Versioned snapshots** | Relational headers (`availability_configurations`) + immutable `JSONB` payloads (`configuration_versions`) with SHA-256 checksums | Preserves full 4-step wizard state for exact reload, audit history, and fast structural diffs without multi-table history joins. |
| **Concurrency & publish safety** | Optimistic Concurrency Control (`base_version` -> `409 Conflict`) + PostgreSQL partial unique index (`WHERE status = 'published'`) | Prevents lost updates during concurrent edits and enforces at most one published version per configuration at the database layer. |
| **Contract scoping & overlap** | Foreign turbine/alarm UUIDs rejected with `422` on save; publishing blocks if another published config shares any turbine and has an inclusive date overlap | Prevents cross-site ID mix-ups (`T01` in Contract A vs `T01` in Contract B) and double-counting turbines across overlapping SLAs. |
| **Portfolio query scaling** | Single-pass `selectinload` in `GET /api/v1/contracts` | Returns all 9 contract cards, turbine counts, live/expired state, and sorted config summaries without N+1 per-card requests. |
| **Serverless-friendly RAG** | Pure-Python Okapi BM25 over `docs/knowledge/*.md` (`129` chunks, `max_per_source=2`) + `httpx` REST client for `gemini-3.5-flash-lite` | Avoids 300+ MB native vector-DB binaries that exceed Vercel's 250 MB Python serverless limit; benchmarks at **97.6% Recall@4** (`41/42`, `MRR@4: 0.853`) on `data/ai_eval/eval_questions.jsonl`. |
| **Graceful AI degradation** | Per-IP sliding-window rate limiter (`15 req/min`), explicit `429`/`503` handling, and status banner in UI | Core drafting, validation, cloning, diffing, and publishing work even if `GEMINI_API_KEY` is unset or rate-limited. |

---

## Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form + Zod
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, `psycopg` v3, `httpx`, managed with `uv`
- **Database:** PostgreSQL 16 (Docker locally; Neon Serverless Postgres in production with `NullPool`)
- **AI:** Google Gemini API (`gemini-3.5-flash-lite`) + Okapi BM25 retriever
- **Deployment & CI:** Vercel Services (`vercel.json` routing `/api/*` to FastAPI and `/*` to Vite SPA), GitHub Actions (`.github/workflows/ci.yml`)
- **Testing:** `pytest` (24 backend tests), Playwright E2E, ESLint, `tsc`

---

## Project Layout

```txt
WindConfig_AI_Copilot/
  backend/
    app/
      api/v1/          # contracts, availability-configurations, catalog, ai, health
      core/            # pydantic-settings (DATABASE_URL/POSTGRES_URL normalization, Gemini config)
      db/              # SQLAlchemy base, session (NullPool in serverless), idempotent seed.py
      domain/          # calculation types, formulas, low/high wind variants
      models/          # Contract, WindFarm, Turbine, AlarmCategory, Alarm, AvailabilityConfiguration, ConfigurationVersion
      schemas/         # Pydantic v2 snapshot drafts, readiness hints, diffs, AI responses
      services/        # business validation, OCC drafts, overlap detection, BM25 RAG, Gemini client
    alembic/           # schema migrations
    scripts/eval_rag.py
    tests/             # 24 pytest integration/unit tests (SQLite in-memory)
  frontend/
    src/
      components/      # ActingUserPicker, ThemeToggle, HealthStatus, shadcn/ui primitives
      features/
        ai/            # AiAssistantPanel (readiness explainer, summary, KB Q&A with citations)
        av-config/     # 4-step wizard, AlarmTree, DatePicker, ReviewPublishPanel, VersionHistoryDialog
        contracts/     # ContractCard, AvConfigCarousel, AvConfigMiniCard, DeleteAvConfigDialog
      pages/           # HomePage, ContractDetailPage, AvConfigWizardPage
    e2e/               # Playwright browser specs
  docs/knowledge/      # 15 Markdown domain policy and formula docs for RAG
  data/ai_eval/        # 50-question RAG evaluation dataset
  vercel.json          # Vercel multi-service config (backend + frontend)
  docker-compose.yml
```

---

## Running Locally

### Option 1: Docker Compose (Recommended)

```powershell
# Optional: enable AI features locally
echo "GEMINI_API_KEY=your_key_here" > .env

docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Swagger docs: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

On startup, `backend/entrypoint.sh` runs `alembic upgrade head` and `python -m app.db.seed`, seeding 9 synthetic contracts (from 0 to 12 availability configurations per contract so empty states, dot pagination, and counter pagination can all be inspected immediately).

### Option 2: Without Docker (Backend + Frontend)

Backend (`backend/`):
```powershell
uv sync --extra dev
uv run alembic upgrade head
uv run python -m app.db.seed
uv run fastapi dev app/main.py
```

Frontend (`frontend/`):
```powershell
npm ci
npm run dev
```

---

## Vercel Deployment Notes

The repository deploys as a single **Vercel Services** project via `vercel.json`:
- `/api/(.*)` routes to the `backend` FastAPI service (`backend/app/main.py`).
- `/assets/(.*)` and SPA catch-all routes serve the `frontend` Vite build (`index.html`).

Required environment variables in Vercel:
- `DATABASE_URL` (or `POSTGRES_URL` from Vercel/Neon Storage — `backend/app/core/config.py` normalizes `postgres://` and `postgresql://` to `postgresql+psycopg://` automatically)
- `FRONTEND_ORIGIN` (e.g. `https://windconfigaicopilot.vercel.app`)
- `GEMINI_API_KEY` (optional; if omitted, the app runs normally with AI features disabled)

Because Vercel serverless functions do not run `entrypoint.sh`, apply migrations and seed data once against your hosted database:
```powershell
$env:HOSTED_DB="postgresql://..."
docker exec -e DATABASE_URL="$env:HOSTED_DB" windconfig-backend alembic upgrade head
docker exec -e DATABASE_URL="$env:HOSTED_DB" windconfig-backend python -m app.db.seed
```

---

## Testing & Verification

```powershell
# Backend integration & unit tests (24 tests)
cd backend
uv run --extra dev pytest

# RAG retrieval benchmark (Recall@1, Recall@4, MRR@4 across 50 questions)
uv run python -m scripts.eval_rag

# Frontend lint & production typecheck/build
cd ../frontend
npm run lint
npm run build

# Playwright end-to-end tests (requires running app on localhost:5173)
npx playwright install chromium
npm run test:e2e
```

---

## API Overview (`/api/v1`)

```txt
GET    /api/v1/health
GET    /api/v1/health/db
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

---

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system boundaries, data ownership, validation responsibilities
- [`docs/AVAILABILITY_CONFIG_MILESTONES.md`](docs/AVAILABILITY_CONFIG_MILESTONES.md) — design decisions (D1–D15), schema v2 spec, milestone log
- [`docs/INTERVIEW_STORY.md`](docs/INTERVIEW_STORY.md) — architecture walkthrough and trade-off Q&A
