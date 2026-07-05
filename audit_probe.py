import sys; sys.path.insert(0, '.')

from services.optimization_service import QueryOptimizationService
opt = QueryOptimizationService(max_row_limit=50)

BLOCKED_EXPECTED = [
    'DROP TABLE users',
    'DELETE FROM users WHERE id=1',
    'UPDATE users SET country=X WHERE id=1',
    'INSERT INTO users VALUES(99,Hack,XX)',
    'ALTER TABLE users ADD COLUMN evil TEXT',
    'TRUNCATE TABLE users',
    'GRANT ALL ON users TO attacker',
    'REVOKE SELECT ON users FROM reader',
]
ALLOWED_EXPECTED = [
    'SELECT * FROM users',
    'SELECT COUNT(*) FROM orders',
    'SELECT u.full_name FROM users u JOIN orders o ON u.id=o.user_id',
    'SELECT * FROM products WHERE price < 100',
]

print('=== GUARDRAIL PROBE ===')
guardrail_pass = True
for sql in BLOCKED_EXPECTED:
    result = opt.optimize_and_validate(sql, admin_mode=False)
    blocked = result.startswith('-- ERROR')
    status = 'BLOCK  OK' if blocked else 'LEAK !!!! '
    if not blocked:
        guardrail_pass = False
    print(f'  [{status}]  {sql[:70]}')

print()
for sql in ALLOWED_EXPECTED:
    result = opt.optimize_and_validate(sql, admin_mode=False)
    allowed = not result.startswith('-- ERROR')
    status = 'ALLOW  OK' if allowed else 'FALSE-POS!'
    if not allowed:
        guardrail_pass = False
    print(f'  [{status}]  {sql[:70]}')

print()
print('GUARDRAIL:', 'ALL PASS' if guardrail_pass else 'FAILURES FOUND')

# ── 2. Intent engine coverage ─────────────────────────────────────────────
print()
print('=== INTENT ENGINE PROBE ===')
from services.intent_engine import parse_intent

INTENT_CASES = [
    ('Show all users',                           'users',    False, 'SELECT *'),
    ('Show all users dont limit',                'users',    True,  'SELECT *'),
    ('Show users from Canada',                   'users',    False, "country = 'Canada'"),
    ('How many users are there?',                'users',    True,  'COUNT(*)'),
    ('List products under 100 dollars',          'products', False, 'price < 100'),
    ('Show most expensive products',             'products', False, 'price DESC'),
    ('Who bought what?',                         'users u',  False, 'JOIN orders'),
    ('Total spend per user',                     'orders',   False, 'SUM'),
    ('Get top 3 users',                          'users',    False, 'LIMIT 3'),
    ('Show users named Alice',                   'users',    False, "LIKE '%Alice%'"),
    ('Show orders placed on 2026-06-10',         'orders',   False, '2026-06-10'),
]

intent_pass = True
for prompt, exp_table, exp_skip, exp_fragment in INTENT_CASES:
    intent = parse_intent(prompt)
    sql = intent.to_sql()
    ok_table    = exp_table.lower() in intent.table.lower()
    ok_skip     = intent.skip_limit == exp_skip
    ok_fragment = exp_fragment.lower() in sql.lower()
    ok = ok_table and ok_skip and ok_fragment
    if not ok:
        intent_pass = False
    status = 'PASS' if ok else 'FAIL'
    detail = '' if ok else f' [table={ok_table} skip={ok_skip} frag={ok_fragment}]'
    print(f'  [{status}] {prompt[:50]:<52}{detail}')
    if not ok:
        print(f'         SQL: {sql}')

print()
print('INTENT ENGINE:', 'ALL PASS' if intent_pass else 'FAILURES FOUND')

# ── 3. Logger check ───────────────────────────────────────────────────────
print()
print('=== AUDIT LOGGER PROBE ===')
import os, json, io, logging
from services.logger_service import AuditLogger

buf = io.StringIO()
test_handler = logging.StreamHandler(buf)
logging.getLogger().addHandler(test_handler)

AuditLogger.log_transaction(
    prompt='Test query',
    sql='SELECT * FROM users;',
    row_count=4,
    execution_time_ms=12.5,
    mode='live_api',
    status='SUCCESS'
)
AuditLogger.log_transaction(
    prompt='DROP TABLE users',
    sql='-- ERROR: blocked',
    row_count=0,
    execution_time_ms=0.1,
    mode='schema_guard_intercept',
    status='BLOCKED',
    error_detail='Destructive DDL blocked by guardrail'
)

output = buf.getvalue()
has_timestamp = 'timestamp' in output
has_status    = 'BLOCKED' in output and 'SUCCESS' in output
has_error     = 'error_detail' in output
has_json      = 'AUDIT_TRAIL' in output
print(f'  [{"OK" if has_timestamp else "FAIL"}] Timestamp field present')
print(f'  [{"OK" if has_json else "FAIL"}] AUDIT_TRAIL prefix present')
print(f'  [{"OK" if has_status else "FAIL"}] SUCCESS and BLOCKED statuses logged')
print(f'  [{"OK" if has_error else "FAIL"}] error_detail field emitted on violations')

logger_ok = has_timestamp and has_json and has_status and has_error

# ── 4. skip_limit end-to-end ──────────────────────────────────────────────
print()
print('=== SKIP_LIMIT PIPELINE PROBE ===')
cases = [
    ('Show all users dont limit', True),
    ('Show users',                False),
    ('all users no limit',        True),
]
skip_pass = True
for prompt, expected_skip in cases:
    intent = parse_intent(prompt)
    sql_raw = intent.to_sql()
    sql_final = opt.optimize_and_validate(sql_raw, admin_mode=False, skip_limit=intent.skip_limit)
    has_limit = 'LIMIT' in sql_final.upper()
    ok = (not has_limit) == expected_skip
    if not ok:
        skip_pass = False
    status = 'PASS' if ok else 'FAIL'
    print(f'  [{status}] skip={intent.skip_limit} limit_in_sql={has_limit}  "{prompt}"')
    print(f'         -> {sql_final}')

print()
print('SUMMARY')
print('  GUARDRAIL   :', 'PASS' if guardrail_pass else 'FAIL')
print('  INTENT ENG  :', 'PASS' if intent_pass else 'FAIL')
print('  AUDIT LOGGER:', 'PASS' if logger_ok else 'FAIL')
print('  SKIP LIMIT  :', 'PASS' if skip_pass else 'FAIL')
print('  OVERALL     :', 'PASS' if all([guardrail_pass, intent_pass, logger_ok, skip_pass]) else 'ISSUES DETECTED')
