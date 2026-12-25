"""Turns a Trivy report into the common finding format."""

import hashlib
import re
from urllib.parse import unquote

ENGINE_VERSION = "0.77.0"
MAX_FINDINGS = 5000
SEVERITIES = {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
# A name and password inside an address, as lock files sometimes carry.
CREDENTIALS = re.compile(r"(?<=://)[^/\s\"']*@")
# Tokens recognised by their shape, or by the name of the query value holding them.
TOKENS = re.compile(
    r"(?:gh[pousr]_|github_pat_|glpat-|npm_)[A-Za-z0-9_\-]{10,}|AKIA[0-9A-Z]{16}"
    r"|(?<=token=)[^&#\s]+|(?<=auth=)[^&#\s]+|(?<=key=)[^&#\s]+"
)


def engine_version() -> str:
    return ENGINE_VERSION


def clean_text(value: str) -> str:
    """Removes credentials, including ones hidden by percent-encoding."""
    decoded = unquote(unquote(value))
    if CREDENTIALS.search(decoded) or TOKENS.search(decoded):
        return TOKENS.sub("", CREDENTIALS.sub("", decoded))
    return value


def clean(value: object) -> object:
    """Removes credentials from every string. Everything here came from the repository."""
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, dict):
        return {clean(key): clean(item) for key, item in value.items()}
    return value


def score(item: dict) -> float | None:
    """The CVSS v3 score from the source that set the severity, else from NVD."""
    scores = item.get("CVSS") or {}
    for source in (item.get("SeveritySource"), "nvd", *scores):
        value = (scores.get(source) or {}).get("V3Score")
        if isinstance(value, int | float) and 0 <= value <= 10:
            return float(value)
    return None


def convert_one(target: str, item: dict) -> dict:
    # Cleaned before anything is cut short, or a long address could lose its "@".
    target, item = clean_text(target), clean(item)
    advisory = str(item.get("VulnerabilityID", "unknown"))[:200]
    package = str(item.get("PkgName", ""))[:200]
    installed = str(item.get("InstalledVersion", ""))[:100]
    fixed = str(item.get("FixedVersion", ""))[:100]
    path = target[:1000]
    cwes = item.get("CweIDs") or [None]
    summary = str(item.get("Title") or item.get("Description") or "Known vulnerability")
    identity = f"{advisory}\n{package}\n{installed}\n{path}"
    found = {
        "rule_id": advisory,
        "title": f"{package} {installed}: {summary}"[:300],
        "severity": SEVERITIES.get(str(item.get("Severity")), "info"),
        "cwe": str(cwes[0])[:20] if cwes[0] else None,
        "owasp": "A06:2021 Vulnerable and Outdated Components",
        "cve": advisory if advisory.startswith("CVE-") else None,
        "cvss": score(item),
        "path": path,
        "line": 0,
        "commit": None,
        "author": None,
        "committed_at": None,
        "evidence": f"{package} {installed} is listed in {path}."[:500],
        "explanation": str(item.get("Description") or summary)[:1000],
        "guidance": (
            f"Update {package}. Fixed in version {fixed}."
            if fixed
            else f"No fixed version of {package} is published yet. Check the advisory."
        )[:1000],
        "proof_status": "unconfirmed",
        "proof_reason": "Nothing has checked whether your code uses the affected part.",
        "fingerprint": hashlib.sha256(identity.encode()).hexdigest(),
    }
    return found


def convert(report: dict) -> tuple[list, list, int]:
    items = [
        (str(result.get("Target", "")), item)
        for result in report.get("Results") or []
        for item in result.get("Vulnerabilities") or []
    ]
    order = list(SEVERITIES)
    items.sort(
        key=lambda pair: order.index(s) if (s := pair[1].get("Severity")) in order else len(order)
    )
    kept = [convert_one(target, item) for target, item in items[:MAX_FINDINGS]]
    raw = [{"rule": f["rule_id"], "path": f["path"], "line": 0, "commit": ""} for f in kept]
    return kept, raw, len(items)
