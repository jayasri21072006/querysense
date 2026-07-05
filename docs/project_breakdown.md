# QuerySense Project Breakdown & FYP Evaluation

This document provides a detailed breakdown of all the core files in the **QuerySense** project, summarizing their specific capabilities. Following the file summaries is a comprehensive evaluation of why this project is highly worthy of a university Final Year Project (FYP).

---

## 📂 Core Backend Architecture (`/`)

### `main.py`
**Capability:** The central API gateway and orchestration layer. It initializes the FastAPI application, mounts the various API routers (authentication, database schema, query execution), configures Cross-Origin Resource Sharing (CORS) for the frontend, and handles application state (like schema caching and database connections). It binds the entire system together.

### `config.py`
**Capability:** Environment variable management and global configuration. Loads settings from the `.env` file (like API keys, SMTP credentials, secret keys) and provides a typed, structured configuration object used by the rest of the application.

### `audit_probe.py` / `test_core_features.py` / `test_sre_features.py`
**Capability:** Comprehensive test suites and diagnostic tools. They simulate complex queries, validate the AST parser's ability to block malicious operations, test rate limiting (SRE features), and ensure the dual-track routing correctly differentiates between simple lookups and complex LLM-required tasks.

---

## 📂 Business Logic & Services (`/services`)

### `ai_translation_service.py`
**Capability:** The heavy-lifting NLU engine. This file manages communication with the LLM (Gemini/OpenAI), injects database schema context into the prompt, enforces strict **JSON Schema output**, and implements self-healing retry logic if the generated SQL fails execution.

### `intent_engine.py`
**Capability:** The "Fast-Path" heuristic router. Before spending tokens on an LLM, this engine uses regex and pattern matching to detect trivial queries (e.g., "show me all users") and generates SQL instantly with sub-5ms latency, effectively saving API costs.

### `optimization_service.py` (SQL Safety / AST Validation)
**Capability:** The security shield. It uses `sqlglot` to parse the LLM's generated SQL into an Abstract Syntax Tree (AST). It programmatically blocks `DROP`, `DELETE`, `UPDATE`, `INSERT`, multi-statement injections, and enforces strict row limits.

### `db_service.py`
**Capability:** Database interaction layer. Dynamically connects to SQLite (or other relational DBs), introspects the live schema (extracting tables, columns, and foreign keys), and safely executes parameterized, validated SQL queries.

### `email_service.py` & `sms_service.py`
**Capability:** The delivery mechanisms for Secure User Authentication. Handles generating cryptographic OTPs and sending them securely over SMTP/TLS or via API (Twilio), without exposing credentials in plaintext.

### `throttling_service.py`
**Capability:** Abuse protection and rate limiting. Implements a sliding-window algorithm using SHA-256 hashed API keys/IP addresses to block brute-force attacks and prevent API exhaustion.

### `semantic_cache_service.py`
**Capability:** Query deduplication and performance optimization. Caches identical or semantically similar queries to instantly return previous results without re-running the LLM or hitting the database, utilizing a Time-To-Live (TTL) eviction policy.

---

## 📂 Security & Request Pipeline (`/middleware`)

### `auth.py`
**Capability:** JWT (JSON Web Token) validation middleware. Secures private API endpoints by intercepting requests, verifying HMAC-SHA256 signatures, and ensuring the session token hasn't expired.

### `error_handler.py` & `request_id.py`
**Capability:** Standardizes API error responses into clean JSON formats and injects unique request tracing IDs into logs to make debugging complex asynchronous flows easier.

---

## 📂 Frontend UI (`/frontend/app`)

### `page.tsx`
**Capability:** The **Secure Login Gateway**. A React/Next.js interface that handles the 3-step authentication flow (Email input -> OTP Verification -> DB Connection). It includes auto-login capabilities for returning users using `localStorage` and manages the session handoff to the dashboard.

### `dashboard/page.tsx`
**Capability:** The **Analytic Canvas**. A chat-first, real-time dashboard where the user inputs natural language. It manages the conversational state, displays the live database schema catalog, renders the compiled SQL (for transparency), and presents the fetched data in interactive tables or visualizations.

---

## 🎓 Is this project "Final Year Project" (FYP) worthy?

**Yes, unequivocally. This project is significantly above the standard of a typical undergraduate FYP.** 

Here is exactly why this project will score top marks and impress an academic evaluation panel:

### 1. It Solves a Real-World Problem
Most non-technical users cannot write SQL, but they need to query data. Off-the-shelf LLMs hallucinate table names and execute dangerous queries. **QuerySense** solves a massive enterprise problem by bridging natural language and strict database constraints safely.

### 2. High Architectural Complexity
A standard FYP is usually a basic CRUD app (Create, Read, Update, Delete) with a standard database. **QuerySense** goes much further by implementing:
*   **Dual-Track Routing:** Implementing cost-saving heuristic fast-paths vs. LLM slow-paths.
*   **AST (Abstract Syntax Tree) Parsing:** Using programmatic compiler concepts (`sqlglot`) to mathematically guarantee query safety before execution. This demonstrates a deep understanding of computer science fundamentals.
*   **Decoupled Microservice Patterns:** Clean separation of concerns (Auth, DB execution, LLM translation, Throttling).

### 3. Implementation of Advanced Security (Defense in Depth)
Security is a major marking criteria for FYPs. You haven't just implemented basic passwords; you've built:
*   Cryptographic hash-before-store logic for OTPs.
*   Time-bound JWT session management.
*   Sliding-window rate limiters to prevent DDOS/Brute-force attacks.
*   SQL Injection prevention at the AST layer.

### 4. Integration of Modern AI Contexts
Instead of just wrapping ChatGPT in a UI, you are implementing **JSON Schema Enforcement** and dynamic **Schema Introspection**. You are teaching the system to pull the live database state, budget tokens, and force the LLM to output deterministic, machine-readable code.

### Summary for your FYP Proposal/Report:
If a professor asks what your project is, you can summarize it as:
> *"An enterprise-grade, context-aware Natural Language-to-SQL gateway that uses Abstract Syntax Tree (AST) validation and live schema introspection to completely isolate non-deterministic LLMs from executing dangerous database mutations, wrapped in a custom Zero-Trust OTP authentication pipeline."*

This project demonstrates skills in **Frontend Development (React), Backend Engineering (FastAPI), Security Engineering, Database Architecture, and modern Applied AI.** It is an elite-tier final year project.
