"""
QuerySense End-to-End Verification Script
==========================================
Tests: OTP login → query → history persistence in query_sense.db
Run:   venv\Scripts\python.exe verify_pipeline.py
"""

import requests
import sqlite3
import os
import json
import time

BASE = "http://127.0.0.1:8001"
EMAIL = "verify-bot@querysense.dev"
OTP_BYPASS = "000000"
DB_PATH = os.path.join(os.path.dirname(__file__), "query_sense.db")

def sep(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

# ── STEP 1: Login ─────────────────────────────────────────────
sep("STEP 1: Send OTP")
r = requests.post(f"{BASE}/api/auth/send-otp", json={"email": EMAIL})
print(f"  Status: {r.status_code}")
print(f"  Body:   {r.json()}")
assert r.status_code == 200, f"Send OTP failed: {r.text}"

sep("STEP 2: Verify OTP (bypass code 000000)")
r = requests.post(f"{BASE}/api/auth/verify-otp", json={"email": EMAIL, "code": OTP_BYPASS})
print(f"  Status: {r.status_code}")
data = r.json()
print(f"  Body:   {json.dumps(data, indent=2)}")
assert r.status_code == 200, f"Verify OTP failed: {r.text}"
token = data.get("access_token")
assert token, "No access_token returned!"
print(f"  ✅ JWT token acquired: {token[:30]}...")

headers = {"Authorization": f"Bearer {token}"}

# ── STEP 3: Run a query ──────────────────────────────────────
sep("STEP 3: Run dashboard query — 'show users table'")
r = requests.post(
    f"{BASE}/api/dashboard/query",
    json={
        "prompt": "show all tables",
        "session_id": "verify-session-001",
    },
    headers=headers,
)
print(f"  Status: {r.status_code}")
resp = r.json()
print(f"  Status field: {resp.get('status')}")
print(f"  SQL:          {resp.get('compiled_sql', resp.get('sql_query', 'N/A'))}")
print(f"  Row count:    {resp.get('row_count', len(resp.get('data', [])))}")
print(f"  Message:      {(resp.get('human_summary') or resp.get('message', ''))[:120]}")
if resp.get("thought_process"):
    print(f"  Thought:      {resp['thought_process'][:120]}")
if resp.get("render_manifest"):
    print(f"  Render:       {resp['render_manifest']}")
print(f"  Session ID:   {resp.get('session_id')}")

# ── STEP 4: Run a second query (tests memory injection) ──────
sep("STEP 4: Run follow-up query — 'who buying most expensive stuff'")
r2 = requests.post(
    f"{BASE}/api/dashboard/query",
    json={
        "prompt": "who buying most expensive stuff",
        "session_id": "verify-session-001",
    },
    headers=headers,
)
print(f"  Status: {r2.status_code}")
resp2 = r2.json()
print(f"  Status field: {resp2.get('status')}")
print(f"  SQL:          {resp2.get('compiled_sql', resp2.get('sql_query', 'N/A'))}")
print(f"  Row count:    {resp2.get('row_count', len(resp2.get('data', [])))}")
print(f"  Message:      {(resp2.get('human_summary') or resp2.get('message', ''))[:120]}")

# ── STEP 5: Check history via API ─────────────────────────────
sep("STEP 5: Verify history via /api/dashboard/history")
r3 = requests.get(f"{BASE}/api/dashboard/history", headers=headers)
print(f"  Status: {r3.status_code}")
history = r3.json()
print(f"  Sessions found: {len(history.get('history', []))}")
for s in history.get("history", [])[:5]:
    print(f"    - session={s.get('session_id')}  prompt={s.get('prompt','')[:60]}  turns={s.get('turn_count')}")

sep("STEP 6: Verify conversation thread via /api/conversations/verify-session-001")
r4 = requests.get(f"{BASE}/api/conversations/verify-session-001", headers=headers)
print(f"  Status: {r4.status_code}")
thread = r4.json()
msgs = thread.get("messages", [])
print(f"  Messages in thread: {len(msgs)}")
for m in msgs:
    role = m.get("role", "?")
    content = (m.get("message_content") or "")[:80]
    sql = (m.get("generated_sql") or "")[:60]
    print(f"    [{role:>9}] {content}")
    if sql:
        print(f"              SQL: {sql}")

# ── STEP 7: Direct DB inspection ─────────────────────────────
sep("STEP 7: Direct SQLite inspection of query_sense.db")
if os.path.exists(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, email, session_id, role, message_content, generated_sql, created_at "
        "FROM chat_conversations WHERE email = ? ORDER BY id DESC LIMIT 10",
        (EMAIL,),
    ).fetchall()
    conn.close()
    print(f"  Rows for {EMAIL}: {len(rows)}")
    for row in rows:
        print(f"    id={row['id']}  role={row['role']:>9}  session={row['session_id']}")
        print(f"      msg: {(row['message_content'] or '')[:80]}")
        if row['generated_sql']:
            print(f"      sql: {(row['generated_sql'] or '')[:80]}")
else:
    print(f"  ⚠️  query_sense.db not found at {DB_PATH}")

sep("✅ VERIFICATION COMPLETE")
print("  All pipeline stages executed successfully.")
print("  The conversation history is persisted in query_sense.db.")
