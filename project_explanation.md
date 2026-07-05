# OpenClaw GitHub Agent — Full Project Explanation

## What This Project Does

This is a **GitHub management dashboard** powered by **OpenClaw** (an AI agent framework). It lets you manage your GitHub repositories — list issues, list pull requests, create issues, post comments, and approve PRs — all from a web UI or CLI, with AI agent capabilities baked in via the **MCP (Model Context Protocol)** standard.

> [!TIP]
> Think of it as: **"An AI-powered GitHub control panel"** — you type natural language like *"list my issues"* or *"approve PR #4"*, and it figures out which GitHub API tool to call and executes it.

---

## Architecture Overview

```mermaid
graph TD
    A["👤 User"] --> B["web-frontend (HTML/JS/CSS)"]
    B -->|"HTTP API calls"| C["web-backend (Flask)"]
    C -->|"calls functions from"| D["github_tools.py"]
    C -->|"imports MCP tools from"| E["server.py (MCP Server)"]
    D -->|"GitHub REST API"| F["🐙 GitHub API"]
    E -->|"wraps"| D
    
    G["🤖 OpenClaw Agent"] -->|"MCP protocol (stdio)"| E
    H["💻 CLI (cli.py)"] -->|"calls directly"| D
    
    I["openclaw.json"] -.->|"configures"| G
    J[".env"] -.->|"provides tokens"| D
```

---

## The Three Ways to Use This Project

| Access Method | Entry Point | How It Works |
|---|---|---|
| **Web Dashboard** | [web-backend/main.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/main.py) → browser | Flask serves HTML pages; JS makes API calls to Flask routes |
| **OpenClaw AI Agent** | [server.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/server.py) via MCP | OpenClaw spawns `server.py` as an MCP server, calls tools via stdio protocol |
| **CLI** | [cli.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/cli.py) | Direct command-line access: `python cli.py list-issues` |

---

## Role of OpenClaw

> [!IMPORTANT]
> **OpenClaw is the AI agent orchestrator.** It's NOT part of the code in this repo — it's an external framework installed on your system at `C:\Users\Jayasri t\.openclaw\`.

### What OpenClaw Does:

1. **Runs an AI model** (configured as `ollama/qwen3:8b` in the project, with `llama3.2:3b` as the global default) using Ollama locally
2. **Connects to this project as an MCP server** — it spawns `server.py` and talks to it over stdio
3. **Provides the AI brain** — when you type natural language, OpenClaw's LLM decides which MCP tool to call
4. **Manages a gateway** on port `18789` for local AI inference

### How OpenClaw Connects:

The configuration lives in two places:

#### Project-level: [openclaw.json](file:///c:/Users/Jayasri%20t/openclaw-github-agent/openclaw.json)
```json
{
  "mcp": {
    "servers": {
      "github-mcp": {
        "command": "C:/Users/Jayasri t/.../venv/Scripts/python.exe",
        "args": ["server.py"],
        "cwd": "C:/Users/Jayasri t/openclaw-github-agent"
      }
    }
  }
}
```
This tells OpenClaw: *"To use GitHub tools, run `server.py` with Python, and all tools (`*`) are available."*

#### Global-level: [~/.openclaw/openclaw.json](file:///c:/Users/Jayasri%20t/.openclaw/openclaw.json)
Configures the gateway, AI models (Ollama provider), fallback chains, and auth tokens.

---

## How Backend and Frontend Are Connected

### The Connection Flow:

```mermaid
sequenceDiagram
    participant User as 👤 Browser
    participant FE as web-frontend (HTML+JS)
    participant BE as web-backend (Flask)
    participant GT as github_tools.py
    participant GH as GitHub API

    User->>FE: Types "list my issues"
    FE->>FE: app.js parses prompt (inferAgentFromPrompt)
    FE->>BE: GET /api/agent/list-issues
    BE->>BE: auth.get_current_user() validates token
    BE->>GT: github_tools.list_issues(state="all")
    GT->>GH: GET /repos/{owner}/{repo}/issues
    GH-->>GT: JSON array of issues
    GT-->>BE: Formatted issue list
    BE-->>FE: JSON response
    FE->>FE: renderResultCard() builds HTML table
    FE-->>User: Displays issues in dashboard
```

### Frontend → Backend API Mapping:

| Frontend Action | API Endpoint | Backend Handler |
|---|---|---|
| List Issues | `GET /api/agent/list-issues` | [agent.py#L62](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L62) |
| List PRs | `GET /api/agent/list-pull-requests` | [agent.py#L72](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L72) |
| Create Issue | `POST /api/agent/create-issue` | [agent.py#L82](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L82) |
| List Comments | `GET /api/agent/list-comments` | [agent.py#L98](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L98) |
| Create Comment | `POST /api/agent/create-comment` | [agent.py#L108](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L108) |
| Approve PR | `POST /api/agent/approve-pr` | [agent.py#L124](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py#L124) |
| Login | `POST /api/login` | [main.py#L44](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/main.py#L44) |
| Status Check | `GET /api/status` | [main.py#L74](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/main.py#L74) |
| Health Check | `GET /api/health` | [main.py#L114](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/main.py#L114) |

### Authentication Flow:
1. User enters GitHub username + **Personal Access Token** on the login page
2. Backend generates a session token (random hex) and stores it in-memory
3. Frontend stores this token in `localStorage` as `openclaw_token`
4. Every API call includes `Authorization: Bearer <token>` header
5. Backend validates the session token before processing any request

---

## Key Files Explained

### 🔧 Core Engine

| File | Purpose |
|---|---|
| [github_tools.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/github_tools.py) | **The heart of the project.** Contains all GitHub API functions: `list_issues()`, `list_pull_requests()`, `create_issue()`, `create_pr_comment()`, `approve_pr_for_fixes()`, plus git operations like `checkout_branch()`, `commit_changes()`, `push_branch()`. Every other layer calls into this file. |
| [server.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/server.py) | **MCP Server + HTTP API.** Wraps `github_tools.py` functions as MCP tools that OpenClaw can call. Also includes a built-in web UI at `/` and a natural-language command router (`_resolve_tool()`) that parses prompts like *"list my issues"* into tool calls. |
| [cli.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/cli.py) | **Command-line interface.** Direct terminal access: `python cli.py list-issues`, `python cli.py create-issue "title" "body"`, etc. |

### 🌐 Web Backend (Flask)

| File | Purpose |
|---|---|
| [web-backend/main.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/main.py) | **Flask app entry point.** Registers all route blueprints, serves frontend HTML files, handles login, exposes `/api/status` and `/api/health` endpoints. |
| [web-backend/auth.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/auth.py) | **Session-based auth.** `login_user()` creates session tokens, `get_current_user()` validates them. Stores sessions in a Python dict (in-memory, resets on restart). |
| [web-backend/routes/github.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/github.py) | **GitHub API routes** under `/api/github/*`. Syncs GitHub context (OWNER, REPO, TOKEN) from the logged-in user's session before each call. |
| [web-backend/routes/agent.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/agent.py) | **Agent-style routes** under `/api/agent/*`. Same GitHub operations but with friendlier error messages and consistent response format (`{action, status, result}`). This is what the dashboard frontend actually calls. |
| [web-backend/routes/models.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-backend/routes/models.py) | **Model info endpoint** (`/api/models`). Reads `openclaw.json` to report which AI model is configured (primary + fallbacks). |

### 🎨 Web Frontend

| File | Purpose |
|---|---|
| [web-frontend/login.html](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/login.html) | Login page — email + password (actually GitHub username + PAT) |
| [web-frontend/dashboard.html](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/dashboard.html) | Main dashboard — status cards, tool cards, prompt input, result display, activity log |
| [web-frontend/issues.html](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/issues.html) | Dedicated issues page with filtering |
| [web-frontend/app.js](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/app.js) | **All frontend logic** (1093 lines). Handles login, token management, prompt parsing (`inferAgentFromPrompt()`), API calls, tool card rendering, result table/card rendering, toast notifications, activity feed. |
| [web-frontend/styles.css](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/styles.css) | Dark-themed CSS for the entire dashboard UI |

### ⚙️ Configuration

| File | Purpose |
|---|---|
| [openclaw.json](file:///c:/Users/Jayasri%20t/openclaw-github-agent/openclaw.json) | Project-level OpenClaw config — tells OpenClaw how to spawn the MCP server and which AI model to use (`ollama/qwen3:8b`) |
| [~/.openclaw/openclaw.json](file:///c:/Users/Jayasri%20t/.openclaw/openclaw.json) | Global OpenClaw config — gateway settings, Ollama provider config with 4 models, auth profiles |
| [.env.example](file:///c:/Users/Jayasri%20t/openclaw-github-agent/.env.example) | Template for environment variables: `GITHUB_TOKEN`, `OWNER`, `REPO`, `HOST`, `PORT`, `TRANSPORT` |
| [pyproject.toml](file:///c:/Users/Jayasri%20t/openclaw-github-agent/pyproject.toml) | Python package metadata, dependencies: `requests`, `python-dotenv`, `mcp` |

---

## What Happens When You Use the Project

### Scenario 1: Using the Web Dashboard

```
1. Run: python web-backend/main.py         → Flask starts on port 8000
2. Open: http://127.0.0.1:8000/login       → Login page appears
3. Enter: GitHub username + Personal Access Token
4. Backend creates a session token → stored in localStorage
5. Redirected to /dashboard
6. Dashboard loads → fetches /api/status and /api/mcp/tools
7. Shows 6 tool cards: List Issues, List PRs, Create Issue, etc.
8. You type "list my issues" in the prompt bar
9. app.js parses it → detects "list_repo_issues" tool
10. Opens the tool panel → auto-executes (no inputs needed)
11. Calls GET /api/agent/list-issues
12. Backend calls github_tools.list_issues() → GitHub API
13. Returns formatted JSON → frontend renders a table
```

### Scenario 2: Using via OpenClaw Agent

```
1. OpenClaw reads openclaw.json
2. Spawns server.py as an MCP server over stdio
3. The AI model (qwen3:8b) receives your natural language request
4. OpenClaw's LLM decides which MCP tool to call
5. Calls the tool (e.g., list_repo_issues) via MCP protocol
6. server.py executes github_tools.list_issues()
7. Returns result to OpenClaw → AI formats response for you
```

### Scenario 3: Using the CLI

```
1. python cli.py list-issues              → calls list_issues()
2. python cli.py create-issue "Bug" "..."  → calls create_issue()
3. python cli.py approve-pr 4             → calls approve_pr_for_fixes()
```

---

## The 6 MCP Tools (What the AI Agent Can Do)

| Tool | What It Does | GitHub API Called |
|---|---|---|
| `list_repo_issues` | List all issues (open/closed/all) | `GET /repos/{owner}/{repo}/issues` |
| `list_repo_pull_requests` | List all PRs (open/closed/all) | `GET /repos/{owner}/{repo}/pulls` |
| `create_repo_issue` | Create a new issue with title + body | `POST /repos/{owner}/{repo}/issues` |
| `list_issue_comments` | Get comments on an issue/PR | `GET /repos/{owner}/{repo}/issues/{n}/comments` |
| `create_issue_comment` | Post a comment on an issue/PR | `POST /repos/{owner}/{repo}/issues/{n}/comments` |
| `approve_pr` | Approve a PR (with optional fix workflow) | `POST /repos/{owner}/{repo}/pulls/{n}/reviews` |

---

## Smart Features Built In

1. **Natural Language Routing** — Both [server.py](file:///c:/Users/Jayasri%20t/openclaw-github-agent/server.py#L163-L306) and [app.js](file:///c:/Users/Jayasri%20t/openclaw-github-agent/web-frontend/app.js#L416-L443) parse natural language prompts with regex to detect intent
2. **Typo Correction** — `server.py` fixes common typos: `issuws → issues`, `aprove → approve`, etc.
3. **Fallback PR Discovery** — When approving a PR that's not found, `approve_pr_for_fixes()` searches across all user repos and suggests available PR numbers
4. **OpenClaw Command Routing** — All subprocess calls (git, pytest) are routed through `OPENCLAW_COMMAND` env var for security
5. **Auto-execute for read-only tools** — `list_repo_issues` and `list_repo_pull_requests` execute immediately without requiring user to click "Run"
6. **Activity Feed** — Dashboard tracks recent actions with timestamps
7. **Dual API layers** — `/api/github/*` (raw) and `/api/agent/*` (with friendly error messages)

---

## Summary

> This project is an **OpenClaw-powered MCP server** that wraps the GitHub REST API into 6 AI-callable tools. It provides three interfaces (Web Dashboard, AI Agent, CLI) that all funnel through the same core `github_tools.py` module. OpenClaw provides the AI brain (via locally-running Ollama models) and the MCP protocol for tool orchestration.
