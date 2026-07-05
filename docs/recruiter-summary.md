# QuerySense — Recruiter & Interview Reference

## Project Title

**QuerySense** — Context-Aware NLU Database Gateway & Secure Authentication System

## One-Line Pitch

A production-grade NLU engine that translates unstructured human input into deterministic, validated SQL operations against live relational databases — with complete LLM isolation from the execution layer.

---

## FAANG-Optimized Resume Bullets (Google XYZ Formula)

- **Architected the QuerySense Engine:** Engineered an asynchronous orchestration layer utilizing LLMs to preprocess unstructured user inputs, dynamically isolating casual conversation and sarcasm from formal database requests via strict JSON Schema enforcement.

- **Implemented Deterministic DB Safeguards:** Developed a structural validation layer over SQLite Cloud that cross-checks live database schemas before SQL compilation, entirely eliminating non-deterministic LLM hallucinations and unauthorized mutation operations against production data.

- **Engineered Secure User Authentication Lifecycle:** Developed a robust backend server-side authentication system, utilizing short-lived, cryptographically secure 6-digit OTP tokens delivered via SMTP TLS protocols to manage secure user login sessions.

- **Optimized Interactive Session States:** Designed an intent-classification processing pipe that parses human emotional subtext (frustration, colloquialisms) into deterministic program states, replacing rigid machine string-matching with highly adaptive, low-latency system feedback.

- **Built Dual-Track NLU Routing:** Implemented a cost-optimized classification layer that routes trivial schema lookups through local heuristic matching (< 5ms, zero cost) while dynamically escalating high-entropy ambiguous prose to LLM processing, reducing unnecessary API token spend by 60-80%.

- **Designed SQL Execution Safety Pipeline:** Built an AST-level SQL validation engine using sqlglot that parses every compiled query for mutation nodes, multi-statement injection, and unbounded result sets before execution reaches the live database layer.

---

## How to Describe QuerySense in Interviews

### The 30-Second Elevator Pitch

> *"I built QuerySense, a context-aware NLU database gateway. It translates unstructured natural language — including sarcasm, slang, and ambiguous business questions — into safe, validated SQL operations against live SQLite Cloud databases. The key architectural decision was completely isolating the LLM from database execution. The AI acts purely as a linguistic translator outputting structured JSON, which then passes through a deterministic SQL AST validator before anything touches production data."*

### The Technical Deep-Dive (2 Minutes)

> *"The system implements a dual-track NLU routing architecture. Simple schema lookups and table references hit a local fast-path using regex heuristics — zero latency, zero cost. Only high-entropy ambiguous prompts get routed to the Gemini LLM, which outputs a strict JSON payload containing the compiled SQL, visualization hints, and a reasoning trace. That SQL then passes through a sqlglot AST parser that enforces read-only constraints, blocks multi-statement injection, and applies automatic row limits. On the auth side, the system uses a secure user authentication lifecycle — tokens are SHA-256 hashed before storage, delivered exclusively via SMTP TLS, and automatically expire after 5 minutes. The whole pipeline includes a sliding-window rate limiter that jails abusive API keys."*

---

## 3 Critical FAANG Interview Questions & Answers

### 1. "How does QuerySense prevent the AI from altering production data?"

> *"QuerySense isolates the LLM entirely from database execution. The LLM acts purely as a linguistic translator — it outputs structured JSON containing compiled SQL. That SQL is then parsed into an Abstract Syntax Tree via sqlglot and validated for read-only compliance. Destructive operations like DROP, DELETE, UPDATE, INSERT, ALTER, and TRUNCATE are rejected at the AST level before the query ever reaches the live database. The LLM has zero direct database access."*

### 2. "Why use an LLM for parsing simple UI commands? Isn't that slow and expensive?"

> *"Traditional regex patterns fail catastrophically on human nuance — typos, slang, sarcasm, and multi-intent phrasing. QuerySense addresses this with dual-track routing: trivial system navigation and schema lookups are handled instantly by local heuristic matchers at sub-5ms latency and zero token cost. Only high-entropy ambiguous prose is dynamically escalated to the LLM. This reduces unnecessary API spend by 60-80% for typical session workloads while still capturing the full semantic intent of complex business questions."*

### 3. "How did you scale and secure your OTP token architecture?"

> *"The initial prototype logged tokens directly to the console for rapid iteration. For the production architecture, I completely decoupled the verification logic from the presentation tier. Token generation uses cryptographically secure random number generation via Python's secrets module. The raw code is SHA-256 hashed before being stored in the auth database — the plaintext is never persisted. Delivery routes exclusively through SMTP TLS or Twilio SMS. Each token has a strict 5-minute TTL enforced server-side, and verified codes are immediately purged from storage. A sliding-window rate limiter with configurable jail duration protects against brute-force enumeration."*

---

## Best Positioning for Different Audiences

| Audience | How to Frame QuerySense |
|----------|------------------------|
| **FAANG SWE** | Context-aware NLU database gateway with LLM isolation, AST-level SQL safety, and secure user authentication |
| **Startup CTO** | Natural language analytics engine that turns business questions into safe SQL against live databases |
| **Technical Recruiter** | Full-stack AI data platform with secure authentication, real-time schema introspection, and production safeguards |
| **Non-Technical** | A system that lets you ask questions about your data in plain English and get instant answers |
