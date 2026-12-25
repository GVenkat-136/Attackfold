"""Turns a Trivy report into the common finding format."""

import hashlib
import re

ENGINE_VERSION = "0.77.0"
MAX_FINDINGS = 5000
SEVERITIES = {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
# A name and password inside an address, as lock files sometimes carry.
CREDENTIALS = re.compile(r"(?<=://)[^/\s\"']*@")


def engine_version() -> str:
    return ENGINE_VERSION


def clean(value: object) -> object:
    """Removes credentials from every string. Everything here came from the repository."""
    if isinstance(value, str):
        return CREDENTIALS.sub("", value)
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
    return clean(found)


def convert(report: dict) -> tuple[list, list, int]:
    items = [
        (str(result.get("Target", "")), item)
        for result in report.get("Results") or []
        for item in result.get("Vulnerabilities") or []
    ]
    kept = [convert_one(target, item) for target, item in items[:MAX_FINDINGS]]
    raw = [{"rule": f["rule_id"], "path": f["path"], "line": 0, "commit": ""} for f in kept]
    return kept, raw, len(items)
