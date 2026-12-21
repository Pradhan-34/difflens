import hashlib
from pathlib import Path
import sqlite3
import streamlit as st

from src.db import init_db
from src.parser import parse_unified_diff
from src.rules import compute_risk_score, evaluate_lines

DB_PATH = Path("difflens.db")
EXAMPLES_DIR = Path("examples")

st.set_page_config(page_title="DiffLens — Git Diff Risk Analyzer", page_icon="🔍", layout="wide")

st.title("DiffLens")
st.caption("Pre-commit & PR safety check: parses unified Git diffs, flags risky edits, suggests tests, and logs runs to SQLite.")

# Sidebar: quick sample loader
st.sidebar.header("Load a Sample Diff")
example_files = sorted(EXAMPLES_DIR.glob("*.diff")) if EXAMPLES_DIR.exists() else []
selected = st.sidebar.selectbox(
    "Choose fixture",
    options=["(Custom / Paste)"] + [f.name for f in example_files],
)

default_diff = ""
if selected != "(Custom / Paste)":
    default_diff = (EXAMPLES_DIR / selected).read_text(encoding="utf-8")

diff_text = st.text_area(
    "Paste a unified git diff (`git diff`):",
    value=default_diff,
    height=220,
    placeholder="--- a/app/auth.py\n+++ b/app/auth.py\n@@ -10,2 +10,3 @@\n+    ...",
)

if st.button("Analyze Diff", type="primary"):
    if not diff_text.strip():
        st.warning("Paste a diff or select a sample from the sidebar first.")
    else:
        lines = parse_unified_diff(diff_text)
        findings = evaluate_lines(lines)
        risk = compute_risk_score(findings)
        diff_hash = hashlib.sha256(diff_text.encode("utf-8")).hexdigest()[:12]

        conn = init_db(DB_PATH)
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

        col1, col2, col3 = st.columns(3)
        col1.metric("Risk Score", risk)
        col2.metric("Findings", len(findings))
        col3.metric("Run ID / Hash", f"#{run_id} ({diff_hash})")

        if findings:
            st.subheader("Detected Findings")
            for f in findings:
                badge = "🔴" if f.severity == "HIGH" else ("🟠" if f.severity == "MEDIUM" else "🔵")
                with st.expander(f"{badge} [{f.severity}] {f.rule_id} — {f.file_path}:{f.line_no}", expanded=True):
                    st.write(f"**Issue:** {f.message}")
                    st.write(f"**Suggested Test:** {f.suggested_test}")
        else:
            st.success("No risky patterns flagged by current rules.")

st.divider()
st.subheader("Audit Log (SQLite Run History)")
conn = init_db(DB_PATH)
rows = conn.execute(
    "SELECT id, diff_hash, risk_score, finding_count, mode, created_at FROM runs ORDER BY id DESC LIMIT 15"
).fetchall()
conn.close()

if rows:
    st.dataframe(
        [
            {
                "Run ID": r[0],
                "Hash": r[1],
                "Risk": r[2],
                "Findings": r[3],
                "Mode": r[4],
                "Timestamp": r[5],
            }
            for r in rows
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No runs logged yet. Analyze a diff above to create your first entry.")
