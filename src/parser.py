from dataclasses import dataclass
import re

@dataclass
class AddedLine:
    file_path: str
    line_no: int
    content: str

def parse_unified_diff(diff_text: str) -> list[AddedLine]:
    current_file = "<unknown>"
    line_no = 0
    added: list[AddedLine] = []
    hunk_re = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

    for raw in diff_text.splitlines():
        if raw.startswith("+++ b/"):
            current_file = raw[6:].strip()
        elif raw.startswith("@@"):
            match = hunk_re.match(raw)
            line_no = int(match.group(1)) if match else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            added.append(AddedLine(current_file, line_no, raw[1:]))
            line_no += 1
        elif not raw.startswith("-"):
            line_no += 1
    return added
