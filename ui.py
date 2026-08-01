from __future__ import annotations

GLOBAL_STYLES = r"""
<style>
  :root {
    color-scheme: dark;
    --bg: #08111f;
    --bg-alt: #0c172a;
    --panel: rgba(12, 23, 42, 0.74);
    --panel-strong: rgba(15, 28, 50, 0.92);
    --panel-soft: rgba(255, 255, 255, 0.04);
    --border: rgba(255, 255, 255, 0.08);
    --border-strong: rgba(255, 255, 255, 0.14);
    --text: #edf4ff;
    --muted: #9fb0cf;
    --accent: #7cf7d4;
    --accent-2: #76a7ff;
    --accent-3: #f4d06f;
    --danger: #ff7d7d;
    --shadow: 0 30px 80px rgba(0, 0, 0, 0.34);
    --radius-xl: 28px;
    --radius-lg: 20px;
    --radius-md: 16px;
    --radius-sm: 12px;
    --font: "Manrope", "Avenir Next", "Segoe UI", sans-serif;
  }

  * { box-sizing: border-box; }

  html, body {
    margin: 0;
    min-height: 100%;
    background:
      radial-gradient(circle at 10% 20%, rgba(118, 167, 255, 0.25), transparent 40%),
      radial-gradient(circle at 90% 80%, rgba(124, 247, 212, 0.2), transparent 40%),
      radial-gradient(circle at 50% 50%, rgba(200, 100, 255, 0.08), transparent 60%),
      linear-gradient(135deg, #050a12 0%, #0a1324 50%, #02050a 100%);
    background-attachment: fixed;
    color: var(--text);
    font-family: var(--font);
  }

  body::before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    background-image:
      linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
    background-size: 60px 60px;
    mask-image: radial-gradient(circle at center, black 40%, transparent 85%);
    opacity: 0.6;
    z-index: 0;
  }

  a { color: inherit; }

  button, input, textarea {
    font: inherit;
  }

  .shell {
    position: relative;
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: 28px;
  }

  .auth-card, .app-frame {
    position: relative;
    width: 100%;
    max-width: 1440px;
    background: linear-gradient(145deg, rgba(16, 26, 45, 0.65), rgba(7, 12, 22, 0.85));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 40px 100px -20px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(35px);
    -webkit-backdrop-filter: blur(35px);
    border-radius: var(--radius-xl);
    overflow: hidden;
    z-index: 1;
  }

  .auth-card {
    display: grid;
    grid-template-columns: 1.2fr 0.95fr;
    min-height: 82vh;
  }

  .hero {
    padding: 44px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 24px;
    background:
      radial-gradient(circle at top right, rgba(118, 167, 255, 0.20), transparent 26%),
      radial-gradient(circle at bottom left, rgba(124, 247, 212, 0.12), transparent 28%);
    border-right: 1px solid var(--border);
  }

  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    width: fit-content;
    padding: 8px 14px;
    border-radius: 999px;
    border: 1px solid rgba(124, 247, 212, 0.28);
    background: rgba(124, 247, 212, 0.08);
    color: #cafff3;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-size: 12px;
    font-weight: 700;
  }

  .hero h1 {
    margin: 0;
    font-size: clamp(2.5rem, 5vw, 5rem);
    line-height: 0.95;
    letter-spacing: -0.06em;
  }

  .hero p {
    margin: 0;
    max-width: 62ch;
    color: var(--muted);
    font-size: 1.02rem;
    line-height: 1.7;
  }

  .hero-stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
  }

  .stat {
    border-radius: var(--radius-md);
    padding: 16px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid var(--border);
  }

  .stat strong {
    display: block;
    font-size: 1.4rem;
    margin-bottom: 4px;
  }

  .stat span {
    color: var(--muted);
    font-size: 0.92rem;
  }

  .auth-panel {
    padding: 42px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 22px;
  }

  .panel-title h2 {
    margin: 0 0 8px;
    font-size: 1.9rem;
    letter-spacing: -0.03em;
  }

  .panel-title p {
    margin: 0;
    color: var(--muted);
    line-height: 1.6;
  }

  .form-grid {
    display: grid;
    gap: 14px;
  }

  .field {
    display: grid;
    gap: 8px;
  }

  .field label {
    color: #d7e6ff;
    font-size: 0.92rem;
    font-weight: 600;
  }

  .field input, .field textarea {
    width: 100%;
    border: 1px solid var(--border);
    background: rgba(8, 15, 27, 0.78);
    color: var(--text);
    border-radius: 14px;
    padding: 14px 15px;
    outline: none;
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
  }

  .field input:focus, .field textarea:focus {
    border-color: rgba(124, 247, 212, 0.5);
    box-shadow: 0 0 0 4px rgba(124, 247, 212, 0.08);
  }

  .field small, .hint {
    color: var(--muted);
    line-height: 1.5;
    font-size: 0.9rem;
  }

  .actions {
    display: flex;
    gap: 12px;
    align-items: center;
    flex-wrap: wrap;
    margin-top: 6px;
  }

  .btn {
    border: 0;
    border-radius: 999px;
    padding: 14px 22px;
    color: #020812;
    background: linear-gradient(135deg, #4df1c0, #00d2ff);
    box-shadow: 0 4px 15px rgba(77, 241, 192, 0.3), inset 0 -2px 0 rgba(0, 0, 0, 0.15);
    font-weight: 800;
    letter-spacing: 0.02em;
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  }

  .btn:hover { transform: translateY(-1px); filter: brightness(1.03); }
  .btn:disabled { opacity: 0.7; cursor: progress; }

  .btn.secondary {
    background: rgba(255, 255, 255, 0.06);
    color: var(--text);
    border: 1px solid var(--border);
  }

  .status {
    min-height: 1.4em;
    color: var(--muted);
    font-size: 0.92rem;
  }

  .app-frame {
    min-height: 100vh;
    display: grid;
    grid-template-columns: 300px minmax(0, 1fr) 360px;
    border-radius: 0;
    max-width: none;
  }

  .topbar {
    grid-column: 1 / -1;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    padding: 18px 22px;
    border-bottom: 1px solid var(--border);
    background: rgba(7, 13, 24, 0.72);
  }

  .brand {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .brand strong {
    font-size: 1rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  .brand span, .db-chip span, .table-meta, .empty-state {
    color: var(--muted);
  }

  .db-chip {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: rgba(255, 255, 255, 0.04);
  }

  .db-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: var(--accent);
    box-shadow: 0 0 0 5px rgba(124, 247, 212, 0.14);
  }

  .sidebar, .workspace, .insights {
    min-height: calc(100vh - 74px);
  }

  .sidebar, .insights {
    padding: 18px;
    background: rgba(255, 255, 255, 0.02);
    border-right: 1px solid var(--border);
  }

  .insights {
    border-right: 0;
    border-left: 1px solid var(--border);
  }

  .workspace {
    display: grid;
    grid-template-rows: 1fr auto;
    min-width: 0;
    background:
      radial-gradient(circle at top, rgba(118, 167, 255, 0.07), transparent 28%),
      linear-gradient(180deg, rgba(10, 19, 34, 0.16), rgba(7, 12, 23, 0.36));
  }

  .section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 14px;
  }

  .section-head h3 {
    margin: 0;
    font-size: 0.96rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #d5e3ff;
  }

  .sidebar-scroll, .insights-scroll {
    display: grid;
    gap: 12px;
    max-height: calc(100vh - 130px);
    overflow: auto;
    padding-right: 4px;
  }

  .table-card, .insight-card, .message-card, .composer, .chart-card, .empty-card {
    border: 1px solid var(--border);
    background: rgba(255, 255, 255, 0.04);
    border-radius: var(--radius-lg);
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.18);
  }

  .table-card, .insight-card, .chart-card, .empty-card {
    padding: 16px;
  }

  .table-card h4, .insight-card h4, .chart-card h4, .empty-card h4 {
    margin: 0 0 8px;
    font-size: 1rem;
  }

  .pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .pill {
    padding: 6px 10px;
    border-radius: 999px;
    background: rgba(118, 167, 255, 0.12);
    color: #dbe7ff;
    border: 1px solid rgba(118, 167, 255, 0.18);
    font-size: 0.8rem;
  }

  .meta-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 12px;
  }

  .meta-box {
    padding: 10px 12px;
    border-radius: 14px;
    background: rgba(0, 0, 0, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.06);
  }

  .meta-box span {
    display: block;
    color: var(--muted);
    font-size: 0.8rem;
    margin-bottom: 4px;
  }

  .meta-box strong {
    font-size: 1rem;
  }

  .messages {
    padding: 18px;
    display: grid;
    gap: 14px;
    align-content: start;
    overflow: auto;
  }

  .message-card {
    padding: 16px;
    max-width: 100%;
  }

  .message-card.user {
    margin-left: auto;
    background: linear-gradient(135deg, rgba(118, 167, 255, 0.22), rgba(118, 167, 255, 0.08));
    border-color: rgba(118, 167, 255, 0.18);
  }

  .message-card.assistant {
    background: rgba(255, 255, 255, 0.05);
  }

  .message-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 10px;
  }

  .message-header strong {
    font-size: 0.94rem;
  }

  .message-body {
    color: #e8f0ff;
    line-height: 1.6;
    white-space: pre-wrap;
  }

  .result-preview {
    display: grid;
    gap: 10px;
    margin-top: 14px;
  }

  .result-row {
    padding: 12px 14px;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: rgba(0, 0, 0, 0.14);
    color: #dfe9ff;
    font-size: 0.92rem;
    line-height: 1.55;
    white-space: pre-wrap;
  }

  .data-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    margin-top: 14px;
    font-size: 0.90rem;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    color: #e2e8f0;
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 6px;
    overflow: hidden;
  }
  
  .data-table th, .data-table td {
    padding: 8px 12px;
    border-right: 1px solid #1e293b;
    border-bottom: 1px solid #1e293b;
    text-align: left;
  }

  .data-table th:last-child, .data-table td:last-child {
    border-right: none;
  }
  
  .data-table th {
    background: #1e293b;
    font-weight: 600;
    color: #cbd5e1;
    border-bottom: 2px solid #334155;
    user-select: none;
  }

  .data-table tr:nth-child(even) {
    background: #131c2e;
  }

  .data-table tr:hover {
    background: #1e293b !important;
  }

  /* Workbench row index column styling */
  .data-table th.row-index, .data-table td.row-index {
    width: 50px;
    text-align: center;
    background: #1e293b;
    color: #64748b;
    font-size: 0.85rem;
    border-right: 2px solid #334155;
    font-weight: 500;
  }

  .data-table tr:last-child td {
    border-bottom: none;
  }

  .assistant-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
  }

  .ghost-btn {
    border: 1px solid var(--border);
    background: rgba(255, 255, 255, 0.04);
    color: var(--text);
    border-radius: 999px;
    padding: 8px 12px;
    cursor: pointer;
  }

  .sql-block {
    display: none;
    margin-top: 12px;
    padding: 14px;
    border-radius: 14px;
    background: rgba(0, 0, 0, 0.28);
    border: 1px solid rgba(255, 255, 255, 0.06);
    overflow: auto;
    white-space: pre-wrap;
    color: #cde1ff;
  }

  .sql-block.open { display: block; }

  .composer {
    margin: 18px;
    padding: 14px;
    display: grid;
    gap: 12px;
  }

  .composer-row {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 12px;
    align-items: end;
  }

  .composer textarea {
    resize: none;
    min-height: 88px;
    border-radius: 18px;
    padding: 16px;
  }

  .chart-canvas {
    width: 100%;
    min-height: 220px;
  }

  .empty-card {
    display: grid;
    gap: 10px;
    place-items: start;
  }

  .empty-card p {
    margin: 0;
    color: var(--muted);
    line-height: 1.6;
  }

  .hidden { display: none !important; }

  @media (max-width: 1180px) {
    .app-frame {
      grid-template-columns: 1fr;
    }
    .sidebar, .insights {
      min-height: auto;
      border-left: 0;
      border-right: 0;
      border-bottom: 1px solid var(--border);
    }
    .workspace {
      min-height: 58vh;
    }
  }

  @media (max-width: 900px) {
    .auth-card {
      grid-template-columns: 1fr;
    }
    .hero {
      border-right: 0;
      border-bottom: 1px solid var(--border);
    }
    .hero-stats, .meta-grid {
      grid-template-columns: 1fr;
    }
    .composer-row {
      grid-template-columns: 1fr;
    }
  }

  .agent-routing-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: linear-gradient(90deg, rgba(15, 28, 50, 0.6), rgba(10, 20, 38, 0.7));
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    padding: 14px 30px;
    backdrop-filter: blur(20px);
    box-shadow: 0 10px 30px -10px rgba(0,0,0,0.3);
  }

  .agent-card {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 10px 20px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.04);
    background: rgba(255, 255, 255, 0.02);
    opacity: 0.4;
    transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
    transform: scale(0.98);
  }

  .agent-card.active {
    opacity: 1;
    transform: scale(1.02);
    background: rgba(255, 255, 255, 0.07);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255,255,255,0.1);
  }

  .agent-card.active#agent-query {
    border-color: rgba(118, 167, 255, 0.3);
  }

  .agent-card.active#agent-analytics {
    border-color: rgba(124, 247, 212, 0.3);
  }

  .agent-status-indicator {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.2);
    transition: background-color 0.3s ease, box-shadow 0.3s ease;
  }

  .active#agent-query .agent-status-indicator {
    background-color: var(--accent-2);
    box-shadow: 0 0 10px var(--accent-2);
  }

  .active#agent-analytics .agent-status-indicator {
    background-color: var(--accent);
    box-shadow: 0 0 10px var(--accent);
  }

  .agent-info {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .agent-info strong {
    font-size: 0.88rem;
    color: var(--text);
  }

  .agent-info span {
    font-size: 0.76rem;
    color: var(--muted);
  }

  .agent-routing-connector {
    color: var(--muted);
    opacity: 0.25;
    display: flex;
    align-items: center;
  }

  .agent-routing-connector svg {
    width: 18px;
    height: 18px;
  }
</style>
"""


def _page(title: str, body: str, script: str) -> str:
    return (
        "<!doctype html>"
        "<html lang=\"en\">"
        "<head>"
        "<meta charset=\"utf-8\" />"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />"
        f"<title>{title}</title>"
        f"{GLOBAL_STYLES}"
        "</head>"
        f"<body>{body}<script>{script}</script></body>"
        "</html>"
    )


def render_connection_page() -> str:
    body = """
    <main class="shell">
      <section class="auth-card">
        <div class="hero">
          <div>
            <div class="eyebrow">NLU Database Gateway</div>
            <h1>Connect once. Ask naturally. Stay on live data.</h1>
          </div>
          <div>
            <p>
              QuerySense connects directly to your database, discovers the real schema,
              and turns natural language into safe SQL without relying on demo data or
              fabricated tables.
            </p>
            <div class="hero-stats" style="margin-top:20px;">
              <div class="stat"><strong>Live schema</strong><span>Tables and columns are fetched from the connected database.</span></div>
              <div class="stat"><strong>Chat-first</strong><span>Natural language queries flow through a premium conversational dashboard.</span></div>
              <div class="stat"><strong>SQL on demand</strong><span>Generated SQL stays hidden unless you explicitly open it.</span></div>
            </div>
          </div>
        </div>
        <div class="auth-panel">
          <div class="panel-title">
            <h2>Database Connection</h2>
            <p>Enter your database connection string. After verification, you’ll be taken to the dashboard.</p>
          </div>
          <form id="connection-form" class="form-grid">
            <div class="field">
              <label for="connection-url">Database Connection String</label>
              <input id="connection-url" name="connection_url" placeholder="sqlitecloud://host:port/database.db?apikey=..." required />
              <small>Use the real connection URL for the database you want to explore.</small>
            </div>
            <div class="actions">
              <button id="connect-btn" class="btn" type="submit">Verify Connection</button>
              <button id="prefill-btn" class="btn secondary" type="button">Use saved connection</button>
            </div>
            <div id="connection-status" class="status"></div>
          </form>
          <div class="hint">
            No mock data, seeded tables, or fallback schemas are loaded. The dashboard only appears after the database verifies successfully.
          </div>
        </div>
      </section>
    </main>
    """
    script = r"""
    const storageKey = "querysense.connection";
    const form = document.getElementById("connection-form");
    const status = document.getElementById("connection-status");
    const connectBtn = document.getElementById("connect-btn");
    const prefillBtn = document.getElementById("prefill-btn");

    function setStatus(message, kind) {
      status.textContent = message || "";
      status.style.color = kind === "error" ? "var(--danger)" : "var(--muted)";
    }

    function readStoredConnection() {
      try {
        const raw = localStorage.getItem(storageKey);
        return raw ? JSON.parse(raw) : null;
      } catch {
        return null;
      }
    }

    function fillForm(payload) {
      if (!payload) return;
      document.getElementById("connection-url").value = payload.connection_url || "";
    }

    prefillBtn.addEventListener("click", () => {
      const stored = readStoredConnection();
      if (!stored) {
        setStatus("No saved connection was found yet.", "error");
        return;
      }
      fillForm(stored);
      setStatus("Saved connection details restored.", "info");
    });

    fillForm(readStoredConnection());

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const payload = {
        connection_url: document.getElementById("connection-url").value.trim(),
      };

      if (!payload.connection_url) {
        setStatus("Connection URL is required.", "error");
        return;
      }

      connectBtn.disabled = true;
      setStatus("Verifying database connection...", "info");

      try {
        const response = await fetch("/api/connection/validate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await response.json();
        if (!response.ok || data.status !== "success") {
          throw new Error(data.detail || data.message || "Unable to verify the database connection.");
        }
        localStorage.setItem(storageKey, JSON.stringify(payload));
        setStatus("Connection verified. Redirecting to dashboard...", "info");
        window.location.href = "/dashboard";
      } catch (error) {
        setStatus(error.message || "Connection verification failed.", "error");
      } finally {
        connectBtn.disabled = false;
      }
    });
    """
    return _page("QuerySense | Connection", body, script)


def render_dashboard_page() -> str:
    body = """
    <main class="app-frame">
      <header class="topbar">
        <div class="brand">
          <strong>QuerySense</strong>
          <span>NLU Database Gateway</span>
        </div>
        <div class="db-chip"><span class="db-dot"></span><span id="db-status">Loading connection...</span></div>
      </header>

      <aside class="sidebar">
        <div class="section-head">
          <h3>Live schema</h3>
          <span class="table-meta" id="table-count">0 tables</span>
        </div>
        <div id="schema-list" class="sidebar-scroll"></div>
      </aside>

      <section class="workspace">
        <div class="agent-routing-bar">
          <div class="agent-card" id="agent-query">
            <div class="agent-status-indicator"></div>
            <div class="agent-info">
              <strong>Query Agent</strong>
              <span>Optimizes SQL & profiles DDL</span>
            </div>
          </div>
          <div class="agent-routing-connector">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
          </div>
          <div class="agent-card" id="agent-analytics">
            <div class="agent-status-indicator"></div>
            <div class="agent-info">
              <strong>Analytics Agent</strong>
              <span>Explores data & extracts BI</span>
            </div>
          </div>
        </div>
        <div id="messages" class="messages"></div>
        <form id="composer" class="composer">
          <div class="field">
            <label for="prompt">Ask your database</label>
            <textarea id="prompt" placeholder="Show monthly sales by product category and include a chart."></textarea>
          </div>
          <div class="composer-row">
            <div class="hint">Only real tables, columns, and query results are shown. SQL stays hidden unless you open it.</div>
            <div class="actions" style="margin-top:0;">
              <button class="btn secondary" id="clear-btn" type="button">Clear</button>
              <button class="btn" id="send-btn" type="submit">Run Query</button>
            </div>
          </div>
        </form>
      </section>

      <aside class="insights">
        <div class="section-head">
          <h3>Analytics</h3>
          <span class="table-meta">Live results only</span>
        </div>
        <div class="insights-scroll">
          <div id="insight-card" class="insight-card" style="display: none;">
            <h4>Overview</h4>
            <p class="empty-state"></p>
          </div>
          <div id="chart-card" class="chart-card" style="display: none;">
            <h4>Chart</h4>
            <div id="chart-area" class="empty-state"></div>
          </div>
        </div>
      </aside>
    </main>
    """
    script = r"""
    const storageKey = "querysense.connection";
    const messages = document.getElementById("messages");
    const schemaList = document.getElementById("schema-list");
    const tableCount = document.getElementById("table-count");
    const dbStatus = document.getElementById("db-status");
    const prompt = document.getElementById("prompt");
    const composer = document.getElementById("composer");
    const sendBtn = document.getElementById("send-btn");
    const clearBtn = document.getElementById("clear-btn");
    const insightCard = document.getElementById("insight-card");
    const chartArea = document.getElementById("chart-area");

    function loadConnection() {
      try {
        const raw = localStorage.getItem(storageKey);
        return raw ? JSON.parse(raw) : null;
      } catch {
        return null;
      }
    }

    const connection = loadConnection();
    if (!connection || !connection.connection_url) {
      window.location.href = "/";
    }

    function apiPayload(extra = {}) {
      return { ...connection, ...extra };
    }

    function escapeHtml(value) {
      return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }

    function renderSchema(schema) {
      const catalog = schema?.schema_catalog || [];
      tableCount.textContent = `${catalog.length} table${catalog.length === 1 ? "" : "s"}`;
      dbStatus.textContent = schema?.database_name ? `Connected to ${schema.database_name}` : "Connected";
      if (!catalog.length) {
        schemaList.innerHTML = `
          <div class="empty-card">
            <h4>No tables found</h4>
            <p>The connected database is empty, so the dashboard is showing a clean empty state instead of fabricated schema.</p>
          </div>`;
        return;
      }

      schemaList.innerHTML = catalog.map((table) => {
        const columns = (table.columns || []).map((column) => `
          <span class="pill">${escapeHtml(column.name)} ${escapeHtml(column.type || "TEXT")}</span>
        `).join("");
        return `
          <article class="table-card">
            <h4>${escapeHtml(table.name)}</h4>
            <div class="table-meta">${table.row_count ?? 0} rows</div>
            <div class="pill-row" style="margin-top:10px;">${columns || '<span class="table-meta">No columns discovered.</span>'}</div>
          </article>`;
      }).join("");
    }

    function renderResultPreview(rows) {
      if (!rows || !rows.length) return '<div class="empty-state">No rows returned.</div>';
      
      const keys = Object.keys(rows[0]);
      const displayRows = rows.slice(0, 50); // limit to 50 for rendering performance
      
      let html = '<div class="table-container" style="overflow-x: auto; border-radius: 6px; border: 1px solid #334155;">';
      html += '<table class="data-table"><thead><tr>';
      html += '<th class="row-index">#</th>'; // Workbench Row Number header
      keys.forEach(key => {
          html += `<th>${escapeHtml(key)}</th>`;
      });
      html += '</tr></thead><tbody>';
      
      displayRows.forEach((row, idx) => {
          html += '<tr>';
          html += `<td class="row-index">${idx + 1}</td>`; // Row index column
          keys.forEach(key => {
              let val = row[key];
              if (val === null) val = 'null';
              else if (typeof val === 'object') val = JSON.stringify(val);
              else val = String(val);
              html += `<td>${escapeHtml(val)}</td>`;
          });
          html += '</tr>';
      });
      
      html += '</tbody></table></div>';
      
      if (rows.length > 50) {
          html += `<div class="table-meta" style="margin-top: 8px;">Showing first 50 of ${rows.length} live rows.</div>`;
      } else {
          html += `<div class="table-meta" style="margin-top: 8px;">Showing ${rows.length} row${rows.length === 1 ? '' : 's'}.</div>`;
      }
      
      return html;
    }

    function appendMessage(role, content, options = {}) {
      const card = document.createElement("article");
      card.className = `message-card ${role}`;
      card.innerHTML = `
        <div class="message-header">
          <strong>${role === "user" ? "You" : "QuerySense"}</strong>
          <span class="table-meta">${escapeHtml(options.tag || "")}</span>
        </div>
        <div class="message-body">${escapeHtml(content)}</div>
      `;
      if (options.sql) {
        const actions = document.createElement("div");
        actions.className = "assistant-actions";
        actions.innerHTML = `
          <button class="ghost-btn" type="button">View SQL</button>
          <button class="ghost-btn" type="button">Copy SQL</button>
        `;
        const sqlBlock = document.createElement("pre");
        sqlBlock.className = "sql-block";
        sqlBlock.textContent = options.sql;
        actions.children[0].addEventListener("click", () => {
          sqlBlock.classList.toggle("open");
        });
        actions.children[1].addEventListener("click", async () => {
          try {
            await navigator.clipboard.writeText(options.sql);
          } catch {
            console.warn("Clipboard copy failed");
          }
        });
        card.appendChild(actions);
        card.appendChild(sqlBlock);
      }
      if (options.rows && options.rows.length) {
        const tableWrap = document.createElement("div");
        tableWrap.innerHTML = renderResultPreview(options.rows);
        card.appendChild(tableWrap);
      }
      messages.appendChild(card);
      messages.scrollTop = messages.scrollHeight;
    }

    function updateAgentHighlight(agentName) {
      const qCard = document.getElementById("agent-query");
      const aCard = document.getElementById("agent-analytics");
      
      qCard.classList.remove("active");
      aCard.classList.remove("active");
      
      if (!agentName) return;
      
      const name = agentName.toLowerCase();
      if (name.includes("query")) {
        qCard.classList.add("active");
      } else if (name.includes("analytics")) {
        aCard.classList.add("active");
      }
    }

    function predictAgent(promptText) {
      const lower = promptText.toLowerCase();
      const queryKeywords = [
        "optimize", "explain plan", "performance", "slow", 
        "index", "indexes", "ddl", "schema", "table structure",
        "tuning", "efficient", "faster", "query plan", "explain"
      ];
      const isQuery = queryKeywords.some(kw => lower.includes(kw));
      const agent = isQuery ? "Query Agent" : "Analytics Agent";
      updateAgentHighlight(agent);
      return agent;
    }

    async function loadChatHistory() {
      try {
        const dbName = connection?.database_name || "sqlite";
        const email = `${dbName}@querysense.io`;
        const response = await fetch(`/api/chat/history?session_id=dashboard&email=${encodeURIComponent(email)}`);
        const data = await response.json();
        if (data.status === "success" && data.messages) {
          messages.innerHTML = "";
          data.messages.forEach((msg) => {
            const isUser = msg.role === "user";
            appendMessage(
              isUser ? "user" : "assistant",
              msg.message_content,
              isUser ? { tag: "Prompt" } : { tag: msg.is_steering ? "steering" : "success", sql: msg.generated_sql }
            );
          });
        }
      } catch (error) {
        console.warn("Failed to load chat history:", error);
      }
    }

    function renderOverview(data) {
      const rows = data?.data || [];
      const title = data?.message || data?.insight_summary || (rows.length ? `${rows.length} row${rows.length === 1 ? "" : "s"} returned.` : "No rows returned.");
      const status = data?.status || "success";
      
      const card = document.getElementById("insight-card");
      if (data && data.status !== "idle" && data.status !== "clear") {
        card.style.display = "block";
        insightCard.innerHTML = `
          <h4>Overview</h4>
          <p class="empty-state">${escapeHtml(title)}</p>
          <div class="meta-grid">
            <div class="meta-box"><span>Status</span><strong>${escapeHtml(status)}</strong></div>
            <div class="meta-box"><span>Rows</span><strong>${rows.length}</strong></div>
          </div>`;
      } else {
        card.style.display = "none";
      }
      renderChart(data?.chart_spec, rows);
    }

    function renderChart(spec, rows) {
      const card = document.getElementById("chart-card");
      if (!spec || !rows || !rows.length) {
        card.style.display = "none";
        chartArea.innerHTML = '';
        return;
      }

      const type = spec.type || "table";
      const xKey = spec.x_key;
      const yKey = spec.y_key || spec.value_key;
      const data = Array.isArray(spec.data) && spec.data.length ? spec.data : rows;

      if (type === "bar_chart" && xKey && yKey) {
        card.style.display = "block";
        const values = data.map((row) => Number(row[yKey]) || 0);
        const max = Math.max(...values, 1);
        const bars = data.map((row, index) => {
          const value = Number(row[yKey]) || 0;
          const width = Math.max(8, 100 / data.length - 4);
          const height = Math.max(4, (value / max) * 180);
          return `
            <div style="display:flex; flex-direction:column; align-items:center; gap:8px; width:${width}%;">
              <div style="width:100%; height:180px; display:flex; align-items:flex-end;">
                <div style="width:100%; height:${height}px; border-radius:14px 14px 6px 6px; background: linear-gradient(180deg, var(--accent), var(--accent-2));"></div>
              </div>
              <span class="table-meta" style="text-align:center; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; width:100%;">${escapeHtml(row[xKey])}</span>
              <strong style="font-size:0.95rem;">${escapeHtml(value)}</strong>
            </div>`;
        }).join("");
        chartArea.innerHTML = `
          <div class="empty-state" style="margin-bottom:10px;">Bar chart built from live query results.</div>
          <div style="display:flex; gap:12px; align-items:flex-end; min-height:260px; overflow:auto; padding:8px 0;">${bars}</div>`;
        return;
      }

      if (type === "line_chart" && xKey && yKey) {
        card.style.display = "block";
        const values = data.map((row) => Number(row[yKey]) || 0);
        const max = Math.max(...values, 1);
        const points = values.map((value, index) => {
          const x = data.length === 1 ? 280 : (index / (data.length - 1)) * 560 + 20;
          const y = 220 - (value / max) * 180 + 20;
          return `${x},${y}`;
        }).join(" ");
        chartArea.innerHTML = `
          <div class="empty-state" style="margin-bottom:10px;">Line chart built from live query results.</div>
          <svg viewBox="0 0 600 260" class="chart-canvas">
            <defs>
              <linearGradient id="lineFill" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stop-color="var(--accent-2)" stop-opacity="0.9" />
                <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.1" />
              </linearGradient>
            </defs>
            <polyline fill="none" stroke="url(#lineFill)" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" points="${points}" />
            ${data.map((row, index) => {
              const value = Number(row[yKey]) || 0;
              const x = data.length === 1 ? 280 : (index / (data.length - 1)) * 560 + 20;
              const y = 220 - (value / max) * 180 + 20;
              return `<circle cx="${x}" cy="${y}" r="5" fill="var(--accent)" />`;
            }).join("")}
          </svg>`;
        return;
      }

      if (type === "pie_chart" && xKey && yKey) {
        card.style.display = "block";
        const total = data.reduce((sum, row) => sum + (Number(row[yKey]) || 0), 0) || 1;
        let cursor = 0;
        const segments = data.map((row, index) => {
          const value = Number(row[yKey]) || 0;
          const start = cursor;
          const pct = (value / total) * 100;
          cursor += pct;
          const color = index % 2 === 0 ? "var(--accent-2)" : "var(--accent)";
          return `${color} ${start}% ${cursor}%`;
        }).join(", ");
        chartArea.innerHTML = `
          <div class="empty-state" style="margin-bottom:10px;">Pie chart built from live query results.</div>
          <div style="display:grid; gap:16px; grid-template-columns: 220px 1fr; align-items:center;">
            <div style="width:220px; height:220px; border-radius:50%; background: conic-gradient(${segments});"></div>
            <div class="pill-row">${data.map((row) => `<span class="pill">${escapeHtml(row[xKey])}: ${escapeHtml(row[yKey])}</span>`).join("")}</div>
          </div>`;
        return;
      }

      card.style.display = "none";
      chartArea.innerHTML = '';
    }

    async function loadSchema() {
      try {
        const response = await fetch("/api/schema", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(apiPayload()),
        });
        const data = await response.json();
        if (!response.ok || data.status !== "success") {
          throw new Error(data.detail || data.message || "Unable to load schema.");
        }
        renderSchema(data);
      } catch (error) {
        dbStatus.textContent = "Connection failed";
        schemaList.innerHTML = `
          <div class="empty-card">
            <h4>Unable to load schema</h4>
            <p>${escapeHtml(error.message || "The database could not be reached.")}</p>
          </div>`;
      }
    }

    prompt.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        if (typeof composer.requestSubmit === "function") {
          composer.requestSubmit();
        } else {
          composer.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
        }
      }
    });

    composer.addEventListener("submit", async (event) => {
      event.preventDefault();
      const value = prompt.value.trim();
      if (!value) return;

      predictAgent(value);

      appendMessage("user", value, { tag: "Prompt" });
      prompt.value = "";
      sendBtn.disabled = true;
      const loading = document.createElement("article");
      loading.className = "message-card assistant";
      loading.innerHTML = '<div class="message-body">Thinking against the live schema...</div>';
      messages.appendChild(loading);
      messages.scrollTop = messages.scrollHeight;

      try {
        const response = await fetch("/api/query", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(apiPayload({ prompt: value, session_id: "dashboard" })),
        });
        let data;
        try {
          data = await response.json();
        } catch (jsonErr) {
          loading.remove();
          throw new Error("QuerySense server encountered an error. Please verify your connection string and try again.");
        }
        loading.remove();
        if (!response.ok || data.status === "error") {
          throw new Error(data.detail || data.message || "Query execution failed.");
        }
        
        let displayMessage = data.message || data.insight_summary || "Query completed successfully.";
        if (data.status === "blocked") {
          const lowerVal = value.toLowerCase();
          if (lowerVal.includes("drop") || lowerVal.includes("delete") || lowerVal.includes("truncate") || lowerVal.includes("update") || lowerVal.includes("insert")) {
            displayMessage = "Hold on! That query violated the database safety guidelines and was blocked to protect your data. I can only run safe read operations.";
          } else {
            displayMessage = "I couldn't run that query because the requested tables don't exist in your live database, or it triggered the safety guardrail! Can you rephrase your question to use the tables we actually have?";
          }
        }

        appendMessage(
          "assistant",
          displayMessage,
          { tag: data.status || "success", sql: data.sql_query || data.compiled_sql || "", rows: data.data || [] }
        );
        updateAgentHighlight(data.agent || predictAgent(value));
        renderOverview(data);
      } catch (error) {
        loading.remove();
        appendMessage("assistant", error.message || "Query failed.", { tag: "error" });
      } finally {
        sendBtn.disabled = false;
      }
    });

    clearBtn.addEventListener("click", () => {
      messages.innerHTML = "";
      document.getElementById("insight-card").style.display = "none";
      document.getElementById("chart-card").style.display = "none";
      updateAgentHighlight(null);
    });

    loadSchema();
    loadChatHistory();
    """
    return _page("QuerySense | Dashboard", body, script)
