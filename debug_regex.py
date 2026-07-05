import sys; sys.path.insert(0, '.')
import re

_NO_LIMIT_RE = re.compile(
    r"\b(don'?t\s+limit|no\s+limit|show\s+all|all\s+rows|without\s+limit|"
    r"remove\s+limit|unlimited|fetch\s+all|get\s+all|list\s+all|return\s+all|"
    r"display\s+all|give\s+me\s+all|every\s+row|every\s+record|all\s+records|"
    r"all\s+users|all\s+products|all\s+orders)\b",
    re.IGNORECASE,
)

tests = ['Show all users', 'show all users', 'Show All Users', 'all users', 'Show users']
for t in tests:
    m = _NO_LIMIT_RE.search(t)
    print(repr(t), '->', m.group(0) if m else 'NO MATCH')
