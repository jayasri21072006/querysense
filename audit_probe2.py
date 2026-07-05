import sys; sys.path.insert(0, '.')

# Fix test case — "Show all users" SHOULD be skip_limit=True
from services.intent_engine import parse_intent

INTENT_CASES = [
    ('Show all users',                           'users',    True,  'SELECT *'),   # CORRECTED
    ('Show all users dont limit',                'users',    True,  'SELECT *'),
    ('Show users from Canada',                   'users',    False, "country"),
    ('How many users are there?',                'users',    True,  'COUNT(*)'),
    ('List products under 100 dollars',          'products', False, 'price < 100'),
    ('Show most expensive products',             'products', False, 'price DESC'),
    ('Who bought what?',                         'users u',  False, 'JOIN orders'),
    ('Total spend per user',                     'orders',   False, 'SUM'),
    ('Get top 3 users',                          'users',    False, 'LIMIT 3'),
    ('Show users named Alice',                   'users',    False, "LIKE"),
    ('Show orders placed on 2026-06-10',         'orders',   False, '2026-06-10'),
    ('Show users',                               'users',    False, 'SELECT *'),   # no "all"
    ('all users no limit',                       'users',    True,  'SELECT *'),
]

print('=== CORRECTED INTENT ENGINE PROBE ===')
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
    detail = '' if ok else f'  <- table={ok_table} skip={ok_skip}(got {intent.skip_limit} exp {exp_skip}) frag={ok_fragment}'
    print(f'  [{status}] {prompt:<50}{detail}')
    if not ok:
        print(f'         SQL: {sql}')

print()
print('INTENT ENGINE:', 'ALL PASS' if intent_pass else 'FAILURES FOUND')
