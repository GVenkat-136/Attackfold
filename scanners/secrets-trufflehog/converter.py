"""Turns TruffleHog results into the common finding format, keeping no secret.

Raw, RawV2, Redacted, SecretParts, ExtraData, StructuredData and the error text
can all hold the secret, so none of them is ever read into the output.
"""

import hashlib
import re
from collections import Counter
from datetime import datetime

ENGINE_VERSION = "3.101.0"
MAX_FINDINGS = 5000
MASK = "••••••"
LONG_STRING = re.compile(r"[A-Za-z0-9+/=_\-]{12,}")
KEY_LIKE = re.compile(r"(?=[A-Za-z0-9+=]*[0-9])(?=[A-Za-z0-9+=]*[A-Za-z])[A-Za-z0-9+=]{16,}")


def engine_version() -> str:
    return ENGINE_VERSION


def proof(item: dict, verify: bool) -> tuple[str, str]:
    if not verify:
        return "unconfirmed", "Nothing has checked whether this value still works."
    if item.get("Verified") is True:
        return "confirmed", "The provider accepted this value when it was checked."
    if item.get("VerificationError"):
        return "unconfirmed", "We could not reach the provider to check this value."
    return "unconfirmed", "The provider did not accept it. It may already be revoked."


def when(text: str) -> str | None:
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S %z").isoformat()
    except ValueError:
        return None


def convert_one(item: dict, verify: bool, seen: Counter) -> dict:
    git = ((item.get("SourceMetadata") or {}).get("Data") or {}).get("Git") or {}
    detector = str(item.get("DetectorName", "unknown"))[:100]
    path = str(git.get("file", ""))[:1000]
    line = max(int(git.get("line") or 0), 0)
    commit = str(git.get("commit") or "")[:64] or None
    # The name only: this field is "Name <email>".
    author = str(git.get("email") or "").split("<")[0].strip()
    place = f"{detector}\n{path}\n{line}\n{commit or ''}"
    seen[place] += 1
    status, reason = proof(item, verify)
    return {
        "rule_id": f"trufflehog:{detector}",
        "title": f"{detector} secret",
        "severity": "high",
        "cwe": "CWE-798",
        "owasp": "A07:2021 Identification and Authentication Failures",
        "path": KEY_LIKE.sub(MASK, path),
        "line": line,
        "commit": commit,
        "author": LONG_STRING.sub(MASK, author)[:200] or None,
        "committed_at": when(str(git.get("timestamp") or "")),
        "evidence": MASK,
        "explanation": "A value that looks like a password, key or token is stored in the "
        "repository. Anyone who can read the code or its history can copy it.",
        "guidance": "Replace the key or password with the provider first, then remove it from "
        "the code and load it from a secret store. Deleting the line does not remove it from "
        "the history.",
        "proof_status": status,
        "proof_reason": reason,
        "checked": verify and not item.get("VerificationError"),
        "fingerprint": hashlib.sha256(f"{place}\n{seen[place]}".encode()).hexdigest(),
    }


def convert(results: list, verify: bool) -> tuple[list, list]:
    seen: Counter = Counter()
    findings = [convert_one(item, verify, seen) for item in results[:MAX_FINDINGS]]
    raw = [
        {"rule": f["rule_id"], "path": f["path"], "line": f["line"], "commit": f["commit"] or ""}
        for f in findings
    ]
    return findings, raw
