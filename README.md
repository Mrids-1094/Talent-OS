# Talent OS

> Super-agent HCM portal — Recruiter, Manager, and Employee personas powered by LangGraph multi-agent orchestration.

## Architecture

```
Entry Point (user_request + persona)
    ↓
Super Agent Router [GPT-4o-mini] — intent + persona classification
    ↓
Personalization Node — loads long-term memory from PostgreSQL

┌──────────────────────────────────────────────────────────────┐
│ RECRUITER SUBGRAPH                                           │
│  JD Generator [claude-sonnet-4-6] → Quality Check (≥0.80)  │
│  Talent Search [bi-encoder + cross-encoder]                  │
│  Fan-Out parallel fetch (rank #1/2/3)                        │
│  Compare Profiles [RAG, claude-sonnet-4-6]                   │
│  Human Review [HITL interrupt_before] ← PAUSE POINT         │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│ MANAGER SUBGRAPH                                             │
│  Learning Path [claude-sonnet-4-6]                           │
│  Succession Plan [claude-opus-4-6]                           │
│  Manager Approval [HITL interrupt_before] ← PAUSE POINT     │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│ EMPLOYEE SUBGRAPH                                            │
│  Career & Dev [Reflexion pattern]                            │
│  Self Reflection [evaluator, MAX 3 retries]                  │
└──────────────────────────────────────────────────────────────┘
Checkpoint [PostgresSaver, SELECTIVE-PRUNED]
Audit Node
Error Recovery [LLM Failure | Search Failure | Tool Failure | Quality Gate]
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router) + TypeScript + Tailwind CSS |
| Backend | FastAPI + Python 3.11 + LangGraph |
| Database | PostgreSQL 16 + pgvector |
| Cache | Redis 7 |
| LLMs | claude-sonnet-4-6, claude-opus-4-6, gpt-4o-mini |
| Embeddings | text-embedding-3-small (bi-encoder), cross-encoder/ms-marco |
| Auth | JWT (python-jose + passlib) |
| Migrations | Alembic |
| Containers | Docker + Docker Compose |

## Quick Start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY and OPENAI_API_KEY
```

### 2. Start with Docker Compose

```bash
docker-compose up --build
```

Services:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000 (Swagger: http://localhost:8000/docs)
- **Adminer (DB UI)**: http://localhost:8080

### 3. Create your first user

```bash
curl -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"recruiter@example.com","password":"password123","persona":"recruiter"}'
```

## Project Structure

```
talent-os/
├── backend/                    # FastAPI + LangGraph
│   ├── app/
│   │   ├── agents/             # LangGraph state, nodes, graphs
│   │   ├── api/v1/             # REST endpoints
│   │   ├── db/                 # SQLAlchemy models, CRUD, pgvector
│   │   ├── middleware/         # JWT auth
│   │   ├── schemas/            # Pydantic models
│   │   └── main.py             # FastAPI app with lifespan
│   ├── migrations/             # Alembic migrations
│   └── Dockerfile
├── frontend/                   # Next.js App Router
│   ├── app/
│   │   ├── recruiter/          # Recruiter persona pages
│   │   ├── manager/            # Manager persona pages
│   │   └── employee/           # Employee persona pages
│   ├── components/             # Shared UI components
│   ├── lib/                    # API client, hooks, types
│   └── Dockerfile
├── infra/
│   ├── init.sql                # PostgreSQL extensions bootstrap
│   └── nginx/nginx.conf        # Reverse proxy config
├── docker-compose.yml          # Dev stack
├── docker-compose.prod.yml     # Production overrides
└── .env.example
```

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| POST | `/v1/auth/register` | Register user |
| POST | `/v1/auth/login` | Login, get JWT |
| POST | `/v1/agents/invoke` | Start agent session |
| GET | `/v1/agents/{thread_id}/status` | Get session status |
| POST | `/v1/agents/{thread_id}/resume` | Resume HITL pause |
| GET | `/v1/agents/{thread_id}/stream` | SSE event stream |
| GET/POST | `/v1/jobs/` | List / create jobs |
| GET/POST | `/v1/candidates/` | List / create candidates |
| GET | `/v1/candidates/search?q=` | Hybrid vector+keyword search |
| GET | `/v1/audit/logs?thread_id=` | Session audit log |

Full Swagger docs: http://localhost:8000/docs

## HITL Flow

1. Agent runs until reaching `human_review` or `manager_approval` node
2. `interrupt()` suspends execution — state persisted by PostgresSaver
3. Frontend polls `GET /v1/agents/{thread_id}/status` → `{interrupted: true}`
4. `HITLDialog` component shows comparison report / learning plan
5. User clicks Approve or Reject + optional feedback
6. `POST /v1/agents/{thread_id}/resume` → graph resumes from checkpoint

## Production Deployment

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Production uses Gunicorn + Uvicorn workers, Next.js standalone output, and Nginx reverse proxy.

## Environment Variables

See `.env.example` for all required variables:

```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
JWT_SECRET=<random 32-byte hex>
DATABASE_URL=postgresql+asyncpg://...
CHECKPOINTER_DSN=postgresql://...
```
