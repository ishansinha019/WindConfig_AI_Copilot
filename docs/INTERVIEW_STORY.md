# WindConfig AI Interview Story

## Elevator Pitch

WindConfig AI is a local-first AI copilot for wind farm contract and turbine configuration management. It models a realistic enterprise workflow where users manage contracts, group turbines, define production periods, configure alarm categories, set availability rules, save drafts, publish configurations, and use a local AI assistant to summarize, validate, compare, and explain configurations.

The project is designed to show practical AI integration in a domain workflow, not just a generic chatbot.

## Target Users

TPMs:
- Coordinate contract setup and review.
- Track draft and published configuration state.
- Use AI to summarize configurations and identify missing information before publish.

Site Managers:
- Understand turbine grouping, production periods, alarms, and downtime options.
- Use AI to explain configuration gaps in plain language.

Contract Managers:
- Review contract dates, customer visibility, availability percentage, downtime rules, and optional extras.
- Use AI to generate business-readable summaries.

Operations Analysts:
- Investigate alarm categories and turbine configuration status.
- Use RAG search to answer questions from local synthetic knowledge documents.

## Practical Business Value

The product helps users handle complex configuration data with fewer mistakes.

Without the copilot, a user may manually inspect many turbines, groups, production periods, alarm categories, optional downtime settings, and draft JSON snapshots. This is slow and error-prone.

With the copilot, the user can ask:
- Is this contract ready to publish?
- Which turbines are missing production periods?
- What changed since the previous draft?
- Summarize this contract for a site manager.
- Explain why this alarm category matters.

The system can respond with a plain-English explanation while backend validation remains responsible for correctness.

## Technical Architecture Explanation

Frontend:
- React, TypeScript, Vite, Tailwind CSS, and shadcn/ui provide the user interface.
- TanStack Query manages server state, loading states, caching, and mutations.

Backend:
- FastAPI exposes REST APIs.
- Pydantic validates request and response data.
- SQLAlchemy maps Python models to PostgreSQL tables.
- Alembic manages database schema migrations.
- pytest verifies backend behavior.

Data:
- PostgreSQL stores structured business data.
- Draft configurations are stored as JSON snapshots for reload and comparison.

AI & RAG:
- Pure-Python Okapi BM25 retriever indexing 15 domain Markdown documents (`129` chunks, `97.6% Recall@4` across 42 answerable evaluation questions).
- Google Gemini API (`gemini-3.5-flash-lite`) via `httpx` with per-IP sliding-window rate limiting and graceful degradation when `GEMINI_API_KEY` is unconfigured.
- Zero heavy vector-DB binaries so the FastAPI service deploys cleanly inside Vercel's 250 MB serverless limit.

Runtime:
- Docker Compose runs PostgreSQL, FastAPI backend, and Vite frontend locally.
- Deployed live on Vercel Services (Vite SPA + FastAPI serverless functions) backed by Neon PostgreSQL.

## Why The Architecture Is Resume-Worthy

This project demonstrates:
- Full-stack development with React, TypeScript, shadcn/ui, and FastAPI.
- Optimistic Concurrency Control (OCC), immutable JSONB snapshot versioning, and partial unique indexes in PostgreSQL.
- Deterministic validation and overlap detection separated cleanly from AI explanations.
- Lightweight, evaluated RAG (`97.6% Recall@4` on `eval_questions.jsonl`) with Gemini 3.5 Flash-Lite and source citations.
- Docker Compose local workflow + multi-service Vercel & Neon serverless deployment.
- Automated testing with `pytest` (24 tests), Playwright E2E, and GitHub Actions CI.

## Example Interview Explanation

"I built WindConfig AI Copilot as an enterprise workflow platform for wind farm availability contract configuration, deployed on Vercel with Neon PostgreSQL. Users manage contracts, organize contract-scoped turbine fleets, map alarm categories, save versioned JSONB drafts with optimistic concurrency control, and validate against overlap and compliance rules before publishing. I embedded a RAG pipeline using an evaluated Okapi BM25 retriever (`97.6% Recall@4` across 50 benchmark questions) and Gemini 3.5 Flash-Lite to summarize configurations, explain blocking readiness errors, compare draft diffs, and answer policy questions with citations—while keeping deterministic business correctness 100% in FastAPI."

## Likely Interview Questions

### Why did you build this project?

I wanted to build an AI project that connects to a real enterprise workflow instead of creating a generic chatbot. Since I understand wind domain workflows, I modeled contract and turbine configuration and added AI where it has practical value: explanation, summarization, draft comparison, and knowledge retrieval.

### Why use a pure-Python BM25 retriever + Gemini REST instead of Chroma?

Chroma pulls in ~300–500 MB of native runtime dependencies (`onnxruntime`, `tokenizers`), which exceeds Vercel's 250 MB serverless function bundle limit. Because the domain knowledge base is curated Markdown (`docs/knowledge/*.md`), an in-process Okapi BM25 retriever with heading/filename weighting and per-source diversification achieves `97.6% Recall@4` with zero cold-start or bundle bloat, and pairs cleanly with Gemini's Free Tier REST API over `httpx`.

### What does RAG mean in this project?

RAG means retrieval augmented generation. When a user asks a question or requests a readiness explanation, the backend retrieves the top matching sections from `docs/knowledge/*.md` via Okapi BM25, injects them into the Gemini prompt, and returns the answer along with source citations.

### Why not let AI validate everything?

AI is useful for explanation, but deterministic backend rules should decide correctness. For example, date ranges, required alarm categories (`GRID`, `MAINT`), contract turbine scoping, and overlapping published config checks are enforced deterministically by FastAPI and PostgreSQL. The AI explains those errors in plain English.

### What happens if the AI service is unconfigured or rate-limited?

The core app still works 100%. Users can create drafts, compare diffs, validate readiness, and publish configurations. AI endpoints return structured `503` / `429` responses and the UI displays a clear status banner without interrupting the workflow.

### How is this different from a chatbot?

The AI is embedded inside a real workflow. It has access to contract state, draft versions, structural diffs, deterministic validation blockers, and domain policy documents.

## Resume Bullet Drafts

- Built and deployed **WindConfig AI Copilot** (React, TypeScript, shadcn/ui, FastAPI, PostgreSQL/Neon, Vercel Services) for wind farm availability contract configuration.
- Engineered immutable JSONB snapshot versioning, Optimistic Concurrency Control (`409 Conflict`), partial unique publish constraints, and turbine/date overlap detection in FastAPI & PostgreSQL.
- Designed and evaluated a zero-bloat Okapi BM25 RAG pipeline over 15 domain policy docs (`97.6% Recall@4` across benchmark queries) integrated with Gemini 3.5 Flash-Lite for readiness explanations, config summaries, and draft diff analysis.
- Automated verification with 24 `pytest` integration tests, Playwright E2E browser flows, and GitHub Actions CI.
