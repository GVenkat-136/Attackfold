"""Turns Opengrep results into the common finding format.

The flagged line of code is the evidence, and code can hold passwords. So text in
quotes, comments, values in config files and key-like words are all masked.
"""

import hashlib
import os
import re
from collections import Counter

ENGINE_VERSION = "2.2.0"
MAX_FINDINGS = 5000
MASK = "••••••"
SEVERITIES = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}
QUOTED = re.compile(r"""(["'`])(?:\\.|(?!\1).)*(?:\1|$)""")
COMMENT = re.compile(r"(#|//|/\*).*$")
KEY_LIKE = re.compile(r"(?=[A-Za-z0-9+=]*[0-9])(?=[A-Za-z0-9+=]*[A-Za-z])[A-Za-z0-9+=]{16,}")
CONFIG_VALUE = re.compile(r"^(\s*(?:-\s*)?[^:=\s]+\s*[:=]).*$")
CONFIG_SUFFIXES = (".yaml", ".yml", ".env", ".ini", ".toml", ".properties", ".conf", ".sh")
# A value given to a name that says it is secret, in any kind of file.
SECRET_ASSIGNMENT = re.compile(
    r"((?:password|passwd|pwd|secret|token|key|credential|auth)[\w\-]*\s*[:=]\s*)[^\s,;)]+",
    re.IGNORECASE,
)
# Marks that open a string running over several lines.
BLOCKS = {".py": ('"""', "'''"), ".js": ("`",), ".ts": ("`",), ".jsx": ("`",), ".tsx": ("`",)}


def engine_version() -> str:
    return ENGINE_VERSION


def mask_line(line: str, path: str) -> str:
    text = line.strip()
    name = os.path.basename(path).lower()
    if name.endswith(CONFIG_SUFFIXES) or name.startswith((".env", "dockerfile")):
        found = CONFIG_VALUE.match(text)
        return f"{found.group(1)} {MASK}" if found else MASK
    text = QUOTED.sub(lambda m: f"{m.group(1)}{MASK}{m.group(1)}", text)
    text = COMMENT.sub(lambda m: f"{m.group(1)} {MASK}", text)
    text = SECRET_ASSIGNMENT.sub(lambda m: f"{m.group(1)}{MASK}", text)
    return KEY_LIKE.sub(MASK, text)[:300]


def line_of(root: str, path: str, number: int) -> str:
    """The flagged line, or nothing when it sits inside a longer string."""
    full = os.path.realpath(os.path.join(root, path))
    if not full.startswith(os.path.realpath(root) + os.sep):
        return ""
    marks = BLOCKS.get(os.path.splitext(path)[1].lower(), ())
    seen = dict.fromkeys(marks, 0)
    with open(full, encoding="utf-8", errors="replace") as file:
        for at, line in enumerate(file, start=1):
            if at == number:
                return "" if any(count % 2 for count in seen.values()) else line[:2000]
            for mark in marks:
                seen[mark] += line.count(mark)
    return ""


def explain(message: str, source: str) -> str:
    """Rule messages can quote the code, so anything quoted there is masked here too."""
    for found in QUOTED.finditer(source):
        inside = found.group()[1:-1]
        if len(inside) >= 4:
            message = message.replace(inside, MASK)
    return KEY_LIKE.sub(MASK, message)


def cwe_of(value: object) -> str | None:
    first = value[0] if isinstance(value, list) and value else value
    found = re.search(r"CWE-\d+", str(first or ""))
    return found.group() if found else None


def convert_one(item: dict, root: str, seen: Counter) -> dict:
    extra = item.get("extra") or {}
    metadata = extra.get("metadata") or {}
    # The last part: the rest is the folder the rule file sits in.
    rule = str(item.get("check_id", "unknown")).split(".")[-1][:200]
    path = str(item.get("path", ""))[:1000]
    number = max(int((item.get("start") or {}).get("line") or 0), 0)
    source = line_of(root, path, number)
    code = mask_line(source, path)
    # Built from the code, not the line number, so it still matches when lines move.
    place = f"{rule}\n{path}\n{' '.join(code.split())}"
    seen[place] += 1
    message = str(extra.get("message") or "A risky pattern was found in the code.")
    owasp = metadata.get("owasp")
    owasp = owasp[0] if isinstance(owasp, list) and owasp else owasp
    return {
        "rule_id": rule,
        "title": rule.replace("-", " ").replace("_", " ").capitalize()[:300],
        "severity": SEVERITIES.get(str(extra.get("severity")).upper(), "info"),
        "cwe": cwe_of(metadata.get("cwe")),
        "owasp": str(owasp)[:100] if owasp else None,
        "path": KEY_LIKE.sub(MASK, path),
        "line": number,
        "commit": None,
        "author": None,
        "committed_at": None,
        "evidence": code[:500] or MASK,
        "explanation": explain(message.strip(), source)[:1000],
        "guidance": "Check whether a user can control the values on this line. If so, change "
        "the code so they are never treated as code, a query or a command.",
        "proof_status": "unconfirmed",
        "proof_reason": "This matched a code pattern. Nothing has shown it can be exploited.",
        "fingerprint": hashlib.sha256(f"{place}\n{seen[place]}".encode()).hexdigest(),
    }


def convert(report: dict, root: str) -> tuple[list, list, int]:
    items = sorted(
        report.get("results") or [],
        # The worst first, so a flood of minor matches cannot push them out.
        key=lambda r: (
            list(SEVERITIES).index(severity)
            if (severity := str((r.get("extra") or {}).get("severity")).upper()) in SEVERITIES
            else len(SEVERITIES),
            str(r.get("path")),
            (r.get("start") or {}).get("line") or 0,
        ),
    )
    seen: Counter = Counter()
    findings = [convert_one(item, root, seen) for item in items[:MAX_FINDINGS]]
    raw = [
        {"rule": f["rule_id"], "path": f["path"], "line": f["line"], "commit": ""} for f in findings
    ]
    return findings, raw, len(items)
