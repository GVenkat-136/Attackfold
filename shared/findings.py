"""The one finding format. Every scanner produces it, and nothing else is stored."""

import re
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingStatus(StrEnum):
    """What people decided to do about a finding. Separate from whether it is proven."""

    OPEN = "open"
    FIXED = "fixed"
    ACCEPTED_RISK = "accepted_risk"
    DISMISSED = "dismissed"


class ProofStatus(StrEnum):
    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"
    DISMISSED = "dismissed"


# Postgres refuses NUL in text, and none of these belong in a finding.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class FindingData(BaseModel):
    """Scanner output is untrusted, so every text field has a size limit."""

    @field_validator("*", mode="before")
    @classmethod
    def drop_control_characters(cls, value: object) -> object:
        return _CONTROL.sub("", value) if isinstance(value, str) else value

    rule_id: str = Field(max_length=200)
    title: str = Field(max_length=300)
    severity: Severity
    cwe: str | None = Field(default=None, max_length=20)
    owasp: str | None = Field(default=None, max_length=100)
    cve: str | None = Field(default=None, max_length=30)
    cvss: float | None = Field(default=None, ge=0, le=10)
    path: str = Field(max_length=1000)
    # 0 when the finding is about a whole file.
    line: int = Field(ge=0)
    commit: str | None = Field(default=None, max_length=64)
    author: str | None = Field(default=None, max_length=200)
    committed_at: datetime | None = None
    evidence: str = Field(max_length=500)
    explanation: str = Field(max_length=1000)
    guidance: str = Field(max_length=1000)
    proof_status: ProofStatus
    proof_reason: str = Field(max_length=300)
    # Whether something was actually tried. An untried result never undoes a confirmed one.
    checked: bool = False
    fingerprint: str = Field(min_length=64, max_length=64)


class RawRecord(BaseModel):
    """The only raw scanner data that is kept. Anything more is refused."""

    model_config = ConfigDict(extra="forbid")

    @field_validator("rule", "path", "commit", mode="before")
    @classmethod
    def drop_control_characters(cls, value: object) -> object:
        return _CONTROL.sub("", value) if isinstance(value, str) else value

    rule: str = Field(max_length=200)
    path: str = Field(max_length=1000)
    line: int = Field(ge=0)
    commit: str = Field(max_length=64)


class ScannerResult(BaseModel):
    output: "ScannerOutput"
    raw: list[RawRecord] = Field(max_length=5000)


class ScannerOutput(BaseModel):
    engine: str = Field(max_length=50)
    engine_version: str = Field(max_length=50)
    findings: list[FindingData] = Field(max_length=5000)
    truncated: bool = False
    # Files the scanner could not check, so their findings are not known.
    skipped: int = Field(default=0, ge=0)
    # A CycloneDX document. Its size is limited with the rest of the output.
    sbom: dict[str, Any] | None = None
