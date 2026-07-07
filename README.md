# 🧠 AI Data Analyst Agent

> A production-grade, multi-agent analytics copilot that turns natural-language questions into SQL, charts, forecasts, and business recommendations.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![LangGraph](https://img.shields.io/badge/Agents-LangGraph-1c3c3c.svg)](https://langchain-ai.github.io/langgraph/)

**AI Data Analyst Agent** is an enterprise-style analytics platform that fuses the conversational feel of ChatGPT, the visualization power of Power BI/Tableau, and a multi-agent LLM workflow to let non-technical business users explore any relational database by simply asking questions.

---

## ✨ Highlights

- 🤖 **Multi-agent orchestration** built on **LangGraph** (Schema → SQL Gen → Validation → Execution → Analytics → Visualization → Insights → Recommendations)
- 🔌 **Multi-database support** — PostgreSQL, MySQL, SQLite, SQL Server via a unified `ConnectionManager`
- 🛡️ **Security-first** — SQL sandboxing, read-only enforcement, allow-list validation, rate limiting, JWT auth, RBAC
- 📊 **Premium dashboard** — KPI cards, query history, saved reports, dataset overview, AI insights
- 💬 **Conversational analytics** — streaming responses, follow-up questions, query refinement, save reports
- 📈 **Advanced analytics** — trend analysis, customer segmentation, RFM, churn risk, Prophet/SARIMAX forecasting, anomaly detection
- 🎨 **Enterprise UI** — Next.js 14, React, Tailwind, Framer Motion, Recharts, glassmorphism
- 🐳 **One-command deploy** — `docker compose up` brings the entire stack online

---

## 🏛️ Architecture

```mermaid
flowchart LR
    U[👤 Business User] -->|Natural Language| FE[Next.js Frontend]
    FE -->|SSE Stream| API[FastAPI Gateway]
    API -->|JWT/RBAC| AUTH[Auth Service]

    API --> LG[LangGraph Orchestrator]
    LG --> S1[Schema Agent]
    LG --> S2[SQL Gen Agent]
    LG --> S3[SQL Validation Agent]
    LG --> S4[Execution Agent]
    LG --> S5[Analytics Agent]
    LG --> S6[Visualization Agent]
    LG --> S7[Insights Agent]
    LG --> S8[Recommendation Agent]

    S4 --> CM[Connection Manager]
    CM --> PG[(PostgreSQL)]
    CM --> MY[(MySQL)]
    CM --> SQ[(SQLite)]
    CM --> MS[(SQL Server)]

    LG --> AE[Analytics Engine]
    AE --> FB[Prophet / scikit-learn]
    AE --> AN[Anomaly Detector]
    AE --> CL[Customer LTV / Churn]

    API --> OBS[(LangSmith + OpenTelemetry)]
    API --> RD[(Redis Cache)]
    API --> PG_META[(Metadata Store)]
```

### Agent Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant LG as LangGraph
    participant SA as Schema Agent
    participant SG as SQL Gen Agent
    participant SV as Validation Agent
    participant EX as Executor
    participant AN as Analytics
    participant VZ as Viz Engine
    participant IN as Insights
    participant RC as Recommendations

    U->>FE: "Why did sales drop in March?"
    FE->>LG: stream(question, dataset)
    LG->>SA: discover schema
    SA-->>LG: schema context
    LG->>SG: generate SQL
    SG-->>LG: SELECT ...
    LG->>SV: validate (cost, injection)
    SV-->>LG: ✅ safe
    LG->>EX: execute read-only
    EX-->>LG: rows
    LG->>AN: patterns + anomalies
    AN-->>LG: stats
    LG->>VZ: chart spec
    VZ-->>LG: viz payload
    LG->>IN: narrative explanation
    IN-->>LG: insight
    LG->>RC: business actions
    RC-->>LG: recommendations
    LG-->>FE: streamed report
    FE-->>U: chart + insights + actions
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Framer Motion, Recharts, shadcn-style primitives, Lucide icons |
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, asyncpg/aiomysql/aioodbc |
| AI Orchestration | LangGraph, LangChain, OpenAI GPT-4o, Claude 3.5, Llama 3 (via Ollama) |
| Analytics | Prophet, scikit-learn, statsmodels, Pandas, NumPy, SciPy |
| Databases | PostgreSQL (metadata), MySQL / SQLite / SQL Server (analytical sources) |
| Auth | JWT (python-jose), passlib bcrypt, role-based access |
| Infra | Docker, Docker Compose, Redis (rate limit + cache), Nginx |
| Observability | LangSmith, OpenTelemetry, structured JSON logs |
| CI / CD | GitHub Actions |

---

## 📁 Folder Structure

```
AI-data-analyst-agent/
├── frontend/                     # Next.js 14 application
│   ├── app/
│   │   ├── (marketing)/page.tsx
│   │   ├── dashboard/page.tsx
│   │   ├── chat/page.tsx
│   │   ├── datasets/page.tsx
│   │   ├── reports/page.tsx
│   │   └── api/                  # BFF routes
│   ├── components/
│   │   ├── chat/                 # ChatInterface, MessageBubble, StreamingText
│   │   ├── dashboard/            # KPICard, RevenueChart, QueryHistory
│   │   ├── charts/               # AutoChart, BarChart, LineChart, etc.
│   │   ├── layout/               # Sidebar, Topbar
│   │   └── ui/                   # Button, Card, Skeleton, Tooltip...
│   ├── lib/                      # api client, hooks, utils
│   ├── public/
│   ├── tailwind.config.ts
│   ├── next.config.mjs
│   └── package.json
│
├── backend/                      # FastAPI service
│   ├── app/
│   │   ├── main.py               # FastAPI app + CORS + middleware
│   │   ├── core/                 # config, logging, security
│   │   ├── api/v1/               # /auth, /datasets, /query, /reports
│   │   ├── db/                   # SQLAlchemy, models, migrations
│   │   ├── schemas/              # pydantic DTOs
│   │   ├── services/
│   │   │   ├── connection_manager.py
│   │   │   ├── schema_service.py
│   │   │   ├── sql_generator.py
│   │   │   ├── sql_validator.py
│   │   │   ├── query_executor.py
│   │   │   ├── analytics_engine.py
│   │   │   ├── forecasting_engine.py
│   │   │   ├── visualization_engine.py
│   │   │   └── recommendation_engine.py
│   │   ├── agents/               # LangGraph nodes
│   │   │   ├── state.py
│   │   │   ├── graph.py
│   │   │   ├── nodes.py
│   │   │   └── prompts.py
│   │   └── utils/
│   ├── tests/                    # pytest suite
│   ├── alembic/                  # migrations
│   ├── pyproject.toml
│   └── Dockerfile
│
├── database/
│   ├── seed/                     # demo dataset SQL + CSVs
│   ├── migrations/
│   └── init.sql
│
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

---

## 🚀 Quick Start

### Option 1 — Local development (recommended)

```bash
# 1. Clone & enter
git clone <repo-url> AI-data-analyst-agent
cd AI-data-analyst-agent

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e .
cp ../.env.example ../.env
alembic upgrade head
python -m database.seed.run                          # loads demo datasets
uvicorn app.main:app --reload --port 8000

# 3. Frontend (new terminal)
cd ../frontend
npm install
npm run dev
```

Open <http://localhost:3000>.

### Option 2 — Docker

```bash
docker compose up --build
```

This starts: `frontend` (3000), `backend` (8000), `postgres` (5432), `redis` (6379).

### Demo credentials

| Email | Password | Role |
|---|---|---|
| `admin@analyst.ai` | `admin123` | admin |
| `analyst@analyst.ai` | `analyst123` | analyst |
| `viewer@analyst.ai` | `viewer123` | viewer |

---

## 🧪 Example Questions

> *"Show me top-selling products last quarter."*
> *"Which region had the highest growth in 2025?"*
> *"Compare revenue trends over the last 12 months."*
> *"Identify customers likely to churn."*
> *"Why did sales drop in March?"*
> *"Forecast revenue for next 90 days."*
> *"Segment customers by RFM score."*

---

## 🔌 API Reference (summary)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Exchange credentials for JWT |
| `GET`  | `/api/v1/datasets` | List available datasets |
| `POST` | `/api/v1/datasets/connect` | Register a new data source |
| `POST` | `/api/v1/query` | Execute natural-language question (SSE stream) |
| `POST` | `/api/v1/sql/execute` | Run a pre-validated SQL query |
| `GET`  | `/api/v1/reports` | Saved reports |
| `POST` | `/api/v1/reports` | Save a conversation as a report |
| `GET`  | `/api/v1/conversations` | Chat history |

Full OpenAPI spec is served at `http://localhost:8000/docs`.

---

## 🛡️ Security

- **SQL sandboxing** — only `SELECT`/`WITH` allowed; DDL/DML stripped before execution.
- **Statement timeout** — every query has a hard 30s ceiling.
- **Row limit** — automatic `LIMIT 10_000` injected when missing.
- **Identifier allow-list** — table/column names resolved against discovered schema.
- **Rate limiting** — Redis-backed sliding window per user.
- **RBAC** — `admin`, `analyst`, `viewer` roles.
- **JWT** — short-lived access tokens, refresh tokens, httpOnly cookies (optional).

---

## 📊 Screenshots

> _Add screenshots of the dashboard, chat, and chart outputs here._

| Dashboard | Chat | Insights |
|---|---|---|
| ![](docs/screenshots/dashboard.png) | ![](docs/screenshots/chat.png) | ![](docs/screenshots/insights.png) |

---

## 🛣️ Future Improvements

- [ ] Voice queries (Whisper)
- [ ] Slack / Teams bot interface
- [ ] Snowflake & BigQuery connectors
- [ ] Semantic layer (MetricFlow / Cube)
- [ ] Row-level security policies
- [ ] Auto-generated executive PDF reports
- [ ] Multi-tenant org management
- [ ] Vector memory for long-running sessions

---

## 📝 License

MIT © 2026 — Built as a portfolio-grade reference architecture.
