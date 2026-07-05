# QuerySense

**Context-Aware NLU Database Gateway & Secure Authentication System**

QuerySense is a production-grade natural language understanding (NLU) engine that translates unstructured human input into deterministic, validated SQL operations against live relational databases — with zero direct LLM-to-database coupling.

---

## System Architecture

```text
                                  [ QUERYSENSE SYSTEM ARCHITECTURE ]

  ┌──────────────────┐      User Sign-In      ┌──────────────────────┐      Schema Parsing      ┌───────────────┐
  │   Frontend UI    │ ─────────────────────► │ Secure Login Gateway │ ──────────────────────► │ SQLite Cloud  │
  │ (Analytic Canvas)│ ◄───────────────────── │  (OTP Authentication)│ ◄────────────────────── │ (Live DB State)│
  └──────────────────┘      Session Token     └──────────────────────┘     Structured Data      └───────────────┘
          ▲                                            │                                           ▲
          │                                     OTP Hash Store                                     │
          │                                     (SHA-256 + TTL)                                    │
          │                                                                                        │
          └───────────────────────────── Dual-Track NLU Controller ───────────────────────────────┘
                                          │                      │
                                   Local Fast-Path         LLM Slow-Path
                                  (Regex + Heuristic)    (JSON Schema Enforced)
                                          │                      │
                                          ▼                      ▼
                                   ┌──────────────────────────────────┐
                                   │   SQL AST Validator (sqlglot)    │
                                   │   Read-Only Enforcement Layer    │
                                   │   Schema Snapshot Cross-Check    │
                                   └──────────────────────────────────┘
```

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| API Gateway | Python / FastAPI | Asynchronous request orchestration |
| Database | SQLite Cloud | Live schema introspection & query execution |
| NLU Engine | Gemini 2.5 Flash | Structured JSON intent extraction from natural language |
| SQL Validation | sqlglot AST Parser | Deterministic read-only enforcement before execution |
| Auth | HMAC-SHA256 JWT + OTP | Secure user authentication lifecycle with SMTP/TLS delivery |
| Frontend | Next.js / TypeScript | Three-step authenticated gateway + analytic canvas |
| Caching | In-memory semantic cache | Token-aware TTL deduplication of repeated queries |
| Observability | OpenTelemetry | Distributed tracing across the request pipeline |

---

## Core Engineering Decisions

### 1. LLM Isolation Architecture

The LLM never touches the database. It operates as a **pure linguistic translator** inside a sandboxed context:

```
User Input → Intent Classifier → [Fast-Path OR LLM] → Structured JSON → SQL AST Validator → Execution Engine
```

- The LLM outputs a **JSON payload** conforming to a strict schema contract
- The compiled SQL is parsed into an AST via `sqlglot` and validated for read-only compliance
- Only after passing structural validation does the query reach the live database layer
- Destructive operations (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `GRANT`) are rejected at the AST level

### 2. Dual-Track NLU Routing

Not every user input requires an LLM call. QuerySense implements a **dual-track classification** strategy:

| Track | Trigger | Latency | Cost |
|-------|---------|---------|------|
| **Local Fast-Path** | Schema lookups, table references, trivial navigation | < 5ms | Zero |
| **LLM Slow-Path** | Ambiguous prose, sarcasm, multi-table joins, aggregation intent | 200-800ms | Token-based |

The intent engine pre-classifies input using deterministic heuristics. Only high-entropy, ambiguous prompts are routed to the LLM, reducing unnecessary API spend by 60-80% for typical session workloads.

### 3. Secure User Authentication Lifecycle

The authentication pipeline implements a complete decoupling of token generation from presentation:

1. **OTP Generation** — Cryptographically secure 6-digit codes via `secrets.SystemRandom()`
2. **Hash-Before-Store** — SHA-256 hash applied before persistence; raw code never stored
3. **Secure Delivery** — Routed exclusively via SMTP/TLS or Twilio SMS; never exposed in API responses
4. **Time-Bounded Expiry** — 5-minute TTL enforced server-side with automatic cleanup
5. **Session Token** — HMAC-SHA256 JWT issued on successful verification with configurable expiry

### 4. Schema-Aware Query Planning

Before any SQL compilation occurs, QuerySense fetches a **live schema snapshot** from SQLite Cloud:

- Table catalog with column types, constraints, and foreign key relationships
- Schema relevance ranking to select only contextually appropriate tables
- Schema signature caching with TTL to minimize redundant introspection calls
- Context budgeting to prevent LLM token overflow on large schemas

---

## System Resiliency & Fail-Safes

### Rate Limiting & Brute-Force Protection

QuerySense implements a sliding-window throttling service (`ThrottlingService`) that protects all authenticated routes:

- **Sliding Window** — Configurable time window (default: 60s) tracks event frequency per API key
- **Threshold Enforcement** — After N violations (default: 5) within the window, the key is **jailed**
- **Jail Duration** — Blocked keys are quarantined for a configurable duration (default: 300s)
- **Persistent State** — Jail state survives server restarts via local JSON checkpoint
- **Hash-Based Tracking** — API keys are SHA-256 hashed before storage to prevent key leakage in logs

### Token Expiration & Cache Invalidation

OTP tokens implement a time-sensitive caching mechanism with automatic expiration:

- **Server-Side TTL** — Each OTP record stores an `expires_at` timestamp; expired codes are rejected and purged on access
- **Single-Use Enforcement** — Verified codes are immediately deleted from the auth store after successful validation
- **No Client-Side Exposure** — In production mode (SMTP/Twilio configured), the raw OTP code is never included in any API response payload
- **Schema Cache TTL** — Database schema snapshots are cached with configurable TTL (default: 300s) and automatically invalidated

### SQL Execution Safety

- **AST-Level Validation** — Every compiled query is parsed through `sqlglot` to detect mutation nodes
- **Multi-Statement Blocking** — Semicolon-separated compound queries are rejected before execution
- **Row Limit Enforcement** — Non-aggregated queries automatically receive a `LIMIT` cap
- **Automatic SQL Repair** — Failed queries trigger a repair loop that re-generates SQL with error context
- **Audit Trail** — All query executions are logged with timestamps, user context, and execution metadata

---

## Project Structure

```text
querysense/
├── main.py                          # API gateway & request orchestration
├── config.py                        # Environment-driven settings (pydantic)
├── services/
│   ├── ai_translation_service.py    # LLM translation engine & repair loop
│   ├── intent_engine.py             # Deterministic intent classifier (fast-path)
│   ├── optimization_service.py      # SQL AST validator & read-only enforcer
│   ├── db_service.py                # Schema introspection & query execution
│   ├── semantic_cache_service.py    # In-memory semantic deduplication cache
│   ├── memory_service.py            # Session-scoped conversation history
│   ├── planner_service.py           # Multi-step query planner & chart spec
│   ├── visualization_service.py     # Chart type detection & render hints
│   ├── rag_service.py               # Retrieval-augmented schema context
│   ├── prompt_templates.py          # LLM system prompt contracts
│   ├── jwt_service.py               # HMAC-SHA256 JWT encode/decode
│   ├── email_service.py             # SMTP/TLS OTP delivery (Resend fallback)
│   ├── sms_service.py               # Twilio SMS OTP delivery
│   ├── throttling_service.py        # Sliding-window rate limiter & jail
│   ├── migration_service.py         # Schema migration runner
│   └── api_key_dependency.py        # FastAPI API key guard
├── middleware/
│   └── auth.py                      # JWT session validation middleware
├── schemas/
│   ├── requests.py                  # Pydantic request models
│   └── responses.py                 # Pydantic response models
├── frontend/                        # Next.js analytic canvas & auth gateway
│   └── app/
│       ├── page.tsx                 # Three-step OTP login gateway
│       ├── dashboard/page.tsx       # Chat-first analytic canvas
│       ├── layout.tsx               # Root layout with typography
│       └── globals.css              # Design system tokens
├── docs/
│   ├── architecture.md              # Detailed system architecture
│   ├── recruiter-summary.md         # FAANG-optimized resume bullets
│   └── roadmap.md                   # Engineering roadmap
└── tests/                           # Smoke & integration test suites
```

---

## Setup

### One-Command Startup

```bash
python start_dev.py
```

This starts:
- **Backend** at `http://127.0.0.1:8000` (FastAPI + Uvicorn)
- **Frontend** at `http://127.0.0.1:3000` (Next.js dev server)

### Manual Setup

**Backend:**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3000
```

### Configuration

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key
DB_CONNECTION_STRING=sqlitecloud://host:port/database.db?apikey=...
ADMIN_API_KEY=your_admin_key

# OTP Delivery (optional — falls back to console in dev)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email
SMTP_PASSWORD=your_app_password
```

---

## Verification

```bash
# Python compile check
python -m py_compile main.py

# Frontend lint + build
cd frontend && npm run build

# Run smoke tests
python -m pytest test_core_features.py -v
python -m pytest test_sre_features.py -v
```

---

## Roadmap

See [docs/roadmap.md](docs/roadmap.md) for the full engineering roadmap including:
- Redis-backed semantic cache migration
- Embedding-based schema retrieval
- PostgreSQL and MySQL connector abstraction
- Multi-tenant workspace access control
- Scheduled query execution and threshold alerting
