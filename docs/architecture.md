# QuerySense Architecture

## System Overview

QuerySense is a context-aware NLU database gateway and secure authentication system that converts unstructured natural language into deterministic, validated SQL operations against live relational databases.

The system enforces a strict architectural boundary: **the LLM never interacts with the database directly.** It operates as an isolated linguistic translator that outputs structured JSON, which is then validated through a deterministic safety pipeline before execution.

### Design Principles

- **LLM Isolation** — Complete decoupling of the AI translation layer from database execution
- **Deterministic Validation** — AST-level SQL analysis via sqlglot before any query touches production data
- **Dual-Track Routing** — Cost-optimized classification that minimizes unnecessary LLM API calls
- **Secure Auth** — Hash-before-store OTP lifecycle with time-bounded session tokens
- **Schema-First Planning** — Live schema introspection drives query compilation, not hardcoded table lists

## System Architecture Diagram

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

## Runtime Pipeline

```text
User Input
  ↓
Intent Classifier (Dual-Track Router)
  ├── Fast-Path: Local heuristic match → Direct SQL generation (< 5ms)
  └── Slow-Path: LLM context injection → JSON Schema enforcement → Structured output
         ↓
Schema Explorer (Live catalog from SQLite Cloud)
  ↓
Query Planner (Table relevance ranking + context budgeting)
  ↓
SQL Generator (Compiled from structured intent payload)
  ↓
AST Validator (sqlglot parse → read-only check → mutation node rejection)
  ↓
Execution Engine (Parameterized query against SQLite Cloud)
  ↓
Result Analyzer (Row count, type inference, visualization hint)
  ↓
Response Generator (Structured API payload with render manifest)
```

## Backend Module Responsibilities

### `main.py` — API Gateway & Orchestration

- Owns the full API surface and request lifecycle
- Routes to schema, query, auth, and admin endpoints
- Manages schema cache with TTL-based invalidation
- Handles SQL repair retries on execution failure

### `services/ai_translation_service.py` — LLM Translation Engine

- Manages the LLM slow-path for ambiguous prompt resolution
- Enforces JSON Schema output contracts
- Implements circuit-breaker pattern for API resilience
- Handles automatic SQL repair with error context injection

### `services/intent_engine.py` — Deterministic Intent Classifier

- Provides the local fast-path for trivial inputs
- Detects joins, aggregations, chart requests, and filter patterns
- Classifies visualization type from natural language
- Zero-cost, sub-5ms execution

### `services/optimization_service.py` — SQL Safety Layer

- Parses compiled SQL into AST via sqlglot
- Blocks multi-statement payloads
- Rejects non-read-only operations at the syntax tree level
- Enforces row limits on unbounded queries

### `services/db_service.py` — Schema & Execution

- Extracts live table catalog with columns, types, and foreign keys
- Ranks table relevance against user prompt
- Manages schema context selection for LLM token budgeting
- Executes validated queries against SQLite Cloud

### `services/semantic_cache_service.py` — Query Deduplication

- Canonicalizes prompt intent for similarity matching
- Serves cached responses for semantically equivalent queries
- TTL-based expiration to prevent stale results

### `services/throttling_service.py` — Rate Limiting & Abuse Protection

- Sliding-window event tracking per API key (SHA-256 hashed)
- Configurable threshold breach detection
- Automatic jail with persistent state across restarts

### `services/jwt_service.py` + `services/email_service.py` — Auth Pipeline

- HMAC-SHA256 JWT encode/decode with expiry enforcement
- OTP generation via `secrets.SystemRandom()` with SHA-256 hash-before-store
- SMTP/TLS delivery with Resend SDK fallback
- Twilio SMS as secondary OTP delivery channel

## Frontend Architecture

### Auth Gateway (`page.tsx`)

Three-step authenticated flow with a conversational gateway persona:

1. **Email** → OTP sent via backend SMTP/TLS pipeline
2. **OTP** → 6-digit code verification with auto-submit and resend
3. **Connection** → Live database connection string validation

### Analytic Canvas (`dashboard/page.tsx`)

Chat-first interface that operates on live schema data:

- Table catalog loaded on session initialization
- Natural language prompt input with session history
- Compiled SQL display with result preview
- Security sandbox banner for DML interception

## Safety Strategy (Defense in Depth)

| Layer | Mechanism | Purpose |
|-------|-----------|---------|
| 1 | Intent heuristics | Pre-classify trivial vs. ambiguous inputs |
| 2 | JSON Schema enforcement | Constrain LLM output to valid structural contracts |
| 3 | SQL AST validation (sqlglot) | Detect and reject mutation operations |
| 4 | Read-only execution rules | Block INSERT/UPDATE/DELETE at the query level |
| 5 | Schema exposure minimization | Only surface contextually relevant tables to the LLM |
| 6 | Row limit enforcement | Prevent unbounded result dumps |
| 7 | Execution retry repair | Re-generate SQL with error context on failure |
| 8 | Sliding-window rate limiting | Throttle and jail abusive API keys |
| 9 | Audit logging | Full execution trail with timestamps and user context |

## Future Extensions

- Redis-backed semantic cache for distributed deployments
- Embedding-based schema retrieval for large catalogs
- PostgreSQL and MySQL connector abstraction layer
- Multi-tenant workspace access control
- Scheduled query execution and threshold alerting
