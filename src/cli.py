import argparse
import hashlib
from pathlib import Path
import sys
from src.db import init_db
from src.parser import parse_unified_diff
from src.rules import compute_risk_score, evaluate_lines

def write_html_report(out_path: Path, risk: str, findings) -> None:
    rows = "\n".join(
        f"<tr><td>{f.severity}</td><td>{f.rule_id}</td><td>{f.file_path}:{f.line_no}</td>"
        f"<td>{f.message}</td><td>{f.suggested_test}</td></tr>"
        for f in findings
    )
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>DiffLens Report</title>
<style>body{{font-family:system-ui;margin:2rem}}table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:8px;text-align:left}}</style></head>
<body><h1>DiffLens Report — Risk: {risk}</h1>
<table><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Finding</th><th>Suggested Test</th></tr>
{rows}</table></body></html>"""
    out_path.write_text(html, encoding="utf-8")

def main() -> None:
    parser = argparse.ArgumentParser(description="DiffLens: Git diff risk & test checker")
    parser.add_argument("--file", type=Path, help="Path to a .diff file (defaults to stdin)")
    parser.add_argument("--db", type=Path, default=Path("difflens.db"))
    parser.add_argument("--html", type=Path, help="Optional HTML output path")
    args = parser.parse_args()

    diff_text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
    if not diff_text.strip():
        print("No diff input provided.", file=sys.stderr)
        sys.exit(1)

    lines = parse_unified_diff(diff_text)
    findings = evaluate_lines(lines)
    risk = compute_risk_score(findings)
    diff_hash = hashlib.sha256(diff_text.encode("utf-8")).hexdigest()[:12]

    conn = init_db(args.db)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO runs (diff_hash, risk_score, finding_count, mode) VALUES (?, ?, ?, ?)",
        (diff_hash, risk, len(findings), "rules"),
    )
    run_id = cur.lastrowid
    for f in findings:
        cur.execute(
            """INSERT INTO findings (run_id, file_path, line_no, rule_id, severity, message, suggested_test)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (run_id, f.file_path, f.line_no, f.rule_id, f.severity, f.message, f.suggested_test),
        )
    conn.commit()
    conn.close()

    print(f"Run #{run_id} | Hash: {diff_hash} | Risk: {risk} | Findings: {len(findings)}")
    for f in findings:
        print(f"  [{f.severity}] {f.rule_id} @ {f.file_path}:{f.line_no} — {f.message}")
        print(f"      Test: {f.suggested_test}")

    if args.html:
        write_html_report(args.html, risk, findings)
        print(f"Wrote HTML report to {args.html}")

if __name__ == "__main__":
    main()
