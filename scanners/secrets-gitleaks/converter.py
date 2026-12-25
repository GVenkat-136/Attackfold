"""Turns Gitleaks results into the common finding format, keeping no secret.

--redact hides the secret Gitleaks matched, but not a second secret on the same
line, the commit message or the author's email. So only named fields are copied,
and no text from the line is kept except the name the secret is assigned to.
"""

import hashlib
import re

ENGINE_VERSION = "8.30.1"
MAX_FINDINGS = 5000
MASK = "••••••"
LONG_STRING = re.compile(r"[A-Za-z0-9+/=_\-]{12,}")
# Letters and digits with no separator: how keys look in a file or folder name.
KEY_LIKE = re.compile(r"(?=[A-Za-z0-9+=]*[0-9])(?=[A-Za-z0-9+=]*[A-Za-z])[A-Za-z0-9+=]{16,}")
# A name made of letters that says it holds a secret, just before the secret.
ASSIGNED_NAME = re.compile(
    r"""(?:^|[\s"'`({\[,;.])"""
    r"""([A-Za-z_.\-]{0,30}(?:key|token|secret|password|passwd|pwd|auth|credential)[A-Za-z_\-]{0,20})"""
    r"""["']?\s*(?::=|=>|=|:)\s*["'`]?$""",
    re.IGNORECASE,
)


def engine_version() -> str:
    return ENGINE_VERSION


def mask(text: str) -> str:
    return LONG_STRING.sub(MASK, text)


def mask_path(path: str) -> str:
    return KEY_LIKE.sub(MASK, path)


def evidence(match: str) -> str:
    """The name being assigned, if there is a clear one, and never the rest of the line."""
    lead = match.split("REDACTED")[0] if "REDACTED" in match else ""
    name = ASSIGNED_NAME.search(lead[-80:])
    return f"{name.group(1)} = {MASK}" if name else MASK


def convert_one(item: dict) -> dict:
    rule = str(item.get("RuleID", "unknown"))[:200]
    path = str(item.get("File", ""))[:1000]
    line = max(int(item.get("StartLine") or 0), 0)
    commit = str(item.get("Commit") or "")[:64] or None
    column = str(item.get("StartColumn") or 0)
    identity = "\n".join([rule, path, str(line), column, commit or ""])
    return {
        "rule_id": rule,
        "title": str(item.get("Description") or rule)[:300],
        "severity": "high",
        "cwe": "CWE-798",
        "owasp": "A07:2021 Identification and Authentication Failures",
        "path": mask_path(path),
        "line": line,
        "commit": commit,
        "author": mask(str(item.get("Author") or ""))[:200] or None,
        "committed_at": item.get("Date") or None,
        "evidence": evidence(str(item.get("Match") or ""))[:500],
        "explanation": "A value that looks like a password, key or token is stored in the "
        "repository. Anyone who can read the code or its history can copy it.",
        "guidance": "Replace the key or password with the provider first, then remove it from "
        "the code and load it from a secret store. Deleting the line does not remove it from "
        "the history.",
        "proof_status": "unconfirmed",
        "proof_reason": "Nothing has checked whether this value still works.",
        "fingerprint": hashlib.sha256(identity.encode()).hexdigest(),
    }


def raw_record(item: dict) -> dict:
    return {
        "rule": str(item.get("RuleID", ""))[:200],
        "path": mask_path(str(item.get("File", "")))[:1000],
        "line": max(int(item.get("StartLine") or 0), 0),
        "commit": str(item.get("Commit") or "")[:64],
    }


def convert(raw: list) -> tuple[list, list]:
    items = [item for item in raw if isinstance(item, dict)][:MAX_FINDINGS]
    safe_raw = [raw_record(item) for item in items]
    return [convert_one(item) for item in items], safe_raw
