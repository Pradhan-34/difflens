from src.parser import parse_unified_diff
from src.rules import compute_risk_score, evaluate_lines

SAMPLE = """--- a/app/auth.py
+++ b/app/auth.py
@@ -10,2 +10,3 @@
 def find_user(username):
+    query = "SELECT * FROM users WHERE name = '" + username + "'"
"""

def test_sql_concat_detected():
    lines = parse_unified_diff(SAMPLE)
    findings = evaluate_lines(lines)
    assert len(findings) == 1
    assert findings[0].rule_id == "SQL_CONCAT"
    assert compute_risk_score(findings) == "HIGH"
