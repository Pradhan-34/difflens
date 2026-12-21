from dataclasses import dataclass
import re
from src.parser import AddedLine

@dataclass
class Finding:
    file_path: str
    line_no: int
    rule_id: str
    severity: str  # LOW | MEDIUM | HIGH
    message: str
    suggested_test: str

RULES = [
    (
        "SQL_CONCAT",
        "HIGH",
        re.compile(r"(SELECT|INSERT|UPDATE|DELETE).{0,80}(\+|f\"|f'|%s|\{\w+\})", re.I),
        "Potential SQL string interpolation/concatenation; verify parameterized queries.",
        "Test with a single-quote/payload input like \"' OR '1'='1\" and assert rejection.",
    ),
    (
        "SWALLOWED_EXC",
        "MEDIUM",
        re.compile(r"except\s*:\s*$|except\s+Exception\s*:\s*$|catch\s*\([^)]*\)\s*\{\s*\}"),
        "Exception appears swallowed or overly broad; failures may hide silently.",
        "Force an upstream error and assert a non-200/error result or structured log.",
    ),
    (
        "HARDCODED_SECRET",
        "HIGH",
        re.compile(r"(api_key|secret|password|token)\s*=\s*['\"][^'\"]{6,}['\"]", re.I),
        "Possible hardcoded credential or token in diff.",
        "Add a secret-scan assertion in CI and move value to environment config.",
    ),
    (
        "TODO_FIXME",
        "LOW",
        re.compile(r"\b(TODO|FIXME|HACK)\b"),
        "Unfinished marker introduced in diff.",
        "Verify whether this path is reachable in production before merging.",
    ),
]

def evaluate_lines(lines: list[AddedLine]) -> list[Finding]:
    findings: list[Finding] = []
    for item in lines:
        for rule_id, severity, pattern, msg, test_hint in RULES:
            if pattern.search(item.content):
                findings.append(
                    Finding(item.file_path, item.line_no, rule_id, severity, msg, test_hint)
                )
    return findings

def compute_risk_score(findings: list[Finding]) -> str:
    points = sum({"LOW": 1, "MEDIUM": 3, "HIGH": 6}[f.severity] for f in findings)
    if points >= 6:
        return "HIGH"
    if points >= 3:
        return "MEDIUM"
    return "LOW"
